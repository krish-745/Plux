#!/usr/bin/env python
"""Deterministic generator for AUD/README.md and AUD/tickets/*.md. No network. Rerun any time:
    python ops/audits/2026-12-04-contract-audit/raw/build-readme.py
Every number is recomputed from raw/*.json on each run (persistence-proof.json is re-read each time).
"""
import json, re, sys, pathlib
from collections import Counter, defaultdict

RAW = pathlib.Path(__file__).resolve().parent
AUD = RAW.parent
REPO = AUD.parent.parent.parent
TICKETS = AUD / "tickets"


def L(name):
    return json.loads((RAW / name).read_text(encoding="utf-8"))


def T(name, default=""):
    p = RAW / name
    return p.read_text(encoding="utf-8", errors="replace") if p.exists() else default


def c(s, n=0):
    s = re.sub(r"\s+", " ", str(s if s is not None else "")).replace("|", "/").strip()
    return (s[: n - 1] + "~") if n and len(s) > n else s


def table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "|".join("---" for _ in head) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(x) for x in r) + " |")
    return "\n".join(out)


# ---------------------------------------------------------------- load
A = L("verified-A.json")
Bd = L("verified-B.json")
B = Bd["rows"]
ROWS = [dict(r, half="A", rid=r.get("orig_idx")) for r in A] + [dict(r, half="B", rid=r.get("idx")) for r in B]
B_BWU = Bd["backend_without_ui"]
B_UWB = Bd["ui_without_backend"]
IW = L("intended-wiring.json")
EP = L("endpoint-proof.json")
PP = L("persistence-proof.json")
RB = L("route-buckets.json")
SJ = L("spec-join.json")
CW = L("crosswalk.json")
ES = L("element-sources.json")
FC = L("frontend-calls.json")
OA = L("openapi.json")
ALLOW = L("contract-allow.json")
FINV = L("frontend-inventory.json")
BT = T("backend-tests.txt").strip()
CA, CB = T("contracts-A.md"), T("contracts-B.md")
NORT = T("spec/no-route-yet.tsv")
STREAMS_TXT = (REPO / "ops/streams.yaml").read_text(encoding="utf-8") if (REPO / "ops/streams.yaml").exists() else ""
STREAM = {int(m[0]): (m[1], m[2]) for m in re.findall(r"^\s+(\d+): \{name: ([\w-]+), owner: ([\w-]+)\}", STREAMS_TXT, re.M)}


def so(n):
    return f"stream {n} {STREAM[n][0]} ({STREAM[n][1]})" if n in STREAM else f"stream {n}"


METHODS = ("get", "post", "put", "patch", "delete")
OPS = [(m.upper(), p, op) for p, v in OA["paths"].items() for m, op in v.items() if m in METHODS]
N_OPS, N_PATHS = len(OPS), len(OA["paths"])
N_ADMIN = sum(1 for m, p, o in OPS if p.startswith("/api/admin"))
N_ADMIN_PATHS = sum(1 for p in OA["paths"] if p.startswith("/api/admin"))


def untyped(op):
    s = op.get("responses", {}).get("200", {}).get("content", {}).get("application/json", {}).get("schema")
    def has_fields(x):
        if not isinstance(x, dict):
            return False
        if "$ref" in x or "properties" in x or "anyOf" in x or "allOf" in x or "oneOf" in x:
            return True
        return has_fields(x.get("items"))
    return not has_fields(s)


N_UNTYPED = sum(1 for m, p, o in OPS if untyped(o))
N_GET = sum(1 for m, p, o in OPS if m == "GET")
N_GET_UNTYPED = sum(1 for m, p, o in OPS if m == "GET" and untyped(o))

PW = [x for x in FC if x["app"] == "prototype/web"]
PW_API = [x for x in PW if str(x["path_template"]).startswith("/api")]
FR = [x for x in FC if x["app"] == "frontend"]
FR_API = [x for x in FR if str(x["path_template"]).startswith("/api")]
OB = [x for x in FC if x["app"] == "onboarding-branch"]

vv = lambda r: r["verified_verdict"]
st = lambda r: r["status"]
GAPS = [r for r in ROWS if vv(r) == "shape-gap"]
MISS = [r for r in ROWS if vv(r) == "missing-route"]
NOUI = [r for r in ROWS if vv(r) == "no-ui-writer"]
OKR = [r for r in ROWS if vv(r) == "ok"]

# screen -> ticket
SCREEN_TICKET = {}
for tk, scr in {
    "notebook": ["notebook"],
    "today": ["today", "today-deck", "today-todos", "today-packs", "today-changes", "today-coming", "today-week", "today-cards",
              "changes-tray", "check-sheet", "cards-review", "open-card-pack", "todo", "rewards", "proven-reveal"],
    "arena": ["arena", "arena-studio-room", "studio", "board", "dock", "lessons"],
    "plan": ["map", "plan-trail", "fork"],
    "you": ["you"],
    "onboarding": ["welcome", "landing", "unsure"],
    "admin": ["admin", "dev"],
}.items():
    for s in scr:
        SCREEN_TICKET[s] = tk
VOICE_RE = re.compile(r"\b(voice|speech|speak|speaking|stt|tts|speed|mute|talk)\b", re.I)


def ticket_of(r):
    if "T176" in st(r) or r["screen"] == "voice-pick" or VOICE_RE.search(r["ui_element"] + " " + r.get("response_schema_fields_missing_for_ui", "") + " " + r.get("ui_fields_not_in_schema", "")):
        if r["screen"] in ("welcome",) and not ("T176" in st(r) or "voice" in r["ui_element"].lower()):
            pass
        else:
            return "voice"
    return SCREEN_TICKET.get(r["screen"], "gate")


# ---------------------------------------------------------------- 2. false-positive rate
flipped = [r for r in ROWS if r["verdict"] != vv(r)]
refuted = [r for r in ROWS if st(r) == "refuted"]
wrong = len(flipped) + len(refuted)
n_rows = len(ROWS)
dead_rows = [r for r in B_BWU if r.get("list") == "dead_bucket"]
false_dead = [r for r in dead_rows if r.get("status") == "false-dead"]
unver = [r for r in ROWS if st(r).startswith("unverified")]
unver_gap = [r for r in GAPS if st(r).startswith("unverified")]
kinds_unver = Counter(re.sub(r"unverified\((.*)\)", r"\1", st(r)) for r in unver)

# ---------------------------------------------------------------- 4. endpoint proof
ops_ep = EP["operations"]
ep_ok = sum(1 for o in ops_ep if o["outcome"] == "ok")
ep_exp = sum(1 for o in ops_ep if o["outcome"] == "expected-4xx")
ep_unx = [o for o in ops_ep if o["outcome"].startswith("unexpected")]
ep_5xx = [o for o in ops_ep if int(o.get("status") or 0) >= 500]
ep_codes = Counter(o["status"] for o in ops_ep)

# anchor check: rerun the script, then read its report
import subprocess
subprocess.run([sys.executable, str(RAW / "anchor-check.py")], check=True, capture_output=True, env=dict(__import__("os").environ, PYTHONUTF8="1"))
_ar = (RAW / "anchor-check-report.md").read_text(encoding="utf-8")
_g = lambda label: int(re.search(r"\| " + label + r"[^|]*\| (\d+) \|", _ar).group(1))
_fixed = _ar.split("## Fixed since the first run")[1].split(chr(10) * 2)[1]
ANCHOR_SUMMARY = "%d unique anchors (%d occurrences): %d resolved and in range, %d bad, %d fix entries applied to the sources since the first run (some cover several anchors)" % (
    _g("Unique anchors"), _g("Anchor occurrences"), _g("Resolved and in range"), _g("Bad"), len(re.findall(r"^\| `", _fixed, re.M)))

# ---------------------------------------------------------------- 1. backend lists
tag_of = {r["route"]: r for r in B_BWU}
corrected = Counter()
corr_rows = defaultdict(list)
for route, b in RB.items():
    v = tag_of.get(route)
    if v:
        tag = v["verified_tag"].split("(")[0]
        key = {"used-by": "used-by", "needs-UI": "needs-UI", "internal": "internal", "admin-only": "admin-only"}.get(tag, "truly-dead")
    elif b["bucket"] == "dead":
        key = "truly-dead"
    elif b["bucket"] == "user":
        key = "has-screen"
    else:
        key = b["bucket"]
    corrected[key] += 1
    corr_rows[key].append(route)
orig = Counter(b["bucket"] for b in RB.values())

# ---------------------------------------------------------------- 3. sample data
by_place = defaultdict(list)
for f in ES["features"]:
    by_place[f["place"]].append(f)

# ---------------------------------------------------------------- 5. spec join
R = SJ["rids"]
norm_owner = lambda s: s.strip() or "unassigned"
neither = {k: v for k, v in R.items() if v["route_none"] and not v["screens"]}
st_total = Counter(v["status"] for v in R.values())
st_neither = Counter(v["status"] for v in neither.values())
st_screen_only = Counter(v["status"] for v in R.values() if v["route_none"] and v["screens"])
st_route_noscreen = Counter(v["status"] for v in R.values() if not v["route_none"] and not v["screens"])

# ---------------------------------------------------------------- persistence
SC = PP.get("scenarios", [])
sc_fail = [s for s in SC if str(s.get("verdict", "")).upper().startswith("FAIL")]
sc_pass = [s for s in SC if str(s.get("verdict", "")).upper().startswith("PASS")]
FAILS = []
for s in SC:
    for ln in s.get("observed", []):
        if "FAIL" in ln:
            FAILS.append((s["operation"], ln))
NOWRITE = PP.get("features_without_a_write_route", [])

# ---------------------------------------------------------------- contracts parse
def split_sections(md, rx):
    parts, cur = {}, None
    for line in md.splitlines():
        m = re.match(rx, line)
        if m:
            cur = m.group(1).strip()
            parts[cur] = [line]
        elif line.startswith("## ") or line.startswith("# "):
            cur = None
        elif cur:
            parts[cur].append(line)
    return {k: "\n".join(v).strip() for k, v in parts.items()}


CA_S = split_sections(CA, r"^### ((?:[A-Z]\d)\.[^\n]*)")
CB_S = split_sections(CB, r"^### ([^\n]*)")
ROW_BY_ID = {}
for r in ROWS:
    ROW_BY_ID.setdefault(r["rid"], r)


def lab(r):
    """Label scheme (2026-12-05): frontend/ is the shipped UI, nothing is wired, so every finding about it is intended.
    prototype/web is a working reference only: a row it already calls is 'intended + reference'."""
    if r.get("origin") == "n/a":
        return "n/a"
    ref = r.get("ref_in_prototype_web")
    if ref:
        return "intended + reference" + (" (%s)" % c(ref, 50) if isinstance(ref, str) else "")
    return "intended"


def origin_of_section(txt):
    ids = []
    for m in re.finditer(r"rows? (\d+(?:(?:, | and )\d+)*)", txt):
        ids += [int(x) for x in re.findall(r"\d+", m.group(1))]
    o = Counter(("intended + reference" if ROW_BY_ID[i].get("ref_in_prototype_web") else "intended") for i in ids if i in ROW_BY_ID)
    if o:
        return " / ".join(sorted(o))
    return "intended"


def pick(secs, prefixes):
    out = []
    for k, v in secs.items():
        if any(k.startswith(p) for p in prefixes):
            out.append((k, v))
    return out


FIELD_ADD = []
for line in CB.splitlines():
    if line.startswith("- ") and "## Field additions" in CB and CB.index(line) > CB.index("## Field additions"):
        FIELD_ADD.append(line)

# ---------------------------------------------------------------- tickets
INSTR = ("Who does what: frontend items go to the product lead; backend items go to the tech lead and the owning stream "
         "(`ops/streams.yaml`). Never edit another stream's paths: file the change as a task to its owner.")
DONE = ("Done when: (1) a persistence round-trip test for each route above passes (write, read back, restart, still there; "
        "repeat write not double counted; unknown student rejected; other student untouched); "
        "(2) `scripts/contract-check.sh` is green with the routes in `raw/openapi.json` and the call sites in the allowlist updated; "
        "(3) the matching rows in `raw/verified-*.json` are re-judged `ok`.")

DONE_OVERRIDE = {
    "typing": ("Done when: every route in `raw/openapi.json` has a typed `response_model` (target: 0 untyped operations in the README count); "
               "`scripts/contract_check.py` fails when a TS type reads a field the schema lacks; `scripts/contract-check.sh` is green."),
    "gate": ("Done when: `scripts/contract-check.sh` runs in CI on every push and blocks a merge on exit 1; the persistence failures above are fixed or "
             "waived in writing; the endpoint-proof and persistence-proof scripts rerun green on the new routes."),
    "voice": ("Done when: T176 stt and tts routes have a persistence round-trip test (audio in, transcript stored or discarded as the consent says, "
              "restart, still there); `scripts/contract-check.sh` is green; the voice rows above re-judge `ok`."),
}

TICKET_DEFS = [
    dict(id="01-notebook", key="notebook", title="Notebook: mount the existing routers, wire the UI, add the missing writes",
         owner=[1, 6], contracts=("A", ["B1", "B2", "B3", "B4", "B5"]),
         intro=("Verified by grep on the base (5 Dec, `cfa3ccfe`, which is `99453f0d` plus the audit commits): the notebook router file exists on the base "
                "(`prototype/api/notebook.py:33`, routes `POST ''`, `GET ''`, `GET /{block_id}/versions` only; `uploads.py:14` for note uploads) because "
                "`origin/int/6.54-merge-4dec`, `origin/wbs/5.21-t167-notebook` and `origin/wbs/5.31-t167-keep-notebook` are all merged into it. "
                "It is NOT mounted: base `prototype/api/main.py` has no import of `notebook` and no `include_router` for it or for `uploads` (nor does the tip of 6.54). "
                "The mount lives on `origin/wbs/6.17-source-todos-and-tools`, which is not merged: `main.py:248` `include_router(notebook.router, dependencies=[Depends(_sid)])`, "
                "`main.py:174` uploads (behind `note_uploads_enabled()`), `main.py:141` `source_material.router` (`/items/{item_id}/teaching-sources`, `/skills/{skill_id}/passages`, new file), "
                "and `notebook.py:57` `POST /draft` (the 'Make me notes' row, not in base notebook.py). "
                "Step 1 is to mount `notebook.router` (and uploads, if wanted) in base `main.py` or merge the 6.17 hunks, with `source_material.py`; "
                "step 2 is the draft routes below; step 3 is to make `frontend/src/riffs/notebook/v1/store.ts` call them. "
                "Label: intended (frontend/ not wired yet); `prototype/web` has no notebook screen, so no reference."),
         extra=lambda: [f"- No write route today for: {c(x['feature'])}. Evidence: {c(x['evidence'])}" for x in NOWRITE if "notebook" in x["feature"].lower()]),
    dict(id="02-today-deck-packs-todos", key="today", title="Today: deck, packs, to-dos, comeback and change-card Keep",
         owner=[5, 1], contracts=("B", ["POST /api/students/{sid}/todos", "POST /api/students/{sid}/packs", "POST /api/students/{sid}/comeback"]),
         intro=("Today reads its deck, packs and to-dos from sample data (`frontend/src/riffs/today/v2/data.ts`). "
                "Verified 5 Dec on the base: `todos.py:18`, `rewards.py:18` (incl. `POST /shop/{item}` at :397) and `challenges.py:17` exist because `wbs/5.29-t171-to-dos`, "
                "`wbs/5.28-t166-challenges` and `wbs/5.26-t166-rewards` are merged, but none is mounted in base `main.py` (mounted at `origin/wbs/6.17-source-todos-and-tools` main.py:140, 163, 164, not merged). "
                "`wbs/1.22-t207-calendar` (`calendar_routes.py`, mounted at its main.py:130) is not merged and the file is not on the base; `wbs/6.35-continuity-l` (`continuity.py`, mounted at its main.py:146) likewise. "
                "Mount or merge before writing new routes. Label: intended (frontend/ not wired yet)."),
         extra=None),
    dict(id="03-arena-studio-board-rooms", key="arena", title="Arena, studio rooms and board: room list, report card save, Plux quiet/catch",
         owner=[5, 1, 6], contracts=("A", ["C1", "C2", "D1"]),
         intro=("Arena rooms are built locally in `frontend/src/mvp/arena.ts`. Studio submit and ghost run are in `prototype/api/studio/routes.py` on the base (`origin/int/6.54-merge-4dec` and `wbs/5.39-t173-studio-marking` are merged) "
                "but base `main.py` does not mount `studio_router` (mounted behind `config.studio_enabled()` at `origin/wbs/6.17-source-todos-and-tools` main.py:168, not merged). "
                "The Board command runtime (`wbs/5.36-t170-board-runtime`, `prototype/api/board/`) is merged; its row 'Generated lesson states' is not a missing route on the base files. "
                "Drift: `POST /api/students/{sid}/board-tap` (main.py:684, `{skill, item, correct}`) is a graded Board tap, not the quiet/catch route, so row 135 stays open. "
                "Interview/role-play rooms need `plux/turn` session state (rows below). Label: intended (frontend/ not wired yet)."),
         extra=None),
    dict(id="04-plan-edits-calendar", key="plan", title="Plan edits: move session, probe sprint, add-back, course-changes, calendar and record",
         owner=[5, 1], contracts=("A", ["A1", "A2", "A3", "A4"]),
         intro=("Calendar sync is T207 (`origin/wbs/1.22-t207-calendar`), academic record is T198 (`origin/wbs/5.17-t198-academic-record`), "
                "goals are T199 (product-lead). Land those before inventing parallel routes. Verified 5 Dec: the T198 branch is merged and `academic_record.py:15` (`/api/students/{sid}/record`, GET/POST/PATCH) is on the base but unmounted "
                "(mount line is `origin/wbs/5.17-t198-academic-record` main.py:125); T207 calendar is not merged and not on the base. "
                "Drift: `PATCH /api/admin/edit/record/{sid}` (admin_edit.py:328) now serves the admin record edit only. `GET /api/students/{sid}/gaps` (main.py:695, `{gaps: [{skill, practice_acc, practice_n, exam_acc, exam_n}]}`) "
                "is not consumed by any audited row: `frontend/` at 58ff392e has no call to it; the Board 'Find my gaps' card (LearnBoard.tsx:1490) is a 10-question check, not this read. Unclassified, no screen yet. "
                "Label: intended (frontend/ not wired yet); the plan shape-gaps are also reference (the prototype/web Plan page already uses those routes, see the file:line in the rows)."),
         extra=None),
    dict(id="05-you-memory-pickups-disputes", key="you", title="You and memory: disputes, observation feedback, 3-state pick-ups, lighter week",
         owner=[6, 1], contracts=("B", ["POST /api/students/{sid}/beliefs", "POST /api/students/{sid}/observations", "PUT /api/students/{sid}/memory/pickups", "POST /api/students/{sid}/lighter-week"]),
         intro=("Memory add, pin, export and forget routes exist and passed the persistence run; `frontend/` has no element for add, pin or export "
                "(rows tagged no-ui-writer below). Pick-ups need a 3-state mode (today only `pause` boolean). "
                "Verified 5 Dec: the record rows below are `academic_record.py` routes on the base, unmounted (mount line at `origin/wbs/5.17-t198-academic-record` main.py:125); the admin PATCH record route does not serve them. Label: intended (frontend/ not wired yet)."),
         extra=None),
    dict(id="06-onboarding-schema-and-slugs", key="onboarding", title="Onboarding: schema and slug mismatches between the design UI and onboarding.py",
         owner=[1, 6], contracts=("B", ["POST /api/students/{sid}/trials"]),
         intro=("The design UI sends programme slugs (cse, aids, me, econ, other), a cgpa 'unknown' sentinel, and a separate transcript-consent tick; "
                "`prototype/api/onboarding.py` wants programme names, a float, and no transcript field. The onboarding branch `wbs/1.11-onboarding-view` "
                "(local only, d38ee93d, unpushed) adds no calls. Verified 5 Dec: transcript upload and confirm (`origin/wbs/5.48-t205-transcript-upload:prototype/api/transcript_routes.py:52,84`, mounted at its main.py line 129) exist only on "
                "that branch and `origin/int/5.48-t205`, neither merged, and the file is not on the base; the record rows need `academic_record.router` mounted (on the base, unmounted). Pick one side per field and record the call on the ticket. Label: intended (frontend/ not wired yet) for `riffs/onboarding/v4`; the `/start` page in prototype/web is a reference only."),
         extra=None),
    dict(id="07-voice-stt-tts", key="voice", title="Voice: speech-to-text, text-to-speech and the voice list (T176)",
         owner=[7, 1], contracts=None,
         intro=("T176 (tech-3) owns stt/tts. Persistence run found no audio upload route; speech routes only set prefs, mark spoken-upto and stream TTS. "
                "`GET /api/speech/*` and `/speech/say|tts` are used by prototype/web (reference, not shipped) but frontend/ has no caller (intended). "
                "Draft contract is thin: no 'new' row exists, so the owner drafts it from T176."),
         extra=lambda: [f"- No write route today for: {c(x['feature'])}. Evidence: {c(x['evidence'])}" for x in NOWRITE if "voice" in x["feature"].lower()]),
    dict(id="08-admin-courseedit-review-queues", key="admin", title="Admin: CourseEdit fields, event kinds, eval lab and review queues (T208)",
         owner=[7, 2], contracts=("A", ["E1"]),
         intro=("65 admin operations exist and answered in the endpoint run. The shape-gaps below are fields the admin screen edits that the route drops "
                "(CourseEdit has only credits and semester). T196/T208 run reviews on a file-based page; add a live write only if the admin screen must save. Label: intended (frontend/ not wired yet) + reference (prototype/web admin already uses these routes)."),
         extra=None),
    dict(id="09-typed-response-models", key="typing", title="Typed response_model on every route so shapes can be machine-checked",
         owner=[7, 6], contracts=None,
         intro=("OpenAPI is untyped: {nu} of {no} operations have no response schema ({ng} of {ngt} GET routes return no typed fields). "
                "A shape check cannot be run by a tool, so the {n_gap} shape-gap rows in this audit were read by hand. "
                "Add `response_model` (pydantic) per route, start with the routes named in the shape-gap table of the README, "
                "then extend `scripts/contract_check.py` to compare each TS type's fields to the schema. Label: actual (reproduced against the backend): the untyped responses are read from `raw/openapi.json`."
                ).format(nu=N_UNTYPED, no=N_OPS, ng=N_GET_UNTYPED, ngt=N_GET, n_gap=len(GAPS)),
         extra=None),
    dict(id="10-contract-gate-t111", key="gate", title="Contract gate (T111): keep scripts/contract-check.sh green in CI",
         owner=[7, 2], contracts=None,
         intro=("`scripts/contract-check.sh` fails (exit 1) on: a new backend operation not in `raw/openapi.json`, a removed one, a frontend call whose path or "
                "method has no route, and a dynamic path not in `raw/contract-allow.json` (currently {na} entry). It needs fastapi>=0.110 "
                "(system 0.103 fails) and `LLM_FAKE=1`. Wire it into CI. Also make the persistence scenarios below pass or waive them with a reason, "
                "and re-run the endpoint proof after each route change. "
                "Scope today: `scripts/contract_check.py` scans `prototype/web` (app, lib, components) AND `frontend/src`, but it only recognises `api(`, `useApi(`, `post(`, `del(`, `put(`, `patch(` style helpers (plus two wrapper files in WRAP). "
                "The shipped target is `frontend/`, which makes 0 backend calls, so on `frontend/` the gate currently checks nothing; it is effectively guarding the reference UI `prototype/web`. "
                "Recommendation (not built): add a `--strict` mode that fails on every `frontend/` screen whose intended route (`raw/intended-wiring.json`) has no backend route in the OpenAPI, and switch it on when wiring starts. "
                "Label: intended (frontend/ not wired yet)."
                ).format(na=len(ALLOW.get("allow", []))),
         extra=lambda: ["Persistence defects found (file each to the owner of the route):"] + [f"- {c(op, 90)}: {c(ln, 200)}" for op, ln in FAILS]),
]


def rows_for(key):
    out = []
    for r in ROWS:
        if vv(r) == "ok" or st(r) == "refuted" or st(r).startswith("unverified"):
            continue
        if ticket_of(r) == key:
            out.append(r)
    return out


def row_line(r):
    miss = r.get("response_schema_fields_missing_for_ui") or r.get("ui_fields_not_in_schema") or r.get("note") or ""
    return [lab(r), vv(r), c(st(r), 40), c(r["ui_element"], 60), c(miss, 70), c(r["file:line"], 60)]


def ticket_body(d):
    rows = rows_for(d["key"])
    n_unv = sum(1 for r in ROWS if st(r).startswith("unverified") and ticket_of(r) == d["key"])
    o = ["# " + d["title"], "", "Area: " + d["id"] + ". Draft ticket from the contract audit, not yet in ops/tasks.", "",
         "Owner (suggested, tech-pm decides): " + "; ".join(so(n) for n in d["owner"]) + ".", "", d["intro"], ""]
    if d["contracts"]:
        src, keys = d["contracts"]
        secs = CA_S if src == "A" else CB_S
        o.append("## Draft contracts (copied from raw/contracts-%s.md)" % src)
        o.append("")
        for k, v in pick(secs, keys):
            o.append("Label: " + origin_of_section(v) + " (frontend/ not wired yet)")
            o.append("")
            o.append(re.sub(r"^### ", "### ", v))
            o.append("")
    fa = [x for x in FIELD_ADD if (d["key"] == "onboarding" and "onboarding" in x.lower()) or
          (d["key"] == "voice" and "/speech" in x) or
          (d["key"] == "you" and any(w in x for w in ("habits", "outside", "progress", "/model")))]
    if fa:
        o += ["## Field additions on existing routes", ""] + fa + [""]
    if d.get("extra"):
        ex = d["extra"]()
        if ex:
            o += ["## Also"] + [""] + ex + [""]
    if rows:
        o += ["## Audit rows for this area (confirmed, new, on-branch or planned; refuted and unverified left out)", "",
              table(["label", "verdict", "status", "UI element", "missing / dropped", "file:line"], [row_line(r) for r in rows]), ""]
    notes = [r for r in ROWS if r.get("drift_note") and ticket_of(r) == d["key"]]
    if notes:
        o += ["Drift since the pin (5 Dec, base `cfa3ccfe`):", ""] + ["- row `%s`: %s. %s" % (c(r["file:line"], 60), c(r["ui_element"], 60), c(r["drift_note"])) for r in notes] + [""]
    if d["key"] not in ("typing", "gate"):
        o.append(f"Unverified rows in this area (no live sample, not a finding): {n_unv}.")
    o += ["", DONE_OVERRIDE.get(d["key"], DONE), "", INSTR, ""]
    return "\n".join(o)


# ---------------------------------------------------------------- README
M = []
w = M.append

w("# Contract audit: frontend to backend (4-5 Dec 2026)")
w("")
w("Generated by `raw/build-readme.py` from `raw/*.json`. Rerun it after any input changes. Labels: **intended (frontend/ not wired yet)** is every finding about the shipped design app `frontend/`, which makes 0 backend calls. **intended + reference** adds that `prototype/web` (a working reference, not shipped) already calls the same route, so the route is proven with a UI but this is not a shipped call; the file:line is given. **actual (reproduced against the backend)** is used only for backend defects reproduced by running the backend (persistence proof, ticket 11).")
w("")
w("> **Read [WIRED-314.md](WIRED-314.md) first.** The 3.14 report (frontend `origin/wbs/3.14-integration`, wired, on backend base `07968aa5`) supersedes every section below that describes the unwired `58ff392e` state: 'frontend/ makes 0 backend calls', the pins, the counts in sections 2 and 4, and the wiring rows. Tickets 01-10 carry an 'On 3.14 + base 07968aa5' section at the end; tickets 12-14 are new. Sections below stay as the record of the first pass. Decision 2026-12-05: the shipped target is `frontend/` as integrated on 3.14 (includes 1.11 frontend synced to `1ea453eb`); `prototype/web` is reference only.")
w("")
w("**Drift:** the base moved after the pin (174 -> 177 operations). See [DRIFT.md](DRIFT.md) before using the lists.")
w("")
w("## 1. Pins")
w("")
w("**Current target (decision 2026-12-05).** Details and counts: [WIRED-314.md](WIRED-314.md).")
w("")
w(table(["What", "Value"], [
    ["Shipped frontend", "`frontend/` as integrated on `origin/wbs/3.14-integration` `c0117537` (tech-3, wired; includes 1.11 frontend synced to `1ea453eb`)"],
    ["Backend base", "`origin/wbs/6.4-unified-backend` `07968aa5` (189 operations: 177 in the gate baseline, 10 calendar, 2 admin turns; the base tip has since moved to `e9133b1d`, not re-probed)"],
    ["Evidence tree", "`47d8fe7f` (scratch/audit-all: 3.14 plus base 07968aa5)"],
    ["Reference only", "`prototype/web`: shows which routes a real UI already uses, nothing more"],
]))
w("")
w("**Pins of the first pass (sections below).**")
w("")
w(table(["What", "Value"], [
    ["Backend", "`47982503` (origin/wbs/6.4-unified-backend)"],
    ["Frontend", "origin/wbs/1.11-prd-v2-build `58ff392e`"],
    ["Shipped frontend (decision 2026-12-05)", "`frontend/` (the new design app) ships. `prototype/web` is a working reference only: it shows which routes a real UI already uses, nothing more"],
    ["Scratch merge", "`86905ed9`"],
    ["Env", "`LLM_FAKE=1`; needs fastapi>=0.110 (system 0.103 fails)"],
    ["Onboarding branch", "`wbs/1.11-onboarding-view`, local only (`d38ee93d`, unpushed); adds no calls (%d comment-only rows in frontend-calls.json)" % len(OB)],
]))
w("")
w(table(["Frontend", "Role", "Backend call sites", "Wiring"], [
    ["`frontend/`", "SHIPPED (decision 2026-12-05)", "%d (0 backend calls; %d non-backend rows: fonts, dev tools, scripts)" % (len(FR_API), len(FR)), "status.json: %d sample, %d none, %d wired (%d features)" % (FINV["wiring"]["sample"], FINV["wiring"]["none"], FINV["wiring"]["wired"], len(ES["features"]))],
    ["`prototype/web`", "working reference only, NOT shipped (older prototype UI inside the backend base)", "~108 call sites seen by the gate (`scripts/contract-check.sh`); frontend-calls.json has %d rows, %d with an /api path" % (len(PW), len(PW_API)), "shows which routes a real UI already uses"],
]))
w("")
w("`frontend/` file:line refer to origin/wbs/1.11-prd-v2-build@58ff392e.")
w("")
w("The one `/api` string in `frontend/src` is a comment in `riffs/notebook/v1/Notebook.tsx` (%s). It is not a call." % ", ".join(c(x["path"]) for x in FINV["frontend_api_strings"]))
w("")

w("## 2. Headline counts and how to rerun")
w("")
w(table(["Count", "Value"], [
    ["Backend paths / operations", "%d / %d" % (N_PATHS, N_OPS)],
    ["Under /api/admin (paths / operations)", "%d / %d" % (N_ADMIN_PATHS, N_ADMIN)],
    ["Operations with an untyped response (no `$ref` or `properties`: `{}` or free-form object)", "%d of %d (GET: %d of %d)" % (N_UNTYPED, N_OPS, N_GET_UNTYPED, N_GET)],
    ["Wiring rows judged (UI element to route)", "%d (%d intended + reference, %d intended only)" % (n_rows, sum(1 for r in ROWS if r.get('ref_in_prototype_web')), sum(1 for r in ROWS if not r.get('ref_in_prototype_web')))],
    ["Rows by verified verdict", ", ".join("%s %d" % (k, v) for k, v in sorted(Counter(vv(r) for r in ROWS).items()))],
    ["Features on sample or hardcoded data", "%d of %d" % (len(ES["features"]), len(ES["features"]))],
    ["Requirements with neither route nor screen", "%d of %d" % (len(neither), len(R))],
    ["Tickets drafted", "%d in `tickets/`" % (len(TICKET_DEFS) + len([p for p in TICKETS.glob("*.md") if p.stem not in {d["id"] for d in TICKET_DEFS}]))],
]))
w("")
w("Rerun the gate: `scripts/contract-check.sh` (runs `scripts/contract_check.py`, exit 1). It fails on: a new backend operation not in `raw/openapi.json`; a removed one; a frontend call whose path or method has no route; a dynamic path not in `raw/contract-allow.json` (%d entry now). It does not check response shapes (untyped OpenAPI). `--update` rewrites the baseline: only after classifying new routes." % len(ALLOW.get("allow", [])))
w("")
w("**False-positive rate of the first-pass helper verdicts** (a verifier re-checked every row). This rate is the agreement between two helper passes (first pass vs verifier), not hand-measured accuracy: a row both passes got wrong is not counted.")
w("")
w("Anchor check (`raw/anchor-check.py`, report in `raw/anchor-check-report.md`): %s. It checks that the file exists and the line is inside it, not that the line says what the row claims." % ANCHOR_SUMMARY)
w("")
w(table(["Check", "Wrong / total", "Rate"], [
    ["Wiring verdict flipped by the verifier", "%d / %d" % (len(flipped), n_rows), "%.1f%%" % (100 * len(flipped) / n_rows)],
    ["Shape-gap claim refuted by the verifier (verdict kept, claim wrong)", "%d / %d" % (len(refuted), n_rows), "%.1f%%" % (100 * len(refuted) / n_rows)],
    ["Both together: rows wrongly judged", "%d / %d" % (wrong, n_rows), "%.1f%%" % (100 * wrong / n_rows)],
    ["'dead' routes that are in fact used", "%d / %d" % (len(false_dead), len(dead_rows)), "%.0f%%" % (100 * len(false_dead) / max(1, len(dead_rows)))],
]))
w("")
w("Flipped rows: " + "; ".join("%s -> %s (%s)" % (r["verdict"], vv(r), c(r["ui_element"], 40)) for r in flipped) + ".")
w("")
w("**unverified** means the route gave no 2xx sample in the endpoint run (or the helper had no keys), so the field gap was read from the TS type and the handler only. It is not a finding and not refuted. Count: %d rows (%s); %d of them are shape-gap rows." % (len(unver), ", ".join("%s %d" % (k, v) for k, v in sorted(kinds_unver.items())), len(unver_gap)))
w("")

w("## 3. Endpoint proof (all %d operations called once as one student, LLM_FAKE=1)" % EP["total"])
w("")
w(table(["Outcome", "Count", "Meaning"], [
    ["ok (2xx)", ep_ok, "route answered with a body"],
    ["expected-4xx", ep_exp, "404/409/422 for a made-up id or empty body: proves the route is reachable and validates, nothing more"],
    ["unexpected-4xx", len(ep_unx), "; ".join("%s %s -> %s (%s)" % (o["method"], o["path"], o["status"], c(o.get("note"))) for o in ep_unx) or "none"],
    ["5xx", len(ep_5xx), "none" if not ep_5xx else "; ".join("%s %s" % (o["method"], o["path"]) for o in ep_5xx)],
]))
w("")
w("Status codes seen: " + ", ".join("%s x%d" % (k, v) for k, v in sorted(ep_codes.items())) + ".")
w("")
w("A 4xx only proves reachability. It says nothing about the shape of a success response.")
w("")
w("Backend test suite: **no claim.** " + c(BT))
w("")

w("## 4. The five lists")
w("")
w("### 4.1 Backend routes with no screen")
w("")
w("First pass (`raw/route-buckets.json`): %s. After the verifier (`raw/verified-B.json` backend_without_ui, %d rows): the %d routes bucketed 'dead' that are in fact called are **not dead**." % (", ".join("%s %d" % (k, v) for k, v in sorted(orig.items())), len(B_BWU), len(false_dead)))
w("")
w(table(["Corrected bucket", "Routes", "Meaning"], [
    ["has-screen", corrected["has-screen"], "mapped to a requirement or screen (not in this list)"],
    ["used-by", corrected["used-by"], "reference: prototype/web already calls it; no element in frontend/ yet"],
    ["needs-UI", corrected["needs-UI"], "backend exists, a screen is intended, nothing calls it (intended)"],
    ["internal", corrected["internal"], "eval, shadow or in-process route: no screen wanted"],
    ["admin-only", corrected["admin-only"], "/api/admin plus routes only the admin console uses"],
    ["truly-dead", corrected["truly-dead"], "no caller, no intended element"],
    ["total", sum(corrected.values()), ""],
]))
w("")
w("Routes outside `has-screen` with evidence:")
w("")
rows41 = []
for r in sorted(B_BWU, key=lambda x: (x["verified_tag"].split("(")[0], x["route"])):
    rows41.append([r["verified_tag"].split("(")[0] + (" (was dead)" if r["list"] == "dead_bucket" else ""), lab(r), "`%s`" % r["route"], c(r["evidence"], 90), c(r["verifier_note"], 70)])
w(table(["Bucket", "Label", "Route", "Evidence", "Note"], rows41))
w("")
w("Routes that exist but where `frontend/` has no element to write (verdict no-ui-writer, %d rows): %s." % (len(NOUI), "; ".join(c(r["ui_element"], 40) for r in NOUI)))
w("")

w("### 4.2 UI elements with no backend route")
w("")
cat = lambda r: "new" if st(r) == "new" else ("on-branch" if st(r).startswith("on-branch") else ("planned" if st(r).startswith("planned") else "other"))
mc = Counter(cat(r) for r in MISS)
w("%d rows have no route (verified). Only **new** becomes a ticket; on-branch means the router exists on a branch (several of them are already merged, so the file is on the base) but is not mounted in base `prototype/api/main.py` (checked by grep on 5 Dec; see the tickets); planned means a ticket owns it." % len(MISS))
w("")
w(table(["Split", "Rows", "Action"], [["new", mc["new"], "ticket (see `tickets/`)"], ["on-branch", mc["on-branch"], "mount the branch (ticket 01, 04, 06 etc.)"],
                                      ["planned", mc["planned"], "the named ticket delivers"], ["other", mc["other"], "none"]]))
w("")
w(table(["Split", "Label", "UI element", "file:line", "Branch / ticket", "Ticket"],
        [[cat(r), lab(r), c(r["ui_element"], 55), c(r["file:line"], 55),
          c(re.sub(r"^(on-branch|planned)\((.*)\)$", r"\2", st(r)) if cat(r) in ("on-branch", "planned") else "-", 50), "tickets/" + TICKET_DEFS[[d['key'] for d in TICKET_DEFS].index(ticket_of(r))]["id"] if cat(r) == "new" else "-"]
         for r in sorted(MISS, key=lambda x: (["new", "on-branch", "planned", "other"].index(cat(x)), x["screen"], x["rid"]))]))
w("")

w("### 4.3 Screens still on sample data")
w("")
w("Source: `raw/element-sources.json`. No fetch or axios call exists in `frontend/src` or `frontend/app`. 'sample' comes from status.json; **hardcoded** is *inferred* (status.json wiring = none, no fetch found), not read per feature. Label for all of it: intended (frontend/ not wired yet); this is the current state of `frontend/`, read from status.json.")
w("")
w(table(["Place", "Features", "sample", "hardcoded (inferred)", "Data module"],
        [[p, len(fs), sum(1 for f in fs if f["data_source"] == "sample"), sum(1 for f in fs if f["data_source"] == "hardcoded"), ", ".join(sorted({"`%s`" % f["file"] for f in fs}))] for p, fs in sorted(by_place.items())]))
w("")
for p, fs in sorted(by_place.items()):
    w("- **%s**: %s" % (p, ", ".join("%s%s" % (f["feature_id"], " (H?)" if f["data_source"] == "hardcoded" else "") for f in fs)))
w("")
w("(H?) = hardcoded, inferred.")
w("")

w("### 4.4 Response-shape mismatches")
w("")
conf = [r for r in GAPS if st(r) in ("confirmed", "confirmed(handler)", "confirmed-partial")]
cc = Counter(st(r) for r in conf)
w("Rows judged shape-gap: %d. Listed here: %d (%s). `confirmed(handler)` = read from the route handler, no 2xx sample. Unverified: %d (not listed). Refuted: %d (listed below as refuted)." % (len(GAPS), len(conf), ", ".join("%s %d" % (k, v) for k, v in sorted(cc.items())), len(unver_gap), len(refuted)))
w("")
w(table(["Label", "Status", "Screen", "UI element (field read)", "Missing from route / UI field with no home", "file:line"],
        [[lab(r), st(r), r["screen"], c(r["ui_element"], 50), c((r.get("response_schema_fields_missing_for_ui") or "-") + " || " + (r.get("ui_fields_not_in_schema") or "-"), 110), c(r["file:line"], 55)] for r in sorted(conf, key=lambda x: (x["screen"], x["rid"]))]))
w("")
w("Refuted (first pass said gap, verifier says the claim is wrong):")
w("")
w(table(["Label", "Screen", "UI element", "Why refuted", "file:line"],
        [[lab(r), r["screen"], c(r["ui_element"], 50), c(r.get("verifier_note") or r.get("evidence"), 110), c(r["file:line"], 55)] for r in refuted]))
w("")

w("### 4.5 Requirements with neither route nor screen")
w("")
w("Source: `raw/spec-join.json` (%d requirements, %d screens; `raw/spec/map.tsv` has %d lines because of its header row, so any '265' is a line count, not a requirement count). 'Neither' = no route in `map.tsv` and no screen." % (len(R), len(SJ["screens"]), len(R) + 1))
w("")
sts = sorted(st_total)
w(table(["Status", "All", "Neither route nor screen", "Screen but no route", "Route but no screen"],
        [[s, st_total[s], st_neither.get(s, 0), st_screen_only.get(s, 0), st_route_noscreen.get(s, 0)] for s in sts] + [["total", len(R), len(neither), sum(st_screen_only.values()), sum(st_route_noscreen.values())]]))
w("")
by_owner = Counter(norm_owner(v["owner"].replace("needs phase L ticket", "needs phase L ticket")) for v in neither.values())
w("Neither, by owner: " + ", ".join("%s %d" % (k, v) for k, v in sorted(by_owner.items())) + ".")
w("")
by_area = Counter(v["area"] for v in neither.values())
w("Neither, by area (top 10): " + ", ".join("%s %d" % (k, v) for k, v in by_area.most_common(10)) + ".")
w("")
for s in ("built", "later", "not built", "shadow"):
    ids = sorted(k for k, v in neither.items() if v["status"] == s)
    if ids:
        w("- **%s** (%d): %s" % (s, len(ids), ", ".join(ids)))
if not any(v["status"] == "built" for v in neither.values()):
    w("- **built**: 0 (every requirement marked built has a route or a screen).")
w("")

w("## 5. Persistence proof")
w("")
w("Source: `raw/persistence-proof.json` (generated %s, db `%s`, re-read each run). Scenarios: %d. Pass: %d. Fail: %d." % (PP.get("generated"), PP.get("db"), len(SC), len(sc_pass), len(sc_fail)))
w("")
w(table(["Scenario", "Persisted", "Survives restart", "Verdict"], [[c(s["operation"], 95), s.get("persisted"), s.get("restart_survives"), c(s.get("verdict"), 80)] for s in SC]))
w("")
w("Failures (%d checks in %d scenarios):" % (len(FAILS), len(sc_fail)))
w("")
w(table(["Route", "Failing check"], [[c(op, 70), c(ln, 170)] for op, ln in FAILS]))
w("")
w("Features with no write route (%d):" % len(NOWRITE))
w("")
w(table(["Feature", "Evidence"], [[c(x["feature"]), c(x["evidence"], 170)] for x in NOWRITE]))
w("")

w("## 6. Runtime proof (screenshots and HAR over frontend/)")
w("")
w("**PENDING.** `frontend/` makes %d backend calls, so a recorded journey would show no network traffic to the API. Run `scripts/ui-egress-capture.py` and the journey once a screen is wired; until then no journey is claimed. `prototype/web` is wired, but it is a reference, not the shipped app." % len(FR_API))
w("")

w("## 7. Open items")
w("")
nr_notebook = [l for l in NORT.splitlines() if "notebook" in l.lower()]
w("1. **Which frontend ships?** Decided 2026-12-05: `frontend/` (0 calls, not wired yet). `prototype/web` is a working reference only. Every ticket assumes `frontend/`.")
w("2. **Who accepts the proof?** Journeys and acceptance owner are open.")
w("3. **Onboarding branch unpushed.** `wbs/1.11-onboarding-view` (`d38ee93d`) is local only.")
w("4. **Untyped OpenAPI.** %d of %d GET routes return no typed fields (`{}` or free-form object): shapes cannot be machine-checked (ticket 09)." % (N_GET_UNTYPED, N_GET))
w("5. **T161 `spec/no-route-yet.tsv` is stale.** %s The notebook router file is on the base (merged from `origin/int/6.54-merge-4dec`) but is not mounted in base `main.py`; the mount is on unmerged `origin/wbs/6.17-source-todos-and-tools` (ticket 01)." % (("It still lists notebook: `%s`." % c(nr_notebook[0], 140)) if nr_notebook else "No notebook line found in the copy here."))
w("6. **status.json vs T161 screen ids.** %s." % "; ".join(CW["summary"].get("places_screen_conflicts", [])))
w("7. **T161 screens not reached by any status.json place (%d):** %s." % (len(CW["summary"].get("t161_screens_unmatched", [])), ", ".join(CW["summary"].get("t161_screens_unmatched", []))))
w("8. **First-pass helper verdicts are not trusted alone.** Re-run the verifier after any change to inputs.")
w("")
w("## Files")
w("")
w("- `tickets/*.md`: %d draft tickets (%s)." % (len(TICKET_DEFS), ", ".join(d["id"] for d in TICKET_DEFS)))
w("- `raw/`: inputs and this generator.")
w("")

(AUD / "README.md").write_text("\n".join(M), encoding="utf-8", newline="\n")

TICKETS.mkdir(exist_ok=True)
for old in TICKETS.glob("*.md"):
    if old.stem in {d["id"] for d in TICKET_DEFS}:  # only the tickets this script writes: a hand-written ticket (11 and up) stays
        old.unlink()
for d in TICKET_DEFS:
    (TICKETS / (d["id"] + ".md")).write_text(ticket_body(d), encoding="utf-8", newline="\n")

# row -> ticket map for build-314.py (ticket 3.14 sections)
(RAW / "row-ticket-map.json").write_text(json.dumps({"%s-%s" % (r["half"], r["rid"]): ticket_of(r) for r in ROWS}, indent=0, sort_keys=True), encoding="utf-8", newline="\n")

# the 3.14 report and the 'On 3.14' ticket sections are regenerated after the tickets above, so a rerun never loses them
import subprocess
subprocess.run([sys.executable, str(RAW / "build-314.py")], check=True)

# self-check: invariants
assert sum(corrected.values()) == len(RB), "bucket total"
assert len(ROWS) == len(IW), "wiring rows %d != intended-wiring %d" % (len(ROWS), len(IW))
left = [r for r in ROWS if vv(r) != "ok" and ticket_of(r) == "gate"]
print("README + %d tickets written. rows=%d ops=%d neither=%d gate-leftover-rows=%d" % (len(TICKET_DEFS), len(ROWS), N_OPS, len(neither), len(left)))
for r in left:
    print("  unassigned:", r["screen"], c(r["ui_element"], 60))
