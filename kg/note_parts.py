"""The parts of each grouped note (kg-retrieval-plan step 4; kb/migrations/012_note_parts.sql).

pipeline/apply_groups.py merged a group of pieces into one: the first piece keeps its pid, gets the joined text
("\\n\\n" between pieces), the union of pages and `merged_pids`. The original pieces survive in the backups and side
folders under work/<graph>/ (any folder named 04_chunks*, except the live 04_chunks). For each merged piece, this finds
the originals whose texts, joined in order, give back exactly the merged text, and cuts the note's own text at the same
places. A note is only split when its text equals the merged piece's text, so a part is always a slice of text already in
the graph: nothing unscrubbed can leak in. Anything that doesn't line up exactly gets no parts (cited by its whole range).

Usage: uv run --project kb python kg/note_parts.py <work root>   fills kg_note_parts for every loaded note, then
       uv run --project kb python kg/build.py --graph cs --export-seed   writes it into the seed.
"""
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

SEP = "\n\n"  # apply_groups.merge_pieces joins piece texts with this


def note_id_tail(sha, text):
    """The end of a note id, as pipeline/link.py builds it: n_<course>_<sha[:6]>_<sha256(text)[:8]>."""
    return f"_{sha[:6]}_{hashlib.sha256(text.encode('utf-8')).hexdigest()[:8]}"


def split(text, pids, candidates):
    """The original pieces behind a merged text, in order, or None. candidates: pid -> [piece] (different versions)."""
    pos, out = 0, []
    for pid in pids:
        hit = next((p for p in candidates.get(pid, []) if text.startswith(p["text"], pos)), None)
        if hit is None:
            return None
        out.append((pos, pos + len(hit["text"]), sorted(int(x) for x in hit["pages"])))
        pos += len(hit["text"]) + len(SEP)
    return out if pos - len(SEP) == len(text) else None


def parts(work, notes):
    """Rows (note_id, ord, pages, part_text) for every note in `notes` ({id: note_text}) grouped from several pieces."""
    by_tail = {}
    for nid, t in notes.items():
        by_tail[nid[nid.rindex("_", 0, nid.rindex("_")):]] = (nid, t)
    rows = []
    for g in sorted(p for p in work.iterdir() if (p / "04_chunks").is_dir()):
        cand = defaultdict(list)  # (sha, pid) -> unmerged versions of that piece
        for d in sorted(x for x in g.rglob("04_chunks*") if x.is_dir() and x != g / "04_chunks"):
            for f in sorted(d.glob("*.json")):
                try:
                    doc = json.loads(f.read_text(encoding="utf-8"))
                except ValueError:
                    continue
                for p in doc.get("pieces", []):
                    if not p.get("merged_pids") and p["text"] not in [q["text"] for q in cand[doc["sha"], p["pid"]]]:
                        cand[doc["sha"], p["pid"]].append(p)
        for f in sorted((g / "04_chunks").glob("*.json")):
            doc = json.loads(f.read_text(encoding="utf-8"))
            for p in doc["pieces"]:
                if not p.get("merged_pids"):
                    continue
                hit = by_tail.get(note_id_tail(doc["sha"], p["text"]))
                if hit is None or hit[1] != p["text"]:
                    continue
                pieces = split(p["text"], [p["pid"], *p["merged_pids"]],
                               {x: cand[doc["sha"], x] for x in [p["pid"], *p["merged_pids"]]})
                for i, (a, b, pages) in enumerate(pieces or []):
                    rows.append((hit[0], i, pages, hit[1][a:b]))
    return rows


def fill(conn, work, graphs=None):
    """Replace kg_note_parts for the notes of `graphs` (default: every loaded note). Returns the number of parts."""
    q = "SELECT n.id, n.note_text FROM kg_notes n JOIN kg_nodes g ON g.id = n.id"
    notes = dict(conn.execute(q + (" WHERE g.graph = ANY(%s)" if graphs else ""), (list(graphs),) if graphs else ()).fetchall())
    conn.execute("DELETE FROM kg_note_parts WHERE note_id = ANY(%s)", (list(notes),))
    rows = parts(work, {k: v for k, v in notes.items() if v})
    with conn.cursor().copy("COPY kg_note_parts (note_id, ord, pages, part_text) FROM STDIN") as cp:
        for r in rows:
            cp.write_row(r)
    return len(rows)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "kb" / "src"))
    from kb.db import connect, migrate
    with connect() as c:
        migrate(c)
        n = fill(c, Path(sys.argv[1]))
        c.commit()
    print(f"kg_note_parts: {n} parts")
