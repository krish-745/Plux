"""Check a local submission archive or an unpacked rehearsal tree."""

import argparse
import csv
from dataclasses import dataclass
import io
import json
import math
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import subprocess
import tarfile
import tempfile
import uuid
import xml.etree.ElementTree as ET
import zipfile
import zlib


REPO = Path(__file__).resolve().parents[2]
MANIFEST = REPO / "ops/submission/manifest.yaml"
PRIVATE_FILES = {
    ".git", ".claude", ".entire", ".anonymity-local", "team.yaml",
    "agents.md", "claude.md", "node_modules", "__pycache__", ".env",
    ".venv", ".next", ".ds_store",
}
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff", ".heic", ".avif"}
METADATA_LIMIT = 16 * 1024**2


@dataclass
class Check:
    name: str
    failures: list[str]
    skipped: list[str]

    def output(self):
        status = "FAIL" if self.failures else "UNCHECKED" if self.skipped else "PASS"
        detail = "; ".join(self.failures + self.skipped) or "OK"
        return f"| {self.name} | {status} | {detail.replace('|', '/')} |"


def command(args, *, cwd=None, env=None, timeout=60):
    return subprocess.run(
        args, cwd=cwd, env=env, capture_output=True, check=True, timeout=timeout,
    ).stdout


def copy_artifact(source, target, manifest, team, check):
    """Return archive comments. Copy only ordinary files and directories."""
    if source.is_dir():
        check.skipped.append("ZIP filename and password protection require the final ZIP")
        for path in source.rglob("*"):
            relative = path.relative_to(source)
            destination = target / relative
            if path.is_symlink() or not (path.is_file() or path.is_dir()):
                check.failures.append("stand-in contains a link or special file")
                continue
            if path.is_dir():
                destination.mkdir(parents=True, exist_ok=True)
            else:
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, destination)
        return []

    if source.name != manifest["archive"]["path"].format(team_code=team):
        check.failures.append("wrong archive filename")
    password = os.getenv("SUBMISSION_ZIP_PASSWORD")
    comments = []
    with zipfile.ZipFile(source) as bundle:
        comments.append(bundle.comment)
        files = [entry for entry in bundle.infolist() if not entry.is_dir()]
        if not files or any(not entry.flag_bits & 1 for entry in files):
            check.failures.append("archive contents must be password protected")
        seen = set()
        encrypted_unreadable = False
        for entry in bundle.infolist():
            name = entry.orig_filename.rstrip("/")
            parts = name.split("/")
            mode = stat.S_IFMT(entry.external_attr >> 16)
            filesystem_key = name.casefold()
            if (
                not name or "\\" in name or ":" in name
                or any(ord(char) < 32 or ord(char) == 127 for char in name)
                or any(part in {"", ".", ".."} for part in parts)
                or filesystem_key in seen
                or mode not in (0, stat.S_IFDIR if entry.is_dir() else stat.S_IFREG)
            ):
                check.failures.append("unsafe or duplicate ZIP entry")
                continue
            seen.add(filesystem_key)
            destination = target.joinpath(*parts)
            comments.append(entry.comment)
            if entry.is_dir():
                destination.mkdir(parents=True, exist_ok=True)
            elif entry.flag_bits & 1 and not password:
                encrypted_unreadable = True
            else:
                destination.parent.mkdir(parents=True, exist_ok=True)
                with bundle.open(entry, pwd=password.encode() if password else None) as incoming:
                    with destination.open("xb") as outgoing:
                        shutil.copyfileobj(incoming, outgoing)
        if encrypted_unreadable:
            check.failures.append("set SUBMISSION_ZIP_PASSWORD to extract the ZIP")
    return comments


def check_layout(root, manifest, team, check):
    selected = {}
    allowed = list(manifest["prototype_support"])
    for artifact in manifest["artifacts"]:
        choices = [path.format(team_code=team) for path in artifact["paths"]]
        allowed.extend(choices)
        existing = []
        for choice in choices:
            path = root / choice
            if choice.endswith("/"):
                if path.is_dir() and any(item.is_file() for item in path.rglob("*")):
                    existing.append(path)
            elif path.is_file() and path.stat().st_size:
                existing.append(path)
        if len(existing) == 1:
            selected[artifact["id"]] = existing[0]
        else:
            reason = "missing required file or nonempty directory" if not existing else "multiple alternatives"
            check.failures.append(f"{reason}: {' or '.join(choices)}")

    unexpected = 0
    for path in root.rglob("*"):
        relative = path.relative_to(root).as_posix()
        known = any(
            relative == item.rstrip("/")
            or (item.endswith("/") and relative.startswith(item))
            or (path.is_dir() and item.startswith(relative + "/"))
            for item in allowed
        )
        private = any(part.casefold() in PRIVATE_FILES for part in PurePosixPath(relative).parts)
        if (not known or private) and path.is_file():
            unexpected += 1
        elif (not known or private) and path.is_dir() and not any(path.iterdir()):
            unexpected += 1
    if unexpected:
        check.failures.append(f"unexpected file or empty directory ({unexpected}); see manifest allowlist")
    if "profiles" in selected:
        profiles = selected["profiles"]
        minimum = next(item["min_profiles"] for item in manifest["artifacts"] if item["id"] == "profiles")
        try:
            if profiles.suffix == ".csv":
                with profiles.open(newline="", encoding="utf-8-sig") as handle:
                    rows = list(csv.DictReader(handle))
            else:
                rows = json.loads(profiles.read_text(encoding="utf-8-sig"))
            if not isinstance(rows, list) or any(not isinstance(row, dict) or not row for row in rows):
                raise ValueError
            if len(rows) < minimum:
                check.failures.append(f"student profile extract has {len(rows)} rows (minimum {minimum})")
        except (OSError, ValueError, csv.Error):
            check.failures.append("student profile extract is unreadable")
    return selected


def read_text(path):
    if path.suffix.lower() == ".pdf":
        return command(["pdftotext", "-layout", path, "-"]).decode("utf-8", errors="replace")
    return path.read_text(encoding="utf-8-sig")


def check_media(root, selected, manifest, main_pages, pages, video):
    pdfs = [path for path in root.rglob("*") if path.is_file() and path.suffix.lower() == ".pdf"]
    report = selected.get("report")
    if not report:
        pages.skipped.append("report PDF missing")
    if pdfs and not shutil.which("pdfinfo"):
        pages.skipped.append("pdfinfo unavailable")
    elif pdfs:
        report_rule = next(item for item in manifest["artifacts"] if item["id"] == "report")
        for path in pdfs:
            try:
                info = command(["pdfinfo", path]).decode(errors="replace")
                count = int(re.search(r"(?m)^Pages:\s+(\d+)$", info).group(1))
                if count < 1:
                    raise ValueError
                if path == report:
                    effective = count
                    if main_pages:
                        start, end = main_pages
                        if not 1 <= start <= end <= count:
                            pages.failures.append("main-page range outside report PDF")
                            continue
                        effective = end - start + 1
                    limit = report_rule["max_main_pages"]
                    if effective > limit:
                        pages.failures.append(f"report has {effective} counted pages (limit {limit})")
            except (OSError, subprocess.SubprocessError, AttributeError, ValueError):
                pages.failures.append("unable to read PDF page count")

    if "demo" not in selected:
        video.skipped.append("demo MP4 missing")
    elif not shutil.which("ffprobe"):
        video.skipped.append("ffprobe unavailable")
    else:
        rule = next(item for item in manifest["artifacts"] if item["id"] == "demo")
        try:
            seconds = float(command([
                "ffprobe", "-v", "error", "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1", selected["demo"],
            ]))
            if not math.isfinite(seconds) or not rule["min_seconds"] <= seconds <= rule["max_seconds"]:
                video.failures.append(f"demo duration {seconds:.2f}s is outside 180–300s")
        except (OSError, subprocess.SubprocessError, ValueError):
            video.failures.append("unable to read video duration")


def strings(data):
    """Convert printable binary metadata, including UTF-16 fields, to scan text."""
    yield from (item.decode("utf-8", errors="replace") for item in re.findall(rb"[^\x00-\x1f\x7f]{3,}", data))
    for encoding, pattern in [
        ("utf-16-le", rb"(?:[\x20-\x7e]\x00){3,}"),
        ("utf-16-be", rb"(?:\x00[\x20-\x7e]){3,}"),
    ]:
        yield from (item.decode(encoding) for item in re.findall(pattern, data))


def inflate_metadata(data):
    inflater = zlib.decompressobj()
    decoded = inflater.decompress(data, METADATA_LIMIT + 1)
    if len(decoded) > METADATA_LIMIT or not inflater.eof:
        raise ValueError("invalid or oversized compressed metadata")
    return decoded


def png_metadata(path):
    with path.open("rb") as handle:
        if handle.read(8) != b"\x89PNG\r\n\x1a\n":
            raise ValueError("invalid PNG header")
        while header := handle.read(8):
            if len(header) != 8:
                raise ValueError("invalid PNG chunk header")
            length, kind = int.from_bytes(header[:4], "big"), header[4:]
            if kind in {b"tEXt", b"zTXt", b"iTXt", b"eXIf"}:
                if length > METADATA_LIMIT:
                    raise ValueError("oversized PNG metadata")
                payload = handle.read(length)
                if len(payload) != length:
                    raise ValueError("truncated PNG metadata")
                yield payload
                if kind == b"zTXt":
                    _, compressed = payload.split(b"\0", 1)
                    yield inflate_metadata(compressed[1:])
                elif kind == b"iTXt":
                    _, fields = payload.split(b"\0", 1)
                    if fields[:1] == b"\x01":
                        yield inflate_metadata(fields[2:].split(b"\0", 2)[2])
                handle.seek(4, io.SEEK_CUR)
            else:
                handle.seek(length + 4, io.SEEK_CUR)
            if kind == b"IEND":
                return
        raise ValueError("missing PNG end chunk")


def raw_strings(handle):
    """Yield strings while preserving terms across read boundaries."""
    overlap = b""
    while chunk := handle.read(1024 * 1024):
        yield from strings(overlap + chunk)
        overlap = chunk[-4096:]


def scan_metadata(root, comments, output, check):
    with output.open("w", encoding="utf-8") as report:
        for comment in comments:
            report.write("\n".join(strings(comment)) + "\n")
        for path in root.rglob("*"):
            if not path.is_file():
                continue
            report.write(path.relative_to(root).as_posix() + "\n")
            suffix = path.suffix.lower()
            try:
                if suffix == ".pdf":
                    if shutil.which("pdfinfo"):
                        for params in [[], ["-meta"]]:
                            report.write(command(["pdfinfo", *params, path]).decode(errors="replace") + "\n")
                    elif "structured PDF metadata: pdfinfo unavailable" not in check.skipped:
                        check.skipped.append("structured PDF metadata: pdfinfo unavailable")
                    with path.open("rb") as handle:
                        for line in raw_strings(handle):
                            report.write(line + "\n")
                elif suffix == ".png":
                    for data in png_metadata(path):
                        report.write("\n".join(strings(data)) + "\n")
                elif suffix in IMAGE_SUFFIXES:
                    if shutil.which("exiftool"):
                        report.write(command([
                            "exiftool", "-a", "-G1", "-s", "-EXIF:all", "-IPTC:all", "-XMP:all", path,
                        ]).decode(errors="replace") + "\n")
                    else:
                        # Fall back to printable EXIF, IPTC and XMP string fields.
                        with path.open("rb") as handle:
                            for line in raw_strings(handle):
                                report.write(line + "\n")
                elif suffix in {".docx", ".xlsx", ".pptx", ".zip"}:
                    with zipfile.ZipFile(path) as bundle:
                        for comment in [bundle.comment, *(item.comment for item in bundle.infolist())]:
                            report.write("\n".join(strings(comment)) + "\n")
                        if suffix != ".zip" and "docProps/core.xml" in bundle.namelist():
                            entry = bundle.getinfo("docProps/core.xml")
                            if entry.file_size > METADATA_LIMIT:
                                raise ValueError("oversized Office metadata")
                            core = ET.fromstring(bundle.read(entry))
                            report.write("\n".join(core.itertext()) + "\n")
            except (OSError, subprocess.SubprocessError, ValueError, IndexError, LookupError,
                    RuntimeError, ET.ParseError, zipfile.BadZipFile, zlib.error):
                check.failures.append(f"unreadable {suffix or 'file'} metadata")


def scan_anonymity(scan_root, source, terms, label, check):
    """Use the repository's scanner and its local term sources on a scratch index."""
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull, LC_ALL="C")
    scan_root.mkdir()
    command(["git", "init", "-q", scan_root], env=env)
    for name in ("team.yaml", ".anonymity-local"):
        if (terms / name).is_file():
            shutil.copyfile(terms / name, scan_root / name)
        elif name == "team.yaml":
            check.failures.append("team.yaml term source missing")
        else:
            check.skipped.append("site-specific terms: .anonymity-local unavailable")

    payload = scan_root / "payload"
    if source.is_dir():
        shutil.copytree(source, payload, copy_function=os.link, ignore=shutil.ignore_patterns(".git"))
    else:
        payload.mkdir()
        os.link(source, payload / "metadata.txt")
    command(["git", "add", "-N", "-f", "--", "payload"], cwd=scan_root, env=env, timeout=120)
    env["BASH_ENV"] = str(Path(__file__).with_name("scanner-env.sh"))
    result = subprocess.run(
        ["bash", REPO / "scripts/anonymity-check.sh"], cwd=scan_root, env=env,
        capture_output=True, text=True, errors="replace", timeout=300,
    )
    if result.returncode:
        categories = []
        for heading in result.stdout.splitlines():
            if heading.startswith("FAIL email address found:"):
                categories.append("email address")
            elif heading.startswith("FAIL roll-number pattern found:"):
                categories.append("roll-number pattern")
            elif heading.startswith("FAIL '"):
                categories.append("private term or path")
        for category in sorted(set(categories) or {"scanner reported a finding"}):
            check.failures.append(f"{label}: {category}")
    elif result.stderr or "PASS anonymity check" not in result.stdout:
        check.failures.append(f"{label}: scanner reported an execution error")


def model_declarations(text, key):
    model = r"([A-Za-z0-9][A-Za-z0-9._:/+-]*)"
    pattern = rf"(?m)^\s*\|?\s*\x60?{key}\x60?(?:[ \t]*[=|:][ \t]*|[ \t]+)\x60?{model}"
    return set(re.findall(pattern, text))


def csv_rows(path):
    with path.open(newline="", encoding="utf-8-sig") as handle:
        table = csv.DictReader(handle)
        if not table.fieldnames or len(set(table.fieldnames)) != len(table.fieldnames):
            raise ValueError("invalid header")
        rows = []
        for row in table:
            if None in row or any(value is None for value in row.values()):
                raise ValueError("invalid row")
            rows.append(tuple(sorted((key.strip(), value.strip()) for key, value in row.items())))
        return sorted(rows)


def credits_lines(text, title):
    heading = re.search(rf"(?mi)^[ \t]*(?:#+[ \t]+)?{re.escape(title)}:?[ \t]*$", text)
    if not heading:
        return []
    section = re.split(r"(?m)^[ \t]*#+[ \t]+", text[heading.end():], maxsplit=1)[0]
    return sorted(
        " ".join(line.split())
        for line in re.findall(r"(?m)^[ \t]*(?:[-*•]|\d+[.)])[ \t]+(.+)$", section)
    )


def check_credits(root, files, rules, report_source, models, agreement, entrypoint):
    readme = files.get("readme")
    if readme:
        readme_text = read_text(readme)
        links = re.findall(r"\[[^]\n]+\]\(([^)\s]+)\)", readme_text)
        relative_links = {
            (readme.parent / path.split("#", 1)[0]).resolve()
            for path in links if not path.startswith(("/", "#")) and "://" not in path
        }
        for doc in rules["readme_links"]:
            if files.get(doc) not in relative_links:
                entrypoint.failures.append(f"README lacks a working {doc} link")
        if any("prd_v2" in path.casefold() for path in links):
            entrypoint.failures.append("README links the internal PRD")
    else:
        entrypoint.failures.append("README missing")

    report = report_source or files.get("report")
    if report and readme and "env" in files:
        try:
            texts = [read_text(path) for path in [files["env"], readme, report]]
            for index, key in enumerate(rules["models"]):
                values = [model_declarations(text, key) for text in texts]
                if index and not any(values):
                    continue
                if any(len(value) != 1 for value in values):
                    models.failures.append(f"{key} missing or ambiguous in env, README or report")
                elif not all(value == values[0] for value in values[1:]):
                    models.failures.append(f"{key} differs across env, README and report")
        except (OSError, subprocess.SubprocessError, UnicodeError):
            models.failures.append("model declarations unreadable (PDF text needs pdftotext)")
    else:
        models.failures.append("model comparison needs env, README and report text")

    source = root / rules["prototype_sources"]
    try:
        left = csv_rows(source)
        right = csv_rows(files["sources"])
        if not left or not right or left != right:
            agreement.failures.append("sources lists differ or are empty")
    except (OSError, KeyError, csv.Error, UnicodeError, ValueError):
        agreement.failures.append("sources CSV missing or malformed in prototype or data")

    try:
        left = credits_lines(read_text(files[rules["prototype_credits"]]), rules["section"])
        right = credits_lines(read_text(files[rules["data_credits"]]), rules["section"])
        if not left or not right or left != right:
            agreement.failures.append("credits lists differ or are empty")
    except (OSError, KeyError, subprocess.SubprocessError, UnicodeError):
        agreement.failures.append("credits lists unreadable in prototype or data")


def check_compose(files, limits, boot, blocked, config, cold):
    if "compose" not in files:
        config.failures.append("prototype/docker-compose.yml missing")
        cold.skipped.append("Compose project missing")
        return
    if not shutil.which("docker"):
        config.failures.append("Docker unavailable for compose config")
        cold.skipped.append("Docker unavailable")
        return
    compose = files["compose"]
    project = compose.parent
    env = {
        key: value for key, value in os.environ.items()
        if not key.startswith(("COMPOSE_", "LLM_", "EMBEDDING_", "OPENROUTER_"))
    }
    env.update(LLM_FAKE="1", LLM_API_KEY="", DOCKER_DEFAULT_PLATFORM=limits["platform"])
    project_name = "release-check-" + uuid.uuid4().hex[:12]
    prefix = [
        "docker", "compose", "--project-directory", project,
        "--project-name", project_name, "-f", compose,
    ]
    if "env" in files:
        prefix.extend(["--env-file", files["env"]])
    try:
        definition = json.loads(command([*prefix, "config", "--format", "json"], cwd=project, env=env))
        services = definition["services"]
        if not services:
            config.failures.append("Compose has no services")
        for service in services.values():
            if service.get("container_name"):
                config.failures.append("service uses a fixed container name")
            build = service.get("build")
            if build:
                context = (project / build["context"]).resolve()
                dockerfile = (context / build.get("dockerfile", "Dockerfile")).resolve()
                if not context.is_relative_to(project) or not dockerfile.is_relative_to(project):
                    config.failures.append("build context or Dockerfile escapes packaged prototype")
                elif not context.is_dir() or not dockerfile.is_file():
                    config.failures.append("build context or Dockerfile missing from packaged prototype")
            if service.get("platform", limits["platform"]) != limits["platform"]:
                config.failures.append("service platform differs from linux/arm64")
            reservations = service.get("deploy", {}).get("resources", {}).get("reservations", {})
            if service.get("gpus") or service.get("runtime") == "nvidia" or any(
                "gpu" in device.get("capabilities", []) for device in reservations.get("devices", [])
            ):
                config.failures.append("service requests a GPU")
            if any(
                mount.get("type") == "bind"
                and not (project / mount["source"]).resolve().is_relative_to(project)
                for mount in service.get("volumes", [])
            ):
                config.failures.append("service bind mount escapes packaged prototype")
        for kind in ("volumes", "networks"):
            if any(
                item.get("external") or not item.get("name", "").startswith(project_name + "_")
                for item in definition.get(kind, {}).values()
            ):
                config.failures.append(f"Compose {kind} are not isolated to the scratch project")
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError):
        config.failures.append("docker compose config failed")

    if not boot:
        cold.skipped.append("run with --boot on a clean arm64 Docker host")
        return
    if config.failures:
        cold.failures.append("Compose configuration failed before boot")
        return
    if blocked:
        cold.skipped.append("artifact has release-check failures")
        return
    try:
        arch = command(["docker", "info", "--format", "{{.OSType}}/{{.Architecture}}"], env=env).strip()
    except (OSError, subprocess.SubprocessError):
        cold.failures.append("Docker daemon unavailable")
        return
    if arch not in {b"linux/arm64", b"linux/aarch64"}:
        cold.failures.append("cold boot requires a linux/arm64 Docker daemon")
        return
    try:
        command(
            [*prefix, "up", "--build", "--pull", "never", "--wait", "--wait-timeout", "300"],
            cwd=project, env=env, timeout=1200,
        )
    except (OSError, subprocess.SubprocessError):
        cold.failures.append("docker compose up failed or services were not ready")
    finally:
        try:
            command([*prefix, "down", "--volumes", "--remove-orphans"], cwd=project, env=env)
        except (OSError, subprocess.SubprocessError):
            cold.failures.append("scratch Compose project cleanup failed")


def docker_layers(tags, scratch, destination, limits, check):
    if not tags or not shutil.which("docker"):
        check.skipped.append("supply --image with locally built image tags and Docker")
        return
    saved = scratch / "images.tar"
    try:
        images = json.loads(command(["docker", "image", "inspect", *tags]))
        sizes = {image["Id"]: image["Size"] for image in images}
        if sum(sizes.values()) >= limits["image_bytes_exclusive"]:
            check.failures.append("selected images total 5 GB or more")
        if any(f"{image['Os']}/{image['Architecture']}" != limits["platform"] for image in images):
            check.failures.append("selected images include a non-linux/arm64 image")
        command(["docker", "save", "-o", saved, *tags], timeout=1200)
        with tarfile.open(saved) as archive, destination.open("w", encoding="utf-8") as output:
            index = json.load(archive.extractfile("manifest.json"))
            configs = {record["Config"] for record in index}
            layers = {layer for record in index for layer in record["Layers"]}
            if not layers:
                raise ValueError("image save contained no layers")
            for name in configs:
                config = json.load(archive.extractfile(name))
                # Scan decoded strings as well as labels and build history in the JSON.
                output.write(json.dumps(config, ensure_ascii=False) + "\n")
                for item in config.get("config", {}).get("Env", []):
                    output.write(item + "\n")
            for name in layers:
                with archive.extractfile(name) as stream, tarfile.open(fileobj=stream, mode="r|*") as layer:
                    for member in layer:
                        output.write(member.name + "\n" + member.linkname + "\n")
                        if member.isfile():
                            with layer.extractfile(member) as content:
                                for line in raw_strings(content):
                                    output.write(line + "\n")
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError, tarfile.TarError):
        check.failures.append("unable to inspect or scan selected Docker image layers")


def pages_argument(value):
    match = re.fullmatch(r"(\d+)-(\d+)", value)
    if not match:
        raise argparse.ArgumentTypeError("use FIRST-LAST with one-based PDF pages")
    return tuple(map(int, match.groups()))


def parse_args():
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog="For an encrypted ZIP, set SUBMISSION_ZIP_PASSWORD in the environment.",
    )
    parser.add_argument("artifact", type=Path, help="submission ZIP or stand-in directory")
    parser.add_argument("--team-code", default=os.getenv("SUBMISSION_TEAM_CODE"))
    parser.add_argument("--terms-root", type=Path, default=REPO, help="directory with local anonymity term sources")
    parser.add_argument("--report-source", type=Path, help="report text for stand-in trees; ZIPs use the shipped PDF")
    parser.add_argument("--main-pages", type=pages_argument, help="verified FIRST-LAST of main content if appendix is present")
    parser.add_argument("--image", action="append", default=[], help="local Docker image tag to scan; repeat for all shipped images")
    parser.add_argument("--boot", action="store_true", help="build and cold boot with Docker, then remove scratch containers and volumes")
    args = parser.parse_args()
    if not args.team_code or not re.fullmatch(r"[A-Za-z0-9_-]+", args.team_code):
        parser.error("set --team-code or SUBMISSION_TEAM_CODE to letters, digits, underscores or hyphens")
    if args.report_source and not args.artifact.is_dir():
        # The source may help a rehearsal, but cannot stand in for the shipped PDF.
        args.report_source = None
    return args


def main():
    args = parse_args()
    manifest = json.loads(MANIFEST.read_text())
    checks = [
        Check(name, [], []) for name in (
            "Archive", "Layout", "PDF pages", "Demo duration", "File anonymity", "Metadata anonymity",
            "Image layers", "Compose config", "Cold boot", "Tested models", "Sources and credits", "README entry point",
        )
    ]
    archive, layout, pages, video, content, meta, layers, config, cold, models, agreement, entrypoint = checks
    with tempfile.TemporaryDirectory(prefix="submission-check-") as temporary:
        scratch = Path(temporary).resolve()
        root = scratch / "extract"
        root.mkdir()
        try:
            comments = copy_artifact(args.artifact, root, manifest, args.team_code, archive)
        except (OSError, ValueError, RuntimeError, zipfile.BadZipFile, NotImplementedError):
            archive.failures.append("unable to unpack ZIP or stand-in (check password and ZIP encryption support)")
            comments = []
        files = check_layout(root, manifest, args.team_code, layout)
        check_media(root, files, manifest, args.main_pages, pages, video)
        metadata = scratch / "metadata.txt"
        scan_metadata(root, comments, metadata, meta)
        layer_text = scratch / "layers.txt"
        docker_layers(args.image, scratch, layer_text, manifest["limits"], layers)
        for source, label, check in [
            (root, "file content", content),
            (metadata, "metadata", meta),
            (layer_text, "image layer", layers),
        ]:
            if source.is_dir() or source.is_file():
                try:
                    scan_anonymity(scratch / f"scan-{check.name.replace(' ', '-')}", source, args.terms_root, label, check)
                except (OSError, subprocess.SubprocessError):
                    check.failures.append(f"{label}: unable to run anonymity scanner")
        try:
            check_credits(root, files, manifest["credits"], args.report_source, models, agreement, entrypoint)
        except (OSError, UnicodeError):
            entrypoint.failures.append("README unreadable")
        check_compose(files, manifest["limits"], args.boot, any(check.failures for check in checks), config, cold)
    status = "FAIL" if any(check.failures for check in checks) else "PASS"
    print("| Check | Status | Detail |\n| --- | --- | --- |")
    for check in checks:
        print(check.output())
    print(f"| Result | {status} | UNCHECKED rows require separate verification |")
    return int(status == "FAIL")


if __name__ == "__main__":
    raise SystemExit(main())
