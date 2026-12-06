"""Build text-only learning-resource rows from relevant external PDFs."""
from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from collections import Counter, defaultdict
from pathlib import Path

from relevant import relevant_external
from scrub import Scrubber

MAX_SHARD_BYTES = 40 * 1024 * 1024
CHUNK_CHARS = 200 * 1024
PAGE_NUMBER = re.compile(r"^\s*\d{1,5}\s*$")
HYPHEN_BREAK = re.compile(r"(?<=\w)-\s*\n\s*(?=\w)")
BLANK_RUN = re.compile(r"\n(?:[ \t]*\n)+")


def norm_path(path: Path) -> str:
    """Use Windows extended paths where needed."""
    value = os.path.abspath(path)
    if os.name == "nt" and len(value) >= 248 and not value.startswith("\\\\?\\"):
        return "\\\\?\\" + value
    return value


def clean_pdf_text(value: str) -> str:
    value = value.replace("\r\n", "\n").replace("\r", "\n")
    value = HYPHEN_BREAK.sub("", value)
    lines = [line.rstrip() for line in value.split("\n") if not PAGE_NUMBER.fullmatch(line)]
    return BLANK_RUN.sub("\n\n", "\n".join(lines)).strip()


def extract(path: Path) -> tuple[str | None, str | None]:
    """Extract text, retrying once from a short temporary path on any failure."""
    input_path = norm_path(path)
    try:
        result = subprocess.run(["pdftotext", "-q", "-enc", "UTF-8", input_path, "-"],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=90, check=True)
        return result.stdout.decode("utf-8", errors="replace"), None
    except subprocess.TimeoutExpired:
        first_kind = "timeout"
    except (OSError, subprocess.CalledProcessError):
        first_kind = "failed"

    temp_path = None
    try:
        fd, temp_path = tempfile.mkstemp(prefix="pdf-", suffix=".pdf")
        os.close(fd)
        shutil.copyfile(input_path, temp_path)
        result = subprocess.run(["pdftotext", "-q", "-enc", "UTF-8", temp_path, "-"],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=90, check=True)
        return result.stdout.decode("utf-8", errors="replace"), None
    except subprocess.TimeoutExpired:
        return None, "timeout"
    except (OSError, subprocess.CalledProcessError):
        return None, first_kind
    finally:
        if temp_path:
            try:
                os.unlink(temp_path)
            except OSError:
                pass


def split_row(row: dict) -> list[dict]:
    text = row["text"]
    if len(json.dumps(row, ensure_ascii=False).encode("utf-8")) <= MAX_SHARD_BYTES:
        return [row]
    chunks = []
    for index, start in enumerate(range(0, len(text), CHUNK_CHARS), 1):
        item = dict(row)
        item["doc_id"] = f"{row['doc_id']}-p{index:03d}"
        item["text"] = text[start:start + CHUNK_CHARS]
        chunks.append(item)
    return chunks


def row_from_manifest(manifest: dict, text: str, scrubber: Scrubber) -> dict:
    row = {
        "doc_id": manifest["doc_id"],
        "source": manifest.get("source", "unknown"),
        "title": scrubber.scrub(str(manifest.get("title") or "")),
        "kind": manifest.get("kind"),
        "doc_type": manifest.get("doc_type"),
        "licence_id": manifest.get("licence_id"),
        "licence_url": manifest.get("licence_url"),
        "licence_scope": manifest.get("licence_scope"),
        "nc": bool(manifest.get("nc", False)),
        "status": manifest.get("status"),
        "url": manifest.get("url"),
        "sha256": manifest.get("sha256"),
        "field": manifest.get("field"),
        "level": manifest.get("level"),
        "skills": manifest.get("skills"),
        "text": scrubber.scrub(text),
    }
    if "pages" in manifest:
        row["pages"] = manifest["pages"]
    return row


def build(ext_dir: Path, seed_ref: str, out_dir: Path, workers: int = 4) -> dict:
    start = time.monotonic()
    manifest_rows = sorted((r for r in relevant_external(ext_dir, seed_ref)
                            if str(r.get("format", "")).lower() == "pdf"),
                           key=lambda r: (str(r.get("source", "unknown")), str(r.get("doc_id", ""))))
    stats = Counter(total=len(manifest_rows), needs_ocr=sum(r.get("needs_ocr") is True for r in manifest_rows))
    pdf_bytes = 0
    pdf_bytes_by_source = Counter()
    pdf_bytes_by_source_status = Counter()
    for manifest in manifest_rows:
        path = ext_dir / "raw" / str(manifest.get("source", "")) / str(manifest.get("file", ""))
        if path.is_file():
            size = path.stat().st_size
            pdf_bytes += size
            source = re.sub(r"[^A-Za-z0-9_-]", "_", str(manifest.get("source", "unknown"))) or "unknown"
            status = str(manifest.get("status") or "unknown")
            pdf_bytes_by_source[source] += size
            pdf_bytes_by_source_status[f"{source}/{status}"] += size
    out_dir.mkdir(parents=True, exist_ok=True)
    scrub_counts = Counter()
    by_source = Counter()
    by_status = Counter()
    out_bytes_by_source = Counter()
    out_bytes_by_status = Counter()
    out_bytes_by_source_status = Counter()
    shard_states = {}
    shard_counts = Counter()

    def write_row(row: dict) -> None:
        source = re.sub(r"[^A-Za-z0-9_-]", "_", str(row["source"])) or "unknown"
        encoded = (json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
        if len(encoded) > MAX_SHARD_BYTES:
            raise ValueError("row exceeds shard limit after chunking")
        state = shard_states.get(source)
        if state is None or state[1] + len(encoded) > MAX_SHARD_BYTES:
            if state is not None:
                state[0].close()
            number = shard_counts[source]
            shard_counts[source] += 1
            handle = (out_dir / f"{source}-pdf-{number:03d}.jsonl").open("wb")
            state = [handle, 0]
            shard_states[source] = state
        state[0].write(encoded)
        state[1] += len(encoded)
        by_source[source] += 1
        status = str(row.get("status") or "unknown")
        by_status[status] += 1
        out_bytes_by_source[source] += len(encoded)
        out_bytes_by_status[status] += len(encoded)
        out_bytes_by_source_status[f"{source}/{status}"] += len(encoded)

    def work(manifest: dict):
        if manifest.get("needs_ocr") is True:
            return "needs_ocr", None, 0
        path = ext_dir / "raw" / str(manifest.get("source", "")) / str(manifest.get("file", ""))
        if not path.is_file():
            return "failed", None, 0
        extracted, error = extract(path)
        if error:
            return error, None, 0
        cleaned = clean_pdf_text(extracted or "")
        if len(cleaned) < 200:
            return "empty", None, 0
        local_scrubber = Scrubber()
        row = row_from_manifest(manifest, cleaned, local_scrubber)
        return "extracted", split_row(row), path.stat().st_size, local_scrubber.counts

    # Do extraction concurrently; map preserves input order for deterministic output.
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
            for item in pool.map(work, manifest_rows):
                result, rows, size = item[:3]
                stats[result] += 1
                if len(item) > 3:
                    scrub_counts.update(item[3])
                if rows:
                    stats["extracted_files"] += 1
                    stats["pdf_bytes_extracted"] += size
                    for row in rows:
                        write_row(row)
    finally:
        for handle, _ in shard_states.values():
            handle.close()
    stats["text_bytes_out"] = sum(out_bytes_by_source.values())
    stats["seconds"] = round(time.monotonic() - start, 2)
    stats["scrub_counts"] = dict(sorted(scrub_counts.items()))
    stats["rows_by_source"] = dict(sorted(by_source.items()))
    stats["rows_by_status"] = dict(sorted(by_status.items()))
    stats["text_bytes_by_source"] = dict(sorted(out_bytes_by_source.items()))
    stats["text_bytes_by_status"] = dict(sorted(out_bytes_by_status.items()))
    stats["text_bytes_by_source_status"] = dict(sorted(out_bytes_by_source_status.items()))
    stats["pdf_bytes_total"] = pdf_bytes
    stats["pdf_bytes_by_source"] = dict(sorted(pdf_bytes_by_source.items()))
    stats["pdf_bytes_by_source_status"] = dict(sorted(pdf_bytes_by_source_status.items()))
    stats["shards"] = dict(sorted(shard_counts.items()))
    return dict(stats)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--ext-dir", required=True, type=Path)
    parser.add_argument("--seed-ref", default="origin/v2-final")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    if shutil.which("pdftotext") is None:
        raise SystemExit("pdftotext is not available on PATH")
    summary = build(args.ext_dir, args.seed_ref, args.out, args.workers)
    print(json.dumps(summary, sort_keys=True))


if __name__ == "__main__":
    main()
