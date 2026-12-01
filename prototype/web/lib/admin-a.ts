import type { WeekSummary } from "@/lib/api"

// Types for the console views FE-A builds (Look and Change). Mirrors prototype/api/admin.py, patterns.py, digest.py
// and admin_edit.py. Every payload carries a plain `line` and a `tag` (Simulated / Session / Onboarded / Mixed).

export type Tag = "Simulated" | "Session" | "Onboarded" | "Mixed" | string
export type Rate = { value: number | null; count: number }
export type DayValue = { day: number; value: number | null; count?: number }

export type AttentionGroup = {
  kind: string
  label: string
  tip: string
  count: number
  of: number
  tag: Tag
  available: boolean
  note: string | null
}
export type AttentionRow = {
  student: string
  label: string
  tag: Tag
  kind: string
  kind_label: string
  reason: string
  more: number
  rank: number
}
export type Attention = {
  line: string
  tag: Tag
  students: { count: number }
  groups: AttentionGroup[]
  rows: AttentionRow[]
  not_this: { yes: number; not_this: number; answered: number; of_students: number }
  flags: { held: number; of_students: number }
}

export type Kpi = {
  key: string
  label: string
  value: number
  recent: number
  students: number
  tag: Tag
  series: { day: number; value: number | null }[]
  tip: string
}
export type Overview = { line: string; tag: Tag; last_day: number; kpis: Kpi[] }

export type FeedItem = {
  seq: number
  kind: string
  student: string
  day: number
  at: string
  text: string
  answer?: { topic: string; correct: boolean | null }
  plan?: { version: number; trigger: string }
  flag?: { question: string; action: string }
  tap?: { version: number; verdict: string }
  onboarding?: { step: string }
  edit?: { edit: number; status: string }
}
export type Feed = { cursor: number; count: number; items: FeedItem[] }

export type Digest = {
  headline: string
  points: string[]
  next_step: string
  why: string
  allowed: { id: string; label: string }[]
  source: "model" | "template"
  label: string
}

export type StudentRef = { id: string; label: string; tag: Tag }
export type StudentList = { default: string; students: StudentRef[] }

export type PatternLabel = { label: string; rule: string; count: number; of: number }
export type PatternRow = {
  student: string
  label: string
  tag: Tag
  pattern: string
  rule: string
  why: string
  answers: number
  longest_run: number
  days_away: number | null
  median_seconds: number | null
  hint_rate: Rate
  dont_know_rate: Rate
  accuracy?: Rate
}
export type Patterns = {
  line: string
  tag: Tag
  labels: PatternLabel[]
  rows: PatternRow[]
  cohort: {
    accuracy_by_day: DayValue[]
    answers_by_day: DayValue[]
    hours: { hour: number; value: number }[]
  }
}
export type PatternOne = {
  line: string
  pattern: { label: string; rule: string; why: string }
  metrics: {
    answers: { count: number }
    accuracy_by_day: DayValue[]
    answers_by_day: DayValue[]
    sessions_per_week: { basis: string; series: DayValue[] }
    hours: { hour: number; value: number }[]
    hours_count: number
    median_seconds: number | null
    seconds_count: number
    hint_rate: Rate
    dont_know_rate: Rate
    longest_run: number
    days_away: number | null
  }
  empty: string | null
}

export type JourneyOption = { id: string; name: string }
export type OnboardingStep =
  | { label: string; value: string }
  | {
      step: string
      label: string
      question: string | null
      value: unknown
      source: string | null
      offered: { group: string; options: JourneyOption[] }[] | null
      options_recorded: boolean
      typed: boolean
      at: string | null
    }
export type CheckRow = {
  item: string
  subject: string | null
  topic: string | null
  question: string | null
  options: string[] | null
  options_recorded: boolean
  picked: number | string | null
  dont_know: boolean
  correct: boolean | null
  seconds: number | null
  at: string | null
}
export type TimelineAnswer = {
  kind: "answer"
  key: string | number
  day: number
  topic: string
  correct: boolean | null
  seconds: number | null
  hints: number
  dont_know: boolean
  logged: boolean
}
export type TimelineChange = {
  kind: "change"
  key: string
  version: number
  why: string
  trigger: string
  initial: boolean
  text: string
  feedback: { verdict: string; reason: string | null } | null
  added: string[]
  removed: string[]
  inserted: string[]
  pruned: string[]
}
export type Journey = {
  line: string
  student: string
  label: string
  tag: Tag
  synthetic: boolean
  goal: string
  day: number
  version: number
  onboarding: OnboardingStep[]
  onboarding_check: CheckRow[]
  onboarding_meta: { started: string | null; finished: string | null; skipped: boolean } | null
  timeline: (TimelineAnswer | TimelineChange)[]
  flags: unknown[]
  behaviour: Record<string, number | null>
  counts: { answers: number; changes: number }
}
export type FastForward = {
  student: string
  answered: number
  version_from: number
  version_to: number
  days: number
  why: string[]
  change: TimelineChange | null
  week: unknown[]
  line: string
  copy_deleted: boolean
}

// Live journey (prototype/api livesim.py): simulated weeks written onto the REAL student.
export type LivePattern = "strong" | "mixed" | "weak" | "varied" | "slipping" | "recovering"
export type LiveWeek = {
  week: number
  quality: "strong" | "mixed" | "weak" | string
  version_from: number
  version_to: number
  summary: WeekSummary
}
export type LiveRun = { student: string; batch: number; pattern: LivePattern; day: number; version: number; line?: string; weeks: LiveWeek[] }
export type LiveUndo = { student: string; undone: number; day: number; version: number }
export type LiveStatus = { student: string; batches: { id: number; pattern: LivePattern; weeks: number; created_at: string }[]; patterns: LivePattern[] }

export type FunnelRow = {
  step: string
  label: string
  reached: number
  of: number
  share: number | null
  left_here: number
  median_seconds: number | null
  seconds_count: number
  session_median_seconds: number | null
  session_count: number
  tag: Tag
}
export type OnboardingFunnel = {
  line: string
  tag: Tag
  students: { count: number; finished: number }
  funnel: FunnelRow[]
  slowest: FunnelRow | null
  said_vs_tested: {
    area: string
    name: string
    said: number | null
    asked: number
    right: number
    dont_know: number
    right_share: number | null
  }[]
  questions: { asked: number; of_students: number }
}

export type CoverageRow = {
  programme: string
  goal: string
  goal_name: string
  has_map: boolean
  students: number
  plans_made: number
  topics: number
  topics_by_questions: Record<"0" | "1" | "2" | "3+", number>
  tag: Tag
}
export type Coverage = {
  line: string
  tag: Tag
  topics: { count: number; no_questions: number; fewer_than_3: number }
  rows: CoverageRow[]
  mechanical_software?: {
    programme: string
    goal: string
    priority_units: number
    ready_units: number
    skills: { skill: string; name: string; questions: number; path: "practice" | "outside" }[]
  }
  gaps: {
    count: number
    rows: { goal: string; goal_name: string; topic: string; topic_name: string; questions: number; students_on_goal: number }[]
  }
  export: string
}

export type EditResult = { ok: boolean; audit: AuditRow; replanned: number; checked: number; message: string }
export type AuditRow = {
  id: number
  at: string
  source: "admin" | "database" | string
  kind: string
  target: string
  what: string
  before: unknown
  after: unknown
  status: string
  message: string | null
  students_checked: number
  students_replanned: number
}
export type Edits = { count: number; pending: number; rows: AuditRow[] }

export type FullStatus = {
  llm: {
    model: string | null
    calls: Record<string, number>
    fallbacks: Record<string, number>
    latency_p50_ms: number | null
    door?: {
      fake?: boolean
      cache?: boolean
      daily_cap?: number
      real_calls_today?: number
      today?: { calls: number; cost_usd: number | null; cache_hits: number; failures: number; avg_latency_ms: number }
    }
    preflight: { ok: boolean; model?: string; ms?: number; error?: string } | null
  }
  tracing?: { on: boolean; why: string }
  explanations: Record<string, number>
  flags: { question_id: string; reason: string; note: string; created_at: string }[]
  students: { id: string; day: number; version: number }[]
}

// ------------------------------------------------------------------ helpers

export const NEXT_LABEL: Record<string, string> = {
  open_journey: "Open the journey",
  fast_forward: "Dry run a week on a copy",
  run_twins: "Run the plan-reacts checks",
  review_flags: "Review the held questions",
  check_bank: "Check the question bank",
  edit_profile: "Edit the profile",
  run_scenario: "Run a time-machine scenario",
}

/** Where a digest's next step goes. `sid` is the student on screen, if there is one. */
export function nextStepHref(id: string, sid?: string): string | null {
  switch (id) {
    case "open_journey":
      return sid ? `/admin/students/${sid}` : "/admin/students"
    case "fast_forward":
      return sid ? `/admin/students/${sid}?tab=journey#fast-forward` : "/admin/students"
    case "run_twins":
      return "/admin/twins"
    case "review_flags":
      return "/admin?group=flagged"
    case "check_bank":
      return "/admin/checks"
    case "edit_profile":
      return sid ? `/admin/students/${sid}?tab=edit` : "/admin/data"
    case "run_scenario":
      return "/admin/time"
    default:
      return null
  }
}

export const pctOf = (v: number | null | undefined, digits = 0) =>
  v === null || v === undefined ? "not recorded" : `${(v * 100).toFixed(digits)}%`

export const secs = (v: number | null | undefined) => (v === null || v === undefined ? "not recorded" : `${Math.round(v)} s`)

export function clock(at: string | null | undefined) {
  if (!at) return "time not recorded"
  const d = new Date(at)
  return Number.isNaN(d.getTime()) ? at : d.toLocaleString([], { dateStyle: "medium", timeStyle: "short" })
}

/** The seed students have no behaviour log; say so instead of showing a zero. */
export const NOT_LOGGED = "no behaviour log for seed students"
