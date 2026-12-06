"""What the onboarding replay's Prove it changes on a walk-through student's record. Run it once before the replay
(`before`) and once after (`after`); it prints the topics whose state, ability or belief moved, the week's sessions
that changed, and the newest plan-log entry.
Usage: python scripts/demo/prove_effect.py <api> before|after <file.json> [N01 C011 S037]"""
import json
import sys
import urllib.request

api, mode, path, *only = sys.argv[1:]
sids = only or ["N01", "C011", "S037"]


def get(p: str):
    with urllib.request.urlopen(f"{api.rstrip('/')}/api/{p}", timeout=120) as r:
        return json.loads(r.read())


def snap(sid: str) -> dict:
    model = {t["topic"]: {"state": t["state"], "ability": (t.get("progress") or {}).get("ability"),
                          "belief": (t.get("progress") or {}).get("belief"), "name": t["name"]}
             for t in get(f"students/{sid}/model")["topics"]}
    week = get(f"students/{sid}/plan/week")
    blocks = sorted({b.get("topic") or "" for b in week.get("blocks", [])})
    return {"model": model, "week": blocks, "version": week.get("version")}


if mode == "before":
    json.dump({sid: snap(sid) for sid in sids}, open(path, "w"))
    print("saved", path)
    sys.exit(0)

old = json.load(open(path))
for sid in sids:
    new = snap(sid)
    print(f"== {sid}")
    for t, a in new["model"].items():
        b = old[sid]["model"].get(t)
        if b != a:
            print(f"  {a['name']}: {b and b['state']} -> {a['state']}, ability {b and b['ability']} -> {a['ability']}, "
                  f"belief {b and b['belief']} -> {a['belief']}")
    gone = sorted(set(old[sid]["week"]) - set(new["week"]))
    came = sorted(set(new["week"]) - set(old[sid]["week"]))
    print(f"  plan version {old[sid]['version']} -> {new['version']}; week out {gone or '-'}; in {came or '-'}")
