#!/usr/bin/env python3
"""Audit a local ZIP with aggregate-only output and no files extracted to disk.

Run from the repository root with Python 3.8+ and Poppler's pdftotext.
Sampling uses size and CRC32 as a deduplication proxy. Text classes describe
poppler output for the first four pages, with sparse text flagging OCR candidates.
T041's manifest hashes cover grouped sources, so the exact byte comparison uses
the KB and reconciled seed catalogs that record file-level hashes.
"""

import argparse
from collections import Counter
from pathlib import PurePosixPath
import hashlib
import json
import os
import posixpath
import re
import shutil
import stat
import subprocess
import unicodedata
import zipfile
import zlib

BUCKETS = (2**16, 2**20, 2**23, 2**26)
SAMPLE_SEED = "archive-pdf-intake-v1"
KNOWN_SUFFIXES = {".docx", ".html", ".ipynb", ".json", ".md", ".pdf", ".pptx", ".rst", ".txt"}
CODE_REFS = {
    "kb": "9c1beab5091bc1617e0dbe81e3d421142f603450",
    "t041": "d7f472e0db1a55b9448caf96a0818ef532cb412d",
    "reconciled": "e9a6d702b4068db70d963eaf8be42d682eaa7abf",
}
KB_ROOT = "experiments/knowledge_graphs/kg/cs"
KB_FILES = (f"{KB_ROOT}/sources.json", f"{KB_ROOT}/ext/sources.json")
SEED_FILE = re.compile(r"seed_data/kg/[^/]+/(documents|kg_question_sources)\.json")
FULL_SHA = re.compile(r"[0-9a-fA-F]{64}")
TEXT_CLASSES = (
    "usable_text", "low_or_no_text", "unreadable_pdf", "archive_read_error", "timeout",
)


def git_output(*args):
    return subprocess.check_output(["git", *args], stderr=subprocess.DEVNULL)


def source_hashes():
    seed_tree = git_output("ls-tree", "-r", "--name-only", CODE_REFS["reconciled"], "seed_data/kg")
    seed_files = [path for path in seed_tree.decode().splitlines() if SEED_FILE.fullmatch(path)]
    if not seed_files:
        raise ValueError("Missing reconciled seed manifests")
    catalogs = {}
    for name, paths in (("kb", KB_FILES), ("reconciled", seed_files)):
        hashes = set()
        for path in paths:
            rows = json.loads(git_output("show", f"{CODE_REFS[name]}:{path}"))
            hashes.update(
                value.lower()
                for row in rows
                if isinstance(value := row.get("sha256"), str) and FULL_SHA.fullmatch(value)
            )
        if not hashes:
            raise ValueError("Missing file-level hashes")
        catalogs[name] = hashes
    return catalogs


def inventory(archive):
    sizes = Counter()
    anomalies = Counter()
    suffixes = Counter()
    raw_names = set()
    norm_names = set()
    fingerprints = {}
    for entry in archive.infolist():
        raw = entry.orig_filename
        name = raw.replace("\\", "/")
        parts = name.split("/")
        anomalies["unsafe_or_nonportable_path_entries"] += (
            name.startswith("/") or ".." in parts or "\\" in raw
            or bool(re.match(r"^[A-Za-z]:", name)) or "\x00" in raw
        )
        anomalies["encrypted_entries"] += bool(entry.flag_bits & 1)
        symlink = stat.S_ISLNK(entry.external_attr >> 16)
        anomalies["symlink_entries"] += symlink
        repeated = raw in raw_names
        anomalies["repeated_exact_path_entries"] += repeated
        if not repeated:
            raw_names.add(raw)
            key = unicodedata.normalize("NFC", posixpath.normpath(name)).casefold()
            anomalies["distinct_normalization_collision_paths"] += key in norm_names
            norm_names.add(key)

        if entry.is_dir():
            sizes["directory_entries"] += 1
            continue
        sizes["file_entries"] += 1
        sizes["uncompressed_file_bytes"] += entry.file_size
        sizes["compressed_file_bytes"] += entry.compress_size
        sizes["zero_byte_files"] += not entry.file_size
        suffix = PurePosixPath(name).suffix.lower()
        suffixes[suffix if suffix in KNOWN_SUFFIXES else "other" if suffix else "no_extension"] += 1
        sidecar = parts[0] == "__MACOSX" or parts[-1].startswith("._")
        sizes["metadata_entries"] += sidecar
        if suffix != ".pdf":
            continue
        if sidecar:
            sizes["metadata_pdf_entries"] += 1
        elif symlink:
            sizes["symlink_pdf_entries"] += 1
        else:
            sizes["payload_pdf_entries"] += 1
            fingerprints.setdefault((entry.file_size, entry.CRC), entry)

    sizes["entries"] = len(archive.infolist())
    anomalies.setdefault("distinct_normalization_collision_paths", 0)
    sizes["unique_payload_pdf_size_crc32_pairs"] = len(fingerprints)
    sizes["repeat_payload_pdf_size_crc32_pairs"] = sizes["payload_pdf_entries"] - len(fingerprints)
    return dict(sizes), dict(anomalies), dict(suffixes), fingerprints


def sample(fingerprints, per_bucket):
    groups = {bound: [] for bound in (*BUCKETS, None)}
    for (size, crc), entry in fingerprints.items():
        bound = next((limit for limit in BUCKETS if size <= limit), None)
        order = hashlib.sha256(f"{SAMPLE_SEED}:{size}:{crc}".encode()).digest()
        groups[bound].append((order, entry))
    for bound, entries in groups.items():
        selected = sorted(entries, key=lambda item: item[0])[:per_bucket] if bound else []
        yield bound, len(entries), [entry for _, entry in selected]


def inspect_pdf(archive, entry):
    if entry.compress_size > BUCKETS[-1]:
        return "archive_read_error", None
    try:
        payload = archive.read(entry)
    except (EOFError, OSError, RuntimeError, NotImplementedError, zipfile.BadZipFile, zlib.error):
        return "archive_read_error", None
    digest = hashlib.sha256(payload).hexdigest()
    try:
        result = subprocess.run(
            ["pdftotext", "-q", "-f", "1", "-l", "4", "-enc", "UTF-8", "-", "-"],
            input=payload, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=20, check=False,
        )
    except subprocess.TimeoutExpired:
        return "timeout", digest
    if result.returncode:
        return "unreadable_pdf", digest
    if len(result.stdout.decode("utf-8", errors="replace").strip()) > 80:
        return "usable_text", digest
    return "low_or_no_text", digest


def audit(archive_path, per_bucket, catalogs):
    with open(archive_path, "rb") as handle, zipfile.ZipFile(handle) as archive:
        size = os.fstat(handle.fileno()).st_size
        # ZipFile already resolved the central-directory start, including ZIP64 offsets.
        handle.seek(archive.start_dir)
        trailer = hashlib.sha256()
        for block in iter(lambda: handle.read(2**20), b""):
            trailer.update(block)
        summary, anomalies, extensions, fingerprints = inventory(archive)
        strata = []
        for limit, count, selected in sample(fingerprints, per_bucket):
            classes = Counter(dict.fromkeys(TEXT_CLASSES, 0))
            matches = Counter(dict.fromkeys(catalogs, 0))
            any_catalog = 0
            for entry in selected:
                status, digest = inspect_pdf(archive, entry)
                classes[status] += 1
                in_seed = {name for name, hashes in catalogs.items() if digest in hashes}
                any_catalog += bool(in_seed)
                matches.update(in_seed)
            strata.append({
                "max_pdf_bytes": limit,
                "distinct_size_crc32_pairs": count,
                "sampled": len(selected),
                "classification": dict(classes),
                "sha256_matches": dict(matches),
                "sha256_matches_any_catalog": any_catalog,
            })
    return {
        "archive_bytes": size,
        "archive_sha256_from_central_directory_to_eof": trailer.hexdigest(),
        "inventory": summary,
        "path_and_entry_anomalies": anomalies,
        "file_extensions": extensions,
        "sample_seed": SAMPLE_SEED,
        "samples_per_size_stratum": per_bucket,
        "pdftotext_version": subprocess.run(
            ["pdftotext", "-v"], capture_output=True, text=True, check=True,
        ).stderr.splitlines()[0],
        "code_refs_inspected": CODE_REFS,
        "distinct_sha256_values_per_file_catalog": {name: len(hashes) for name, hashes in catalogs.items()},
        "strata": strata,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive")
    parser.add_argument("--per-bucket", type=int, default=24)
    args = parser.parse_args()
    if args.per_bucket <= 0:
        parser.error("--per-bucket must be positive")
    if not shutil.which("pdftotext"):
        parser.exit(1, "Required local command unavailable: pdftotext\n")
    try:
        catalogs = source_hashes()
        report = audit(args.archive, args.per_bucket, catalogs)
    except (OSError, zipfile.BadZipFile, ValueError, subprocess.CalledProcessError):
        parser.exit(1, "Archive or pinned source catalogs could not be read; no report written.\n")
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
