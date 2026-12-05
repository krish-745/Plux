"""Contract check: fail on a NEW orphan either way (frontend call with no backend route; backend route not yet classified).
Run: python scripts/contract_check.py [--update]
Needs fastapi>=0.110 (LLM_FAKE=1 is set here). Baseline + allowlist live in ops/audits/2026-12-04-contract-audit/raw/:
  gate-baseline.json      backend operations the gate knows (raw/openapi.json is the pinned 47982503 dump, audit evidence: never overwritten) (--update rewrites it: do this only after classifying the new routes)
  contract-allow.json     hand-resolved call sites (dynamic paths) and known not-yet-built calls, keyed by file + call + path
Exit 1 on: a new backend operation, a removed one, a frontend call whose path or method has no route, an unresolved call not in the allowlist.
"""
import json, os, re, sys, pathlib
os.environ.setdefault("LLM_FAKE", "1")
R = pathlib.Path(__file__).resolve().parent.parent
RAW = R / "ops/audits/2026-12-04-contract-audit/raw"
ALLOW = RAW / "contract-allow.json"
UPDATE = "--update" in sys.argv
sys.path.insert(0, str(R))
import fastapi
if tuple(int(x) for x in fastapi.__version__.split(".")[:2]) < (0, 110):
    sys.exit(f"fastapi {fastapi.__version__} < 0.110: use a venv (pip install 'fastapi>=0.110')")
from prototype.api.main import app

METHODS = ("get", "post", "put", "patch", "delete")
spec = app.openapi()
ops = {f"{m.upper()} {p}" for p, v in spec["paths"].items() for m in v if m in METHODS}
base_path = RAW / "gate-baseline.json"
known = {f"{m.upper()} {p}" for p, v in json.load(open(base_path, encoding="utf-8"))["paths"].items() for m in v if m in METHODS}

tmpl = [(o.split(" ", 1)[0], re.compile("^" + re.sub(r"\\\{[^}]*\\\}", "[^/]+", re.escape(o.split(" ", 1)[1].rstrip("/"))) + "$")) for o in ops]
HELPER = {"api": None, "useApi": "GET", "post": "POST", "del": "DELETE", "put": "PUT", "patch": "PATCH"}
call_re = re.compile(r"\b(api|useApi|post|del|put|patch)(?:<[^>]*>)?\(\s*([`'\"])(/api/)?([^`'\"]*)\2?")
# local wrappers whose real path prefix is added inside the file: file -> (wrapper name, prefix, replaces the generic helper of the same name)
WRAP = {"prototype/web/components/funda/memory-panel.tsx": ("post", "/api/students/X/memory", True),
        "prototype/web/components/funda/actions.ts": ("command", "/api/students/X", False)}
calls = []
for base in ("frontend/src", "prototype/web/app", "prototype/web/lib", "prototype/web/components"):
    d = R / base
    if not d.exists():
        continue
    for f in d.rglob("*"):
        if f.suffix not in (".ts", ".tsx", ".js", ".jsx", ".mjs") or "node_modules" in f.parts or ".next" in f.parts:
            continue
        for i, line in enumerate(f.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
            if line.lstrip().startswith(("//", "*", "/*")):
                continue
            rel = str(f.relative_to(R)).replace("\\", "/")
            if rel in WRAP:
                wfn, wpre, _ = WRAP[rel]
                for wm in re.finditer(r"(?<![\w.])" + wfn + r"\(\s*([`'\"])([^`'\"]*)", line):
                    wp = re.sub(r"\$\{[^}]*\}", "X", wm.group(2)).split("?")[0].rstrip("/")
                    calls.append((rel, i, wfn, "POST", wpre + ("/" + wp.lstrip("/") if wp else "")))
            for m in call_re.finditer(line):
                fn, _, pref, path = m.groups()
                if rel in WRAP and WRAP[rel][2] and fn == WRAP[rel][0]:
                    continue
                if base.startswith("frontend") and not pref:
                    continue
                method = HELPER[fn]
                if fn == "api":  # api(path, {method?, body?}): method is in the same call, else POST when a body is sent
                    tail = line[m.end():]
                    mm = re.search(r"method:\s*[\"'](\w+)[\"']", tail)
                    method = mm.group(1).upper() if mm else ("POST" if "body" in tail else "GET" if tail.strip().startswith((")", ",)")) else None)
                path = re.sub(r"(?<=[A-Za-z])\$\{[^}]*\}", "", path)  # ?q=${x} glued to a word
                path = re.sub(r"\?.*$", "", re.sub(r"\$\{[^}]*\}", "X", path)).strip("/")
                calls.append((str(f.relative_to(R)).replace("\\", "/"), i, fn, method, "/api/" + path))

allow = set(json.load(open(ALLOW, encoding="utf-8"))["allow"]) if ALLOW.exists() else set()
key = lambda f, fn, p: f"{f} {fn} {p}"
firsts = {o.split(" ", 1)[1].split("/")[2] for o in ops}
bad, unresolved = [], []
for f, i, fn, method, path in calls:
    p = path.rstrip("/")
    hit = [mth for mth, rx in tmpl if rx.match(p)]
    dynamic = p.split("/")[2:3] in (["X"], [""]) or p.endswith("/X")
    if hit:
        if method and method not in hit and key(f, fn, path) not in allow:  # allowlisted: a route mounted only behind a flag
            bad.append(f"{f}:{i} {fn} {method} {path} (path exists; backend has {hit})")
        continue
    if key(f, fn, path) in allow:
        continue
    (unresolved if dynamic else bad).append(f"{f}:{i} {fn} {method or ''} {path} ({'dynamic path: resolve by hand and add to contract-allow.json' if dynamic else 'no such backend path'})")

fails = []
new_ops, gone = sorted(ops - known), sorted(known - ops)
if new_ops:
    fails.append(("NEW backend operation not in the audited baseline: classify it (screen, admin, internal) then run --update", new_ops))
if gone:
    fails.append(("Baseline operation removed from the backend (a screen may still call it)", gone))
if bad:
    fails.append(("Frontend call hits a path or method the backend does not have (UI without backend)", sorted(set(bad))))
if unresolved:
    fails.append(("Frontend call with a dynamic path that is not in the allowlist", sorted(set(unresolved))))

if UPDATE:
    json.dump(spec, open(base_path, "w", encoding="utf-8"), indent=1)
    keep = sorted(allow | {key(f, fn, p) for f, i, fn, mth, p in calls
                           if not [m for m, rx in tmpl if rx.match(p.rstrip("/"))]})
    json.dump({"note": "calls with no matching route today (dynamic or not built yet); remove an entry when it is fixed", "allow": keep},
              open(ALLOW, "w", encoding="utf-8"), indent=1)
    print(f"updated baseline ({len(ops)} ops) and allowlist ({len(keep)} entries)")
    sys.exit(0)

for title, items in fails:
    print("FAIL:", title)
    for x in items[:60]:
        print("  ", x)
print(f"backend ops {len(ops)}, frontend call sites {len(calls)}, allowlisted {len(allow)}, failures {len(fails)}")
sys.exit(1 if fails else 0)
