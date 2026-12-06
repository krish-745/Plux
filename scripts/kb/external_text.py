"""Build text-only external learning-resource shards from relevant scrape files."""
from __future__ import annotations

import argparse
import hashlib
import html
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
from collections import Counter, defaultdict

from relevant import relevant_external
from scrub import Scrubber

TEXT_FORMATS = {"md", "mdx", "rst", "adoc", "txt", "tex", "qmd", "ptx", "asc", "bib", "wiki"}
SKIP_FORMATS = {"pdf", "parquet", "tsv", "db", "py", "go", "sh", "toml"}
DROP_TAGS = {"script", "style", "nav"}
MAX_SHARD_BYTES = 40 * 1024 * 1024


def open_path(path: Path, mode: str = "rb"):
    """Open a path, adding the Windows extended prefix if needed."""
    try:
        return open(path, mode)
    except OSError:
        if os.name != "nt" or len(str(path.absolute())) < 248:
            raise
        absolute = str(path.absolute())
        long_path = "\\\\?\\" + absolute if not absolute.startswith("\\\\") else "\\\\?\\UNC\\" + absolute[2:]
        return open(long_path, mode)


def read_bytes(path: Path) -> bytes:
    with open_path(path, "rb") as fh:
        return fh.read()


class TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.dropping = 0
        self.parts: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() in DROP_TAGS:
            self.dropping += 1

    def handle_endtag(self, tag):
        if tag.lower() in DROP_TAGS and self.dropping:
            self.dropping -= 1

    def handle_data(self, data):
        if not self.dropping:
            self.parts.append(data)


def strip_html(value: str) -> str:
    parser = TextExtractor()
    parser.feed(value)
    parser.close()
    return re.sub(r"\s+", " ", " ".join(parser.parts)).strip()


def notebook_text(obj: dict) -> str:
    parts = []
    for cell in obj.get("cells", []):
        source = cell.get("source", "")
        if isinstance(source, list):
            source = "".join(source)
        if not isinstance(source, str) or cell.get("cell_type") not in {"markdown", "code"}:
            continue
        if cell.get("cell_type") == "code":
            parts.append("```text\n" + source + "\n```")
        else:
            parts.append(source)
    return "\n\n".join(parts)


def answer_text(answer) -> list[str]:
    """Extract answer bodies without retaining author or other post metadata."""
    if answer is None:
        return []
    if isinstance(answer, str):
        return [strip_html(answer)]
    if isinstance(answer, dict):
        body = answer.get("body_md", answer.get("body", answer.get("text", "")))
        return [strip_html(body)] if isinstance(body, str) else []
    if isinstance(answer, list):
        result = []
        for item in answer:
            result.extend(answer_text(item))
        return result
    return []


def json_posts(obj):
    """Yield normalized StackExchange post records from the observed JSON shape."""
    if isinstance(obj, list):
        for item in obj:
            if isinstance(item, dict):
                yield from json_posts(item)
    elif isinstance(obj, dict):
        if any(k in obj for k in ("body_md", "body")) and "title" in obj:
            yield {
                "title": obj.get("title", ""),
                "body": obj.get("body_md", obj.get("body", "")),
                "answers": answer_text(obj.get("answer", obj.get("answers"))),
            }
        else:
            for value in obj.values():
                if isinstance(value, (dict, list)):
                    yield from json_posts(value)


def shard_name(source: str, index: int) -> str:
    safe = re.sub(r"[^A-Za-z0-9_-]+", "_", source).strip("_") or "source"
    return f"{safe}-{index:03d}.jsonl"


def build(ext_dir: Path, out_dir: Path, seed_ref: str = "origin/v2-final") -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    scrubber = Scrubber(internal=False)
    stats = {"rows": Counter(), "bytes": Counter(), "formats": Counter(), "status": Counter(),
             "skipped": Counter(), "scrub": scrubber.counts}
    rows_by_source: dict[str, list[dict]] = defaultdict(list)
    manifest_rows = sorted(relevant_external(ext_dir, seed_ref), key=lambda r: (r.get("doc_id") or "", r.get("source") or ""))
    for meta in manifest_rows:
        fmt = (meta.get("format") or Path(meta.get("file", "")).suffix.lstrip(".")).lower()
        stats["formats"][fmt] += 1
        if fmt in SKIP_FORMATS:
            stats["skipped"][fmt] += 1
            continue
        source = str(meta.get("source") or "unknown")
        if fmt == "json" and source != "stackexchange":
            stats["skipped"]["json_non_stackexchange"] += 1
            continue
        if fmt not in TEXT_FORMATS | {"html", "ipynb", "json"}:
            stats["skipped"]["unsupported_format"] += 1
            continue
        path = ext_dir / "raw" / source / str(meta["file"])
        try:
            raw = read_bytes(path).decode("utf-8", errors="replace")
            decoded = json.loads(raw) if fmt in {"ipynb", "json"} else None
        except (OSError, ValueError, KeyError):
            stats["skipped"]["read_or_parse_error"] += 1
            continue
        posts = list(json_posts(decoded)) if fmt == "json" else [None]
        if fmt == "json" and not posts:
            stats["skipped"]["json_no_posts"] += 1
            continue
        for post_index, post in enumerate(posts):
            title = post["title"] if post is not None else str(meta.get("title") or "")
            if post is not None:
                body = post.get("body", "")
                text = "\n\n".join([strip_html(body) if isinstance(body, str) else ""] + post["answers"])
            elif fmt == "html":
                text = strip_html(raw)
            elif fmt == "ipynb":
                text = notebook_text(decoded)
            else:
                text = raw
            title = scrubber.scrub(title)
            text = scrubber.scrub(text)
            text = re.sub(r"\s+", " ", text).strip()
            if len(text) < 50:
                stats["skipped"]["under_50_chars"] += 1
                continue
            doc_id = str(meta.get("doc_id") or hashlib.sha256((str(meta.get("sha256", "")) + str(post_index)).encode()).hexdigest())
            row = {
                "doc_id": doc_id, "source": source, "title": title,
                "kind": meta.get("kind"), "doc_type": meta.get("doc_type"),
                "licence_id": meta.get("licence_id"), "licence_url": meta.get("licence_url"),
                "licence_scope": meta.get("licence_scope"), "nc": bool(meta.get("nc", False)),
                "status": meta.get("status"), "url": meta.get("url") or None,
                "sha256": meta.get("sha256"), "field": meta.get("field"),
                "level": meta.get("level"), "skills": meta.get("skills") or [], "text": text,
            }
            rows_by_source[source].append(row)
            stats["rows"][source] += 1
            stats["status"][str(row["status"])] += 1
    for source, rows in sorted(rows_by_source.items()):
        rows.sort(key=lambda r: r["doc_id"])
        shard_index, shard_size = 0, 0
        fh = None
        try:
            for row in rows:
                line = (json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
                if fh is None or (shard_size and shard_size + len(line) > MAX_SHARD_BYTES):
                    if fh:
                        fh.close()
                    path = out_dir / shard_name(source, shard_index)
                    fh = open_path(path, "wb")
                    shard_index += 1
                    shard_size = 0
                fh.write(line)
                shard_size += len(line)
                stats["bytes"][source] += len(line)
        finally:
            if fh:
                fh.close()
    return stats


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ext-dir", type=Path, required=True)
    parser.add_argument("--seed-ref", default="origin/v2-final")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    stats = build(args.ext_dir, args.out, args.seed_ref)
    print(json.dumps({k: {str(a): b for a, b in v.items()} for k, v in stats.items()}, sort_keys=True))


if __name__ == "__main__":
    main()
