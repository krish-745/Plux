// Types mirror prototype/api (views.py, main.py, professor.py). The server grades and plans; the client only shows.

export type ProofState = "not_started" | "you_said_so" | "practising" | "proven" | "review_due"

export type Readiness = {
  goal_id: string
  goal: string
  topics: number
  proven_share: number
  proven: number
  practising: number
  has_topic_map: boolean
  outside_total?: number
  outside_done?: number
}

// PTS (product.md 8.2): computed on the server from the answer record; never a stored counter
export type Points = {
  points: number
  streak: number
  longest: number
  multiplier: number
  studied_today: boolean
  broken: boolean
  heatmap: { day: number; checks: number }[]
  this_week: { checks: number; topics: number }
  earned?: number
}

// OUT (product.md 8.4): a step done away from Funda, from the goal's outside material
export type OutsideStep = {
  skill: string
  name: string
  area: string
  w: number
  done: boolean
  checked?: boolean
  check_available?: boolean
  due_day: number
  resources: { id: string; role: string; title: string; url: string; licence: string | null; course: string }[]
}

export type Student = {
  id: string
  synthetic: boolean
  joined: boolean
  name: string | null
  programme: string
  year: number
  semester: number
  cgpa: number | null
  goal_id: string
  goal: string
  weekly_hours: number
  remaining_open_electives: number
  credit_headroom: number
  preferences: string[]
  completed_courses: number
  claims: number
  persona: string
  readiness?: Readiness
}

export type Goal = { id: string; name: string; mapped: boolean }

export type Source = {
  kind: "pyq" | "tutorial" | "assignment" | "derived" | "note" | "resource" | string
  label: string
  course_code: string | null
  exam: string | null
  year: number | null
  number: string | null
  pages: number[]
  url: string | null
  licence: string | null
  graph: string | null
  recorded: boolean
  from: Source[]
}

export type Resource = { title: string; url: string; role: string; licence: string }

export type PlanItem = {
  id: string
  activity: string
  minutes: number
  format: string | null
  gradable: boolean
  source: "pyq" | "derived" | null
  sources?: Source[]
  done?: boolean
}

export type Block = {
  topic: string
  topic_name: string
  reason: string
  reason_words: string
  why: string
  minutes: number
  items: PlanItem[]
  assessed: number
  recommended: Resource[]
  checks_left: number | null
  sources?: Source[]
  done?: boolean
}

export type ChangeFeedback = { verdict: "yes" | "not_this"; reason: string | null }

export type StrengthBar = {
  value: number
  at_last_check: number
  faded: boolean
  band: string
  words: string
}

export type ReadyNext = {
  topics: { topic: string; name: string; in_week: boolean; for_goal: boolean }[]
  total: number
  title: string
  note: string
  empty: string
}

export type Moved = {
  topic: string
  name: string
  words: string
  gained: number
  note: string | null
  before: { checks: number; checks_needed: number }
  after: { checks: number; checks_needed: number }
}

export type Change = {
  version: number
  trigger: string
  initial: boolean
  why: string
  feedback: ChangeFeedback | null
  trigger_words: string
  reason: string
  added: string[]
  removed: string[]
  moved: unknown[]
  inserted: string[]
  pruned: string[]
  explanation?: string
  explanation_source?: string
  text: string
  source: "llm" | "template" | string
  pending_words: boolean
}

export type Today = {
  student: Student
  day: number
  minutes: number
  step: Block | null
  alternatives: Block[]
  changes: Change[]
  readiness: Readiness
  reviews_due: { topic: string; name?: string }[]
  week_minutes: number
  blocks_open: number
  blocks_total: number
  outside: OutsideStep[]
  progress: Points
  coverage: {
    covered: boolean
    goal: string
    missing?: string
    electives: { code: string; name: string; credits: number }[]
  }
}

export type Course = {
  code: string
  name: string
  credits: number | null
  type: string
  slot: string | null
  feeds: string[]
  compulsory: boolean
}

export type Semester = { semester: number; courses: Course[]; credits: number; current: boolean }

export type SemesterPlan = {
  version: number
  goal_id: string
  goal: string
  semesters: Semester[]
  completed: string[]
  completed_named: { code: string; name: string }[]
  excluded: Record<string, string>
  coverage: { level: string; no_topic_map: boolean; outside_catalogue: string[]; limits: string[] }
  standing: { cpi: number; level: string; line: number }
}

export type WeekPlan = {
  version: number
  budget_minutes: number
  minutes: number
  blocks: Block[]
  reviews_due: { topic: string; name?: string }[]
  no_material: { topic: string; name: string }[]
  no_material_count: number
  deferred: unknown[]
  outside?: OutsideStep[]
}

export type Progress = {
  checks: number
  checks_needed: number
  distinct_passes: number
  passes_needed: number
  last_missed: boolean
  ability: number
  ability_needed: number
  belief: number
  next_review_day: number | null
}

export type TopicRow = {
  topic: string
  name: string
  state: ProofState
  for_goal: boolean
  goal_level: number | null
  progress: Progress
  claimed_level: number | null
  evidence_source: string | null
  strength: "strong" | "medium" | "weak" | null
  bar: StrengthBar | null
}

export type Evidence = {
  event_id: number
  topic: string
  topic_name: string
  item_id: string
  score: number
  attempts: number
  day: number
}

export type Memory = { id: number; fact: string; source: string; created_at: string }

export type Model = {
  topics: TopicRow[]
  readiness: Readiness
  goal_topics_untouched: number
  completed_courses: { code: string; grade: number }[]
  evidence: Evidence[]
  memory: Memory[]
  strength_note: string
}

export type Question = {
  item_id: string
  question_id: string
  format: "mcq" | "msq" | "numeric" | string
  text: string
  stem: string | null
  options: string[] | null
  difficulty: number | null
  source: "pyq" | "derived"
  gradable: boolean
  sources?: Source[]
  minutes: number
  done: boolean
}

export type BlockDetail = {
  topic: string
  topic_name: string
  reason_words: string
  minutes: number
  recommended: Resource[]
  questions: Question[]
}

export type Result = {
  item_id: string
  correct: boolean | null
  shown: boolean
  held?: boolean
  answer: string | null
  answer_text?: string | null
  solution?: string | null
  steps?: string[]
  sources?: Source[]
}

export type SubmitOut = {
  progress?: Points
  results: Result[]
  recorded: number
  changed: boolean
  version: number
  triggers: string[]
  invalid: string | null
  change: Change | null
  moved?: Moved | null
  proven_now?: { id: string; name: string }[]
}

export type Action = {
  type: "practise" | "reject_course" | "change_goal" | "choose_goal" | "dismiss" | "open" | "back" | string
  label: string
  payload?: Record<string, string>
  target?: string
}

export type Turn = {
  kind: "words" | "change" | "decline" | string
  text: string
  intent: string | null
  source: string | null
  actions: Action[]
  cites: string[]
  sources?: Source[]
  detail: unknown
  route?: string
  latency_ms?: number
}

export type ConvRow = {
  role: "student" | "professor"
  text: string
  intent: string | null
  source: string | null
  reply: { kind: string; cites: string[]; actions: Action[] } | null
  created_at: string
}

export type OptionRow = {
  goal: string
  required: number
  n: number
  mean: number
  ci_90: [number, number]
  p_reach: number
  A_close_gap: {
    path: string[]
    target_level: number
    path_minutes: number
    est_strong_results: number | null
    assumed_score: number
    before_courses: string[]
  }
  B_pivot: {
    goal: string
    still_needs_topic: boolean
    fit: { fit: number; assessed: number; topics: number }
    current_fit: { fit: number; assessed: number; topics: number }
    courses_added: string[]
    courses_removed: string[]
    coverage_level: string
  }
}

export type AdminStatus = {
  llm: {
    model: string | null
    calls: Record<string, number>
    fallbacks: Record<string, number>
    latency_p50_ms: number | null
    preflight: { ok: boolean; model?: string; reply?: string; finish_reason?: string; ms?: number; error?: string } | null
  }
  explanations: Record<string, number>
  flags: { question_id: string; reason: string; note: string; created_at: string }[]
  students: { id: string; day: number; version: number }[]
}

export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

export async function api<T>(path: string, init?: { method?: string; body?: unknown }): Promise<T> {
  const r = await fetch(`/api/${path}`, {
    method: init?.method ?? (init?.body !== undefined ? "POST" : "GET"),
    headers: { "content-type": "application/json" },
    body: init?.body !== undefined ? JSON.stringify(init.body) : undefined,
    cache: "no-store",
  })
  if (!r.ok) {
    let msg = `Something went wrong (${r.status}).`
    try {
      const j = await r.json()
      if (typeof j.detail === "string") msg = j.detail
      // FastAPI's validation errors: a list of {msg}. Show the first, in its words.
      else if (Array.isArray(j.detail) && j.detail[0]?.msg) msg = String(j.detail[0].msg).replace(/^Value error, /, "")
    } catch {}
    throw new ApiError(r.status, msg)
  }
  return r.json() as Promise<T>
}

export const post = <T,>(path: string, body: unknown = {}) => api<T>(path, { body })
export const del = <T,>(path: string) => api<T>(path, { method: "DELETE" })

export function pct(x: number | null | undefined, digits = 0) {
  if (x === null || x === undefined || Number.isNaN(x)) return "–"
  return `${(x * 100).toFixed(digits)}%`
}

export function dayLabel(day: number) {
  const week = Math.floor(day / 7) + 1
  const d = Math.floor(day % 7) + 1
  return `Week ${week}, day ${d}`
}

// A finished week on the student's own clock (prototype/api livesim.past_weeks). No quality label on purpose.
export type PastItemStatus = "done" | "failed" | "missed"
export type PastBlockStatus = "done" | "partial" | "failed" | "missed"
export type PastItem = { id: string; activity: string; minutes: number; assessed: boolean; status: PastItemStatus }
export type PastBlock = {
  topic: string
  name: string
  reason: string | null
  minutes: number
  status: PastBlockStatus
  items: PastItem[]
}
export type WeekSummary = {
  items: Record<PastItemStatus, number>
  blocks: Record<PastBlockStatus, number>
  triggers?: string[]
  why: string[]
}
export type PastWeek = { week: number; start_day: number; version_from: number; version_to: number; blocks: PastBlock[]; summary: WeekSummary }
export type PastWeeks = { weeks: PastWeek[] }
