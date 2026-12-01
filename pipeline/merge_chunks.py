"""Merge neighbouring note chunks that Sonnet tagged with the same skill set (up to MAX_WORDS).

Usage: uv run pipeline/merge_chunks.py [--dry-run]
Rewrites work/04_chunks/<sha>.json (merged piece keeps the first pid, lists dropped ones in `merged_pids`)
and work/05_tag/out/notes_*.jsonl (merged chunk gets the word-weighted mean of the weights; dropped pids' lines go).
Only full-text, tagged, non-junk chunks merge. Back up work/04_chunks and work/05_tag/out first.
"""
import json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from link import CHUNK_DIR, TAG_OUT, note_tags  # noqa: E402  (both follow FUNDA_SFX, so tags and chunks always match)

MAX_WORDS = 600


def key(tag):
    r = tag[0] if tag and tag[2] == "full_text" else None
    return tuple(sorted(c["skill"] for c in r["covers"])) if r and not r.get("junk") and r.get("covers") else None


def merge(pieces, tags, sha):
    """pieces: chunk dicts in order. tags: {(sha, pid): tag row}. Returns (new pieces, {pid: new tag row}, dropped pids)."""
    out, new_tags, dropped = [], {}, []
    for p in pieces:
        t, k, n = tags.get((sha, p["pid"])), None, len(p["text"].split())
        k = key(t)
        last = out[-1] if out else None
        if last and k is not None and last["_k"] == k and last["_words"] + n <= MAX_WORDS:
            last["text"] += "\n\n" + p["text"]
            last["pages"] = sorted(set(last["pages"]) | set(p["pages"]))
            last["merged_pids"] = last.get("merged_pids", []) + [p["pid"]]
            last["_parts"].append((n, {c["skill"]: c["w"] for c in t[0]["covers"]}))
            last["_words"] += n
            if re.fullmatch(r"untitled|example|examples", last["title"].strip(), re.I):
                last["title"] = p["title"]
            dropped.append(p["pid"])
        else:
            out.append({**p, "_k": k, "_words": n, "_parts": [(n, {c["skill"]: c["w"] for c in t[0]["covers"]})] if k else []})
    for p in out:
        if len(p["_parts"]) > 1:
            tot = sum(n for n, _ in p["_parts"])
            w = {s: round(sum(n * d[s] for n, d in p["_parts"]) / tot, 3) for s in p["_parts"][0][1]}
            new_tags[p["pid"]] = [{"skill": s, "w": v} for s, v in w.items()]
        for f in ("_k", "_words", "_parts"):
            del p[f]
    return out, new_tags, dropped


def main(dry):
    tags = note_tags([(TAG_OUT, "full_text")])
    tags_all = {k: v for k, v in tags.items()}
    changed_tags, gone, before, after = {}, set(), 0, 0
    for f in sorted(CHUNK_DIR.glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        if d["kind"] != "notes":
            continue
        pieces, nt, dropped = merge(d["pieces"], tags_all, d["sha"])
        before += len(d["pieces"]); after += len(pieces)
        changed_tags.update({(d["sha"], pid): c for pid, c in nt.items()})
        gone |= {(d["sha"], pid) for pid in dropped}
        if dropped and not dry:
            d["pieces"] = pieces
            f.write_text(json.dumps(d, indent=1), encoding="utf-8")
    if not dry:
        for f in TAG_OUT.glob("notes_*.jsonl"):
            lines = []
            for line in f.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                r = json.loads(line)
                k = (r.get("sha"), r.get("pid"))
                if k in gone:
                    continue
                if k in changed_tags:
                    r["covers"] = changed_tags[k]
                lines.append(json.dumps(r, ensure_ascii=False))
            f.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print({"chunks_before": before, "chunks_after": after, "merged_away": len(gone), "dry_run": dry})


if __name__ == "__main__":
    main("--dry-run" in sys.argv)
