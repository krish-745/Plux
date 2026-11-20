"""S2: "Ready next" = topics not known yet whose every prerequisite is proven or likely known (63 students)."""

from __future__ import annotations

from prototype.api import strength
from prototype.api.engine import world


def test_ready_next_over_the_63_students(client):
    client.post("/api/admin/reset")
    w = world()
    seeds = [s for s in w.student_ids if w.is_seed(s)]
    assert len(seeds) >= 63
    nonempty = with_prereq = listed = 0
    for sid in seeds:
        states = w.states(sid)
        out = strength.ready_next(w, sid, limit=10_000)
        listed += len(out["topics"])
        nonempty += bool(out["topics"])
        for r in out["topics"]:
            t = r["topic"]
            assert not strength.known(states[t]), (sid, t)
            pre = [x for x in w.kg.prereqs(t) if x in states]
            with_prereq += bool(pre)
            assert all(strength.known(states[x]) for x in pre), (sid, t)
    print(f"S2: {nonempty}/{len(seeds)} students have a ready-next group; {listed} topics listed; "
          f"{with_prereq} of them have a prerequisite")
    assert nonempty >= len(seeds) // 2  # an always-empty group would pass the loop above and prove nothing
    assert with_prereq > 0


def test_ready_next_route(client):
    r = client.get("/api/students/S028/ready-next")
    assert r.status_code == 200 and "topics" in r.json()
    assert client.get("/api/students/NOPE/ready-next").status_code == 404
