"""Check source-map.yaml: every reference resolves, counts match, no unsafe rows.

Run: python3 docs/sources/deep-goals/check_map.py   (exit 1 on any failure)
"""
import re
import sys
from collections import Counter
from pathlib import Path

import yaml

HERE = Path(__file__).parent
m = yaml.safe_load((HERE / "source-map.yaml").read_text())
fail = []

src, gen, people = m["sources"], m["gen"], m["needs_a_person"]
known = set(src) | set(gen) | {"seed"}
studios = {f"M{i}" for i in range(1, 24)}
STATUS = {"ship", "ship_nc", "verify", "link", "not_usable"}
METHOD = set("ABCDEFGHI") | {"GEN"}
INST_HOST = re.compile(r"\biit[a-z]*\.ac\.in|\.iit[a-z]*\.|iisc\.ac\.in", re.I)

for k, s in src.items():
    for f in ("title", "publisher", "licence", "status", "verified_by", "method", "effort_h", "risk"):
        if f not in s:
            fail.append(f"{k}: missing {f}")
    if s.get("status") not in STATUS:
        fail.append(f"{k}: bad status {s.get('status')}")
    if str(s.get("method")) not in METHOD:
        fail.append(f"{k}: bad method {s.get('method')}")
    if s.get("status") in ("ship", "ship_nc") and s.get("verified_by") != "page":
        fail.append(f"{k}: ship rows need verified_by: page (else status verify)")
    if s.get("url") and INST_HOST.search(s["url"]):
        fail.append(f"{k}: institute-named host must be masked")

for goal, g in m["goals"].items():
    for card, c in g["cards"].items():
        for field in ("learn", "prove", "prove_extra", "mock", "links"):
            for ref in c.get(field, []):
                if ref not in known:
                    fail.append(f"{goal}.{card}.{field}: unknown {ref}")
        for st in c.get("studio", []):
            if st not in studios:
                fail.append(f"{goal}.{card}: unknown modality {st}")
        if c.get("proof") not in ("code", "known", "kappa", "viva"):
            fail.append(f"{goal}.{card}: bad proof {c.get('proof')}")
        if not c.get("learn"):
            fail.append(f"{goal}.{card}: no learn source or notes spec")
        if not c.get("prove"):
            fail.append(f"{goal}.{card}: no prove source or spec")

    cards = g["cards"]
    graded = sum(c["proof"] in ("code", "known") for c in cards.values())
    v = m["verdict"].get(goal)
    if v and isinstance(v.get("cards"), int):
        if v["cards"] != len(cards) or v["graded"] != graded:
            fail.append(f"verdict.{goal}: says {v['cards']}/{v['graded']}, map has {len(cards)}/{graded}")

counts = Counter(s["status"] for s in src.values())
t = m["totals"]
if t["sources"] != len(src):
    fail.append(f"totals.sources {t['sources']} != {len(src)}")
if dict(counts) != t["by_status"]:
    fail.append(f"totals.by_status {t['by_status']} != {dict(counts)}")
gen_fixed = sum(g["items"] for g in gen.values() if isinstance(g["items"], int))
people_n = sum(p["items"] for k, p in people.items() if k != "permission_asks")


def budget(g):
    """Collection hours, fixed generated items and person items for one goal."""
    refs = set()
    for c in g["cards"].values():
        for f in ("learn", "prove", "prove_extra", "mock", "links"):
            refs |= set(c.get(f, []))
    hours = sum(src[r]["effort_h"] for r in refs if r in src)
    items = sum(gen[r]["items"] for r in refs if r in gen and isinstance(gen[r]["items"], int))
    return round(hours, 1), items

print(f"sources {len(src)} {dict(counts)}; fixed gen items {gen_fixed}; person items {people_n}")
for goal, g in m["goals"].items():
    cards = g["cards"]
    graded = sum(c["proof"] in ("code", "known") for c in cards.values())
    hours, items = budget(g)
    person = sum(p["items"] for p in people.values() if p.get("goal") == goal)
    print(f"  {goal}: {graded}/{len(cards)} graded ({100 * graded // len(cards)}%); "
          f"collect {hours} h; gen {items} items; person {person}")
    b = m.get("budget", {}).get(goal)
    if b and (b["collect_h"] != hours or b["gen_items"] != items or b["person_items"] != person):
        fail.append(f"budget.{goal}: says {b}, map gives {hours} h / {items} / {person}")
if fail:
    print("FAIL")
    print("\n".join(fail))
    sys.exit(1)
print("PASS source map")
