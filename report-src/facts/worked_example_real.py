"""Worked example on the real catalogue, offline: no server, no network, no model."""
import json, sys
from pathlib import Path
from experiments.prototype_1_3.demo import mock_seed, ev
from experiments.prototype_1_3.real_run import make_world
from experiments.prototype_1_3 import realdata as R
from experiments.prototype_1_3.event_store import Store
from experiments.prototype_1_3.kt_engine import Calibration
from experiments.prototype_1_3.orchestrator import Buddy
from experiments.prototype_1_3.rules import REAL_RULES

root = Path("evals/students")
_, mock_students = mock_seed()
print("mock students:", type(mock_students).__name__, type(mock_students[0]).__name__ if isinstance(mock_students, list) else list(mock_students)[:2])
from prototype.api import programmes
programmes.install()
kg, c2l = make_world()
sid = sys.argv[1]
raw = R.read_visible_student(sid, root)
prof = R.profile_dict(raw, kg, c2l)
print("profile keys:", sorted(prof))
st = Store(kg, Calibration())
st.reset_all([prof] if isinstance(mock_students, list) else {sid: prof})
b = Buddy(st, rules=REAL_RULES, llm=None)
p = b.initial_plan(sid)
print("goal:", st.profile(sid).goal_id, "hours:", st.profile(sid).weekly_hours_available)
print("v1:", json.dumps(b._current(sid)["semesters"], default=str)[:1500])
def show(tag, o):
    d = o.get("delta") if isinstance(o, dict) else None
    print(tag, "trigger:", o.get("trigger") if isinstance(o, dict) else None, "| reason:", (o.get("reason") if isinstance(o, dict) else o))
    if d is not None:
        print("   added:", getattr(d, "added_courses", None), "removed:", getattr(d, "removed_courses", None))
    print("   plan:", json.dumps(b._current(sid)["semesters"]))
for code in sys.argv[2:]:
    try:
        show(f"reject {code}:", b.reject_course(sid, code))
    except Exception as e:
        print("reject", code, "->", type(e).__name__, str(e)[:200])
cur = b._current(sid)["semesters"]
first = sorted(cur, key=int)[0]
course = cur[first][0]
k = [k for k in c2l if course.lower() in str(k).lower()]; print("c2l sample", list(c2l)[:3], k[:2]); leaves = c2l.get("recursion", []); print("recursion leaves", leaves[:3])
print("struggle on", course, "leaf", leaves[:1])
if leaves:
    o = None
    for i in range(10):
        o = b.process_event(ev(sid, leaves[0], 0.2, 1.0 + i * 0.1))
        if o.get("trigger"):
            print("  event", i, "trigger", o.get("trigger"))
    p = b._current(sid)
    print("options:", json.dumps(p.get("options"), default=str)[:600])
    print("week blocks:", json.dumps([x.get("micro") for x in p["week"]["blocks"]])[:400])
