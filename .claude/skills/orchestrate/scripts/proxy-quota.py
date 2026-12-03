"""When can Codex work again? Reads the CLIProxyAPI log for each account's latest quota cooldown,
and counts recent requests and errors per provider. Account names are masked (no emails printed).
Usage: python3 proxy-quota.py [minutes=30]"""
import datetime as dt, hashlib, os, re, sys

LOG = os.path.expanduser("~/.cli-proxy-api/logs/main.log")
window = int(sys.argv[1]) if len(sys.argv) > 1 else 30
ts_rx = re.compile(r"^\[(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\]")
cool_rx = re.compile(r"provider=(\w+) auth_file=([^,\]]+), reason=(\w+), remaining=([0-9hms]+)")
model_rx = re.compile(r'model "([^"]+)"')

def secs(s):
    t = 0
    for n, u in re.findall(r"(\d+)([hms])", s):
        t += int(n) * {"h": 3600, "m": 60, "s": 1}[u]
    return t

def mask(name):
    return name.split("-")[0] + "#" + hashlib.sha1(name.encode()).hexdigest()[:4]

lines = open(LOG, errors="ignore").read().splitlines()[-20000:]
now = None
for line in reversed(lines):
    m = ts_rx.match(line)
    if m:
        now = dt.datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S"); break
wall = dt.datetime.now()
latest = {}
recent = {"req": 0, "429": 0, "5xx": 0}
models = {}
for line in lines:
    m = ts_rx.match(line)
    if not m:
        continue
    t = dt.datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S")
    for prov, auth, reason, rem in cool_rx.findall(line):
        latest[(prov, mask(auth))] = (t + dt.timedelta(seconds=secs(rem)), reason)
    if (wall - t).total_seconds() <= window * 60:
        if "POST" in line:
            recent["req"] += 1
            if " 429 " in line: recent["429"] += 1
            if re.search(r" 50[0-4] ", line): recent["5xx"] += 1
        mm = model_rx.search(line)
        if mm: models[mm.group(1)] = models.get(mm.group(1), 0) + 1

print(f"now {wall:%H:%M}  (log's last line {now:%H:%M})")
print(f"last {window} min: {recent['req']} requests, {recent['429']} x 429, {recent['5xx']} x 5xx")
if not latest:
    print("no quota cooldowns in the log tail")
for (prov, auth), (until, reason) in sorted(latest.items(), key=lambda kv: kv[1][0]):
    left = (until - wall).total_seconds()
    state = f"free again at {until:%H:%M} ({int(left // 60)} min)" if left > 0 else "should be free now"
    print(f"  {prov:8} {auth:16} {reason:8} {state}")
if models:
    print("models named in recent log lines:", ", ".join(f"{k} {v}" for k, v in sorted(models.items(), key=lambda x: -x[1])[:8]))
