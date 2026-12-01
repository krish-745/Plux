import dataclasses, math, numpy as np
from datetime import datetime, timedelta
from experiments.t046 import sim
from experiments.t046.sim import *
from experiments.t046.policies import *
from experiments.t046.memory import Fsrs6, GOOD, AGAIN, FSRS_DEFAULT_WEIGHTS
from experiments.t046.profiles import load_dev_profiles

# 1 ladder
pol = LadderPolicy(); due = pol.start(0); day = 0; gaps = []
seq = [True]*8 + [False] + [True]*8
for ok in seq:
    day = due; r = pol.review(day, ok); gaps.append(r - day); due = r
print("1 ladder next gaps after each review:", gaps)

# 2 fsrs vs prototype_2
from experiments.prototype_2.memory import Fsrs as P2
t0 = datetime(2026, 1, 1)
p2 = P2(FSRS_DEFAULT_WEIGHTS); f = Fsrs6()
s2 = p2.start(GOOD, t0); s1 = f.start(GOOD, 0)
out1 = [f.interval_days(s1)]; out2 = [p2.interval_days(s2, 0.9)]
day = 0
for g in (GOOD, GOOD, AGAIN, GOOD):
    day += out1[-1]
    s1 = f.review(s1, g, day); s2 = p2.review(s2, g, t0 + timedelta(days=day))
    out1.append(f.interval_days(s1)); out2.append(p2.interval_days(s2, 0.9))
print("2 t046:", out1, "proto2:", out2, out1 == out2)

# 3/4 scoring & overdue
profs = load_dev_profiles()
def run(prof, seed, arm, unl, miss=None, hol=True):
    old = sim.MISS_PROB, sim.HOLIDAY_LENGTH
    if miss is not None: sim.MISS_PROB = miss
    if not hol: sim.HOLIDAY_LENGTH = 0
    try: return run_student_seed_job(prof, seed, (arm,), unlimited=unl).arm_results[0]
    finally: sim.MISS_PROB, sim.HOLIDAY_LENGTH = old
r = run(profs[0], 46, "ladder", False)
print("3 total", r.card_days_total, 24*168)
for lab, kw in (("miss0 nohol", dict(miss=0.0, hol=False)), ("default", {}), ("miss0 hol", dict(miss=0.0)), ("miss.15 nohol", dict(hol=False))):
    print("4", lab, [run(profs[i], 46, a, True, **kw).overdue_card_days for i in range(3) for a in ("ladder","fsrs_default")])

# 5 ceiling
class Every:
    def start(self, d): return d + 1
    def review(self, d, p): return d + 1
orig = sim.make_policy
sim.make_policy = lambda arm, fitted_scale=1.0: Every() if arm == "every" else orig(arm, fitted_scale=fitted_scale)
tot = [0, 0, 0, 0]
lad = [0, 0, 0]
for p in profs[:20]:
    res = run_student_seed_job(p, 46, ("every", "ladder"), unlimited=True).arm_results
    for a, t in ((res[0], tot), (res[1], lad)):
        t[0] += a.card_days_ge_85; t[1] += a.card_days_ge_70; t[2] += a.card_days_total
print("5 ceiling >=.85 %.4f >=.70 %.4f ; ladder(20 stud) %.4f %.4f" % (tot[0]/tot[2], tot[1]/tot[2], lad[0]/lad[2], lad[1]/lad[2]))
