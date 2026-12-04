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
}

export type Student = {
  id: string
  synthetic: boolean
  programme: string
  year: number
  semester: number
  cgpa: number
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

export type Resource = { title: string; url: string; role: string; licence: string }

export type PlanItem = {
  id: string
  activity: string
  minutes: number
  format: string | null
  gradable: boolean
  source: "pyq" | "derived" | null
  done?: boolean
}

export type Block = {
  topic: string
  topic_name: string
  reason: string
  reason_words: string
  minutes: number
  items: PlanItem[]
  assessed: number
  recommended: Resource[]
  checks_left: number | null
  done?: boolean
}

export type Change = {
  version: number
  trigger: string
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
  completed: { code: string; name?: string }[]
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

export type MemoryType = "about" | "learning" | "goals" | "pointers"

// One durable fact per memory (6.1 memory.py): a type, a short name, a one-line description and the fact itself.
export type Memory = {
  id: number
  type: MemoryType
  name: string
  description: string
  body: string
  fact: string
  source: "student" | "professor" | string
  created_at: string
  updated_at: string
}

export type Effort = "low" | "medium" | "high"

export type Model = {
  topics: TopicRow[]
  readiness: Readiness
  goal_topics_untouched: number
  completed_courses: { code: string; grade: number }[]
  evidence: Evidence[]
  memory: Memory[]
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
  answer: string | null
  answer_text?: string | null
  solution?: string | null
  steps?: string[]
}

export type SubmitOut = {
  results: Result[]
  recorded: number
  changed: boolean
  version: number
  triggers: string[]
  invalid: string | null
  change: Change | null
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
  detail: unknown
  route?: string
  latency_ms?: number
  // The model's own reasoning summary: only on medium/high and only when the provider shares it. Never invented.
  thinking?: string | null
  effort?: Effort | null
  reasoning_tokens?: number | null
  memory_saved?: { id: number; type: MemoryType; name: string; description: string }[]
  // The notes behind an explain_topic answer: file (sha256) and pages. For citations and the gold eval.
  sources?: { note_id: string; sha256: string; pages: number[] }[]
}

export type ConvRow = {
  role: "student" | "professor"
  text: string
  intent: string | null
  source: string | null
  reply: {
    kind: string
    cites: string[]
    actions: Action[]
    thinking?: string | null
    effort?: Effort | null
    reasoning_tokens?: number | null
    memory_saved?: Turn["memory_saved"]
  } | null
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
    } catch {}
    throw new ApiError(r.status, msg)
  }
  return r.json() as Promise<T>
}

export const post = <T,>(path: string, body: unknown = {}) => api<T>(path, { body })
export const del = <T,>(path: string) => api<T>(path, { method: "DELETE" })
export const patch = <T,>(path: string, body: unknown) => api<T>(path, { method: "PATCH", body })

export function pct(x: number | null | undefined, digits = 0) {
  if (x === null || x === undefined || Number.isNaN(x)) return "–"
  return `${(x * 100).toFixed(digits)}%`
}

export function dayLabel(day: number) {
  const week = Math.floor(day / 7) + 1
  const d = Math.floor(day % 7) + 1
  return `Week ${week}, day ${d}`
}
