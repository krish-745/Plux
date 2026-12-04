"""Extract selected, licensed ZIP members into page/section passage.v1 JSONL locally."""

import argparse
import json
import re
import subprocess
import tempfile
import zipfile
from collections import Counter
from contextlib import ExitStack
from html.parser import HTMLParser
from pathlib import Path

TYPES = {
    "article", "book", "chapter", "guide", "lecture_notes", "notes",
    "reference", "slides", "transcript", "tutorial", "wiki_page",
}
TYPE_ALIASES = {"lesson": "guide", "wiki": "wiki_page"}
TEXT_SUFFIXES = {".adoc", ".asc", ".htm", ".html", ".md", ".mdx", ".qmd", ".rst", ".txt", ".wiki"}
CHUNK_WORDS = 180
COMMON_WORDS = {"and", "for", "from", "into", "the", "with"}
ASSESSMENT = re.compile(
    r"\b(?:assignments?|exams?|examsolutions?|midterms?|p[-_ ]?sets?|problem[-_ ]+sets?|"
    r"solutions?|answer[-_ ]+keys?)\b", re.I,
)


def teaching_source(row):
    kind = TYPE_ALIASES.get(row["doc_type"], row["doc_type"])
    # Archive metadata sometimes classifies actual assignments as guides.
    label = row["source_title"].replace("_", " ")
    name = Path(row["archive_path"]).stem.replace("_", " ")
    return (
        kind in TYPES and row["status"] in {"ship", "ship_nc"} and bool(row["licence_id"])
        and bool(row["skill_ids"]) and not ASSESSMENT.search(label) and not ASSESSMENT.search(name)
    )


def key_terms(text):
    return {word for word in re.findall(r"[a-z0-9]+", text.lower())
            if len(word) > 2 and word not in COMMON_WORDS}


def matched_skills(text, profiles):
    words = key_terms(text)
    matches = []
    for skill, profile in profiles.items():
        name = key_terms(profile["name"])
        desc = key_terms(profile.get("description", ""))
        phrases = [key_terms(alias) for alias in profile.get("aliases", [])]
        if (name and name <= words) or any(p and p <= words for p in phrases):
            matches.append(skill)
        elif len(name & words) >= 2 and len((desc - name) & words) >= 2:
            matches.append(skill)
    return sorted(matches)


class HTMLText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style"}:
            self.hidden += 1
        if tag in {"article", "blockquote", "br", "div", "li", "p", "section"}:
            self.parts.append("\n")
        if re.fullmatch(r"h[1-6]", tag):
            self.parts.append("\n" + "#" * int(tag[1]) + " ")

    def handle_endtag(self, tag):
        if tag in {"script", "style"} and self.hidden:
            self.hidden -= 1
        if re.fullmatch(r"h[1-6]", tag):
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def pages(data, suffix, pdftotext):
    if suffix == ".pdf":
        result = subprocess.run(
            [pdftotext, "-layout", "-enc", "UTF-8", "-", "-"],
            input=data, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=90, check=True,
        )
        yield from enumerate(result.stdout.decode("utf-8", "replace").split("\f"), 1)
        return
    text = data.decode("utf-8", "replace")
    if suffix in {".htm", ".html"}:
        parser = HTMLText()
        parser.feed(text)
        text = "".join(parser.parts)
    yield None, text


def sections(text):
    heading, lines = None, []
    for line in text.splitlines():
        match = re.match(r"^\s{0,3}(?:#{1,6}\s+|={2,6}\s*|\d+\.\d+(?:\.\d+)*\s+)(\S.*)$", line)
        if match and len(match[1]) <= 120:
            if lines:
                yield heading, "\n".join(lines)
            heading, lines = match[1].strip(" =#"), []
        else:
            lines.append(line)
    if lines:
        yield heading, "\n".join(lines)


def passage_rows(row, data, suffix, pdftotext):
    kind = TYPE_ALIASES.get(row["doc_type"], row["doc_type"])
    if not teaching_source(row):
        return
    for page, text in pages(data, suffix, pdftotext):
        ordinal = 0
        for section, content in sections(text):
            words = content.replace("\x00", "").split()
            for start in range(0, len(words), CHUNK_WORDS):
                part = words[start:start + CHUNK_WORDS]
                if sum(any(ch.isalpha() for ch in word) for word in part) < 8:
                    continue
                body = " ".join(part)
                skill_ids = row["skill_ids"]
                if "skill_profiles" in row:
                    skill_ids = matched_skills(" ".join(x for x in (section, body) if x), row["skill_profiles"])
                    if not skill_ids:
                        continue
                ordinal += 1
                source = row["source_id"]
                title = row["source_title"]
                approved = sorted(set(skill_ids) & set(row.get("approved_skill_ids", [])))
                citation = f"{title}, p. {page}" if page else f"{title}, {section}" if section else title
                yield {
                    "id": f"x_{source}_p{page or 0}_{ordinal}", "text": body,
                    "note_id": None, "graph": row["graph"], "pages": [page] if page else [],
                    "rank": 0.0, "sources": [], "kind": "ext_chunk", "provenance": "external",
                    "source_id": source, "source_sha256": row["sha256"], "source_title": title,
                    "source_review": "approved" if approved else "proposed", "approved_skill_ids": approved,
                    "doc_type": kind, "section": section,
                    "skill_ids": skill_ids, "citation": citation, "url": row.get("url"),
                    "licence": row["licence_id"], "status": row["status"], "nc": row["nc"],
                    "archive_path": row["archive_path"],
                }


def extract(rows, archives, output, receipt, pdftotext):
    counts = Counter()
    skips = []
    with ExitStack() as stack:
        zips = {path.name: stack.enter_context(zipfile.ZipFile(path)) for path in archives}
        tmp = stack.enter_context(tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=output.parent, prefix=output.name + ".", delete=False))
        tmp_path = Path(tmp.name)
        try:
            for row in rows:
                graph = row["graph"]
                counts[graph, "requested"] += 1
                suffix = Path(row["archive_path"]).suffix.lower()
                if not teaching_source(row) or suffix not in TEXT_SUFFIXES | {".pdf"}:
                    skips.append((graph, row["source_id"], "ineligible"))
                    continue
                n = 0
                try:
                    with zips[row["archive"]].open(row["archive_path"]) as member:
                        data = member.read()
                    for passage in passage_rows(row, data, suffix, pdftotext):
                        tmp.write(json.dumps(passage, ensure_ascii=False) + "\n")
                        n += 1
                except (subprocess.SubprocessError, KeyError, zipfile.BadZipFile) as exc:
                    skips.append((graph, row["source_id"], type(exc).__name__))
                else:
                    if not n:
                        skips.append((graph, row["source_id"], "no_text"))
                counts[graph, "chunks"] += n
                counts[graph, "text_sources"] += bool(n)
            tmp.close()
            tmp_path.replace(output)
        finally:
            tmp_path.unlink(missing_ok=True)
    summary = {
        "counts": {graph: {name: n for (g, name), n in sorted(counts.items()) if g == graph}
                   for graph in sorted({g for g, _ in counts})},
        "skips": skips,
    }
    receipt.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary["counts"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jobs", type=Path, help="selected source records, one JSON object per line")
    parser.add_argument("output", type=Path)
    parser.add_argument("receipt", type=Path)
    parser.add_argument("--archive", action="append", type=Path, required=True)
    parser.add_argument("--pdftotext", default="pdftotext")
    args = parser.parse_args()
    with args.jobs.open(encoding="utf-8") as jobs:
        summary = extract((json.loads(line) for line in jobs if line.strip()), args.archive,
                          args.output, args.receipt, args.pdftotext)
    print(json.dumps(summary, sort_keys=True))


if __name__ == "__main__":
    main()
