"""Add duration_s (seconds) to every YouTube video resource in kg/{cs,founder,design}/ext/resources.

Fetches the public watch page and reads lengthSeconds. Cache: work/ext/video_durations.json (id -> seconds).
Rerun is safe: cached ids are not fetched again. Rerun after ext_apply.py if it rewrites resource files.
"""
import json, re, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "work" / "ext" / "video_durations.json"
FILES = [f for g in ("cs", "founder", "design") for f in sorted((ROOT / "kg" / g / "ext" / "resources").glob("*.json"))]
ID = re.compile(r"youtube\.com/watch\?v=([\w-]{11})")


def fetch(vid):
    req = urllib.request.Request(f"https://www.youtube.com/watch?v={vid}", headers={"User-Agent": "Mozilla/5.0"})
    try:
        m = re.search(r'"lengthSeconds":"(\d+)"', urllib.request.urlopen(req, timeout=30).read().decode("utf8", "ignore"))
        return vid, int(m.group(1)) if m else None
    except Exception:
        return vid, None


def main():
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    docs = {f: json.loads(f.read_text(encoding="utf8")) for f in FILES}
    ids = {m.group(1) for d in docs.values() for r in d["resources"] if r["role"] == "video" and (m := ID.search(r["url"] or ""))}
    todo = sorted(i for i in ids if cache.get(i) is None)
    with ThreadPoolExecutor(8) as ex:
        for vid, s in ex.map(fetch, todo):
            cache[vid] = s
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(json.dumps(cache, indent=0))
    miss = 0
    for f, d in docs.items():
        ch = False
        for r in d["resources"]:
            m = r["role"] == "video" and ID.search(r["url"] or "")
            if m:
                s = cache.get(m.group(1))
                if s is None: miss += 1
                elif r.get("duration_s") != s: r["duration_s"] = s; ch = True
        if ch: f.write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n", encoding="utf8")
    print(f"{len(ids)} videos, fetched {len(todo)}, missing {miss}")
    return miss


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
