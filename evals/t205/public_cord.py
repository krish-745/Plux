"""T205: check the image route on real phone photos with labelled answers (CORD v2 receipts, public dataset).

Same image preparation (`to_images`) and the same `litellm.completion` call as the transcript reader; only the
instruction and schema ask for receipt items. Scores item name, count and price, plus the total, against the
dataset's ground truth. Data goes to evals/t205/files/cord/ (git-ignored).

    python evals/t205/public_cord.py --n 8 [--rotate 90] [--env prototype/.env]
"""

from __future__ import annotations

import argparse
import io
import json
import re
import sys
import urllib.request
from difflib import SequenceMatcher
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))
OUT = HERE / "files" / "cord"
ROWS_API = "https://datasets-server.huggingface.co/rows?dataset=naver-clova-ix/cord-v2&config=default&split=test"

SYSTEM = (
    "You read photos of shop receipts. Copy what is printed; never invent an item or a value. "
    "Return one item per purchased line: name as printed, count (quantity) as printed or empty, "
    "price as printed for that line. total is the printed grand total."
)
SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["items", "total"],
    "properties": {
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["name", "count", "price"],
                "properties": {"name": {"type": "string"}, "count": {"type": "string"}, "price": {"type": "string"}},
            },
        },
        "total": {"type": "string"},
    },
}


def fetch(n: int) -> list[Path]:
    """Download n test receipts (image + ground truth) once; later runs reuse them."""
    OUT.mkdir(parents=True, exist_ok=True)
    have = sorted(OUT.glob("*.jpg"))
    if len(have) >= n:
        return have[:n]
    with urllib.request.urlopen(f"{ROWS_API}&offset=0&length={n}", timeout=60) as r:
        rows = json.load(r)["rows"]
    for row in rows:
        i, data = row["row_idx"], row["row"]
        with urllib.request.urlopen(data["image"]["src"], timeout=60) as r:
            (OUT / f"{i:03d}.jpg").write_bytes(r.read())
        (OUT / f"{i:03d}.gt.json").write_text(json.dumps(json.loads(data["ground_truth"])["gt_parse"], indent=1))
    return sorted(OUT.glob("*.jpg"))[:n]


def digits(v) -> str:
    return re.sub(r"\D", "", str(v or ""))


def norm(v) -> str:
    return re.sub(r"[^a-z0-9]", "", str(v or "").lower())


def gt_items(gt: dict) -> list[dict]:
    menu = gt.get("menu", [])
    menu = [menu] if isinstance(menu, dict) else menu
    return [m for m in menu if isinstance(m, dict) and m.get("nm")]


def score(gt: dict, read: dict) -> dict:
    exp, got = gt_items(gt), list(read.get("items", []))
    s = {"items": len(exp), "name": 0, "price": 0, "count": 0, "count_n": 0, "missing": 0}
    for e in exp:
        best = max(got, key=lambda g: SequenceMatcher(None, norm(e["nm"]), norm(g["name"])).ratio(), default=None)
        if best is None or SequenceMatcher(None, norm(e["nm"]), norm(best["name"])).ratio() < 0.6:
            s["missing"] += 1
            continue
        got.remove(best)
        s["name"] += norm(e["nm"]) == norm(best["name"])
        s["price"] += digits(e.get("price")) == digits(best["price"])
        if e.get("cnt"):
            s["count_n"] += 1
            s["count"] += digits(e["cnt"]) == digits(best["count"])
    s["extra"] = len(got)
    total = (gt.get("total") or {}).get("total_price") if isinstance(gt.get("total"), dict) else None
    s["total_n"] = int(bool(total))
    s["total"] = int(bool(total) and digits(total) == digits(read.get("total")))
    return s


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=8)
    ap.add_argument("--rotate", type=int, choices=[0, 90, 180, 270], default=0)
    ap.add_argument("--env", default=str(ROOT / "prototype" / ".env"))
    args = ap.parse_args()
    from score import load_env

    load_env(Path(args.env))
    import litellm
    from PIL import Image

    litellm.suppress_debug_info = True
    from prototype.api.transcript_read import _usage, model_name, read_page, to_images

    total = {}
    cost = 0.0
    for img_path in fetch(args.n):
        data = img_path.read_bytes()
        if args.rotate:
            buf = io.BytesIO()
            Image.open(io.BytesIO(data)).rotate(args.rotate, expand=True).save(buf, "JPEG", quality=90)
            data = buf.getvalue()
        cache = img_path.with_suffix(f".read{args.rotate}.json")
        if cache.exists():  # pay once per receipt and rotation
            read, c = json.loads(cache.read_text()), 0.0
        else:
            (image,) = to_images(data, "image/jpeg")
            try:
                read, resp = read_page(image, model_name(), system=SYSTEM, schema=SCHEMA, name="receipt",
                                       ask="Read this receipt and return the JSON.", key=None)
            except Exception as exc:  # noqa: BLE001 - report and stop: usually the key's credit
                print(f"{img_path.stem}: model call failed ({type(exc).__name__}); stopping")
                break
            c = _usage(resp)[2] or 0
            cache.write_text(json.dumps(read, indent=1))
        cost += c
        s = score(json.loads(img_path.with_suffix(".gt.json").read_text()), read)
        for k, v in s.items():
            total[k] = total.get(k, 0) + v
        print(f"{img_path.stem}: items={s['items']} name={s['name']} price={s['price']} "
              f"count={s['count']}/{s['count_n']} total={s['total']}/{s['total_n']} "
              f"missing={s['missing']} extra={s['extra']} ${c:.4f}")
    if total:
        n = total["items"] or 1
        print(f"rotate={args.rotate}: item names {total['name'] / n:.0%}, prices {total['price'] / n:.0%}, "
              f"counts {total['count']}/{total['count_n']}, totals {total['total']}/{total['total_n']}, "
              f"missing {total['missing']}/{total['items']}, extra {total['extra']}, cost ${cost:.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
