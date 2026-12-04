"""Select a stratified OCR gold set of 30 pages and render them to PNG (work dir only).

Pages with a text layer get an automatic reference (the text layer). Scanned pages and
photos get an empty reference that the stream owner corrects by hand (draft from local OCR).
"""
import json
import random
from pathlib import Path

import pandas as pd
import pymupdf

STRATA = [
    # (name, selector, count, needs_human_reference)
    ("curriculum_text", lambda d: (d.bucket == "curriculum") & (d.ext == ".pdf"), 3, False),
    ("slide_text", lambda d: (d.bucket == "structured") & (d.doc_type == "LECTURE_SLIDE") & (d.ext == ".pdf"), 5, False),
    ("notes_scanned", lambda d: (d.bucket == "structured") & (d.doc_type == "NOTES") & (d.ext == ".pdf"), 5, True),
    ("pyq_scanned", lambda d: (d.bucket == "oldqp") & (d.ext == ".pdf"), 8, True),
    ("pyq_text", lambda d: (d.bucket == "post2018") & (d.ext == ".pdf"), 3, False),
    ("lecture_scanned", lambda d: (d.bucket == "structured") & (d.doc_type == "LECTURE_SLIDE") & (d.ext == ".pdf"), 2, True),
]


def _page_has_text(page) -> bool:
    return len(page.get_text().strip()) > 200


def select_gold(inv: pd.DataFrame, data_root: Path, out_dir: Path, seed: int = 7) -> list[dict]:
    rng = random.Random(seed)
    ok = inv[inv.canonical & inv.exclude_reason.isna() & inv.error.isna() & ~inv.rel_path.str.contains("!/")]
    (out_dir / "pages").mkdir(parents=True, exist_ok=True)
    gold = []
    for name, sel, n, human in STRATA:
        cand = ok[sel(ok)]
        cand = cand[cand.text_layer_pages < cand.pdf_pages] if human else cand[cand.text_layer_pages > 0]
        cand = cand[(cand.pdf_pages <= 80)]
        rows = cand.sample(frac=1, random_state=rng.randint(0, 10**6))
        got = 0
        for _, r in rows.iterrows():
            if got >= n:
                break
            if any(g["file_sha256"] == r.sha256 for g in gold):
                continue
            try:
                doc = pymupdf.open(data_root / r.rel_path)
                pages = [i for i, pg in enumerate(doc) if _page_has_text(pg) != human]
                if not pages:
                    continue
                i = rng.choice(pages)
                pix = doc[i].get_pixmap(dpi=170)
                gid = f"{name}_{got + 1:02d}"
                png = out_dir / "pages" / f"{gid}.png"
                pix.save(png)
                ref = "" if human else doc[i].get_text()
                gold.append({"id": gid, "stratum": name, "file_sha256": r.sha256, "page": i + 1,
                             "needs_human_reference": human, "reference": ref,
                             "png": str(png.name)})
                got += 1
            except Exception:
                continue
    # photos: standalone images, always human reference
    imgs = ok[ok.ext.isin([".jpg", ".jpeg"])].sample(n=min(4, int(ok.ext.isin([".jpg", ".jpeg"]).sum())), random_state=seed)
    for k, (_, r) in enumerate(imgs.iterrows(), 1):
        gid = f"photo_{k:02d}"
        dst = out_dir / "pages" / f"{gid}{Path(r.rel_path).suffix.lower()}"
        dst.write_bytes((data_root / r.rel_path).read_bytes())
        gold.append({"id": gid, "stratum": "photo", "file_sha256": r.sha256, "page": 1,
                     "needs_human_reference": True, "reference": "", "png": dst.name})
    (out_dir / "gold_manifest.json").write_text(json.dumps(gold, indent=1), encoding="utf-8")
    return gold
