"""Call every OpenAPI operation once, in-process (TestClient), against a throwaway Postgres database.
Run from the worktree root: LLM_FAKE=1 python scripts/contract_endpoint_proof.py
Env: P1_PROOF_ADMIN (admin DB url, default the test db on 5435). Writes ops/audits/2026-12-04-contract-audit/raw/endpoint-proof.json.
No live LLM (LLM_FAKE=1, no key/model); sockets to anything but loopback are refused."""
from __future__ import annotations

import json, os, re, socket, sys, tempfile, time, threading, faulthandler
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
OUT = ROOT / "ops/audits/2026-12-04-contract-audit/raw"
ADMIN = os.environ.get("P1_PROOF_ADMIN", "postgresql://funda:funda@127.0.0.1:5435/funda_test")
DBNAME = "funda_contract_proof"

os.environ.update({"LLM_FAKE": "1", "LLM_MODEL": "", "LLM_API_KEY": "", "EMBEDDING_MODEL": "", "FUNDA_TRACING": "off",
                   "P1_JOBS_WORKER": "0", "PYTHONDONTWRITEBYTECODE": "1",
                   "DATABASE_URL": ADMIN.rsplit("/", 1)[0] + "/" + DBNAME,
                   "P1_DATA_DIR": tempfile.mkdtemp(prefix="p1proof_")})
for k in [k for k in os.environ if k.startswith("LANGFUSE_") or k.endswith("_API_KEY")]:
    del os.environ[k]

_orig = socket.socket.connect
def _guard(self, addr, *a, **k):
    host = addr[0] if isinstance(addr, tuple) else addr
    if isinstance(host, str) and host not in ("127.0.0.1", "localhost", "::1"):
        raise OSError(f"egress blocked by proof script: {host}")
    return _orig(self, addr, *a, **k)
socket.socket.connect = _guard

import psycopg  # noqa: E402

with psycopg.connect(ADMIN, autocommit=True, connect_timeout=5) as c:
    if not c.execute("SELECT 1 FROM pg_database WHERE datname=%s", (DBNAME,)).fetchone():
        c.execute(f"CREATE DATABASE {DBNAME}")

from fastapi.testclient import TestClient  # noqa: E402
from prototype.api.main import app  # noqa: E402

SPEC = app.openapi()

def deref(s, depth=0):
    if not isinstance(s, dict) or depth > 6:
        return s or {}
    if "$ref" in s:
        node = SPEC
        for p in s["$ref"][2:].split("/"):
            node = node[p]
        return deref(node, depth + 1)
    for k in ("anyOf", "oneOf"):
        if k in s:
            opts = [deref(o, depth + 1) for o in s[k]]
            nn = [o for o in opts if o.get("type") != "null"]
            return nn[0] if nn else opts[0]
    if "allOf" in s:
        m = {}
        for o in s["allOf"]:
            o = deref(o, depth + 1); m.update(o)
        return m
    return s

def gen(s, depth=0, name=""):
    s = deref(s, depth)
    if "default" in s and s["default"] is not None: return s["default"]
    if "enum" in s: return s["enum"][0]
    if "const" in s: return s["const"]
    t = s.get("type")
    if t == "object" or "properties" in s:
        out = {}
        for k, v in (s.get("properties") or {}).items():
            if k in (s.get("required") or []) or depth == 0 and False:
                out[k] = gen(v, depth + 1, k)
        return out
    if t == "array": return [gen(s["items"], depth + 1, name)] if (depth < 4 and s.get("items") and s.get("minItems", 0)) else []
    if t == "integer": return max(s.get("minimum", 1), 1)
    if t == "number": return float(max(s.get("minimum", 1), 1))
    if t == "boolean": return False
    if t == "string":
        f = s.get("format")
        if f == "date-time": return "2026-12-04T10:00:00Z"
        if f == "date": return "2026-12-04"
        n = name.lower()
        if "student" in n or n == "sid": return STU
        txt = "hello"
        return txt[: s["maxLength"]] if s.get("maxLength") else txt.ljust(s.get("minLength", 0), "x")
    return "x"

STU = "s1"; IDS: dict = {}; TIMEOUT = 120

def pathval(p):
    return IDS.get(p) or {"sid": STU, "student_id": STU, "skill": "recursion", "skill_id": "recursion", "draft_id": IDS.get("draft_id", "d1")}.get(p, "1")

def classify(status, method, path):
    if 200 <= status < 300: return "ok", ""
    if status >= 500: return "5xx", ""
    if status in (401, 403): return "expected-4xx", "auth"
    if status == 422: return "expected-4xx", "validation (minimal body rejected; see detail)"
    if status == 404: return "expected-4xx", "not-found (plausible id absent)"
    if status in (400, 409, 410, 412, 423, 429): return "expected-4xx", f"business rule {status}"
    return "unexpected-4xx", ""

def main():
    res = []
    with TestClient(app, raise_server_exceptions=False) as cl:
        r = cl.post("/api/admin/reset"); print("reset", r.status_code)
        r = cl.get("/api/students")
        try:
            js = r.json(); lst = js if isinstance(js, list) else next((v for v in js.values() if isinstance(v, list)), [])
            if lst:
                x = lst[0]; globals()["STU"] = x if isinstance(x, str) else x.get("id") or x.get("student_id") or STU
        except Exception: pass
        print("student", STU)
        try:
            d = cl.post("/api/onboarding", json={}).json(); IDS["draft_id"] = d.get("id") or d.get("draft_id") or "d1"
        except Exception: pass
        ops = [(m.upper(), p, o) for p, it in SPEC["paths"].items() for m, o in it.items() if m in ("get","post","put","patch","delete")]
        # destructive/slow ones last
        ops.sort(key=lambda t: ("/admin/live/" in t[1] and t[0] == "POST", "/admin/reset" in t[1] or "/forget" in t[1] or t[0] == "DELETE", t[1]))
        for method, path, op in ops:
            params = {"query": {}, "path": {}}
            for prm in op.get("parameters", []):
                sch = deref(prm.get("schema", {}))
                if prm["in"] == "path": params["path"][prm["name"]] = str(pathval(prm["name"]))
                elif prm["in"] == "query" and prm.get("required"): params["query"][prm["name"]] = gen(sch, 1, prm["name"])
            url = path
            for k, v in params["path"].items(): url = url.replace("{%s}" % k, v)
            kw = {"params": params["query"]}
            rb = (op.get("requestBody") or {}).get("content", {})
            note = ""
            if "application/json" in rb: kw["json"] = gen(rb["application/json"].get("schema", {}), 0)
            elif "multipart/form-data" in rb:
                note = "multipart: sent empty file"; kw["files"] = {"file": ("a.txt", b"hello", "text/plain")}
            elif rb: kw["content"] = b"{}"
            t0 = time.time()
            try:
                box = {}
                def _go():
                    try: box["r"] = cl.request(method, url, **kw)
                    except Exception as e: box["e"] = e
                th = threading.Thread(target=_go, daemon=True); th.start(); th.join(TIMEOUT)
                if th.is_alive():
                    faulthandler.dump_traceback(file=open(OUT / f"hang-{len(res)}.txt", "w"), all_threads=True)
                    raise TimeoutError(f"no response in {TIMEOUT}s (hang)")
                if "e" in box: raise box["e"]
                r = box["r"]
                status, ct = r.status_code, r.headers.get("content-type", "")
                keys = None
                if "json" in ct:
                    try:
                        j = r.json(); keys = sorted(j) if isinstance(j, dict) else f"<{type(j).__name__} len {len(j)}>" if isinstance(j, list) else f"<{type(j).__name__}>"
                        if status >= 400 and isinstance(j, dict): note = (note + " " + str(j.get("detail", ""))[:160]).strip()
                    except Exception: pass
                elif status >= 400: note = (note + " " + r.text[:160]).strip()
            except Exception as e:
                status, ct, keys, note = 0, "", None, f"client exception {type(e).__name__}: {e}"[:200]
            if status == 0: cls, why = "5xx", "exception"
            else: cls, why = classify(status, method, path)
            if status == 404 and "{" not in path: cls, why = "unexpected-4xx", "404 on a path with no id params"
            res.append({"method": method, "path": path, "called": url, "status": status, "response_top_level_keys": keys,
                        "content_type": ct, "outcome": cls, "reason": why, "note": note, "ms": int((time.time() - t0) * 1000)})
            print(f"{status} {cls:14} {method} {url}", flush=True)
    counts = {}
    for x in res: counts[x["outcome"]] = counts.get(x["outcome"], 0) + 1
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "endpoint-proof.json").write_text(json.dumps({"student": STU, "total": len(res), "summary": counts, "operations": res}, indent=1), encoding="utf-8")
    print(counts)

main()
os._exit(0)  # a hung request thread must not keep the process alive
