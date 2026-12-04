"""One-off, idempotent: adds ref_in_prototype_web (true/false/file:line) to verified-A/B rows from the old `origin` field.
2026-12-05 decision: frontend/ is the shipped UI; prototype/web is a working reference only. `origin` is kept unchanged."""
import json, re, pathlib
RAW = pathlib.Path(__file__).resolve().parent
def ref(r):
    if r.get("origin") != "actual":
        return False
    if r.get("actual_call"):
        return r["actual_call"]
    m = re.search(r"used-by\(([^)]*)\)", r.get("verified_tag", ""))
    if m and re.search(r":\d+", m.group(1)):
        return m.group(1).split(";")[0].strip()
    return True
A = json.loads((RAW / "verified-A.json").read_text(encoding="utf-8"))
for r in A:
    r["ref_in_prototype_web"] = ref(r)
(RAW / "verified-A.json").write_text(json.dumps(A, indent=1, ensure_ascii=False), encoding="utf-8")
B = json.loads((RAW / "verified-B.json").read_text(encoding="utf-8"))
for k in ("rows", "backend_without_ui"):
    for r in B[k]:
        r["ref_in_prototype_web"] = ref(r)
(RAW / "verified-B.json").write_text(json.dumps(B, indent=1, ensure_ascii=False), encoding="utf-8")
