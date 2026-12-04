"""Builds intended-wiring.json, ui-without-backend.json, backend-without-ui.json (read-only static comparison).
Judges INTENT: the new frontend makes no backend calls yet. Rows are hand-curated from reading the screen code;
this script only resolves file:line anchors and checks routes against raw/openapi.json."""
import json, re, os, sys
sys.stdout.reconfigure(encoding="utf-8")
import pathlib; ROOT = str(pathlib.Path(__file__).resolve().parents[4]) + "/"
RAW = ROOT + "ops/audits/2026-12-04-contract-audit/raw/"
FE = "frontend/src/"
oa = json.load(open(RAW + "openapi.json", encoding="utf-8"))
OPS = {}
for p, ms in oa["paths"].items():
    for m, op in ms.items():
        sc = op.get("responses", {}).get("200", op.get("responses", {}).get("201", {})).get("content", {}).get("application/json", {}).get("schema")
        typed = bool(sc) and ("$ref" in sc and oa["components"]["schemas"][sc["$ref"].split("/")[-1]].get("properties"))
        OPS[m.upper() + " " + p] = typed
buckets = json.load(open(RAW + "route-buckets.json", encoding="utf-8"))
ROWS, UNRES = [], []

def line_of(file, pat):
    try:
        for i, l in enumerate(open(ROOT + FE + file, encoding="utf-8"), 1):
            if re.search(pat, l):
                return f"{FE}{file}:{i}"
    except FileNotFoundError:
        pass
    UNRES.append((file, pat))
    return f"{FE}{file}:?"

def exists(route):
    parts = [re.sub(r"\s*\(.*$", "", r.strip()) for r in route.split("+") if r.strip()]
    flags = []
    for r in parts:
        if r.startswith("NONE") or r.startswith("PROPOSED") or r.startswith("BRANCH"):
            flags.append(False)
        else:
            flags.append(r in OPS)
    if all(flags): return "yes"
    if any(flags): return "partial"
    return "no"

def R(screen, kind, elem, loc, route, miss="", extra="", verdict=None, note="", place_feature=""):
    ex = exists(route)
    if verdict is None:
        verdict = "ok" if ex == "yes" and not miss and not extra else ("missing-route" if ex == "no" else "shape-gap")
    parts = [re.sub(r"\s*\(.*$", "", r.strip()) for r in route.split("+") if r.strip()]
    untyped = [p for p in parts if p in OPS and not OPS[p]]
    ROWS.append({
        "screen": screen, "kind": kind, "ui_element": elem,
        "file:line": line_of(*loc), "intended_route": route, "route_exists": ex,
        "response_schema_fields_missing_for_ui": miss, "ui_fields_not_in_schema": extra,
        "verdict": verdict, "note": note,
        "openapi_response_untyped": bool(untyped) if kind == "read" else None,
        "place_feature": place_feature,
    })

# ---- route shorthands (exact openapi keys)
TODAY = "GET /api/students/{sid}/today"; WEEK = "GET /api/students/{sid}/plan/week"; SEM = "GET /api/students/{sid}/plan/semester"
PAST = "GET /api/students/{sid}/plan/past"; MODEL = "GET /api/students/{sid}/model"; PROG = "GET /api/students/{sid}/progress"
NUDGES = "GET /api/students/{sid}/nudges"; HIST = "GET /api/students/{sid}/history"; CHG = "GET /api/students/{sid}/changes/{version}"
EXPL = "GET /api/students/{sid}/changes/{version}/explanation"; PROPS = "GET /api/students/{sid}/proposals"
APPROVE = "POST /api/students/{sid}/proposals/{pid}/approve"; DECLINE = "POST /api/students/{sid}/proposals/{pid}/decline"
PLANLOG = "GET /api/students/{sid}/plan-log"; PUTBACK = "POST /api/students/{sid}/plan-log/{version}/put-back"
OBJECT = "POST /api/students/{sid}/plan-log/{version}/object"; BLOCK = "GET /api/students/{sid}/blocks/{topic}"
BANS = "POST /api/students/{sid}/blocks/{topic}/answers"; HINT = "POST /api/items/{item_id}/hint"; FLAG = "POST /api/items/{item_id}/flag"
LEVELS = "GET /api/engine2/{sid}/levels"; EVID = "GET /api/engine2/{sid}/evidence"; FIT = "GET /api/engine2/{sid}/fit-band"
OUT = "POST /api/students/{sid}/outside/{skill}"; OUTC = "POST /api/students/{sid}/outside/{skill}/check"
OUTA = "POST /api/students/{sid}/outside/{skill}/check/answer"
MEM = "GET /api/students/{sid}/memory"; MEMADD = "POST /api/students/{sid}/memory"
MEMED = "PATCH /api/students/{sid}/memory/{memory_id}"; MEMDEL = "DELETE /api/students/{sid}/memory/{memory_id}"
MEMALL = "POST /api/students/{sid}/memory/forget-all"; MEMCONF = "POST /api/students/{sid}/memory/{memory_id}/confirm"
MEMPAUSE = "POST /api/students/{sid}/memory/pause"; MEMEXP = "GET /api/students/{sid}/memory/export"
PLUX = "POST /api/plux/turn"; PROF = "POST /api/professor/turn"; PROFS = "POST /api/professor/turn/stream"
ASIDE = "POST /api/threads/{tid}/asides/{turn_id}/save"
MOCK = "GET /api/students/{sid}/mock"; MOCKA = "POST /api/students/{sid}/mock/answers"
GATEL = "GET /api/students/{sid}/mock/gate"; GATEF = "GET /api/students/{sid}/mock/gate/{form_id}"
GATES = "POST /api/students/{sid}/mock/gate/{form_id}"; GATEP = "PUT /api/students/{sid}/mock/gate/{form_id}/answers/{position}"
GATEX = "POST /api/students/{sid}/mock/gate/{form_id}/submit"
QL = "GET /api/students/{sid}/mock/quant"; QF = "GET /api/students/{sid}/mock/quant/{form_id}"; QS = "POST /api/students/{sid}/mock/quant/{form_id}"
QA = "POST /api/students/{sid}/mock/quant/{form_id}/action"
GOAL = "POST /api/students/{sid}/goal"; OPTS = "GET /api/students/{sid}/options"; OPTC = "POST /api/students/{sid}/options/choose"
PROFILE = "POST /api/students/{sid}/profile"; GOALS = "GET /api/goals"; MODELS = "GET /api/models"
HAB = "GET /api/students/{sid}/habits"; HABIN = "POST /api/students/{sid}/habits/opt-in"
SPEECH = "GET /api/students/{sid}/speech"; SPEECHP = "POST /api/students/{sid}/speech"; TTS = "GET /api/speech/tts"
CLOCK = "POST /api/students/{sid}/clock/advance"; PASTP = "GET /api/topics/{skill_id}/past-papers"
OBS = "GET /api/onboarding/options"; OBSTART = "POST /api/onboarding"; OBGET = "GET /api/onboarding/{draft_id}"
OBPATCH = "PATCH /api/onboarding/{draft_id}"; OBNEXT = "POST /api/onboarding/{draft_id}/check/next"
OBANS = "POST /api/onboarding/{draft_id}/check/answer"; OBSKIP = "POST /api/onboarding/{draft_id}/check/skip"
OBFIN = "POST /api/onboarding/{draft_id}/finish"; OBGUIDE = "POST /api/onboarding/{draft_id}/guide"; OBASK = "POST /api/onboarding/{draft_id}/ask"
OBSAY = "GET /api/onboarding/{draft_id}/say"; RFN = "POST /api/engine2/{sid}/rapid-fire/next"; RFA = "POST /api/engine2/{sid}/rapid-fire/answer"
CHGFB = "POST /api/students/{sid}/changes/{version}/feedback"; SESS = "POST /api/students/{sid}/sessions"
THR = "GET /api/students/{sid}/threads"; STUD = "GET /api/students"; READY = "GET /api/students/{sid}/ready-next"

OB = "riffs/onboarding/v4/Cards.tsx"; OF = "riffs/onboarding/v4/Flow.tsx"

# =============================== landing ===============================
R("landing", "write", "Start CTAs (4 links to #welcome) open a fresh onboarding", ("base/LandingScreen.tsx", r'href="#welcome" className="pill accent go"'), OBSTART, place_feature="onboarding")
R("landing", "read", "Open as existing student (#today link)", ("base/LandingScreen.tsx", r'href="#today"'), STUD, note="No login/session route exists; students are listed, not authenticated. Fine for the prototype, flag for a real build.", miss="auth/session")
R("landing", "read", "Marketing copy, moments carousel", ("base/LandingScreen.tsx", r"onClick=\{\(\) => pick\(i\)\}"), "NONE (static copy)", verdict="ok", note="Static content, nothing to serve.")

# =============================== welcome (onboarding v4) ===============================
W = "welcome"
R(W, "write", "Consent card: 18+ and keep-my-answers ticks (a, b) then Continue", (OB, r"export function Consent"), OBPATCH + "", extra="", note="PATCH {step:'consent', value:{adult, store_answers}}; backend 422s unless both true, UI gates Continue on both ticks, consistent.", place_feature="onboarding-18-and-storage-consent")
R(W, "write", "Separate transcript-consent tick", ("riffs/onboarding/v4/copy.ts", r"consent"), "PROPOSED PATCH /api/onboarding/{draft_id} step=transcript_consent", miss="", extra="transcript_consent (Consent has only adult, store_answers)", verdict="shape-gap", note="status.json says transcript consent must be separate; the draft schema has no such field.", place_feature="onboarding-18-and-storage-consent")
R(W, "write", "Name (hero ask; parseName strips digits/emails)", (OF, r"passDrop"), OBPATCH, note="step 'who' {name}; same rule server-side (letters only, 40 chars).", place_feature="onboarding-welcome-name-and-ai-disclosure")
R(W, "write", "Programme + year/term pickers (Background card)", (OB, r"export function Background"), OBPATCH, extra="programme ids cse/aids/me/econ/other are UI slugs; backend wants the programme NAME string and rejects 'goal_only' programmes other than M.Tech", verdict="shape-gap", note="step 'background' {programme, semester}. UI sends short ids; backend validates against programmes.scope names. Needs a mapping via GET /api/onboarding/options (UI hardcodes PROGRAMMES).", place_feature="onboarding-programme-year-semester")
R(W, "read", "PROGRAMMES, GOALS, SUBJECTS, past cores, LEARN_BY, VOICES option lists (hardcoded in script.ts)", ("riffs/onboarding/v4/script.ts", r"export const PROGRAMMES"), OBS, miss="", extra="UI per-programme CORES lists and 'covered' flags are local; backend returns past_cores(semester, programme)", verdict="shape-gap", note="script.ts says GET /api/onboarding/options replaces these when wired; response is an untyped dict so key names cannot be checked.", place_feature="onboarding-lead-goal-more-goals-one-sharpening-question")
R(W, "write", "Earlier cores untick (Cores card)", (OB, r"export function Cores"), OBPATCH, note="step 'background' {not_passed}; backend verifies each code is an earlier core.", place_feature="onboarding-earlier-core-courses-and-claims")
R(W, "write", "Grades: type CGPA or leave unknown (never zero)", (OF, r"cgpaAsk"), OBPATCH, extra="cgpa='unknown' sentinel (backend: float 0..10 or null)", verdict="shape-gap", note="Backend Background.cgpa is optional float; 'unknown' must map to null; per-course grades also accepted by backend but UI collects none.", place_feature="onboarding-unknown-cgpa-asked-for-never-zero")
R(W, "write", "Grades: PDF/photo transcript upload (file input)", (OB, r'type="file"'), "BRANCH wbs/5.48-t205 upload route (not on base)", verdict="missing-route", note="UI keeps only the file name; no upload/parse route in openapi.", place_feature="onboarding-transcript-consent-and-upload")
R(W, "write", "Transcript review: editable rows (term, course, grade) + Confirm", (OB, r"export function Review"), "BRANCH wbs/5.17-t198 record routes (not on base)", verdict="missing-route", extra="rows with confidence, source, missing terms", note="Backend has no student record route; closest is POST /profile {grades, cgpa}.", place_feature="onboarding-transcript-review-fix-rows-confirm")
R(W, "write", "Term-by-term academic record (credits, grade, result, backlog)", (OF, r"readKept"), "BRANCH GET/POST/PATCH /api/students/{sid}/record (T198, not on base)", verdict="missing-route", place_feature="onboarding-term-by-term-academic-record")
R(W, "write", "Teach-a-junior opener: pick a strength or 'Nothing yet'", (OB, r"export function Teach"), OBPATCH, extra="teach topic (free subject) and 'nothing yet'; Claims.levels only accepts a_little|comfortable per offered subject code", verdict="shape-gap", note="No 'teach' step in STEPS; closest is step 'claims'.", place_feature="onboarding-teach-a-junior-opener")
R(W, "write", "Test-out on the claimed topic: 3 questions, proof new/practising/proven", (OF, r"teachOffer"), OBNEXT + " + " + OBANS, extra="proof level result (backend returns per-subject summary strong/mixed/needs_work, not new/practising/proven); 'sure' flag", verdict="shape-gap", note="check/next+answer exist but run on subjects chosen by claims, not a free-text teach topic.", place_feature="onboarding-test-out-on-the-claimed-topic")
R(W, "write", "Nothing-to-claim micro-lesson route", (OF, r"teachNoneSaid"), "PROPOSED Board micro-lesson + check (T192)", verdict="missing-route", place_feature="onboarding-nothing-to-claim-micro-lesson-route")
R(W, "write", "Goals: lead + up to 2 others, 'not sure yet' tile", (OB, r"export function Goals"), OBPATCH, note="step 'goals' {lead, others<=2}; lead='not_sure' supported. UI hardcodes GOALS (backend GET /api/goals / options).", place_feature="onboarding-lead-goal-more-goals-one-sharpening-question")
R(W, "write", "Sharpen: pick a plannable goal when lead is unmapped/not sure", (OB, r"export function Sharpen"), OBPATCH, note="step 'sharpen' {choice}; only shown when backend says lead not mapped (UI uses local `mapped` flag).")
R("unsure", "write", "Not-sure talk (enjoy/tried/afraid) -> 2-3 trial journeys", ("mvp/Unsure.tsx", r"onDone\(trials\)"), "PROPOSED trial-journey route (YAP-01/05)", verdict="missing-route", note="Only lead='not_sure' is stored; the talk and trials have no route (no-route-yet: Modality/voice, none for trials).", place_feature="onboarding-not-sure-yet-and-trial-journeys")
R(W, "write", "Typed answer -> readback chips (Confirm / Change)", ("riffs/onboarding/v4/Talk.tsx", r"onSubmit"), OBGUIDE, note="POST /guide {step,text} returns mode readback|options_only|form_only; supports goals, sharpen, time only (GUIDE_STEPS); UI offers typing on every step.", extra="guide only for 3 of 8 steps", verdict="shape-gap", place_feature="onboarding-typed-or-spoken-answers-with-readback")
R(W, "write", "Side question during onboarding, then Back to the step", ("riffs/onboarding/v4/Talk.tsx", r"onSubmit"), OBASK, place_feature="onboarding-side-question-then-back-to-the-step", note="Route exists (bucketed dead) but no UI affordance is drawn for it yet (status: design todo).")
R(W, "write", "This term's courses + timetable slots, clash fixing", (OF, r"progAsk"), "PROPOSED seed timeslot table route", verdict="missing-route", place_feature="onboarding-this-term-s-courses-and-timetable")
R(W, "read", "Institute calendar: term dates, exams, holidays, day-load", (OF, r"face|termLabel"), "PROPOSED calendar route (T207, branch)", verdict="missing-route", place_feature="onboarding-institute-calendar-loads-itself")
R(W, "write", "Goal rapid-fire 3-8 questions, don't-know, no score", ("riffs/onboarding/v4/Diagnostic.tsx", r"pick\(o\)"), OBNEXT + " + " + OBANS, extra="sure/'guess' toggle (Answer.sure) not in CheckAnswer {item_id,response,dont_know,seconds}", verdict="shape-gap", note="Draft-stage checks route; after finish the same loop is engine2 rapid-fire (needs sid). UI queue is local BANK.", place_feature="onboarding-goal-rapid-fire-3-8-no-score")
R(W, "write", "Skip the check", (OF, r"checkSkip"), OBSKIP, place_feature="onboarding-goal-rapid-fire-3-8-no-score")
R(W, "write", "Time: weekly hours, session length, learn-by chips", (OB, r"export function Time"), OBPATCH, extra="tone, resources, modality, language (status.json 'needs') not in Time{hours_per_week, session_minutes, learn_by<=3}", verdict="shape-gap", place_feature="onboarding-time-and-learning-preferences")
R(W, "write", "Voice pick with live preview (onHear)", (OB, r"export function Voice"), OBPATCH + " + " + OBSAY, extra="Voice enum is 'one of the two'; UI VOICES list is longer", verdict="shape-gap", note="Preview = GET /onboarding/{id}/say (exists). Speech on/off, language, fallback live in POST /api/students/{sid}/speech (needs sid).", place_feature="onboarding-speech-voice-preview-and-fallback")
R(W, "write", "About-you optional line for the pass", (OF, r"aboutAsk"), MEMADD, extra="about (no draft step; only possible after finish as a memory write needing sid)", verdict="shape-gap", note="Pass 'about' line has no home in the draft schema.")
R(W, "read", "Fit band and honest choices per goal", (OF, r"checkDone"), FIT, miss="coverage, outside hours, alternatives, partial route (untyped; only band known from R-022)", verdict="shape-gap", place_feature="onboarding-fit-band-and-honest-choices")
R("unsure", "write", "When-then moment + 2-7 proof-day target + habit opt-in", ("mvp/Unsure.tsx", r"week.target === n"), HABIN, extra="moment, proof-day target 2-7 (opt-in carries only {on})", verdict="shape-gap", place_feature="onboarding-when-then-moment-weekly-target-habit-opt-in")
R(W, "read", "Earned-trail reveal + first plan inside the budget", (OF, r"finishAsk"), OBFIN, miss="trail with earned cards, budget check (finish returns reveal dict, untyped)", note="finish builds the profile and calls views.today for the first step; no 'earned cards' field known.", verdict="shape-gap", place_feature="onboarding-earned-trail-reveal-and-first-plan")
R(W, "write", "Finish: 'Go' creates the student", (OF, r"finishGo"), OBFIN, place_feature="onboarding-tap-path-draft-resume")
R(W, "read", "Resume where you left off / change an earlier answer", (OF, r"Edit: every answer"), OBGET, miss="source per answer (facts carry provenance 'you_said')", verdict="shape-gap", note="GET draft returns facts+next step; editing an answer = re-PATCH the step. UI replays its own log.", place_feature="onboarding-tap-path-draft-resume")
R(W, "write", "First Board lesson / Today warm-up recall after onboarding", (OF, r"finishAsk"), "PROPOSED first-lesson route (LOOP-28/29)", verdict="missing-route", place_feature="onboarding-first-lesson-and-today-warm-up")
R(W, "write", "Book the next session (ICS download)", ("mvp/TodayMore.tsx", r"onClick=\{book\}"), "NONE (client-built .ics)", verdict="ok", note="Local file, no backend needed.", place_feature="onboarding-book-the-next-session")
R(W, "write", "Ask-later + review/edit/forget what Plux remembers", (OF, r"aboutKept"), MEM + " + " + MEMED + " + " + MEMDEL, verdict="ok", note="Memory routes need sid (post-finish).", place_feature="onboarding-ask-later-and-what-plux-remembers")

# =============================== today (home) + today-* ===============================
R("today", "read", "Next step card: title, why, rule, minutes; 5/10/30 time chips; Why this + alternatives", ("riffs/today/v2/data.ts", r"export function stepFor"), TODAY, miss="step.rule ('Keeps a card from fading'), why-this text; step comes back as a block {minutes, items} not {title, why, rule, min}", extra="step.title/why/rule, alternatives[].why", verdict="shape-gap", note="`?minutes=` param covers the 5/10/30 chips. Block has topic/name/minutes/items, no rule label.", place_feature="today-next-step")
R("today", "read", "Header numbers: proofs this week, weekly ring, streak, points", ("riffs/today/v2/state.ts", r"export const proofs"), TODAY, miss="proof-days per eligible check, frozen days kept (progress has points/streak/heatmap)", verdict="shape-gap", place_feature="today-one-number")
R("today", "read", "Exam countdown in header ('not published' state)", ("riffs/plan/v1/data.ts", r"export const EXAMS"), WEEK + " + " + SEM, miss="verified exam dates; no exam date field known", verdict="shape-gap", place_feature="today-exam-countdown")
R("today", "write", "Set exam date by hand when not published (date input)", ("mvp/TodayMore.tsx", r'type="date"'), "PROPOSED PUT exam date (no route; levers kinds: study_time, credits, minor, offering, skill_score, goal)", verdict="missing-route", place_feature="today-exam-countdown")
R("today", "write", "Start step / finish step (Start, Done)", ("riffs/today/v2/state.ts", r"start\(\)"), SESS, extra="", note="POST /sessions {session, planned_minutes, topic, ended} records start and end; used by habits.", place_feature="today-next-step")
R("today", "read", "First recall question before Today opens ('Not now')", ("mvp/Today.tsx", r"FirstQuestion"), BLOCK, miss="a single-card 'recall' item; blocks are 5-minute task blocks", verdict="shape-gap", place_feature="today-first-recall")
R("today", "write", "Answer first recall", ("mvp/Today.tsx", r"onClick=\{done\}"), BANS, place_feature="today-first-recall")
R("today-deck", "read", "Daily deck: 3-5 cards of 9 kinds (step, recall, teach, recap, insider, quest, checkin, chocolate, warm) with q/options/right/source/due", ("riffs/today/v2/data.ts", r"export const DECK"), TODAY, miss="deck[] with kind, source, due, optional; today has step/alternatives/changes/readiness/reviews_due/outside only", extra="deck cards (kind, art, q, source, due)", verdict="shape-gap", note="No deck endpoint; reviews_due and outside are the nearest raw material.", place_feature="today-daily-deck-swipe")
R("today-deck", "write", "Answer a deck card (right/wrong/unsure) and swipe judgments (done/later)", ("riffs/today/v2/state.ts", r"answer\(card"), BANS, extra="unsure/'later' judgments, confidence (answers accept confidence)", verdict="shape-gap", place_feature="today-daily-deck-swipe")
R("today-deck", "write", "Teach-it-back text box (textarea, Skip)", ("mvp/Today.tsx", r"<textarea id=\{`tb-"), PLUX, extra="teach-back answer graded with feedback; no dedicated route", verdict="shape-gap", note="Only a chat turn could take it; there is no teach-back route.", place_feature="today-daily-deck-swipe")
R("today-deck", "write", "Save a deck mistake to Notebook", ("mvp/Today.tsx", r"saveDeckMistake\(card"), "PROPOSED POST /api/students/{sid}/notebook/blocks", verdict="missing-route", place_feature="notebook-capture")
R("today-todos", "read", "Proactive to-dos (<=3 from Plux + campus + outside + own): kind, path, source, where, when, check", ("riffs/today/v2/data.ts", r"export const TODOS"), NUDGES, miss="path, source, where, when, check, campus type (nudges: nine kinds, per R-125 'unverified')", extra="Todo.{path, source, where, when, check, q}", verdict="shape-gap", place_feature="today-proactive-to-dos")
R("today-todos", "write", "Accept / Skip a to-do with a reason (SKIP_WHY chips)", ("mvp/Today.tsx", r"skipTodo\(t\.id, r\)"), "POST /api/students/{sid}/nudges/{nid}/{status}", extra="skip reason", verdict="shape-gap", note="Status route exists (bucketed dead = nobody calls it); path has no body for a reason.", place_feature="today-proactive-to-dos")
R("today-todos", "write", "Add own to-do (text)", ("riffs/today/v2/state.ts", r"addOwn\(t"), "PROPOSED create personal to-do route", verdict="missing-route", note="No create-nudge route; own tasks would vanish on reload.", place_feature="today-proactive-to-dos")
R("today-todos", "write", "Prove a to-do with its check question", ("riffs/today/v2/data.ts", r"check: "), OUTC + " + " + OUTA, verdict="ok", note="Outside check route is per skill, to-do has a path not a skill id; map needed.", place_feature="today-proactive-to-dos")
R("today-coming", "write", "Outside step: tick done, record what you learned (input), 2-min check", ("mvp/OutsideStep.tsx", r"onSubmit"), OUT + " + " + OUTC + " + " + OUTA, extra="free-text 'what did you learn' (kept as memory)", verdict="shape-gap", note="Tick = POST outside {done}; note could go to POST /memory.")
R("today-changes", "read", "Change cards: tier applied/proposed, what, why, source", ("riffs/today/v2/data.ts", r"export const CHANGES"), TODAY + " + " + CHG + " + " + EXPL, miss="tier (applied/proposed) label; 'source' string", verdict="shape-gap", note="today.changes[] are change cards; explanation endpoint gives model words.", place_feature="today-today-layout")
R("today-changes", "write", "Approve / Not this (reason) / Undo / Keep on a change", ("mvp/ChangeCards.tsx", r"approve\(c\.id"), APPROVE + " + " + DECLINE + " + " + PUTBACK, miss="", extra="'Keep' (acknowledge an applied change) has no route; CHGFB gives verdict+reason", verdict="shape-gap", note="Undo of applied change = plan-log put-back; reasons map to decline {reason}.")
R("changes-tray", "read", "Tray list: what Plux changed or proposed today", ("mvp/ChangesTray.tsx", r"trayAccept\(it\)"), PROPS + " + " + HIST, place_feature="dock-changes-tray")
R("changes-tray", "write", "Accept / Decline / Undo / Redo", ("mvp/ChangesTray.tsx", r"trayRedo\(it\)"), APPROVE + " + " + DECLINE + " + " + PUTBACK, extra="Redo of an undo (no route)", verdict="shape-gap", place_feature="dock-changes-tray")
R("today-packs", "read", "Pack shelf: bronze/silver/gold charging on proof-days, contents on long press", ("riffs/today/v2/data.ts", r"PACKS"), "NONE (rewards rules T166 stream 5)", verdict="missing-route", miss="pack charge, contents", note="today.progress has points/streak/heatmap only.", place_feature="today-packs")
R("today-packs", "write", "Open a pack (tap/hold)", ("mvp/TodayMore.tsx", r"onClick=\{open\}"), "PROPOSED POST open-pack", verdict="missing-route", place_feature="today-packs")
R("today-week", "read", "Week reckoning: 7 days planned/proven/changed, one pattern", ("mvp/TodayMore.tsx", r"Reckoning"), HAB + " + " + PROG, miss="planned vs proven per day, changed list (habits gives patterns after opt-in)", verdict="shape-gap", place_feature="today-weekly-reckoning")
R("today-week", "write", "'Anything outside?' text + habit opt-in", ("mvp/TodayMore.tsx", r'id="r-out"'), HABIN + " + " + OUT, extra="free-text outside activity (no route for unnamed activity; outside/{skill} needs a skill id)", verdict="shape-gap", place_feature="today-weekly-reckoning")
R("today", "write", "Comeback: 'what got in the way?' (GOT_IN_WAY chips) -> smaller Today", ("riffs/today/v2/data.ts", r"GOT_IN_WAY"), "PROPOSED comeback reason route (or PLUX turn)", extra="reason chip and its effect (5-min steps for 7 days)", verdict="missing-route", place_feature="today-comeback")
R("today", "read", "Comeback state: days away, stamp, warm-up", ("riffs/today/v2/data.ts", r"comeback"), TODAY, miss="days_away (today has `day` clock only), warm card", verdict="shape-gap", place_feature="today-comeback")
R("today", "write", "'Slammed this week' weather: drop to 5 min, names what slips, Undo", ("mvp/TodayMore.tsx", r"Weather"), "POST /api/engine2/{sid}/levers/{kind} (study_time)", extra="slips list, undo", verdict="shape-gap", note="study_time lever returns a plan diff on a throwaway copy; applying it is not clear.", place_feature="today-campus-weather")
R("today", "read", "Continuity line after first question (sourced, consent-gated)", ("riffs/today/v2/data.ts", r"CONTINUITY"), "NONE (T155 after core gate)", verdict="missing-route", place_feature="today-continuity-lines")
R("today", "read", "Class recap + ICS booking, calendar week fit labels", ("riffs/plan/v1/data.ts", r"export const DAYS"), "BRANCH calendar contract (T206/T207)", verdict="missing-route", place_feature="today-calendar-and-week-fit")
R("today", "read", "Week wheel (other days' cards)", ("riffs/today/v2/data.ts", r"WEEK_CARDS"), WEEK, miss="per-day card kinds; week has blocks with items and day not known", verdict="shape-gap", place_feature="today-today-layout")
R("today-cards", "read", "Cards collection: proven cards newest-first, per-branch counts", ("mvp/CardsCollection.tsx", r"openSkillCard"), MODEL, miss="newest proof date per card; model has topics/state/proven", verdict="shape-gap")
R("open-card-pack", "write", "Open card pack / celebrate a proven card", ("mvp/holo/Pack.tsx", r"export"), "NONE (frontend moment over proof event)", verdict="ok", note="Animation over proven state; no write.")
R("proven-reveal", "read", "Proven reveal: level name and evidence line", ("mvp/ProvenReveal.tsx", r"celebrate"), LEVELS + " + " + EVID, miss="four proof words 'Not started/In progress/Shaky/Proven' (levels route gives engine level names)", verdict="shape-gap")
R("check-sheet", "read", "Test-out questions on 'I know this' / outside check", ("mvp/CheckSheet.tsx", r"export default function CheckSheet"), OUTC + " + " + LEVELS, miss="", note="Outside check yields attempt; 'I know this' test-out has no skill-claim route (needs claim -> check).", verdict="shape-gap", extra="'60 seconds to prove it' on a claimed card")
R("check-sheet", "write", "Answer test-out question", ("mvp/CheckSheet.tsx", r"onClick=\{next\}"), OUTA, verdict="ok")

# =============================== map (plan) ===============================
R("map", "read", "Trail top to bottom: stops with proof state, evidence line, needs, cup readiness", ("riffs/plan/v1/data.ts", r"export const STOPS"), MODEL + " + " + WEEK, miss="stop.needs (prerequisite edges), evidence line per stop (model has evidence list)", extra="Stop.{ev, why, needs, headStart, noCheck}", verdict="shape-gap", place_feature="plan-the-trail-top-to-bottom-cup")
R("map", "read", "Week view: sessions by day with kind, minutes, clash, busy labels", ("riffs/plan/v1/Week.tsx", r"onClick=\{open\}"), WEEK, miss="per-day slot, session kind (review/practice/new/revision), clash, event/exam/holiday labels", extra="Day.{label, busy, clash}, Sess.at", verdict="shape-gap", note="plan/week returns blocks[]{minutes,items} with no day assignment.", place_feature="plan-course-topic-week")
R("map", "write", "Move a clashing session to Sun 11 am (Week 'Move to')", ("riffs/plan/v1/Week.tsx", r"onClick=\{move\}"), "PROPOSED session reschedule (nearest: POST /api/engine2/{sid}/levers/{kind}, no matching kind)", verdict="missing-route", extra="move-session lever (KINDS: study_time, credits, minor, offering, skill_score, goal)", note="No session reschedule route.", place_feature="plan-trail-extras")
R("map", "read", "Semester view: courses with topics, exam flags, registration, electives", ("riffs/plan/v1/Semester.tsx", r"onClick=\{r\.open\}"), SEM, miss="exam dates, registration opens/eligible/outside, topics-per-course with week position", extra="Course.topics[].week, Exam.when", verdict="shape-gap", place_feature="plan-registration-rules")
R("map", "write", "Pick a department elective (radiogroup)", ("riffs/plan/v1/Semester.tsx", r'role="radiogroup"'), "POST /api/engine2/{sid}/levers/{kind}", extra="elective choice (lever 'offering' takes course+value; credits/minor return 503)", verdict="shape-gap", place_feature="plan-registration-rules")
R("map", "read", "Degree view: terms done/now/ahead, SPI, credits, CPI runway", ("riffs/plan/v1/data.ts", r"export const TERMS"), SEM, miss="per-term SPI and credits, RECORD.{cpi, done, total}; student_card has cgpa", extra="TERMS[].spi", verdict="shape-gap", place_feature="plan-cpi-runway")
R("map", "write", "Enter/Change CGPA, credits done, target CPI (inputs)", ("riffs/plan/v1/Sheets.tsx", r'aria-label="Your CGPA"'), PROFILE, extra="credits done, target CPI (profile takes grades, credit_headroom, not_together, cgpa, hours_per_week)", verdict="shape-gap", note="CGPA saves; target CPI and credits-done have no field.", place_feature="plan-cpi-runway")
R("map", "write", "Letter to future me at the cup (textarea, Save)", ("riffs/plan/v1/Degree.tsx", r"<textarea"), MEMADD, verdict="shape-gap", extra="letter/note-to-self as goal-start line (R-207); no dedicated field", note="Could be a memory type; no spec.", place_feature="plan-deep-goal-maps")
R("map", "write", "Set lead goal / add goal / pause goal (Goals sheet)", ("riffs/plan/v1/Sheets.tsx", r"act\.lead\(to\.id\)"), GOAL, extra="lead vs exploring vs paused roles, multiple goals (POST /goal takes one goal_id)", verdict="shape-gap", place_feature="plan-degree-skills-fork")
R("map", "read", "Goals list with interest vs evidence, fit band, forecast", ("riffs/plan/v1/data.ts", r"export const GOALS"), GOALS + " + " + FIT, miss="interest (Curious/Keen/Committed), forecast ready%/likely range", extra="Goal.{interest, interestWhy, coverage}, FORECAST", verdict="shape-gap")
R("map", "write", "Goal switch rehearsal: preview carry-over, time cost; Yes make it lead", ("riffs/plan/v1/Sheets.tsx", r"make\b"), PLUX + " + " + GOAL, extra="rehearse_switch result (adds, drops, courses, hours)", verdict="shape-gap", note="Rehearsal is a plux turn tool per status; 'make lead' = POST /goal.", place_feature="plan-goal-switch-rehearsal")
R("map", "write", "Probe sprint: predict then answer 3 checks for a new goal", ("riffs/plan/v1/Sheets.tsx", r"plan\.probe\[k\.id\]"), "PROPOSED probe-sprint route", verdict="missing-route", place_feature="plan-degree-skills-fork")
R("map", "write", "Fork screen: commit / lead+side / explore / stash (CHOICES)", ("mvp/ForkScreen.tsx", r"choose\(c\.id, e\)"), OPTC, extra="choice ids commit/lead/explore/stash (backend choice string is free-form; value set unknown)", verdict="shape-gap", note="options/choose is bucketed dead (no caller) but is exactly this action.")
R("fork", "read", "Two journeys side by side: trend, hours pull, taps, pace, forecast range", ("mvp/ForkScreen.tsx", r"const JOURNEYS"), OPTS, miss="trend, pull %, forecast lo-hi, shared skills count", extra="JOURNEYS.{trend, pull, taps, pace}", verdict="shape-gap")
R("fork", "write", "Pick which journey leads (radio)", ("mvp/ForkScreen.tsx", r"setLead\(r\.id\)"), GOAL, verdict="ok")
R("map", "write", "Decline / Accept a plan proposal (timed sets on Thursdays)", ("riffs/plan/v1/Sheets.tsx", r"plan\.proposal = 'accepted'"), APPROVE + " + " + DECLINE, verdict="ok")
R("map", "write", "Put it back / Object with reason on a plan version", ("riffs/plan/v1/Sheets.tsx", r"onClick=\{putBack\}"), PUTBACK + " + " + OBJECT, note="REASONS chips map to object {note}.", verdict="ok", place_feature="plan-change-cards")
R("map", "read", "Plan history: versions with when, why, by, source, moved[]", ("riffs/plan/v1/data.ts", r"VERSIONS"), PLANLOG + " + " + HIST, miss="by (You/Plux), source, moved[] kinds", verdict="shape-gap", place_feature="plan-trail-extras")
R("map", "write", "Add a skipped skill back onto the plan", ("riffs/plan/v1/Degree.tsx", r"add\(s\.id, s\.t\)"), "PROPOSED add-back (nearest: POST /api/engine2/{sid}/levers/{kind}, no matching kind)", verdict="missing-route", extra="add-back lever (none in KINDS)", note="Also Plan 'Put it back' on Today.tsx. Undo has no counterpart either.")
R("map", "read", "Exam view 'what this paper asks': topics by count, years, official link, mock button", ("riffs/plan/v1/Sheets.tsx", r"RailX label=\"Which exam\""), PASTP, miss="count per topic/years, official link and licence, eligible flag (route is per skill_id, UI view is per paper)", verdict="shape-gap", place_feature="plan-exam-view-what-this-paper-asks")
R("map", "read", "Mock forms by level band, goal-specific", ("riffs/plan/v1/Sheets.tsx", r"timed mock of this paper"), MOCK + " + " + GATEL + " + " + QL, miss="band suppression for no eligible items", verdict="shape-gap", place_feature="plan-mock-forms-by-level-band")
R("map", "read", "Registration rules with dates, eligibility, outside steps", ("riffs/plan/v1/data.ts", r"REGISTRATION"), "BRANCH wbs/5.16-t199-real-rules (planner rules)", verdict="missing-route", place_feature="plan-registration-rules")
R("map", "read", "New course lands: mapped tags/links, affected plans", ("riffs/plan/v1/Sheets.tsx", r"COURSE_ADDED"), "NONE student-side (admin: /api/admin/course-changes)", verdict="missing-route", note="Student sees the result as a change card; the data would come via history/changes.", place_feature="plan-new-course-lands")
R("map", "read", "Deep goal maps, sourced citations and licences", ("riffs/plan/v1/data.ts", r"export const DEEP"), "NONE (sample content; sources API T222)", verdict="missing-route", place_feature="plan-external-citations-and-licence")
R("map", "read", "Catalogue source link per step", ("riffs/plan/v1/Sheets.tsx", r"Open the card"), "PROPOSED sources API (T222)", verdict="missing-route", place_feature="plan-catalogue-source-links")
R("map", "read", "Plan nodes/cards with four proof words and evidence", ("riffs/plan/v1/Sheets.tsx", r"RailX label=\"Show cards\""), MODEL + " + " + EVID + " + " + LEVELS, miss="", verdict="ok", place_feature="plan-plan-nodes-and-cards-with-levels", note="model.topics[].state + evidence list cover it; four-word mapping is a UI table (PROOF_WORD).")
R("plan-trail", "read", "Trail path/spine variants, cup fills with readiness, fun facts", ("mvp/Trail.tsx", r"b-cup-btn"), MODEL, miss="", verdict="ok", note="model.readiness/proven/practising feed the cup; forecast range is separate (FORECAST).")
R("map", "read", "Past weeks with outcome per task", ("riffs/plan/v1/Today.tsx", r"Put it back"), PAST, miss="", verdict="ok", note="Skip list 'Put it back' reads missed tasks from plan/past.")

# =============================== you ===============================
R("you", "read", "What Plux thinks you know: card, proof word, evidence line, why", ("mvp/you.ts", r"export interface Belief"), MODEL + " + " + EVID, miss="age of evidence per card ('2 passes, last 18 days ago'); evidence rows give day, score, attempts", verdict="shape-gap", place_feature="you-what-plux-thinks-you-know")
R("you", "write", "'60 seconds to prove it?' on a claimed card", ("mvp/YouMore.tsx", r"60 seconds to prove it"), OUTC + " + " + OUTA, verdict="shape-gap", extra="skill claim check (outside/{skill}/check is for outside steps)", place_feature="you-what-plux-thinks-you-know")
R("you", "write", "'That's wrong' dispute of a belief (text, objection)", ("mvp/YouMore.tsx", r"onClick=\{dispute\}"), "PROPOSED objection/dispute route", verdict="missing-route", extra="objection text; record('objections') local only", note="Closest: POST /api/admin/edit/score (admin) or levers skill_score; nothing student-side.", place_feature="you-what-plux-thinks-you-know")
R("you", "read", "'What I've noticed' observations list", ("mvp/YouMore.tsx", r'data-req="YOU-03"'), HAB, miss="observation id/from; habits returns rolled-up patterns after opt-in only", verdict="shape-gap")
R("you", "write", "Correct / dismiss an observation", ("mvp/YouMore.tsx", r"setGone"), "PROPOSED observation feedback route", verdict="missing-route")
R("you", "read", "What Plux knows: memory rows by section (Goals, About you, How you like to learn, Coming up, This semester, Changed) with provenance", ("mvp/you.ts", r"export interface Kept"), MEM, miss="section (backend has type, name, description, body, status, origin, pinned, learned_day, expires_day); 'from' provenance line", extra="Kept.section, Kept.from", verdict="shape-gap", note="Section names are UI labels; memory.TYPES must map to them.", place_feature="you-what-plux-knows-memory")
R("you", "write", "Keep a proposed memory (Keep chip)", ("mvp/YouMore.tsx", r"keepRow\(r\.id\)"), MEMCONF, verdict="ok", place_feature="you-what-plux-knows-memory")
R("you", "write", "Edit a memory fact (inline input)", ("mvp/YouMore.tsx", r"Edit: \$\{r\.fact\}"), MEMED, verdict="ok", place_feature="you-what-plux-knows-memory")
R("you", "write", "Forget one memory / Forget everything (slide to confirm)", ("mvp/YouMore.tsx", r"forgetOne\(r\.id\)"), MEMDEL + " + " + MEMALL, verdict="ok", place_feature="you-what-plux-knows-memory")
R("you", "write", "Memory on/off switch", ("mvp/YouMore.tsx", r"label=\"Memory\""), MEMPAUSE, verdict="ok")
R("you", "write", "Pick-ups On/Fewer/Off (how often Plux asks)", ("mvp/you.ts", r"pickUps"), "NONE (3-state; memory/pause is boolean)", verdict="missing-route", extra="Fewer state", note="PickUps has 3 states; the only backend toggle is {on:bool}.")
R("you", "read", "Export my memory", ("mvp/YouMore.tsx", r"setConfirm\(true\)"), MEMEXP, verdict="no-ui-writer", note="Backend export exists (GET /memory/export); no export button is drawn in YouMore (the link at 370 is the forget-all confirm).", place_feature="you-what-plux-knows-memory")
R("you", "write", "Add a memory fact myself", ("mvp/YouMore.tsx", r"export"), MEMADD, verdict="no-ui-writer", note="POST /memory exists; no 'add something about me' control in You.")
R("you", "write", "Pin a memory", ("mvp/YouMore.tsx", r"export"), "POST /api/students/{sid}/memory/{memory_id}/pin", verdict="no-ui-writer", note="Backend pin route exists; no pin control.")
R("you", "read", "Sure-and-right and solo rate (counts, thresholds)", ("mvp/you.ts", r"export function reads"), PROG, miss="sure/total confidence calibration, alone/tried solo counts (progress has checks, passes, ability, belief)", extra="Reads.{sure, solo}", verdict="shape-gap", note="Needs confidence recorded on answers (answers accept confidence) and hints (hint route logs).", place_feature="you-sure-and-right-solo-rate")
R("you", "read", "Settings: model list + effort (Quick/Balanced/Deep)", ("mvp/you.ts", r"export const settings"), MODELS, miss="", verdict="ok", note="GET /api/models gives models and effort per R-046.", place_feature="you-settings")
R("you", "write", "Choose model / effort / language", ("mvp/YouMore.tsx", r"settings\.effort"), SPEECHP, extra="model and effort selection (no write route; /speech takes speech_lang only)", verdict="shape-gap", note="Language ok via speech_lang; effort/model would ride on each turn (plux/turn has no field for them).")
R("voice-pick", "read", "Voice list and picked voice", ("mvp/VoicePick.tsx", r"prefs\.voice"), SPEECH + " + " + MODELS, miss="voice list", verdict="shape-gap")
R("voice-pick", "write", "Pick a voice", ("mvp/VoicePick.tsx", r"prefs\.voice = v\.id"), SPEECHP, extra="voice id (speech takes voice_mode, speech_on, speech_lang, speech_light, voice_patience)", verdict="shape-gap")
R("you", "read", "Academic record term by term, credits, eligibility, CGPA runway", ("riffs/plan/v1/Sheets.tsx", r"RailX label=\"Target CPI\""), "BRANCH wbs/5.17-t198 GET /api/students/{sid}/record (not on base)", verdict="missing-route", place_feature="you-academic-record-term-by-term")
R("you", "write", "Edit record rows (course, credits, grade, result, backlog)", ("riffs/plan/v1/Sheets.tsx", r"terms"), "BRANCH wbs/5.17-t198 POST/PATCH record", verdict="missing-route", place_feature="you-academic-record-term-by-term")
R("you", "write", "Lighter week support, expiry, minimal support note", ("base/YouScreen.tsx", r"export"), "NONE (T202, no route)", verdict="missing-route", place_feature="you-lighter-week-support")
R("you", "read", "Support contacts and campus how-tos", ("base/YouScreen.tsx", r"export"), "GET /api/howtos", verdict="ok", note="howtos routes exist (bucketed dead) and fit; contacts are config.", place_feature="you-support-contacts-and-campus-how-tos")
R("rewards", "read", "Stamps, chalk tiers, shop items with price/limit, balance", ("mvp/economy.ts", r"export const SHOP"), "NONE (rewards rules T166 stream 5)", verdict="missing-route", miss="points ledger, owned items, stamps", place_feature="you-stamp-book-chalk-tiers-shop")
R("rewards", "write", "Buy shop item (hint, second look, pack, freeze, character, theme)", ("mvp/Rewards.tsx", r"buy\(item"), "PROPOSED POST shop/buy; hint cost via POST /api/items/{item_id}/hint", verdict="missing-route", note="Points exist in today.progress but there is no spend route.")

# =============================== board / lessons ===============================
BD = "base/LearnBoard.tsx"
R("board", "read", "Lesson content: chapters, nodes/edges scene, check-first question, ladder", ("base/lesson.ts", r"export const CHAPTERS"), BLOCK, miss="chapters with mins, scene commands (Board command runtime T170); block gives items only", extra="CHAPTERS, scene nodes/edges/slots", verdict="shape-gap", place_feature="board-lesson-player-and-stock-scenes")
R("board", "write", "Answer a lesson/check question", (BD, r"void b\.answer\(s\)"), BANS, extra="hint rung used, draft text answer", verdict="shape-gap", place_feature="board-check-first-then-the-lesson")
R("board", "write", "Hints 1-3 / Show me", (BD, r"b\.help\(1\)"), HINT, verdict="ok", note="rung param 1..3, matches the three buttons.")
R("board", "write", "Typed / spoken / photo question to Plux on the board (/btw, Send, Talk, Photo)", (BD, r"aria-label=\"Send\""), PROFS + " + " + PLUX, extra="photo of working (no upload route), page context", verdict="shape-gap", place_feature="board-live-drawing-and-element-questions")
R("board", "write", "Flag this (question wrong)", (BD, r"S\.flagOpen = true"), FLAG, verdict="ok")
R("board", "write", "Save a board line / side-question answer to Notebook", (BD, r"saveLine\(`board-"), "PROPOSED POST /api/students/{sid}/notebook/blocks", verdict="missing-route", note="Side-answer save has ASIDE route but that is thread-only.", place_feature="notebook-capture")
R("board", "write", "Save scene to Notebook at lesson end", (BD, r"saveScene\(card"), "PROPOSED POST /api/students/{sid}/notebook/blocks", verdict="missing-route", place_feature="notebook-capture")
R("board", "write", "Mute / speaking speed / voice", (BD, r"S\.muted = !S\.muted"), SPEECHP, verdict="shape-gap", extra="speed (no field in speech settings)")
R("board", "read", "Talk: speak to Plux, TTS reply", (BD, r"S\.listening"), "PROPOSED POST /api/plux/voice/stt + /tts (contract 3.1)", verdict="missing-route", note="Base has GET speech/tts and say; no stt route.", place_feature="dock-voice-states")
R("board", "read", "Generated lesson states (named loading steps, repair, verified)", (BD, r"Picking 10 questions"), "NONE (Board command runtime T170)", verdict="missing-route", place_feature="board-generated-lesson-states")
R("board", "read", "Level-up moment stamps", (BD, r"export|level"), LEVELS, verdict="ok", place_feature="board-level-up-moment-stamps")
R("board", "write", "Plux gets quieter / Catch it correction", (BD, r"(?i)catch"), "NONE (no route)", verdict="missing-route", place_feature="board-plux-gets-quieter-catch-it")
R("board", "read", "Source chips + notebook pane citations", (BD, r"cite|source"), "POST /api/ground", miss="page/segment link target (grounding returns passages; sources API T222 proposed)", verdict="shape-gap", place_feature="board-source-chips-and-notebook-pane")

# =============================== notebook ===============================
NB = "riffs/notebook/v1/store.ts"
R("notebook", "read", "Notebook shelf and blocks filed by skill in syllabus order (course/goal/mix), mastery per skill", ("riffs/notebook/v1/data.ts", r"export const BOOKS"), "PROPOSED GET /api/students/{sid}/notebook", verdict="missing-route", miss="all (no notebook route on base)", extra="Blk.{kind,src,skill,home,by,text,from,cite,scene,yours,right,options,answer,due,fresh}; Book.{kind,order,of,exam}", note="no-route-yet.tsv: notebook save/versions 'none yet'; branch wbs/5.31-t167 has it.", place_feature="notebook-course-notebook-slice-a")
R("notebook", "write", "Add a typed line (quick capture form: 'Add your own line')", ("riffs/notebook/v1/Notebook.tsx", r'className="nbr-capture"'), "PROPOSED POST /api/students/{sid}/notebook/blocks (T167 branch POST /notebook)", verdict="missing-route", note="Saved only to localStorage key riff-notebook-v1; lost on a new device and never visible to Plux. This is the headline 'would not persist' case.", place_feature="notebook-capture")
R("notebook", "write", "Remove a block (Undo toast / uncapture)", (NB, r"function remove"), "PROPOSED DELETE /api/students/{sid}/notebook/blocks/{id}", verdict="missing-route", place_feature="notebook-capture")
R("notebook", "write", "Receive saved item from Board/deck/mock/btw (receive)", (NB, r"export function receive"), "PROPOSED POST /api/students/{sid}/notebook/blocks (idempotent on src)", verdict="missing-route", place_feature="notebook-capture")
R("notebook", "read", "Plux's edit proposals as a diff (pieces cut/add), why, target", (NB, r"export function accept"), PROPS, miss="diff pieces, target block id; proposals have {id, kind, payload, reason}; 'notebook kind unverified' per map.tsv R-182", extra="Proposal.{target, pieces[], why}", verdict="shape-gap", place_feature="notebook-plux-s-edits-as-a-diff")
R("notebook", "write", "Accept / Edit-then-accept / Decline a proposal", (NB, r"export function accept"), APPROVE + " + " + DECLINE, extra="edited text on accept (approve has no body)", verdict="shape-gap", place_feature="notebook-plux-s-edits-as-a-diff")
R("notebook", "write", "Revert an accepted proposal (Undo)", (NB, r"export function revert"), "PROPOSED notebook version restore", verdict="missing-route", place_feature="notebook-history")
R("notebook", "read", "History: versions n, what, who, when", (NB, r"VERSIONS|versions:"), "PROPOSED GET /api/students/{sid}/notebook/{block_id}/versions (T167 branch)", verdict="missing-route", place_feature="notebook-history")
R("notebook", "write", "Restore an earlier version", (NB, r"export function restore"), "PROPOSED POST notebook version restore", verdict="missing-route", place_feature="notebook-history")
R("notebook", "write", "Make me notes: draft cited lines, Accept / Decline", (NB, r"export function makeNotes"), "BRANCH POST /api/students/{sid}/notebook/make-notes (T221, branch 6.17)", verdict="missing-route", place_feature="notebook-make-me-notes-cheat-sheet")
R("notebook", "write", "Make a mix notebook of 2+ courses/goals", (NB, r"export function makeMix"), "PROPOSED notebook membership route", verdict="missing-route")
R("notebook", "read", "Cited source blocks, learn-this teaching sources", ("riffs/notebook/v1/data.ts", r"export const NOTES"), "BRANCH GET /api/items/{item_id}/teaching-sources + /api/skills/{skill_id}/passage (T221/T222)", verdict="missing-route", place_feature="notebook-cited-source-blocks")
R("notebook", "read", "One-page export / download for course, goal or mix", ("mvp/NotebookMore.tsx", r"export"), "NONE (no export route; local export uses blocks, mastery, past-paper patterns)", verdict="missing-route", miss="needs notebook blocks first", place_feature="notebook-one-page")
R("notebook", "write", "Student note uploads (consent, photo review)", ("mvp/NotebookMore.tsx", r"export"), "BRANCH wbs/5.38-t175 (gated experiment)", verdict="missing-route", place_feature="notebook-student-note-uploads")
R("notebook", "read", "Notebook search (skill/course/source filters)", ("riffs/notebook/v1/Notebook.tsx", r"search|Search"), "NONE (agent search_notes searches teaching material only)", verdict="missing-route", place_feature="notebook-search")
R("notebook", "write", "Share practice (opt-in submission)", ("mvp/NotebookMore.tsx", r"export"), "NONE (contract unverified)", verdict="missing-route", place_feature="notebook-share-practice")
R("notebook", "read", "Practice vs proof boundary on saved items (re-ask saved question)", (NB, r"due|fresh"), BANS, verdict="shape-gap", extra="saved-item exclusion from proof (evidence guard on branch)", place_feature="notebook-practice-proof-boundary")

# =============================== arena ===============================
AR = "mvp/ArenaScreen.tsx"
R("arena", "read", "Arena home: rooms by goal, offer first/also/ask, minutes, past results", ("mvp/arena.ts", r"export const ROOMS"), "PROPOSED GET /api/students/{sid}/arena/rooms", verdict="missing-route", extra="Room.{kind, role, brief, chips, offer, mins}; arena.results[]", note="no-route-yet.tsv: rooms and reports have no route; mock routes only for GATE and Quant.", place_feature="arena-arena-home")
R("arena", "read", "Timed mock: questions, options, window, minutes", ("mvp/arena.ts", r"export const MOCK"), MOCK + " + " + GATEF + " + " + QF, miss="options text, why, source per question may be in items; 'locked Notebook' preview", verdict="shape-gap", place_feature="arena-timed-mock")
R("arena", "write", "Answer mock questions, flag, submit", (AR, r"onClick=\{submit\}"), MOCKA + " + " + GATEP + " + " + GATEX, extra="flagged[] (no field)", verdict="shape-gap", place_feature="arena-timed-mock")
R("arena", "write", "Save mock mistake to Notebook", (AR, r"saveMistake\(x"), "PROPOSED POST /api/students/{sid}/notebook/blocks", verdict="missing-route", place_feature="notebook-capture")
R("arena", "write", "Propose a sprint from mock result (proposeSprint)", (AR, r"proposeSprint"), PROPS, verdict="shape-gap", extra="client-created proposal (proposals are server-created; no create route)")
R("arena", "write", "Practice: answer, 3 hint rungs, free source labels", (AR, r"setRung\(i \+ 1\)"), HINT + " + " + BANS, verdict="ok", place_feature="arena-practice-hints")
R("arena", "write", "Interview / role-play / viva room: talk or type turns, cap 12 turns/15 min, End", (AR, r"onClick=\{grade\}"), PLUX, extra="role-play session state, persistent End (plux/turn has `end`), rubric report", verdict="shape-gap", place_feature="arena-role-play-viva-answer-writing-teach-back")
R("arena", "write", "Hold-to-talk voice answer", (AR, r"Hold the key"), "PROPOSED POST /api/plux/voice/stt", verdict="missing-route", place_feature="arena-voice-mock-interview")
R("arena", "read", "Format report: criteria, redline, replay, next rep, level, state done/grading/split", ("mvp/arena.ts", r"export const CRITERIA"), "PROPOSED GET arena report (Phase L.4 open_marks.py)", verdict="missing-route", place_feature="arena-format-reports")
R("arena", "read", "Quant mock + interview, market-making P&L, proof pad", ("mvp/arena.ts", r"export const ROOMS"), QL + " + " + QF + " + " + QA, miss="market P&L/spread/inventory, proof tasks (partial: quant mock served; families unverified)", verdict="shape-gap", place_feature="arena-quant-mock-and-interview")
R("arena", "read", "Teaching sources + figure holds per graded item, Learn this", (AR, r"source"), "BRANCH GET /api/items/{item_id}/teaching-sources (T216/T221)", verdict="missing-route", place_feature="arena-teaching-sources-and-figure-holds")
R("arena-studio-room", "write", "Studio game M21: 80-in-8 sprint, ghost, result line", ("mvp/StudioRooms.tsx", r"onClick=\{\(\) => setPhase\('live'\)\}"), "PROPOSED arena studio attempt route", verdict="missing-route", note="addResult()/collect() mutate local proxy only.", place_feature="arena-timed-set-ghost-run-chocolate-problem")
R("arena-studio-room", "write", "Studio sheet M16 (numbers + 'where it comes from' text), canvas M12, pad M7 (textarea answer)", ("mvp/StudioRooms.tsx", r"<textarea ref=\{box\}"), "PROPOSED studio submit + grading route (Phase L.4)", verdict="missing-route", extra="typed values, why text, answer text, ink choice", place_feature="arena-studio-canvas-pad-sheet-talk-game")
R("arena-studio-room", "write", "Redo / save report card", ("mvp/StudioRooms.tsx", r"onSave\(\)"), "PROPOSED arena result save", verdict="missing-route", place_feature="arena-format-reports")

# =============================== dock (agent) ===============================
DK = "mvp/DockReply.tsx"
R("dock", "write", "Dock ask: typed text, suggestions, Talk, Snap", ("mvp/dock.ts", r"export const dock"), PLUX, extra="daily cap and model state; client uses DAILY_ASKS=40 locally", verdict="ok", note="plux/turn takes student_id, text, session_id, lane, page, end, off_record.", place_feature="dock-dock")
R("dock", "read", "Reply streams sentence by sentence; tool card lands last; receipts + sources", (DK, r"streams|sentence"), PROFS, miss="tool-event stream shape (response untyped SSE); sources links per cited passage", verdict="shape-gap", place_feature="dock-tool-receipts-and-sources")
R("dock", "read", "Blocked request names its rule + nearest option (R-011); fallbacks (slow/down/cap)", (DK, r"blocked"), PLUX, miss="blocked {rule, nearest}; fallback states (R-012 'fallback not on base')", verdict="shape-gap", place_feature="dock-dock-fallbacks")
R("dock", "write", "Approve / Not this on a change proposed in a reply", (DK, r"approve\(r\.change\.id\)"), APPROVE + " + " + DECLINE, verdict="ok")
R("dock", "write", "Undo a capture ('filed under X')", (DK, r"uncapture\(t\.block\)"), "PROPOSED DELETE notebook block", verdict="missing-route", note="Capture itself (dock.ts captureText -> notebook) has no write route.", place_feature="notebook-capture")
R("dock", "write", "Keep this /btw side answer", ("mvp/DockMore.tsx", r"saveLine\(src"), ASIDE, verdict="ok", note="Aside save route exists (thread asides) but the UI saves to the notebook; routes differ (thread vs notebook).", place_feature="dock-side-questions")
R("dock", "write", "Off the record toggle / keep this", ("mvp/dock.ts", r"export"), PLUX, extra="off_record flag exists on turn; keep-this has no field", verdict="ok", place_feature="dock-off-the-record-keep-this-abuse-and-distress-lines")
R("dock", "write", "Just talk full screen (voice orb), voice states, spoken-up-to", ("agent/VoiceRoom.tsx", r"export function VoiceOrb"), SPEECHP + " + POST /api/students/{sid}/speech/spoken-upto + " + "POST /api/students/{sid}/voice/pending/{pid}/confirm", extra="stt (no route); tts via GET /api/speech/tts exists", verdict="shape-gap", place_feature="dock-voice-states")
R("dock", "read", "Student context used for the active turn", ("mvp/dock.ts", r"Subject"), PLUX, miss="context used (turn trace has `context`, response untyped)", verdict="shape-gap", place_feature="dock-student-context")
R("dock", "read", "Conversation threads / history", ("agent/AgentSidebar.tsx", r"export"), THR, verdict="ok", note="GET threads + GET /api/threads/{tid}.")

# =============================== studio / todo / dev (design surfaces) ===============================
R("studio", "read", "Studio plan: pages and features from status.json (design/wiring)", ("studio/StudioScreen.tsx", r"status"), "NONE (static frontend/src/studio/status.json)", verdict="ok", note="Design checklist file, refreshed by a Codex lane; no backend need.")
R("todo", "read", "Briefs per feature (#todo/<id>) from status.json", ("studio/TodoScreen.tsx", r"status"), "NONE (static JSON)", verdict="ok")
R("cards-review", "read", "Card art in each proof state (dev)", ("mvp/CardsReview.tsx", r"export"), "NONE (dev surface)", verdict="ok")
R("dev", "read", "Card art / holo dev screen", ("mvp/holo/DevScreen.tsx", r"export"), "NONE (dev surface)", verdict="ok")
R("lessons", "read", "Alias of board (#lessons)", ("scenes/LessonsScreen.tsx", r"LearnBoard"), "NONE (alias; see board rows)", verdict="ok")

# =============================== admin ===============================
AD = "mvp/AdminScreen.tsx"
R("admin", "read", "Students and clock: list, attention, funnel, twins, cost", (AD, r"STUDENTS"), "GET /api/admin/students", verdict="ok", note="Also admin/attention, /funnel (onboarding), /cost, /twins.", place_feature="admin-admin-console")
R("admin", "write", "Time machine: advance days, Jump to semester end", (AD, r"SEM_END"), CLOCK + " + POST /api/admin/journey/{sid}/fast-forward", verdict="ok", place_feature="admin-admin-console")
R("admin", "write", "Inject event buttons (EVENTS) into selected student", (AD, r"fire\(e\)"), "POST /api/admin/live/{sid}", extra="event kinds exam/course change/skip (live takes weeks, pattern)", verdict="shape-gap", note="Closest route runs a simulated pattern; named events have no route.")
R("admin", "read", "Judge presets: run preset, before/after plan diff, lever suite", ("mvp/AdminParts.tsx", r"run\(p\.id\)"), "GET /api/admin/time/presets + GET /api/admin/lab/plan-diff", verdict="ok", place_feature="admin-course-processing-and-replan")
R("admin", "write", "Send preset change to the student (send)", ("mvp/AdminParts.tsx", r"onClick=\{send\}"), "PATCH /api/admin/edit/student/{sid} + POST /api/engine2/{sid}/levers/{kind}", verdict="ok")
R("admin", "read", "Catalogue: courses table (code, title, credits, sem, feeds), plans using course", (AD, r"const CATALOGUE"), "GET /api/admin/lookup/courses + GET /api/admin/course-changes", miss="feeds (course to skills) and plansUsing", verdict="shape-gap", place_feature="admin-sourced-academic-rules-and-gaps")
R("admin", "write", "Edit a course: credits and semester, then recheck cap", (AD, r"function save"), "PATCH /api/admin/edit/course/{code} + POST /api/admin/course-changes/preview + POST /api/admin/course-changes/apply", extra="sem and feeds editable in UI; CourseEdit has only name, credits", verdict="shape-gap", place_feature="admin-course-processing-and-replan")
R("admin", "write", "Reset to seed (confirm)", (AD, r"resetAll\(\)"), "POST /api/admin/reset", verdict="ok", place_feature="admin-reset-to-seed")
R("admin", "read", "Eval lab: held-out aggregates, baselines, kappa, review queue", ("mvp/AdminParts.tsx", r"EVL-01"), "GET /api/admin/checks + GET /api/admin/lab/calls", miss="dated held-out aggregates, baselines, kappa (proposed /api/admin/evals/runs)", verdict="shape-gap", place_feature="admin-eval-lab")
R("admin", "write", "Review queue: 'Add as a case' / 'Not a failure'", ("mvp/AdminParts.tsx", r"decide\(q\.id, 'added'\)"), "PROPOSED verdict write-back (T208)", verdict="missing-route", place_feature="admin-eval-cases-human-labels")
R("admin", "write", "Bank: filter by trust, figure-only; coverage", ("mvp/AdminParts.tsx", r"setTrust"), "GET /api/admin/coverage + GET /api/admin/lookup/questions + PATCH /api/admin/edit/question/{qid}", verdict="ok", place_feature="admin-readiness-and-measured-outcomes")
R("admin", "write", "Human review queues, reviewer sign-off, held keys, figure-crop review", ("mvp/AdminParts.tsx", r"export"), "BRANCH T196/T208/T230/T231 (not on base)", verdict="missing-route", place_feature="admin-human-review-eight-queues")
R("admin", "read", "Grades-shape-plan simulation and edit student record", (AD, r"export"), "PATCH /api/admin/edit/student/{sid} + BRANCH record routes", verdict="shape-gap", extra="term-by-term record edit", place_feature="admin-edit-student-record")

# =============================== extra status.json features without a screen element yet ===============================
R("dock", "read", "Gender-neutral Hindi/Hinglish language", ("mvp/dock.ts", r"export"), "NONE (T235 open)", verdict="missing-route", place_feature="dock-gender-neutral-language")
R("today", "read", "Pull-to-plan gesture", ("base/navPull.ts", r"export"), "NONE (frontend navigation)", verdict="ok", place_feature="today-pull-to-plan")

json.dump(ROWS, open(RAW + "intended-wiring.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)

# ---------------- reverse lists ----------------
used = set()
for r in ROWS:
    for p in [x.strip() for x in r["intended_route"].split("+")]:
        # strip trailing annotations
        for k in OPS:
            if p == k or p.startswith(k + " "):
                used.add(k)
used_extra = {
    "POST /api/students/{sid}/speech/spoken-upto", "POST /api/students/{sid}/voice/pending/{pid}/confirm",
    "POST /api/students/{sid}/memory/{memory_id}/pin", "GET /api/students/{sid}/nudges", "POST /api/students/{sid}/nudges/{nid}/{status}",
    "GET /api/howtos", "POST /api/admin/live/{sid}", "GET /api/admin/students", "POST /api/admin/journey/{sid}/fast-forward",
}
used_extra |= {"POST /api/students/{sid}/mock/gate/{form_id}", "POST /api/students/{sid}/mock/quant/{form_id}"}
used |= used_extra
REASON = {
    "POST /api/onboarding/{draft_id}/guide": "In the intended UI (readback chips) but only drawn for onboarding typed answers; bucket says dead.",
    "GET /api/students/{sid}/threads": "Dock/Talk history list is wired in intent (agent sidebar).",
}
back = []
for k, v in buckets.items():
    if v["bucket"] != "user":
        continue
    if k in used:
        continue
    back.append({"route": k, "bucket": v["bucket"], "rids": v.get("rids", []), "opId": v.get("opId"), "reason": ""})
HINTS = {
    "GET /api/onboarding/{draft_id}/say": "Voice preview is drawn on the Voice card; counted used if matched. If listed: no screen reads say-lines.",
    "POST /api/students/{sid}/habits/opt-in": "Habit opt-in exists; UI toggle drawn on onboarding when-then and Today weekly reckoning (matched).",
    "GET /api/students/{sid}/ready-next": "Strength 'ready next' list; no screen shows what is ready to learn next. Candidate: Today alternatives / Plan next stops.",
    "POST /api/students/{sid}/changes/{version}/feedback": "Verdict+reason feedback on a change card; Change cards drawn use Approve/Not this (decline) instead. Candidate: a thumbs on applied changes.",
    "POST /api/students/{sid}/reject-course": "Student rejects a course the engine placed; no Plan control to say 'I am not taking this course'.",
    "GET /api/students/{sid}/progress": "Progress bar parts (checks, passes, ability_needed, next_review_day); no 'progress toward proof' meter on a card or You.",
    "GET /api/students/{sid}/conversation": "Flat conversation log; superseded by threads; no screen.",
    "POST /api/students/{sid}/threads": "Create a thread; the dock would create implicitly via plux/turn thread_id; no explicit new-conversation control.",
    "GET /api/threads/{tid}": "Thread read for pick-up; sidebar draws recent chats but intent not explicit.",
    "POST /api/threads/{tid}/close": "Close a thread; no 'end conversation' control.",
    "GET /api/students/{sid}/plan-log": "Plan log (used by Plan history rows).",
    "POST /api/sim/{sid}/week": "Simulated week for demos; admin-only in spirit, bucketed user.",
    "GET /api/speech/config": "Speech capability probe; needed to show speech-off/fallback states (VOX-06).",
    "GET /api/students/{sid}/speech/tts": "TTS audio per student; Plux voice playback would call it (Board mute/speed).",
    "GET /api/speech/tts": "TTS audio; same as above.",
    "GET /api/students/{sid}/speech/say": "Say-lines; no screen reads.",
    "GET /api/speech/say": "Say-lines; no screen reads.",
    "GET /api/students/{sid}/speech": "Read speech settings; Voice picker and You settings would read it.",
    "GET /api/students/{sid}/plan/semester": "Plan semester (used).",
    "GET /api/students/{sid}/plan/past": "Past weeks (used).",
    "GET /api/engine2/{sid}/state": "Engine state incl. calibration; no screen (admin/eval only). R-247/R-250.",
    "GET /api/engine2/{sid}/next": "Shadow picker; would back Today next-step. Tagged shadow so intentionally not wired.",
    "GET /api/engine2/{sid}/plan-or-blocked": "Current plan or blocked first step; would back the 'no plan yet' state on Plan/Today. No screen draws it.",
    "POST /api/engine2/{sid}/levers/{kind}": "Lever apply (study_time, credits, minor, offering, skill_score, goal) on throwaway copy; admin presets use it, student Plan edits (hours, elective, add-back) would.",
    "POST /api/students/{sid}/profile": "Profile update (grades, cgpa, headroom, hours); only the Plan CGPA input maps, no You 'edit my hours/grades' form.",
    "POST /api/students/{sid}/sessions": "Session start/end log; Start/Finish step maps to it.",
    "POST /api/items/{item_id}/flag": "Flag a question (Board flag maps).",
    "POST /api/ground": "Grounding passages; source chips map.",
    "GET /api/ground/events": "Grounding fallback log; admin-ish, no screen.",
    "GET /api/students/{sid}/blocks/{topic}": "Task block (used by Board/deck).",
    "POST /api/students/{sid}/blocks/{topic}/answers": "Block answers (used).",
    "GET /api/students": "Student list; only a picker/landing 'open as student' needs it.",
    "GET /api/goals": "Goal list (Plan goals sheet maps).",
    "POST /api/professor/turn": "Legacy professor turn; the new UI targets plux/turn.",
    "POST /api/professor/turn/stream": "Streaming professor turn; the dock intends streaming (R-042).",
    "GET /api/students/{sid}/memory": "Memory list (used).",
    "GET /api/students/{sid}/model": "Model (used).",
    "POST /api/students/{sid}/outside/{skill}/check": "Outside check (used).",
    "POST /api/students/{sid}/outside/{skill}/check/answer": "Outside check answer (used).",
    "POST /api/students/{sid}/clock/advance": "Student clock advance; admin time machine, plus 'Skip a week' demo.",
}
HINTS.update({
 "POST /api/engine2/{sid}/rapid-fire/next": "Intended UI uses the draft-stage onboarding check/next; this is the same loop after finish. No post-onboarding 'retake the quick check' screen.",
 "POST /api/engine2/{sid}/rapid-fire/answer": "Same as rapid-fire/next: no post-onboarding retake UI.",
 "POST /api/students/{sid}/mock/gate/{form_id}": "Start-attempt route; matched to Arena mock Start. Listed only if unmatched.",
 "POST /api/students/{sid}/memory/{memory_id}/reject": "Dismissing a PROPOSED memory in You should call reject (UI currently calls forget on proposed rows); route exists, UI uses delete semantics.",
 "POST /api/students/{sid}/memory/{memory_id}/pin": "Pin: no pin control in You; candidate missing UI.",
 "POST /api/threads/{tid}/compact": "Thread compaction is backend housekeeping; no UI needed.",
 "POST /api/students/{sid}/voice/pending/{pid}/cancel": "Voice pending confirm is wired in the dock intent; the cancel half has no drawn 'No' button (confirm only).",
 "GET /api/howtos/{guide_id}": "Support how-to detail; You support contacts/how-tos could open one, list row only is drawn.",
})
final = []
for b in back:
    b["reason"] = HINTS.get(b["route"], "No screen or element reads or calls this in the new frontend.")
    final.append(b)
# add the dead-bucket routes the intended UI actually needs, separately labelled
dead = [{"route": k, "bucket": v["bucket"], "rids": v.get("rids", []), "opId": v.get("opId"),
         "reason": HINTS.get(k) or ("Bucketed dead (no caller today) " + ("but an intended UI element needs it" if k in used else "and no intended screen/element uses it either: remove or design a screen"))} for k, v in buckets.items() if v["bucket"] == "dead"]
json.dump({"note": "User-bucket routes with no intended screen/element in my curated rows (rows cover all 32 T161 screens and 9 status places). Some entries are matched by looser intent (see reason). 'dead' list is separate.",
           "user_bucket_unmatched": final, "dead_bucket": dead}, open(RAW + "backend-without-ui.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)

ui_no = [{"screen": r["screen"], "ui_element": r["ui_element"], "file:line": r["file:line"], "intended_route": r["intended_route"],
          "verdict": r["verdict"], "reason": r["note"] or ("No backend route: " + r["intended_route"])}
         for r in ROWS if r["kind"] == "write" and r["route_exists"] == "no"]
ui_part = [{"screen": r["screen"], "ui_element": r["ui_element"], "file:line": r["file:line"], "intended_route": r["intended_route"],
            "ui_fields_not_in_schema": r["ui_fields_not_in_schema"], "reason": "Route exists but the write cannot carry: " + r["ui_fields_not_in_schema"]}
           for r in ROWS if r["kind"] == "write" and r["route_exists"] != "no" and r["ui_fields_not_in_schema"]]
json.dump({"note": "UI writes that would never be saved (no backend write route), and writes that partly persist (route exists, fields dropped).",
           "writes_with_no_route": ui_no, "writes_with_route_but_dropped_fields": ui_part}, open(RAW + "ui-without-backend.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)

from collections import Counter
print("rows", len(ROWS), Counter(r["verdict"] for r in ROWS), Counter(r["route_exists"] for r in ROWS))
print("screens", len({r["screen"] for r in ROWS}))
print("unresolved anchors", len(UNRES)); [print("  ", u) for u in UNRES]
print("backend-without-ui user unmatched", len(final), "dead", len(dead), "ui no route", len(ui_no), "partial", len(ui_part))
