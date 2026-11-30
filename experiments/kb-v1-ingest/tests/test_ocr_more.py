"""Extra B.Tech material: sorted by department, course and type; zips and code skipped; new
files picked up on the next pass; output under More Data/B.Tech."""
import os
import time
from pathlib import Path

import pytest

from kb.extract import docs, more
from kb.extract.keys import KeyRing

KEY = "sk_test_MOREMOREMORE9999"


@pytest.mark.parametrize("rel,dept,course,t", [
    ("ME 313 Design of Machine Elements X Sir/Book/Bhandari - libgen.lc.pdf", "ME",
     "ME 313 Design of Machine Elements X Sir", "BOOK"),
    ("me3105/pyq/2023.pdf", "ME", "me3105", "PYQ"),
    ("me3105 2/notes/a.pdf", "ME", "me3105", "LECTURES"),
    ("6th Semester/HS304 Development Economics Y Mam/week1.pdf", "HS",
     "HS304 Development Economics Y Mam", "OTHER"),
    ("sem5/os/All/lec 3.pdf", "CS", "os", "LECTURES"),
    ("ME 393 Lab Z Sir/ME393 questions ansys.pptx", "ME", "ME 393 Lab Z Sir", "SLIDES"),
    ("ME 313 M/ME313_classnotes_before_midsem.pdf", "ME", "ME 313 M", "LECTURES"),
    ("ME 313 M/Tutorials_before_midsem_merged.pdf", "ME", "ME 313 M", "OTHER"),
    ("me3102/references/x.pdf", "ME", "me3102", "BOOK"),
    ("IITP SEM7/Traffic (CE543)/a.pdf", "CE", "Traffic (CE543)", "OTHER"),
    ("IITP SEM7/CFD/a.pdf", None, "CFD", "OTHER"),
    ("midsem endsem sem 5.pdf", None, "_General", "PYQ"),
    ("Sem_3/Soft Skills/Slides/a.pdf", "HS", "Soft Skills", "SLIDES"),
    ("sem5/compiler/lab/ch 1234 notes.pdf", "CS", "compiler", "LECTURES"),
    ("sem5/os/th 2023.pdf", "CS", "os", "OTHER"),
    ("Sem_3/Mathematical Statistics/Tutorials/t1.pdf", "HS", "Mathematical Statistics", "OTHER"),
    ("IITP SEM6/ME312/Lab files 2201me47 pdf/r.pdf", "ME", "ME312", "OTHER"),
])
def test_classify_more(rel, dept, course, t):
    c = more.classify_more(rel, {"sem5": "CS", "sem_3": "HS"})
    assert (c["department"], c["course"], c["doc_type"]) == (dept, course, t)


def test_zip_names_give_folder_departments():
    names = ["sem5", "sem5 CSE.zip", "Sem_3", "Sem_3-HS.zip", "Sem_4", "Sem_4-HS-1-001.zip",
             "me3105", "me3105-20261112T071445Z-1-001.zip", "IITP SEM6", "IITP SEM6-2026.zip"]
    assert more.zip_departments(names) == {"sem5": "CS", "sem_3": "HS", "sem_4": "HS"}


def test_same_course_code_shares_one_folder(tmp_path):
    root = tmp_path / "Moreeee Data"
    _tree(root, {"IITP SEM6/ME312/a.pdf": b"1", "6th Semester/ME312 SDC X Sir/b.pdf": b"2"})
    df = more.scan_more(root, tmp_path / "w", hasher=lambda p: p.name, pager=lambda p: 1)
    assert set(df.course_raw) == {"ME312 SDC X Sir"}


def _tree(root: Path, files: dict[str, bytes], age: float = 3600):
    for rel, data in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
        t = time.time() - age
        os.utime(p, (t, t))


def test_scan_skips_zips_code_venvs_and_fresh_files_and_dedups(tmp_path):
    root = tmp_path / "Moreeee Data"
    _tree(root, {"me3105/pyq/a.pdf": b"A", "me3105 2/pyq/a.pdf": b"A", "x.zip": b"Z",
                 "sem5/ml/.venv/lib/doc.pdf": b"V", "sem5/ml/site-packages/x/y.png": b"V",
                 "sem5/ml/train.py": b"P", "sem5/ml/out.txt": b"T", "sem5/ml/plot.png": b"G"})
    _tree(root, {"me3105/notes/new.pdf": b"N"}, age=5)
    hashed = []

    def hasher(p):
        hashed.append(p.name)
        return "h" + p.read_bytes().decode()
    work = tmp_path / "work"
    df = more.scan_more(root, work, min_age=60, hasher=hasher, pager=lambda p: 2)
    assert sorted(df.rel_path) == ["Moreeee Data/me3105 2/pyq/a.pdf", "Moreeee Data/me3105/pyq/a.pdf",
                                   "Moreeee Data/sem5/ml/plot.png"]
    assert df[df.canonical].rel_path.tolist() == ["Moreeee Data/me3105/pyq/a.pdf", "Moreeee Data/sem5/ml/plot.png"]
    assert df.attrs["fresh_skipped"] == 1
    assert (work / "extracted" / "hA.meta.json").exists()
    hashed.clear()
    more.scan_more(root, work, min_age=60, hasher=hasher, pager=lambda p: 2)
    assert hashed == []  # cached: nothing rehashed


def test_watch_pass_ocrs_only_new_files_into_type_folders(tmp_path):
    root = tmp_path / "Moreeee Data"
    pdf = _pdf(tmp_path, 2)
    _tree(root, {"ME 313 M/Book/Bhandari libgen.pdf": pdf})
    work, out = tmp_path / "work", tmp_path / "md"
    kf = tmp_path / "k.env"
    kf.write_text(f"DATALABS_SECRET_KEYS={KEY}\n")
    ring = KeyRing(kf, work / "ocr" / "_spent_keys", interactive=False, out=open(os.devnull, "w"))
    sent = []

    async def convert(client, path, page_range):
        sent.append((Path(path).name, page_range))
        if page_range is None:
            return "{0}------------------------------------------------\n\nslide text", 0.1
        a, b = (int(x) for x in page_range.split("-"))
        return "\n".join(f"{{{n}}}------------------------------------------------\n\npage {n + 1}"
                         for n in range(a, b + 1)), 0.2
    kw = dict(more_root=root, work_dir=work, out_dir=out, ring=ring, process=docs.make_process(convert),
              min_age=60, make_client=lambda k: k)
    more.run_more_once(**kw)
    book = out / "More Data/B.Tech/ME/ME 313 M/Books/Bhandari libgen.md"
    assert book.exists() and "Type: Books" in book.read_text() and "page 2" in book.read_text()
    assert sent == [("Bhandari libgen.pdf", "0-1")]
    _tree(root, {"me3105/pyq/deck.pptx": b"pptx bytes", "me3105/pyq/later.zip": b"zip"})
    res = more.run_more_once(**kw)
    assert sent[1:] == [("deck.pptx", None)] and res["requests"] == 1
    assert (out / "More Data/B.Tech/ME/me3105/PYQs/deck.md").exists()
    assert more.run_more_once(**kw)["requests"] == 0  # nothing new: nothing sent


def _pdf(tmp: Path, pages: int) -> bytes:
    import pymupdf
    d = pymupdf.open()
    for _ in range(pages):
        d.new_page()
    return d.tobytes()


def test_old_export_still_skips_books(tmp_path):
    import pandas as pd
    rows = [{"sha256": "b", "ext": ".pdf", "rel_path": "CS/b.pdf", "parent_sha256": None, "canonical": True,
             "exclude_reason": None, "error": None, "department": "CS", "course_code": None,
             "course_raw": None, "doc_type": "BOOK"}]
    docs.save_page(tmp_path, "b", 1, "t", "x", 0, "")
    assert docs.export_md(pd.DataFrame(rows), tmp_path, tmp_path / "md", None) == 0
    assert docs.export_md(pd.DataFrame(rows), tmp_path, tmp_path / "md", None, include_books=True) == 1
