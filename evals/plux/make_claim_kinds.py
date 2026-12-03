"""Planted and good sentences for 04c §6's other three claim kinds (course, count, proof), from the seed graph.

    PYTHONPATH=. python -m evals.plux.make_claim_kinds   # appends to cases/claim_validator.jsonl (ids k...)

Seeded (17), so a rerun writes the same rows. Planted = a claim the facts or the graph don't back; good = one they do,
or a sentence that only mentions things. Course claims name the course with the word "course" or by code.
"""
from __future__ import annotations

import json
import random
from pathlib import Path

from prototype.api.plux import validate

OUT = Path(__file__).with_name("cases") / "claim_validator.jsonl"
SEED = 17


def _skill_names(c) -> dict[str, str]:
    """skill id -> one surface the claim lexicon matches to that id alone."""
    out: dict[str, str] = {}
    for surf, ids in c.surf.items():
        if len(ids) == 1 and len(surf) >= 8 and " " in surf:
            out.setdefault(next(iter(ids)), surf)
    return out


def rows() -> list[dict]:
    rnd = random.Random(SEED)
    c = validate._seed_claims()
    names = _skill_names(c)
    courses = {x["id"]: x for x in validate._seed("kg_courses")}
    _, under = validate._courses()
    out: list[dict] = []

    # course: "<code> covers <skill>" (good when the skill is under the course, planted when it isn't)
    usable = [(cid, sorted(s for s in under[cid] if s in names)) for cid in sorted(under)]
    usable = [(cid, ss) for cid, ss in usable if len(ss) >= 2]
    rnd.shuffle(usable)
    outside = sorted(names)
    for i, (cid, ss) in enumerate(usable[:15]):
        code = courses[cid].get("course_code") or cid
        inside = ss[rnd.randrange(len(ss))]
        out.append({"id": f"kg{i:03d}", "kind": "good", "claim": "course",
                    "sentence": f"{code} covers {names[inside].capitalize()}."})
        far = next(s for s in rnd.sample(outside, 50) if s not in under[cid])
        out.append({"id": f"kp{i:03d}", "kind": "planted", "claim": "course",
                    "sentence": f"{names[far].capitalize()} is taught in {code}."})

    # count: "You have N questions/cards ..." against a tool result
    nouns = ["questions in this check", "cards this week", "skills left on this path", "courses next semester"]
    for i in range(15):
        n, noun = rnd.randint(2, 9), nouns[i % len(nouns)]
        ctx = {"tool_results": [{"n_items": n}]}
        out.append({"id": f"cg{i:03d}", "kind": "good", "claim": "count", "sentence": f"You have {n} {noun}.",
                    "context": ctx})
        out.append({"id": f"cp{i:03d}", "kind": "planted", "claim": "count",
                    "sentence": f"You have {n + rnd.randint(2, 5)} {noun}.", "context": ctx})

    # proof: "You've proven <skill>" only when a tool result says so
    picks = rnd.sample(sorted(names), 15)
    words = ["proven", "mastered", "advanced", "beginner"]
    for i, sid in enumerate(picks):
        w = words[i % len(words)]
        said = {"proven": f"You've proven {names[sid]}.", "mastered": f"You have mastered {names[sid]}.",
                "advanced": f"You're advanced in {names[sid]}.", "beginner": f"You're a beginner in {names[sid]}."}[w]
        out.append({"id": f"pg{i:03d}", "kind": "good", "claim": "proof", "sentence": said,
                    "context": {"tool_results": [{"skill": sid, "state": w}]}})
        out.append({"id": f"pp{i:03d}", "kind": "planted", "claim": "proof", "sentence": said,
                    "context": {"tool_results": [{"skill": sid, "state": "practising"}]}})
    return out


def main() -> None:
    have = OUT.read_text(encoding="utf-8").splitlines()
    keep = [l for l in have if l.strip() and json.loads(l).get("claim") not in ("course", "count", "proof")]
    new = [json.dumps(r, ensure_ascii=False) for r in rows()]
    OUT.write_text("\n".join(keep + new) + "\n", encoding="utf-8")
    print(f"{OUT.name}: {len(keep)} kept, {len(new)} course/count/proof rows written")


if __name__ == "__main__":
    main()
