#!/usr/bin/env python
"""Deterministic generator for AUD/WIRED-314.md and the 'On 3.14 + base 07968aa5' section at the end of tickets 01-10.
No network, no git. Rerun any time:
    python ops/audits/2026-12-04-contract-audit/raw/build-314.py
build-readme.py runs it as its last step (so a README rerun never loses the 3.14 sections).
Needs raw/row-ticket-map.json, which build-readme.py writes; run build-readme.py first on a fresh clone.
Every number in the report is computed here from raw/*.json. Texts that say what to fix are written by hand in GAP_FIX and TICKET_NOTE below.
Never touched: raw/openapi.json, raw/gate-baseline.json, tickets/11-persistence-defects.md. Tickets 12, 13, 14 are hand-written files.
"""
import json, re, sys, pathlib
from collections import Counter, defaultdict

RAW = pathlib.Path(__file__).resolve().parent
AUD = RAW.parent
TICKETS = AUD / "tickets"
HEAD314 = "## On 3.14 + base 07968aa5"
NEWLBL = "not in the first-pass buckets (new or renamed since)"

PINS = [  # SHAs as given by the tech-pm brief and checked with git on 5 Dec; the base tip moved after the evidence runs
    ("Shipped frontend (decision 2026-12-05)", "`frontend/` as integrated on `origin/wbs/3.14-integration` `c0117537` (tech-3, wired; includes the 1.11 frontend synced to `1ea453eb`)"),
    ("Backend base", "`origin/wbs/6.4-unified-backend` `07968aa5` (T207 calendar merge)"),
    ("Backend base tip now", "`e9133b1d` (voice Parakeet and Supertonic 3, Plux eval rows, T150 claims). Moved after the evidence runs: its new routes and files were not probed. Re-run the gate and the probes before the next merge"),
    ("Evidence tree", "`47d8fe7f` (scratch/audit-all: first parent 3.14 `c0117537`, second parent base `07968aa5`). All int314 probes ran here with `LLM_FAKE=1`"),
    ("1.11 tip (read only)", "`origin/wbs/1.11-prd-v2-build` `1ea453eb`. 3.14 already contains its frontend (commit `72ab9a8c`). Do not merge 1.11 into 3.14"),
    ("Reference only", "`prototype/web`: shows which routes a real UI already uses. Not shipped, not counted below"),
    ("First pass (superseded where it differs)", "backend `47982503`, frontend 1.11 `58ff392e` (README.md sections 2 to 4); `raw/openapi.json` is the pinned 174-operation dump; the gate baseline `raw/gate-baseline.json` is the 177-operation base before T207 and the turns routes"),
    ("Env", "`LLM_FAKE=1`; fastapi>=0.110 (the system 0.103 fails the gate)"),
]
NEW_OPS = [  # the 12 operations added to the 177-operation gate baseline (raw/int314-backend-rows.json summary.new)
    "GET /api/admin/students/{sid}/turns",
    "GET /api/admin/students/{sid}/turns/{turn_id}/calls/{call_id}",
    "POST /api/calendar/week",
    "GET /api/calendar/student/{sid}",
    "PUT /api/calendar/student/{sid}/settings",
    "POST /api/calendar/student/{sid}/exams",
    "DELETE /api/calendar/student/{sid}/exams/{exam_id}",
    "POST /api/calendar/student/{sid}/slots",
    "DELETE /api/calendar/student/{sid}/slots/{slot_id}",
    "GET /api/admin/calendar/overrides",
    "PUT /api/admin/calendar/overrides",
    "DELETE /api/admin/calendar/overrides",
]
TID = {"notebook": "01-notebook", "today": "02-today-deck-packs-todos", "arena": "03-arena-studio-board-rooms", "plan": "04-plan-edits-calendar",
       "you": "05-you-memory-pickups-disputes", "onboarding": "06-onboarding-schema-and-slugs", "voice": "07-voice-stt-tts",
       "admin": "08-admin-courseedit-review-queues", "typing": "09-typed-response-models", "gate": "10-contract-gate-t111"}
SCREEN_AREA = {}
for _k, _v in {"notebook": ["notebook"], "today": ["today", "today-deck", "today-todos", "today-packs", "today-changes", "today-coming", "today-week", "today-cards",
                                                   "changes-tray", "check-sheet", "cards-review", "open-card-pack", "todo", "rewards", "proven-reveal"],
               "arena": ["arena", "arena-studio-room", "studio", "board", "dock", "lessons"], "plan": ["map", "plan-trail", "fork"], "you": ["you"],
               "onboarding": ["welcome", "landing", "unsure"], "admin": ["admin", "dev"], "voice": ["voice-pick"]}.items():
    for _s in _v:
        SCREEN_AREA[_s] = _k


def L(name):
    return json.loads((RAW / name).read_text(encoding="utf-8"))


def c(s, n=0):
    s = re.sub(r"\s+", " ", str(s if s is not None else "")).replace("|", "/").strip()
    return (s[: n - 1] + "~") if n and len(s) > n else s


def table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "|".join("---" for _ in head) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(x) for x in r) + " |")
    return "\n".join(out)


def norm(p):
    p = re.split(r"[ ?]", p.strip())[0]
    return re.sub(r"\{[^}]*\}", "{}", p)


# ------------------------------------------------------------------ load
FC = L("int314-frontend-calls.json")
SW = L("int314-sample-vs-wired.json")
SH = L("int314-shape-check.json")
UW = L("int314-unsaved-writes.json")
BR = L("int314-backend-rows.json")
NP = L("int314-backend-newops-proof.json")
NE = L("int111-new-elements.json")
DP = L("delta-proof.json")
OA = L("gate-baseline.json")  # the 177-operation gate baseline (read only); raw/openapi.json is the older 174-operation dump
RT = L("route-buckets.json")
PP = L("persistence-proof.json")
EP = L("endpoint-proof.json")
if not (RAW / "row-ticket-map.json").exists():
    sys.exit("raw/row-ticket-map.json missing: run raw/build-readme.py first (it runs this script at the end)")
RTM = L("row-ticket-map.json")
SJ = L("spec-join.json")["rids"]
R111 = (RAW / "int111-report.md").read_text(encoding="utf-8")
C111 = (RAW / "int111-conflicts.md").read_text(encoding="utf-8")

METHODS = ("get", "post", "put", "patch", "delete")
OPS_BASE = [(m.upper(), p) for p, v in OA["paths"].items() for m in v if m in METHODS]
assert len(OPS_BASE) == BR["summary"]["ops_base"], "raw/gate-baseline.json is not the 177-op baseline"
OPS = OPS_BASE + [tuple(o.split(" ", 1)) for o in NEW_OPS]
assert len(OPS) == BR["ops"], "%d ops != %d" % (len(OPS), BR["ops"])
assert len(NEW_OPS) == BR["ops"] - BR["summary"]["ops_base"]
assert not (set(OPS_BASE) & {tuple(o.split(" ", 1)) for o in NEW_OPS}), "a new op is already in the baseline"

# ------------------------------------------------------------------ frontend calls
CALLS = [x for x in FC if x["call_id"] in {s["call"] for s in SH}]  # the call definitions that have a shape verdict
assert all(x["path_template"].startswith("/api") for x in CALLS)
OTHER = [x for x in FC if x not in CALLS]
INV = [x for x in CALLS if x["invoked_by_ui"]]
NOT_INV = [x for x in CALLS if not x["invoked_by_ui"]]
CALLID = {x["call_id"]: x for x in FC}
OPSET = {(m, norm(p)) for m, p in OPS}
CALL_NO_ROUTE = [x for x in CALLS if (x["method"], norm(x["path_template"])) not in OPSET]
INV_KEYS = {(x["method"], norm(x["path_template"])) for x in INV}
DEF_KEYS = {(x["method"], norm(x["path_template"])) for x in CALLS}
VERD = Counter(s["verdict"] for s in SH)
GAP = [s for s in SH if s["verdict"] == "gap"]
UNV = [s for s in SH if s["verdict"] == "unverified"]


def area_of_file(f):
    f = f.replace("\\", "/")
    for key, area in (("onboarding", "onboarding"), ("OnboardingScreen", "onboarding"), ("today/", "today"), ("ChangeCards", "today"), ("TodayMore", "today"),
                      ("mvp/evidence", "today"), ("plan/", "plan"), ("arena", "arena"), ("Arena", "arena"), ("notebook", "notebook"), ("YouMore", "you"),
                      ("VoicePick", "voice"), ("admin", "admin"), ("Admin", "admin"), ("agent/", "talk"), ("dock", "talk"), ("api/client", "shared"), ("base/api", "shared")):
        if key in f:
            return area
    return "other"


def area_of_write(u):
    s = u["screen"].lower()
    if "voice" in s:
        return "voice"
    for key, area in (("notebook", "notebook"), ("welcome", "onboarding"), ("today", "today"), ("plan", "plan"), ("arena", "arena"), ("admin", "admin"), ("dock", "talk")):
        if key in s:
            return area
    return "you" if s.startswith("you") else "other"


NOT_READ = [x for x in INV if not x["response_read_by_ui"]]
NOT_READ_GET = [x for x in NOT_READ if x["method"] == "GET"]
NOT_READ_WRITE = [x for x in NOT_READ if x["method"] != "GET"]

# ------------------------------------------------------------------ backend routes with no screen
bucket = lambda m, p: RT.get("%s %s" % (m, p), {}).get("bucket", NEWLBL)
NOSCREEN = [(m, p) for m, p in OPS if (m, norm(p)) not in INV_KEYS]
HASSCREEN = [(m, p) for m, p in OPS if (m, norm(p)) in INV_KEYS]
NOSCREEN_B = Counter(bucket(m, p) for m, p in NOSCREEN)
NOSCREEN_DEFONLY = [(m, p) for m, p in NOSCREEN if (m, norm(p)) in DEF_KEYS]


def group_key(p):
    seg = p.strip("/").split("/")
    cut = 4 if len(seg) > 3 and seg[0] == "api" and seg[1] == "students" else 3
    return "/" + "/".join(seg[:cut])


# ------------------------------------------------------------------ missing-route rows
ROWS62 = BR["rows"]
NOW = Counter(r["now"] for r in ROWS62)
for r in ROWS62:
    assert r["id"] in RTM, r["id"]
TK = lambda r: RTM[r["id"]]
STILL = [r for r in ROWS62 if r["now"] == "still-missing"]
PARTLY = [r for r in ROWS62 if r["now"] == "partly"]
SERVED = [r for r in ROWS62 if r["now"] == "served"]

# ------------------------------------------------------------------ 1.11 elements
NE_ROUTE = Counter(r["route_exists_on_base"] for r in NE)
NE_NO = [r for r in NE if r["route_exists_on_base"] == "no"]
NE_UNM = [r for r in NE if r["route_exists_on_base"] == "unmounted"]
NE_YES = [r for r in NE if r["route_exists_on_base"] == "yes"]

# ------------------------------------------------------------------ sample vs wired
SWD = Counter(r["data_source"] for r in SW)
SWW = Counter(r["wired"] for r in SW)
NEITHER = {k for k, v in SJ.items() if v["route_none"] and not v["screens"]}
CITED = set(re.findall(r"\bR-\d{3}\b", json.dumps(NE) + json.dumps(BR) + json.dumps(SW))) & set(SJ)
CITED_NEITHER = sorted(CITED & NEITHER)

# ------------------------------------------------------------------ hand-written texts
GAP_FIX = {  # call id -> (where, what is wrong, the fix, owner)
    "C08": ("frontend/src/riffs/onboarding/v4/api.ts:33; frontend/src/riffs/onboarding/v4/Flow.tsx:113", "An unmapped lead is never sharpened: `sharpenValue` returns null, `persist()` drops it, finish can 409 'still to answer: sharpen'.",
            "Send `{choice: 'keep'}` for an unmapped lead (the backend accepts it); do not drop a null in `persist()`.", "product lead (frontend); backend already accepts"),
    "C09": ("frontend/src/riffs/onboarding/v4/api.ts:33; frontend/src/riffs/onboarding/v4/Flow.tsx:499-506", "The CGPA and the transcript rows the student typed are collected but never sent.",
            "Add `cgpa` and `grades` to `backgroundValue()`; the PATCH background step accepts both. Read-back needs the GET in ticket 11 row 6.", "product lead (frontend)"),
    "C24": ("frontend/src/riffs/today/v2/api.ts:54; frontend/src/riffs/today/v2/Rows.tsx:121-122", "Approve is fire-and-forget; the card flips to 'approved' even on 404, 409 or refused.",
            "Await the call, read `status`, flip local state only on an approved result, show the error otherwise.", "product lead (frontend)"),
    "C25": ("frontend/src/riffs/today/v2/api.ts:55", "No reason picker; every decline is stored as `something_else`.",
            "Add a picker for `not_enough_time`, `not_my_goal`, `rather_choose`, `something_else` and send it; read the result.", "product lead (frontend)"),
    "C30": ("frontend/src/riffs/plan/v1/api.ts:31", "The TS type `PlanLogResponse` declares `next_before`; the backend returns `{entries, more}`.",
            "Change the type to `{entries, more}` (or add `next_before` to the route). Type only: the body is never read yet.", "product lead (frontend)"),
    "C31": ("frontend/src/riffs/plan/v1/api.ts:32", "`adaptModelTopic` uses `topics[0].name` as 'the topic the student is at'; the route sorts by proof state, so that is not today's step. `bar` is not in the rows.",
            "Use `/today` `step.topic_name` (C19) for the current topic, or add a `current` flag to the model route. Drop `bar` or add it.", "product lead (frontend); tech lead if the route changes"),
    "C34": ("frontend/src/mvp/arenaApi.ts:60; frontend/src/mvp/ArenaScreen.tsx:174", "The live mock overwrites the paper mock's own questions, and a 25-minute paper run is graded against the backend's 20-minute clock (late by definition).",
            "Apply the live mock only in live-mock mode; or send the minutes with the answers and grade `within_time` on them. Show `ready`/`why` when `questions` is empty.", "product lead (frontend); tech lead for the minutes parameter"),
    "C38": ("frontend/src/agent/api.ts:12; frontend/src/agent/TalkScreen.tsx:35", "The turn is not bound to the thread the UI opened, `off_record` is never sent (an off-the-record Talk turn is stored), `fallback` shows as a normal reply, cites and sources are dropped.",
            "Send `off_record` from the dock toggle; bind the turn to the thread (`agent.py` ignores `session_id`); label a fallback reply; render `cites` as source chips.", "tech-3 (Talk wiring); tech lead for `plux/router.py` thread binding"),
    "C47": ("frontend/src/mvp/AdminLive.tsx:101-115; prototype/api/lab.py:67-80", "The route returns the OLDEST 30 calls (`ORDER BY id ASC LIMIT 30`); the page titles them 'newest real model calls' and also receives full prompts.",
            "Order by id DESC, and drop `system`, `user`, `text` from the list payload (fetch one call on demand).", "tech lead (lab.py)"),
}
assert set(GAP_FIX) == {g["call"] for g in GAP}, "gap rows changed: update GAP_FIX"

TICKET_NOTE = {  # ticket id -> what changed on 3.14 + base 07968aa5 (hand-written; the script fills the numbers)
    "01-notebook": "No backend change: `notebook` and `uploads` are still not mounted in base `main.py` ({nbprobe} probes on notebook and uploads return 404). The Notebook riff (`riffs/notebook/v1`) and the mvp notebook still keep everything in localStorage; {nbcalls} frontend calls name a notebook route. 'Make me notes' and 'Save a line' on the Board (1.11) also have no call.",
    "02-today-deck-packs-todos": "Today v2 now calls today, nudges, proposals and options, but only the proposals row is rendered; approve and decline are fire-and-forget. `todos`, `rewards` and `challenges` are still unmounted ({todoprobe} probes on todos and rewards return 404). The exam-date-by-hand row is served by the new calendar route (B-39).",
    "03-arena-studio-board-rooms": "Arena now calls `GET /mock` and `POST /mock/answers`; rapid-fire is defined and never called. `studio` is unmounted (probes 404), board routes register through `mount_board(app)`, which `main.py` never calls. Board work from 1.11 (Catch it, load steps, four new checked kinds) has no route or an unmounted one: see ticket 14 and ticket 12.",
    "04-plan-edits-calendar": "The calendar part is served: 10 new operations (`/api/calendar/*`, `/api/admin/calendar/overrides`), mounted at `main.py:131-132`, proven with a fresh-client read-back and deletes. Reschedule, add-back, registration and ICS are still open. Plan v1 now calls week, semester, past, plan-log and model; put-back and object are defined and never invoked, so the change-card sheet keeps its state in memory.",
    "05-you-memory-pickups-disputes": "No backend change. You v1 (1.11, six sections) arrived on the frontend with 0 backend calls. Record and rewards are unmounted ({recprobe} probes on record and rewards return 404). The 16 routeless You and Board elements are in ticket 14.",
    "06-onboarding-schema-and-slugs": "Onboarding is wired live: {obcalls} of the {obdefs} onboarding call definitions are invoked (`ask` and `guide` are not). The term/timetable row is now partly served and the institute calendar row is served by the calendar routes. Two onboarding gaps (sharpen 'keep', CGPA and grades not sent) are shape defects, not missing routes.",
    "07-voice-stt-tts": "The frontend has one voice call (`PATCH step=voice`, C12). The base tip `e9133b1d` ports Parakeet and Supertonic 3 (T176); that is after the evidence runs, so this ticket's routes were not re-probed here. A student's voice preference is still stored only in the browser (VoicePick, unsaved-write row).",
    "08-admin-courseedit-review-queues": "Admin is wired: {admincalls} of its call definitions are invoked (status, flags and clear, feedback, lab calls, students, reset). Two new base operations list an agent turn and one of its calls; the UI calls neither. The lab calls route returns the oldest 30 (gap C47). Admin course edit (`AdminScreen.tsx:107-118`) still keeps edits in React state only.",
    "09-typed-response-models": "The base has {nops} operations; the {nnew} new ones are not in `raw/gate-baseline.json`, so the untyped count covers the {nbase} of the baseline only: {untyped} untyped. The shape check on 3.14 was done by reading handlers, because a TS type can drift from an untyped route: {ngap} gaps found, {nunv} unverified.",
    "10-contract-gate-t111": "The gate baseline (`raw/gate-baseline.json`, {nbase} operations) is behind the base by {nnew}; `--update` is needed after the new routes are classified. On 3.14 the frontend calls the backend through two generic clients (`api/client.ts`, `base/api.ts`) and a Next rewrite; whether `scripts/contract_check.py` recognises those wrappers was not run against the 3.14 tree (this branch has the script, the evidence tree does not). The 5 duplicate wrappers in `mvp/adminApi.ts` are never imported.",
}


def untyped(op):
    s = op.get("responses", {}).get("200", {}).get("content", {}).get("application/json", {}).get("schema")

    def has_fields(x):
        if not isinstance(x, dict):
            return False
        if "$ref" in x or "properties" in x or "anyOf" in x or "allOf" in x or "oneOf" in x:
            return True
        return has_fields(x.get("items"))
    return not has_fields(s)


N_UNTYPED = sum(1 for p, v in OA["paths"].items() for m, o in v.items() if m in METHODS and untyped(o))

# ------------------------------------------------------------------ the report
M = []
w = M.append
n_calls, n_inv = len(CALLS), len(INV)
unsaved_kind = Counter()
for u in UW:
    s = u["stored_in"].lower()
    unsaved_kind["localStorage" if "localstorage" in s else ("not stored (dropped or not done)" if ("none" in s or "dropped" in s or "not done" in s) else ("server (persisted)" if "server" in s else "memory only (lost on reload)"))] += 1
UW_UNMOUNTED = [u for u in UW if not u["route_mounted_on_3_14"]]
probe_404 = [k for k, v in NP["unmounted_probes"].items() if v == 404]
rt = AUD / "runtime"
har = sorted(rt.glob("har/*.har")) if rt.exists() else []
shots = sorted(rt.glob("screenshots/*.png")) if rt.exists() else []
rt_docs = sorted(rt.glob("*.md")) if rt.exists() else []

# ------------------------------------------------------------------ frontend effort (raw/frontend-effort.json)
FE = L("frontend-effort.json")
FE_GROUPS = FE["groups"]
_fe_ops = [o for g_ in FE_GROUPS for o in g_["operations"]]
assert sorted(_fe_ops) == sorted("%s %s" % (m, p) for m, p in NOSCREEN), "raw/frontend-effort.json does not cover exactly the operations with no screen: regenerate it"
assert len(_fe_ops) == len(set(_fe_ops)), "an operation is in two effort groups"
TIERS = ["VERY HIGH", "MEDIUM", "EASY"]
TIER_RULE = {"VERY HIGH": "a whole new screen or flow, uploads, voice, streaming, or the backend route does not exist yet. More than 3 days and risky.",
             "MEDIUM": "a new section or form inside an existing screen, several states, some shape gaps, or the route is on base but not mounted yet (wait for T278). About 1 to 3 days per group.",
             "EASY": "the route is mounted and works, the answer fits, and only a small control is needed in an existing screen. Half a day or less per group."}


def days(x):
    return ("%g" % x["days_low"]) + ("" if x["days_low"] == x["days_high"] else " to %g" % x["days_high"])


def fe_ops_cell(x):
    parts = ["`%s`" % o for o in x["operations"]]
    if len(parts) > 3:
        parts = parts[:3] + ["and %d more" % (len(parts) - 3)]
    parts += ["also, not in the %d: %s" % (len(NOSCREEN), u) for u in x["unmounted_routers"]]
    return "<br>".join(parts) if parts else "none"


def fe_tier_rows(t):
    return [[x["title"], len(x["operations"]), fe_ops_cell(x), x["build"] or x["why"], x["screen"], days(x), x["dep"] or "-", x["confidence"]] for x in FE_GROUPS if x["tier"] == t]


FE_TOT = {t: {"groups": sum(1 for x in FE_GROUPS if x["tier"] == t), "ops": sum(len(x["operations"]) for x in FE_GROUPS if x["tier"] == t),
              "lo": sum(x["days_low"] for x in FE_GROUPS if x["tier"] == t), "hi": sum(x["days_high"] for x in FE_GROUPS if x["tier"] == t)} for t in TIERS + ["ADMIN"]}
FE_LO = sum(FE_TOT[t]["lo"] for t in TIERS)
FE_HI = sum(FE_TOT[t]["hi"] for t in TIERS)
_sw_no = [r for r in SW if r["wired"] == "no"]
_uw_nb = [u for u in UW if area_of_write(u) == "notebook"]
_uw_ex = [u for u in UW if area_of_write(u) not in ("notebook",) and "localstorage" in u["stored_in"].lower()]
_shape_ok = VERD["ok"]
_ep = EP["summary"]

w("# Wired report: frontend on 3.14 against backend base 07968aa5")
w("")
w("For tech-pm. Generated by `raw/build-314.py` from `raw/int314-*.json`, `raw/int111-*` and `raw/delta-proof.json`. Rerun: `python ops/audits/2026-12-04-contract-audit/raw/build-readme.py` (it runs this script last). "
  "This report supersedes the sections of [README.md](README.md) that describe the unwired `58ff392e` state. DRIFT.md and the first-pass lists stay as the record.")
w("")
w("Words used. **Proven**: a request was executed (endpoint run, delta run, probe, persistence run). **Read**: a person or helper read the code; nothing was run. **Wired**: a screen calls the route and uses the answer. **Partly wired**: it calls, but part of the screen or the answer is still sample. Frontend `file:line` refer to `origin/wbs/3.14-integration` unless marked `@1ea453eb` (1.11).")
w("")
w("## In plain words")
w("")
w("- **What we checked.** We compared the backend (the server) with the frontend (the screens) on the integrated branch, route by route and screen by screen.")
w("- **The backend is mostly fine.** We called %d routes once each as one student: %d behaved as expected (some of those are the right error, such as 'not found' for a made-up id) and %d did not." % (EP["total"], _ep["ok"] + _ep["expected-4xx"], _ep["unexpected-4xx"]))
w("- **The frontend is mostly design, not wiring.** Only %d of %d screen elements are wired to the server, %d are partly wired and %d are not." % (SWW["yes"], len(SW), SWW["partial"], SWW["no"]))
w("- **Most screens show sample data.** %d elements show made-up sample data, %d read the browser's own storage, %d are fixed text and %d have no data yet." % (SWD["sample"], SWD["localStorage"], SWD["hardcoded"], SWD["none"]))
w("- **Most routes have no screen.** %d of the %d backend operations are not called by any screen. %d of them are for admins or testing." % (len(NOSCREEN), len(OPS), FE_TOT["ADMIN"]["ops"]))
w("- **The notebook saves only in the browser.** Close the browser data and the notes are gone, because the server routes for it are not switched on yet (they are not mounted).")
w("- **Two examples.** (1) %s: kept in %s. (2) %s: kept in %s." % (c(_uw_nb[0]["write"], 90) if _uw_nb else "a notebook save", c(_uw_nb[0]["stored_in"], 40) if _uw_nb else "the browser", c(_uw_ex[0]["write"], 90), c(_uw_ex[0]["stored_in"], 40)))
w("- **%d writes we looked at do not survive a reload.** The student thinks it saved; it did not." % len(UW))
w("- **What works today.** %d backend operations are called by a screen and %d of the %d calls have a matching answer shape; every call the frontend makes has a route (%d missing)." % (len(HASSCREEN), _shape_ok, n_calls, len(CALL_NO_ROUTE)))
w("- **The browser run is not complete.** Only journey 1 (onboarding) was run in a real browser: 4 calls, all fine. Journeys 2 and 3 were not proven (a retry used the wrong backend app). Everything else here is proven by API runs or read from the code; see section 8.")
w("- **What to do first.** (1) Mount the routers that exist but are switched off (ticket 12, T278). (2) Fix the %d answer-shape gaps (section 3.4). (3) Make the %d unsaved writes save, starting with the notebook. (4) Then build the screens for the routes with no screen, easy ones first (next section)." % (len(GAP), len(UW)))
w("- **How much frontend work is left for the routes with no screen.** %d groups, very rough: %d very high, %d medium, %d easy, about %g to %g days for one developer. The numbers are estimates, not measurements." % (sum(FE_TOT[t]["groups"] for t in TIERS), FE_TOT["VERY HIGH"]["groups"], FE_TOT["MEDIUM"]["groups"], FE_TOT["EASY"]["groups"], FE_LO, FE_HI))
w("")
w("## Backend endpoints with no screen: how much frontend work")
w("")
w("These are the %d backend operations that no screen calls (counted in section 3.1), sorted into feature groups and then into three sizes of frontend work. A few groups are routers that exist on the base but are not mounted, so they are not in the %d and have no operation count; they are listed by router. **Day ranges are rough estimates for one frontend developer, not measurements.** Source: `raw/frontend-effort.json`; the operations in it are checked against the generator, so a new route fails the build until it is sorted." % (len(NOSCREEN), len(NOSCREEN)))
w("")
w(table(["Tier", "Groups", "Operations", "Rough days (one developer)", "What the tier means"], [[t, FE_TOT[t]["groups"], FE_TOT[t]["ops"], "%g to %g" % (FE_TOT[t]["lo"], FE_TOT[t]["hi"]), TIER_RULE[t]] for t in TIERS] +
  [["**Total**", sum(FE_TOT[t]["groups"] for t in TIERS), sum(FE_TOT[t]["ops"] for t in TIERS), "%g to %g" % (FE_LO, FE_HI), "Admin and internal: %d groups, %d operations, not counted" % (FE_TOT["ADMIN"]["groups"], FE_TOT["ADMIN"]["ops"])]]))
w("")
for t in TIERS:
    w("### %s (%d groups, %d operations, %g to %g days)" % (t, FE_TOT[t]["groups"], FE_TOT[t]["ops"], FE_TOT[t]["lo"], FE_TOT[t]["hi"]))
    w("")
    w("Why this tier: " + TIER_RULE[t])
    w("")
    w(table(["Group", "Ops", "Endpoints", "What to build", "Screen", "Days", "Depends on", "Confidence"], fe_tier_rows(t)))
    w("")
    for x in FE_GROUPS:
        if x["tier"] == t and x["why"]:
            w("- %s: %s" % (x["title"], x["why"]))
    w("")
w("### Admin and internal (no student screen, no tier)")
w("")
w("The admin page and the dev tools use these. They need no student screen. Operations: %d." % FE_TOT["ADMIN"]["ops"])
w("")
w(table(["Group", "Ops", "Endpoints", "Why no student screen", "Depends on"], [[x["title"], len(x["operations"]), fe_ops_cell(x), x["why"], x["dep"] or "-"] for x in FE_GROUPS if x["tier"] == "ADMIN"]))
w("")
w("Confidence is how sure we are of the tier and days: low means the group was judged from the route list and a quick read of the screen, not from a design.")
w("")

w("## 1. Pins")
w("")
w(table(["What", "Value"], [[a, b] for a, b in PINS]))
w("")
w("## 2. Headline counts")
w("")
w(table(["Count", "Value", "Source"], [
    ["Backend operations now (base 07968aa5 + 3.14's two turns routes)", "%d (%d in the gate baseline + %d new: %d admin turns, %d calendar)" % (len(OPS), len(OPS_BASE), len(NEW_OPS), sum(1 for o in NEW_OPS if "/turns" in o), sum(1 for o in NEW_OPS if "calendar" in o)), "int314-backend-rows.json, gate-baseline.json"],
    ["Operations with an untyped response (the %d of the baseline)" % len(OPS_BASE), "%d of %d" % (N_UNTYPED, len(OPS_BASE)), "gate-baseline.json"],
    ["Frontend call definitions (with a shape verdict)", "%d (%d more rows are clients, rewrite, assets, dev widget)" % (n_calls, len(OTHER)), "int314-frontend-calls.json"],
    ["... invoked by a screen", "%d (never invoked: %d)" % (n_inv, len(NOT_INV)), "same"],
    ["... invoked, response read by the screen", "%d (not read: %d, of which %d reads and %d writes)" % (n_inv - len(NOT_READ), len(NOT_READ), len(NOT_READ_GET), len(NOT_READ_WRITE)), "same"],
    ["Call definitions with no backend route (method + path against %d operations)" % len(OPS), "%d" % len(CALL_NO_ROUTE), "computed here"],
    ["UI elements judged for wiring", "%d: wired %d, partly wired %d, not wired %d" % (len(SW), SWW["yes"], SWW["partial"], SWW["no"]), "int314-sample-vs-wired.json"],
    ["... by data source", "sample %d, localStorage %d, hardcoded %d, fetch %d, none (todo, no data yet) %d" % (SWD["sample"], SWD["localStorage"], SWD["hardcoded"], SWD["fetch"], SWD["none"]), "same"],
    ["Shape check of the %d call definitions" % len(SH), "ok %d, gap %d, unverified %d" % (VERD["ok"], VERD["gap"], VERD["unverified"]), "int314-shape-check.json"],
    ["Writes that do not survive (unsaved writes)", "%d (%s)" % (len(UW), ", ".join("%s %d" % (k, v) for k, v in sorted(unsaved_kind.items()))), "int314-unsaved-writes.json"],
    ["First-pass missing-route rows, re-judged on 3.14 + base", "%d: still missing %d, partly %d, served %d" % (len(ROWS62), NOW["still-missing"], NOW["partly"], NOW["served"]), "int314-backend-rows.json"],
    ["New 1.11 elements (You v1, Board) not in the first pass", "%d: route exists %d, router unmounted %d, no route %d" % (len(NE), NE_ROUTE["yes"], NE_ROUTE["unmounted"], NE_ROUTE["no"]), "int111-new-elements.json"],
    ["Backend operations with no invoked screen call", "%d of %d (%s)" % (len(NOSCREEN), len(OPS), ", ".join("%s %d" % (k, v) for k, v in sorted(NOSCREEN_B.items()))), "computed here"],
    ["Operations a screen invokes", "%d of %d" % (len(HASSCREEN), len(OPS)), "computed here"],
    ["Requirements with neither route nor screen", "%d of %d (first pass; not re-joined, see 3.5)" % (len(NEITHER), len(SJ)), "spec-join.json"],
]))
w("")
w("Gate, run 5 Dec on this worktree (177 operations, repo venv with fastapi 0.163): 108 call sites, 0 failures, green. It reads neither the 189-operation base nor the 3.14 frontend, so it proves nothing about either (ticket 10).")
w("")

w("## 3. The five lists, redone for 3.14 + base 07968aa5")
w("")
w("### 3.1 Backend routes with no screen")
w("")
w("A route counts as having a screen when a call that a screen invokes matches method and path (parameter names ignored). Wrappers defined and never invoked do not count (%d of the %d routes below have such a dead wrapper). `prototype/web` is ignored. Bucket is the first-pass bucket (`raw/route-buckets.json`); the first-pass finding that 8 of 11 'dead' routes were in fact used by `prototype/web` still holds, so read 'dead' as 'no shipped screen'." % (len(NOSCREEN_DEFONLY), len(NOSCREEN)))
w("")
w('This table counts the backend operations that no screen calls, by the first-pass label. Use it to see how big the gap is; the sorted list of work is in the section above.')
w("")
w(table(["Bucket", "Operations with no screen"], [[k, v] for k, v in sorted(NOSCREEN_B.items())] + [["total", len(NOSCREEN)]]))
w("")
user_ns = [(m, p) for m, p in NOSCREEN if bucket(m, p) in ("user", NEWLBL) and not p.startswith("/api/admin")]
grp = defaultdict(list)
for m, p in user_ns:
    grp[group_key(p)].append(m)
w("Student-facing routes (not under /api/admin) with no screen: **%d**, in %d groups." % (len(user_ns), len(grp)))
w("")
w('This lists the student-facing routes that no screen calls, grouped by path. Use it as the shopping list for new screens.')
w("")
w(table(["Route group", "Ops", "Methods"], [[("`%s`" % g), len(ms), ", ".join("%s %d" % (k, v) for k, v in sorted(Counter(ms).items()))] for g, ms in sorted(grp.items())]))
w("")
w("Of the 12 new operations, no screen calls: %s." % ", ".join("`%s`" % o for o in NEW_OPS if tuple(o.split(" ", 1)) in NOSCREEN))
w("")
w("Router files on the base that `main.py` never mounts have **no routes at all** in the OpenAPI, so they are not in the table above. They are ticket 12: notebook, uploads, todos, rewards, challenges, studio, academic_record, goal_mocks, outside_work, the quant_mock arena and interview routers, and `mount_board(app)`.")
w("")

w("### 3.2 UI elements with no backend route")
w("")
w("**(a) The %d first-pass missing-route rows, re-judged** (row ids `A-n` / `B-n` as in `raw/verified-A.json` and `raw/verified-B.json`; evidence in `raw/int314-backend-rows.json`): still missing **%d**, partly served **%d**, served **%d**." % (len(ROWS62), NOW["still-missing"], NOW["partly"], NOW["served"]))
w("")
w("Now served or partly served (all by the calendar routes, proven in section 7):")
w("")
w('These screen elements used to have no route; the calendar routes now serve them. Nothing to do except wire the screen.')
w("")
w(table(["Row", "UI element", "file:line", "Now", "Route"], [[r["id"], c(r["ui_element"], 60), c(r["file:line"], 55), r["now"], c(r["route"], 110)] for r in SERVED + PARTLY]))
w("")
w("Still missing, by ticket:")
w("")
bt = Counter(TK(r) for r in STILL)
w('This counts the screen elements that still have no backend route, by the ticket that owns the fix. Use it to see who has to build a route.')
w("")
w(table(["Ticket", "Rows still missing"], [["`%s`" % TID[k], v] for k, v in sorted(bt.items(), key=lambda x: TID[x[0]])] + [["total", len(STILL)]]))
w("")
w('Each row is one screen element that needs a backend route that does not exist yet. The backend owner builds the route, then the frontend wires it.')
w("")
w(table(["Row", "Ticket", "UI element", "file:line", "Intended route"], [[r["id"], TID[TK(r)][:2], c(r["ui_element"], 62), c(r["file:line"], 52), c(r["intended_route"], 70)] for r in sorted(STILL, key=lambda x: (TID[TK(x)], x["id"]))]))
w("")
w("**(b) The %d new 1.11 elements** (You v1 and Board work, tip `1ea453eb`; `raw/int111-new-elements.json`): route exists on the base for **%d**; router file exists but is not mounted for **%d** (ticket 12); no route for **%d** (ticket 14)." % (len(NE), len(NE_YES), len(NE_UNM), len(NE_NO)))
w("")
w("No route (%d):" % len(NE_NO))
w("")
w('These new You and Board elements have no route at all. The contract (what the route takes and gives) still has to be agreed.')
w("")
w(table(["Screen", "UI element", "file:line (@1ea453eb)", "What the route has to do"], [[r["screen"], c(r["element"], 60), c(r["file"].replace("@1ea453eb", ""), 70), c(r["contract_needed"], 110)] for r in NE_NO]))
w("")
w("Router unmounted (%d):" % len(NE_UNM))
w("")
w('These new You and Board elements have a route on the base, but the router is not mounted, so the screen gets a 404. Mount it (ticket 12).')
w("")
w(table(["Screen", "UI element", "file:line (@1ea453eb)", "Intended route"], [[r["screen"], c(r["element"], 55), c(r["file"].replace("@1ea453eb", ""), 70), c(r["intended_route"], 80)] for r in NE_UNM]))
w("")
w("Route exists on the base (%d): %s. These need wiring only (ticket 13 lists the wiring defects that apply)." % (len(NE_YES), "; ".join("%s: %s" % (r["screen"], c(r["element"], 40)) for r in NE_YES)))
w("")

w("### 3.3 Screens still on sample or localStorage data")
w("")
w("Source: `raw/int314-sample-vs-wired.json`. Area is the screen's ticket area (Board, studio and dock count under arena).")
w("")
by_area = defaultdict(list)
for r in SW:
    by_area[SCREEN_AREA.get(r["screen"], "other")].append(r)
rows33 = []
for a, rs in sorted(by_area.items()):
    d = Counter(r["data_source"] for r in rs)
    wd = Counter(r["wired"] for r in rs)
    rows33.append([a, len(rs), wd["yes"], wd["partial"], wd["no"], d["sample"], d["localStorage"], d["hardcoded"], d["none"]])
rows33.append(["total"] + [sum(r[i] for r in rows33) for i in range(1, 9)])
w("This shows, per area, how many screen elements really talk to the server and how many still show sample or browser-only data. A high 'Not wired' means the area is mostly design.")
w("")
w(table(["Area", "Elements", "Wired", "Partly", "Not wired", "Sample", "localStorage", "Hardcoded", "None (todo)"], rows33))
w("")
w("Wired fully (%d): %s." % (SWW["yes"], "; ".join("%s (`%s`)" % (c(r["element"], 50), r["file:line"]) for r in SW if r["wired"] == "yes")))
w("")
w("Partly wired (%d): %s." % (SWW["partial"], "; ".join("%s (`%s`)" % (c(r["element"], 40), r["file:line"]) for r in SW if r["wired"] == "partial")))
w("")
w("On localStorage (%d): %s." % (SWD["localStorage"], "; ".join("%s (`%s`)" % (c(r["element"], 40), r["file:line"]) for r in SW if r["data_source"] == "localStorage")))
w("")

w("### 3.4 Response-shape mismatches: the %d gaps" % len(GAP))
w("")
w("From `raw/int314-shape-check.json` (ok %d, gap %d, unverified %d). A gap is a field the screen needs that the route does not give, a semantic mismatch, or a call that cannot do what the screen asks. Fixes: ticket 13 (frontend), plus the owner in the last column. The fixes are proposals read from the code; none was applied." % (VERD["ok"], VERD["gap"], VERD["unverified"]))
w("")
w("Each row is a place where the screen asks for something the route does not give. Fix the owner's side named in the last column.")
w("")
w(table(["Call", "Route", "file:line", "Gap", "Fix", "Owner"], [[g["call"], "%s `%s`" % (CALLID[g["call"]]["method"], c(CALLID[g["call"]]["path_template"], 60)), c(GAP_FIX[g["call"]][0], 150), c(GAP_FIX[g["call"]][1], 260), c(GAP_FIX[g["call"]][2], 240), c(GAP_FIX[g["call"]][3], 70)] for g in GAP]))
w("")
w("Unverified (%d): the route gave no 2xx sample in the endpoint run, or the wrapper is never invoked. Not findings. %s." % (len(UNV), "; ".join("%s (%s)" % (u["call"], c(u["evidence"], 80)) for u in UNV)))
w("")

w("### 3.5 Requirements with neither a route nor a screen")
w("")
w("First pass: **%d of %d** (`raw/spec-join.json`; list and owners in README.md section 4.5). Re-check against 3.14 + base: the requirement ids cited by the 3.14 evidence (`int111-new-elements`, `int314-backend-rows`, `int314-sample-vs-wired`) are %s; **%d** of them are in the 'neither' set. So by citation none of the %d gains a route or a screen on 3.14. **Not re-joined at requirement level**: that needs the requirement ids of the 12 new routes and the 40 new elements, which the evidence does not carry. Treat %d as an upper bound until `spec-join.json` is rebuilt." % (len(NEITHER), len(SJ), ", ".join(sorted(CITED)) or "none", len(CITED_NEITHER), len(NEITHER), len(NEITHER)))
w("")

w("## 4. Unsaved writes (%d)" % len(UW))
w("")
w("A write the student makes on a screen that does not reach the server, or reaches it and is thrown away. `raw/int314-unsaved-writes.json`. Counted by where the value lives: %s. %d of %d name a backend route that is not mounted (a wired UI would 404)." % (", ".join("%s %d" % (k, v) for k, v in sorted(unsaved_kind.items())), len(UW_UNMOUNTED), len(UW)))
w("")
w('Each row is something the student does that is lost on reload or never reaches the server. Fix these before a demo that shows saving.')
w("")
w(table(["#", "Area", "What the student does", "file:line", "Kept in", "Route that would hold it", "Mounted"], [[i + 1, area_of_write(u), c(u["write"], 70), c(u["file:line"], 56), c(u["stored_in"], 44), c(u["backend_route"], 70), "no" if not u["route_mounted_on_3_14"] else "yes"] for i, u in enumerate(UW)]))
w("")

w("## 5. Wired but not rendered")
w("")
w("Calls a screen invokes whose answer it never shows or never reads: **%d** of %d invoked. Reads fetched and thrown away (%d) cost a request and hide a missing screen; writes whose result is dropped (%d) let the UI flip state when the server refused." % (len(NOT_READ), n_inv, len(NOT_READ_GET), len(NOT_READ_WRITE)))
w("")
w('Each row is a call the screen makes but then ignores the answer. Either show the answer or remove the call.')
w("")
w(table(["Call", "Kind", "Route", "file:line", "Note"], [[x["call_id"], "read" if x["method"] == "GET" else "write", "%s `%s`" % (x["method"], c(x["path_template"], 56)), "%s:%s" % (x["file"], x["line"]), c(x["note"], 120)] for x in NOT_READ]))
w("")
w("Defined and never invoked (%d): %s." % (len(NOT_INV), "; ".join("%s %s `%s:%s`" % (x["call_id"], c(x["path_template"], 46), x["file"].replace("frontend/src/", ""), x["line"]) for x in NOT_INV)))
w("")
ghost = [x for x in OTHER if x["call_id"] == "N03"]
if ghost:
    w("Not a backend call: %s `%s` (%s:%s) is a dev widget endpoint; check it is dropped from the production build." % (ghost[0]["call_id"], ghost[0]["path_template"], ghost[0]["file"], ghost[0]["line"]))
    w("")

w("## 6. Merge advice")
w("")
m_files = re.search(r"delta 3\.14 to 1\.11 is (\d+) files, \+(\d+)/-(\d+)", R111)
m_conf = re.search(r"the (\d+) conflicts", R111 + "\n" + C111, re.I)
assert m_files and m_conf, "int111-report.md wording changed"
nconf = m_conf.group(1)
w('These are the answers to the merge questions in plain form. Read this before merging.')
w("")
w(table(["Question", "Answer"], [
    ["3.14 against 1.11", "3.14 already contains the 1.11 frontend, synced to `1ea453eb` (commit `72ab9a8c`). The only difference 3.14 to 1.11 is %s files, +%s/-%s lines, all wiring that 3.14 added (`raw/int111-report.md`)." % m_files.groups()],
    ["Merge 1.11 into 3.14?", "**No.** The %s conflicts are add/add (unrelated histories, shared base `16b2f951` where `frontend/` did not exist). 1.11 has no content that 3.14 lacks. If a merge is attempted anyway, take 3.14's file for all %s (`-X ours`). Re-sync only commits after `1ea453eb`." % (nconf, nconf)],
    ["Which files conflict", "`raw/int111-conflicts.md`: frontend next.config, agent, mvp Admin/Arena/YouMore, onboarding v4, plan v1, today v2, plus one skill file."],
    ["What 1.11 adds that 3.14 holds on sample data", "You v1 (6 sections), Board work (Boards drawer, Make me notes, Catch it, load steps, 4 checked kinds). %d elements: %d with no route, %d with an unmounted router (section 3.2b)." % (len(NE), len(NE_NO), len(NE_UNM))],
    ["Mount routers in base `main.py`", "One backend change (ticket 12). %d probes on the evidence tree return 404 today (%s). It unblocks You (record, rewards), Board (notebook, board runtime), Today (todos, rewards, challenges), Arena (studio)." % (len(probe_404), ", ".join(sorted({k.split(" ", 1)[1].split("/")[4] for k in probe_404})))],
    ["Order", "1. Mount routers (ticket 12). 2. Wiring defects (ticket 13), starting with the swallowed approve and decline and the unsaved writes. 3. New routes for You v1 and Board (ticket 14). 4. Refresh the gate baseline (+%d operations) and teach it the 3.14 client wrappers (ticket 10). 5. Re-probe the moved base tip `e9133b1d`." % len(NEW_OPS)],
]))
w("")

w("## 7. What is proven and what is read")
w("")
sc = PP.get("scenarios", [])
pf = [s for s in sc if str(s.get("verdict", "")).upper().startswith("FAIL")]
ps = [s for s in sc if str(s.get("verdict", "")).upper().startswith("PASS")]
w("### Proven (a request was executed)")
w("")
w('This lists what was actually run, so you know what to trust.')
w("")
w(table(["Proof", "File", "What it shows", "Scope"], [
    ["Endpoint run, every operation once as one student", "`raw/endpoint-proof.json`", "%s operations called; outcome counts in README.md section 3. A 4xx proves reachability only." % EP.get("total", "?"), "backend only, `LLM_FAKE=1`, one seed student; run on the first-pass base, **not** the %d-operation base" % len(OPS)],
    ["New operations on base 07968aa5", "`raw/int314-backend-newops-proof.json`", "Admin turns: seeded one turn, list 200 with 1 turn, `limit=0` 422, bad call id 404, a fresh client reads it back. Calendar: week 200, student 200, settings PUT 200, exam and slot POST 200, admin override PUT 200, **a fresh client reads back the exam, slot and settings**, then the 3 DELETEs 200. %d of %d unmounted-route probes return 404." % (len(probe_404), len(NP["unmounted_probes"])), "the %d new operations + %d probes" % (len(NEW_OPS), len(NP["unmounted_probes"]))],
    ["Delta proof (3 routes added after the first pin)", "`raw/delta-proof.json`", "gaps 200 (empty list for S028); board-tap correct 200 with scores, wrong tap `recorded:false`, unknown skill 404, one `board_practice` event persisted and read by a fresh process; PATCH admin edit/record 200, revision 1 to 2, a fresh process reads it and one audit row. Old `/api/engine2/..` paths are gone, the `/engine2/..` ones answer.", "3 operations, throwaway DB"],
    ["Persistence run", "`raw/persistence-proof.json`", "%d scenarios: %d held (write, read back, restart, still there), %d failed (ticket 11, not edited here)." % (len(sc), len(ps), len(pf)), "backend; not driven from the 3.14 UI"],
]))
w("")
w("### Read only (nothing was run)")
w("")
w('This lists what was only read from code, so you know what to double check.')
w("")
w(table(["Claim", "Basis", "Weak point"], [
    ["Which of the %d call definitions are invoked, read, or swallowed" % n_calls, "reading `frontend/src` on 3.14", "static: a code path can exist and never run; the runtime run (section 8) is meant to confirm"],
    ["Shape check: ok %d, gap %d, unverified %d" % (VERD["ok"], VERD["gap"], VERD["unverified"]), "TS types and handlers against the endpoint-proof key lists", "'ok' means the keys the screen reads exist in the 2xx sample of the first-pass base; it is not a UI run"],
    ["Wired %d / partly %d / not %d of %d elements" % (SWW["yes"], SWW["partial"], SWW["no"], len(SW)), "reading call sites and each element's data source", "an element can be wired in code and still render sample data (the Today asks row is 'always sample for seed S028')"],
    ["%d unsaved writes" % len(UW), "reading stores and call sites", "no reload test was run on any of them"],
    ["%d new 1.11 elements: route yes / unmounted / no" % len(NE), "reading 1.11 files at `1ea453eb` and the base routers", "'unmounted' rests on grep of `main.py` plus the 404 probes for notebook, uploads, todos, rewards, record, studio; board, goal_mocks, outside_work and the quant arena and interview routers rest on grep only"],
    ["The fixes in 3.4", "reading the code", "proposals; none applied or tested"],
]))
w("")
w("What would raise the proof level: the runtime journey (section 8), the endpoint run repeated on the %d-operation base, and a persistence run driven from the 3.14 screens." % len(OPS))
w("")

w("## 8. Runtime proof")
w("")
if har or shots:
    def api_calls(p):
        ents = json.loads(p.read_text(encoding="utf-8"))["log"]["entries"]
        return ", ".join("%s %s %s" % (e["request"]["method"], "/" + e["request"]["url"].split("//", 1)[1].split("/", 1)[1].split("?")[0], e["response"]["status"]) for e in ents if "/api/" in e["request"]["url"]) or "none"
    w("**Partial, not complete: journey 1 only. A retry on 5 Dec was invalid (it started the wrong backend app), so journeys 2 and 3 are not proven.** See [RUNTIME.md](RUNTIME.md). Local files at build time: %d HAR files (%s; tens of MB each, do not commit as they are), %d screenshots. %s Nothing in this report depends on it." % (
        len(har), ", ".join(p.name for p in har), len(shots), ("Report files: %s." % ", ".join("[%s](runtime/%s)" % (p.name, p.name) for p in rt_docs)) if rt_docs else "No summary or journey report file yet."))
    w("")
    w("Partial readout so far (`/api/` requests in each HAR, computed here): %s. Only the onboarding start was reached in those; a full journey is not yet shown." % "; ".join("%s: %s" % (p.name, api_calls(p)) for p in har))
else:
    w("**Pending.** `runtime/` has not appeared yet. It will hold a browser run of the 3.14 app against the backend (HAR, screenshots). Nothing in this report depends on it.")
w("")

w("## 9. Inconsistencies and open items")
w("")
w("- The base tip is `e9133b1d`, not `07968aa5`: the voice, Plux eval and claims merges came after the evidence runs. Counts here are for `07968aa5`.")
w("- The gate baseline `raw/gate-baseline.json` is the 177-operation base and `raw/openapi.json` the older 174-operation dump (README.md counts 174); the report counts %d. Neither was touched. `--update` is the tech lead's call after classifying the %d new operations." % (len(OPS), len(NEW_OPS)))
w("- The shape check's 'ok' rests on the endpoint-proof sample from the first-pass base, not a rerun on 07968aa5.")
w("- The requirement-level join (3.5) is not rebuilt, so %d of %d is a first-pass number." % (len(NEITHER), len(SJ)))
w("- Section 3.3 counts `data_source` none as 'todo': the helper's wording was 'none', 35 features with no data at all.")
w("- `verified-A.json` and `verified-B.json` still carry 58ff392e anchors; the anchor check resolves them there. 3.14 anchors in this report and in tickets 12 to 14 resolve at `origin/wbs/3.14-integration`; 1.11 element anchors at `1ea453eb` (`raw/anchor-check.py`).")
_ar = (RAW / "anchor-check-report.md")
_bad = re.findall(r"^\| `([^`]+)` \| ([^|]+) \| ([^|]+) \|$", _ar.read_text(encoding="utf-8").split("## Bad anchors", 1)[1].split("\n## ", 1)[0], re.M) if _ar.exists() and "## Bad anchors" in _ar.read_text(encoding="utf-8") else []
if _bad:
    w("- Anchor check (report from the previous run of `raw/anchor-check.py`): %d bad anchor(s), all copied from the helper's `int314-sample-vs-wired.json`, not edited here: %s. They point past the end of the file on 3.14; read them as 'about there'." % (len(_bad), "; ".join("`%s` (%s)" % (a, c(why)) for a, why, _f in _bad)))
w("- Ticket 11 (persistence defects) is unchanged: it is backend-only and still reproduces.")
w("")
w("## 10. Rerun")
w("")
w("`python ops/audits/2026-12-04-contract-audit/raw/build-readme.py` rewrites README.md and tickets 01-10, writes `raw/row-ticket-map.json`, then runs `raw/build-314.py`, which rewrites this file and appends the 3.14 section to tickets 01-10. Tickets 11-14 are hand-written and never rewritten. Anchors: `python raw/anchor-check.py`. Gate: `LLM_FAKE=1 python scripts/contract_check.py` with fastapi>=0.110.")
w("")
(AUD / "WIRED-314.md").write_text("\n".join(M), encoding="utf-8", newline="\n")


# ------------------------------------------------------------------ ticket sections
def ticket_block(tid):
    key = [k for k, v in TID.items() if v == tid][0]
    rows = [r for r in ROWS62 if TK(r) == key]
    st, pa, se = ([r for r in rows if r["now"] == n] for n in ("still-missing", "partly", "served"))
    gaps = [g for g in GAP if area_of_file(CALLID[g["call"]]["file"]) == key]
    nowrite = [u for u in UW if area_of_write(u) == key]
    unin = [x for x in NOT_INV if area_of_file(x["file"]) == key]
    nread = [x for x in NOT_READ if area_of_file(x["file"]) == key]
    areacalls = [x for x in CALLS if area_of_file(x["file"]) == key]
    fill = dict(nbprobe=sum(1 for k in probe_404 if "/notebook" in k or "/uploads" in k), nbcalls=sum(1 for x in FC if "notebook" in x["path_template"]),
                todoprobe=sum(1 for k in probe_404 if "/todos" in k or "/rewards" in k), recprobe=sum(1 for k in probe_404 if "/record" in k or "/rewards" in k),
                obcalls=sum(1 for x in INV if area_of_file(x["file"]) == "onboarding"), obdefs=sum(1 for x in CALLS if area_of_file(x["file"]) == "onboarding"),
                admincalls=sum(1 for x in INV if area_of_file(x["file"]) == "admin"), nops=len(OPS), nnew=len(NEW_OPS), nbase=len(OPS_BASE), untyped=N_UNTYPED, ngap=len(GAP), nunv=len(UNV))
    o = [HEAD314, "",
         "Generated by `raw/build-314.py` (rerun-safe). Frontend `origin/wbs/3.14-integration` `c0117537`, backend base `07968aa5`. Where this section and the text above differ, this section wins. Full report: [../WIRED-314.md](../WIRED-314.md).", "",
         "**What changed.** " + TICKET_NOTE[tid].format(**fill), ""]
    if key in ("typing", "gate"):
        o += ["**Counts.** %d operations, %d untyped among the %d of the baseline; shape check ok %d, gap %d, unverified %d." % (len(OPS), N_UNTYPED, len(OPS_BASE), VERD["ok"], VERD["gap"], VERD["unverified"]), ""]
    else:
        o += ["**Audit rows of this area on 3.14 + base.** %d judged: still missing %d, partly served %d, served %d." % (len(rows), len(st), len(pa), len(se)), ""]
        if se or pa:
            o += ["Now served or partly:", ""] + ["- `%s` %s: %s. Route: %s" % (r["id"], r["now"], c(r["ui_element"], 70), c(r["route"], 110)) for r in se + pa] + [""]
        if st:
            o += ["Still missing (row ids as in `raw/verified-*.json`): " + ", ".join("`%s`" % r["id"] for r in st) + ".", ""]
        o += ["**Wiring defects that apply** (ticket 13 holds the fixes): gap calls %s; invoked but result not read %s; defined and never invoked %s; unsaved writes %d%s; call definitions in this area %d." % (
            ", ".join(g["call"] for g in gaps) or "none", ", ".join(x["call_id"] for x in nread) or "none", ", ".join(x["call_id"] for x in unin) or "none", len(nowrite),
            (" (rows %s of section 4 in WIRED-314.md)" % ", ".join(str(UW.index(u) + 1) for u in nowrite)) if nowrite else "", len(areacalls)), ""]
    o += ["**Done when (added on 3.14).** The row counts above fall as routes are mounted or written; each wiring defect listed is closed in ticket 13 or waived in writing.", ""]
    return "\n".join(o)


written = []
for tid in TID.values():
    p = TICKETS / (tid + ".md")
    if not p.exists():
        print("missing ticket", tid)
        continue
    txt = p.read_text(encoding="utf-8")
    i = txt.find("\n" + HEAD314)
    if i >= 0:
        txt = txt[:i]
    p.write_text(txt.rstrip("\n") + "\n\n" + ticket_block(tid), encoding="utf-8", newline="\n")
    written.append(tid[:2])

print("WIRED-314.md written; 3.14 sections in tickets %s. ops=%d calls=%d invoked=%d gaps=%d unsaved=%d rows62=%d/%d/%d new1.11=%d/%d/%d noscreen=%d" % (
    ",".join(written), len(OPS), n_calls, n_inv, len(GAP), len(UW), NOW["still-missing"], NOW["partly"], NOW["served"], NE_ROUTE["yes"], NE_ROUTE["unmounted"], NE_ROUTE["no"], len(NOSCREEN)))
if CALL_NO_ROUTE:
    print("calls with no backend route:", [(x["call_id"], x["method"], x["path_template"]) for x in CALL_NO_ROUTE])
