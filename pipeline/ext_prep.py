"""T019 Part 1 (D016): decide, for every external file and link, whether it goes in a graph and in what role.

Usage: uv run --with pypdf pipeline/ext_prep.py
Reads External Scrapped Data/ (manifest.jsonl, items.d/, links/, raw/). Writes, under work/ext/:
- ledger.jsonl: one row per manifest row and per links record, kept or dropped, with the reason
- excerpt/<key>.txt: the first words of every kept file (the tagger reads these, never the raw files)
- off_goal.md: the courses no goal graph uses, for the department graphs
No model runs here; rerunning gives the same ledger.
"""
import hashlib, html, json, os, re, sys
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
EXT = REPO / "External Scrapped Data"
OUT = REPO / "work" / "ext"
WORDS = 220            # excerpt length the tagger reads
TRANSCRIPT_WORDS = 600  # a transcript becomes its video's summary, so keep more
MIN_WORDS = 40

DESIGN_ITEMS = {  # the only product-design material in the corpus (audit, 2026-11-14)
    "mit_ocw:15-356-how-to-develop-breakthrough-products-and-services-spring-2012",
    "mit_ocw:15-371-innovation-teams-fall-2017",
    "mit_ocw:15-783j-product-design-and-development-spring-2006",
    "mit_ocw:res-15-009-lead-user-innovation-handbook",
}
DESIGN_ALSO = {  # UX and service-design guides that also serve cs and founder: user research, usability, accessibility
    "18f_guides:guides", "govuk:service-manual", "open_practice_library:openpracticelibrary",
}
SE_SITE_GRAPH = {"softwareengineering": "cs", "stats": "cs", "datascience": "cs", "ai": "cs", "pm": "founder"}
ROLE = {"lecture_notes": "teach", "chapter": "teach", "guide": "teach", "lesson": "teach", "wiki_page": "teach",
        "slides": "teach", "pset": "practice", "exam": "practice", "exercise": "practice",
        "pset_solution": "practice", "exam_solution": "practice", "transcript": "teach", "qa": "discussion"}
BOILERPLATE = re.compile(r"^(license|licence|contributing|code_of_conduct|security|notice|copying|changelog|authors"
                         r"|agents\.md|claude\.md|pull_request_template)", re.I)
TEXT_FORMATS = {"pdf", "md", "html", "wiki", "ipynb", "rst", "asc", "ptx", "mdx", "txt", "py", "htm", "tex",
                "adoc", "qmd", "go"}  # V5: Cassandra docs, R-book chapters, Go by Example (comments teach)
SOL = re.compile(r"(sol|soln|solns|solution|solutions|ans|answer|answers|key)$")
PREFIX = {"cs": "x_", "founder": "fnd_x_", "design": "des_x_",
          "me": "me_x_", "econ": "econ_x_", "common": "common_x_"}  # unique across graphs in one database


def slug(s):
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


def course_id(graph, item_id):
    return PREFIX[graph] + slug(item_id)


def resource_id(graph, key):
    return PREFIX[graph].replace("x_", "r_") + key


def long(p):
    p = str(p.resolve())
    return "\\\\?\\" + p if os.name == "nt" and len(p) > 240 else p


def read_text(path, fmt, limit):
    """The first `limit` words of a file, as plain text. Returns '' when it cannot be read."""
    try:
        if fmt == "pdf":
            from pypdf import PdfReader
            r = PdfReader(long(path))
            t = []
            for page in r.pages[:4]:
                t.append(page.extract_text() or "")
                if sum(len(x.split()) for x in t) > limit:
                    break
            text = "\n".join(t)
        else:
            raw = open(long(path), encoding="utf-8", errors="ignore").read()
            if fmt == "ipynb":
                cells = json.loads(raw).get("cells", [])
                raw = "\n".join("".join(c.get("source", [])) for c in cells)
            if fmt in ("html", "htm"):
                raw = re.sub(r"(?s)<(script|style)\b.*?</\1>", " ", raw)
                raw = html.unescape(re.sub(r"<[^>]+>", " ", raw))
            text = raw
    except Exception:
        return ""
    text = re.sub(r"\{\{[^}]*\}\}|\[\[|\]\]|'''|``", " ", text)  # light wiki and markup noise
    text = text.encode("utf-8", "replace").decode("utf-8")  # lone surrogates from PDF text
    return " ".join(text.split()[:limit])


def norm_stem(f):
    return re.sub(r"[^a-z0-9]", "", Path(f).stem.lower())


def main():
    items = {}
    for p in sorted((EXT / "items.d").glob("*.jsonl")):
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.strip():
                it = json.loads(line)
                items[it["item_id"]] = it
    rows = [json.loads(l) for l in (EXT / "manifest.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    links = [json.loads(l) for p in sorted((EXT / "links").glob("*.jsonl"))
             for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]

    def graphs_for(field, item_id):
        if item_id in DESIGN_ITEMS:
            return ["design"]
        g = (["cs"] if "sde_aiml" in field else []) + (["founder"] if "entrepreneurship" in field else [])
        return g + (["design"] if item_id in DESIGN_ALSO or "design_ux" in field else [])  # design_ux: V5 (2026-11-15)

    ledger, seen_sha = [], {}
    by_item = defaultdict(list)
    for r in rows:
        if r["status"] == "link":
            continue  # the 180 catalogue links are read from links/, once
        it = items.get(r["item_id"], {})
        row = {"key": r["doc_id"], "kind": "file", "item": r["item_id"], "course_name": it.get("title", r["item_id"]),
               "title": r["title"], "doc_type": r["doc_type"], "role": ROLE.get(r["doc_type"]), "ord": int(r["order"] or 0),
               "url": r.get("url"), "licence": r.get("licence_id"), "status": r["status"], "sha256": r.get("sha256"),
               "file": f"raw/{r['source']}/{r['file']}", "format": r.get("format"), "areas": r.get("skills") or [],
               "graphs": [], "keep": False, "reason": None}
        if r["source"] == "stackexchange":
            site = r["item_id"].split(":", 1)[1]
            row.update(graphs=[SE_SITE_GRAPH[site]], keep=True, reason="stackexchange: tag-map pass")
            ledger.append(row)
            continue
        row["graphs"] = graphs_for(r.get("field") or [], r["item_id"])
        name = Path(r["file"]).name
        drop = None
        if not row["graphs"]:
            drop = "off-goal course"
        elif r.get("needs_ocr"):
            drop = "scanned, no text layer"
        elif r["doc_type"] in ("taxonomy", "syllabus"):
            drop = f"{r['doc_type']}: not learning material"
        elif "/.github/" in r["file"] or r["file"].startswith(".github/") or BOILERPLATE.match(name):
            drop = "boilerplate file"
        elif r.get("format") == "json" and name != "canonical-data.json":
            drop = "data file"
        elif r.get("format") not in TEXT_FORMATS and name != "canonical-data.json":
            drop = f"not text ({r.get('format')})"
        elif r.get("sha256") in seen_sha:
            drop = f"duplicate of {seen_sha[r['sha256']]}"
        if drop:
            row["reason"] = drop
        else:
            seen_sha[r["sha256"]] = r["doc_id"]
            row["keep"] = True
            by_item[r["item_id"]].append(row)
        ledger.append(row)

    # Pair each solution with its pset or exam (same course, same name once 'sol'/'ans'/'key' is cut off), 1:1 only.
    for item_id, rs in by_item.items():
        probs = defaultdict(list)
        for r in rs:
            if r["doc_type"] in ("pset", "exam"):
                probs[(r["doc_type"], norm_stem(r["file"]))].append(r)
        for r in rs:
            if r["doc_type"] in ("pset_solution", "exam_solution"):
                stem = SOL.sub("", norm_stem(r["file"]))
                cand = probs.get((r["doc_type"].split("_")[0], stem), [])
                if len(cand) == 1 and not cand[0].get("solution_sha256"):
                    cand[0]["solution_sha256"] = r["sha256"]
                    r.update(keep=False, reason=f"solution of {cand[0]['key']}")

    # Links: course videos (paired with their transcript by YouTube id), platforms, channels and other outside pages.
    transcripts, seen_url = {}, {}
    for item_id, rs in by_item.items():
        for r in rs:
            if r["doc_type"] == "transcript" and r["keep"]:
                transcripts[(item_id, Path(r["file"]).stem)] = r
    for l in links:
        parent = l.get("parent_id") if l.get("parent_id") not in (None, "None") else None
        it = items.get(parent, {}) if parent else {}
        field = l.get("field") or it.get("field") or []
        if isinstance(field, str):
            field = json.loads(field.replace("'", '"'))
        row = {"key": l["link_id"], "kind": "link", "item": parent or f"links:{l['source']}",
               "course_name": it.get("title") or f"{l['source']} (outside links)", "title": l["title"],
               "doc_type": l["kind"], "role": "video" if l["kind"] == "video" and parent else
               "platform" if l["kind"] in ("platform", "video", "tool") else "teach",
               "ord": 0, "url": l["url"], "licence": l.get("licence_id"), "status": "link", "sha256": None,
               "summary_ours": l.get("summary_ours") or "", "areas": l.get("skills") or [],
               "graphs": graphs_for(field, parent), "keep": False, "reason": None}
        if l.get("reason") == "excluded_page":
            row["reason"] = "excluded page"
        elif l["url"] in seen_url:
            row["reason"] = f"duplicate of {seen_url[l['url']]}"
        elif not row["graphs"]:
            row["reason"] = "off-goal course"
        else:
            row["keep"] = True
            seen_url[l["url"]] = l["link_id"]
            if row["role"] == "video" and parent:
                t = transcripts.get((parent, l["link_id"].rsplit(":", 1)[1]))
                if t:
                    row["transcript"] = t["key"]
                    row["ord"] = t["ord"]  # the video sits where its transcript sits in the course
                    t.update(keep=False, reason=f"transcript of {l['link_id']}")
                elif re.search(r": video [\w-]{11}$", l["title"]):  # CS50: no transcript, title is only the id
                    row.update(keep=False, reason="video with no transcript and no title (course notes cover it)")
        ledger.append(row)

    # Excerpts for everything kept (and the transcripts behind videos), cached by key.
    (OUT / "excerpt").mkdir(parents=True, exist_ok=True)
    by_key = {r["key"]: r for r in ledger}
    n_read = 0
    for r in ledger:
        if r["kind"] != "file" or r["reason"] == "stackexchange: tag-map pass":
            continue
        is_tr = r["doc_type"] == "transcript"
        if not (r["keep"] or (is_tr and r["reason"] and r["reason"].startswith("transcript of"))):
            continue
        r["excerpt"] = f"excerpt/{hashlib.sha1(r['key'].encode()).hexdigest()[:16]}.txt"
        dest = OUT / r["excerpt"]
        if not dest.exists():
            dest.write_text(read_text(EXT / r["file"], r["format"], TRANSCRIPT_WORDS if is_tr else WORDS), encoding="utf-8")
            n_read += 1
        words = len(dest.read_text(encoding="utf-8").split())
        if r["keep"] and words < MIN_WORDS:
            r.update(keep=False, reason=f"too short ({words} words)")
    for r in ledger:
        if r.get("transcript"):
            r["excerpt"] = by_key[r["transcript"]].get("excerpt")

    with open(OUT / "ledger.jsonl", "w", encoding="utf-8") as f:
        for r in ledger:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    off = Counter(r["course_name"] for r in ledger if r["reason"] == "off-goal course")
    (OUT / "off_goal.md").write_text("# External courses no goal graph uses (for the department graphs)\n\n"
                                     + "\n".join(f"- {c} ({n} files)" for c, n in sorted(off.items())) + "\n", encoding="utf-8")
    kept = Counter((g, r["role"]) for r in ledger if r["keep"] for g in r["graphs"])
    print(f"ledger {len(ledger)} rows, read {n_read} new excerpts")
    print("kept by graph and role:", dict(sorted(kept.items())))
    print("dropped:", Counter(r["reason"].split(" of ")[0] if r["reason"] else None for r in ledger if not r["keep"]).most_common())


if __name__ == "__main__":
    sys.exit(main())
