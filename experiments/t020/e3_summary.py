"""Summarise out/e3/res_main.json + results_g0.json into the E3 table (pooled over seeds)."""
import json
from pathlib import Path
D = Path(__file__).resolve().parent / "out" / "e3"
cells = {**json.loads((D / "res_main.json").read_text())["cells"]}
for k, v in json.loads((D / "results_g0.json").read_text())["cells"].items():
    cells[k.replace("sim1|", "sim1_g0|")] = v


def pool(ps, key):
    a = sum(p[key][0] for p in ps); b = sum(p[key][1] for p in ps)
    return (100 * a / b if b else float("nan")), b


def mean(ps, key):
    v = [p[key] for p in ps if p[key] is not None]
    return sum(v) / len(v)


print("sim | arm | FP% all (n) | FP% MCQ (n) | FP% nonMCQ (n) | proven% | checks | budget | lapsed% | goal%")
for sim in ("sim1", "sim1_g0", "sim1b", "mixed"):
    bud = mean(cells[f"{sim}|asbuilt"], "checks") + 4
    for arm in ("asbuilt", "elo", "guess", "fastk", "fastk_guess"):
        ps = cells[f"{sim}|{arm}"]
        fa, na = pool(ps, "fp_all"); fm, nm = pool(ps, "fp_mcq"); fn, nn = pool(ps, "fp_nonmcq")
        c = mean(ps, "checks")
        print(f"{sim} | {arm} | {fa:.1f} ({na}) | {fm:.1f} ({nm}) | {fn:.1f} ({nn}) | {100*mean(ps,'proven_share'):.1f} | "
              f"{c:.2f} | {bud:.2f} {'OK' if c <= bud else 'OVER'} | {100*mean(ps,'lapsed'):.1f} | {100*mean(ps,'reached_goal'):.1f}")
print("worst 3 (seed 1):")
for k, ps in cells.items():
    if k.split("|")[1] in ("elo", "guess", "fastk", "fastk_guess"):
        print(k, ps[0]["worst"])
