// Response types for the Try and Measure views (time machine, plan reacts, situations, checks, cost and speed).
// Typed from prototype/api: timemachine.py, admin.py, digest.py, perf.py. The server computes; the client only shows.

import type { Point } from "@/components/admin/charts"

export type Tag = string
export type Count = { count: number; tag?: Tag; [k: string]: unknown }
export type Share = { n: number; of: number; share: number | null }

export type Persona = { id: string; name: string; plain: string }
export type Personas = { title: string; tag: Tag; personas: Persona[] }

export type AdminStudent = { id: string; label: string; tag: Tag }
export type AdminStudents = { default: string; students: AdminStudent[] }

export type ScenarioState = "queued" | "running" | "done" | "failed" | "cancelled" | "interrupted" | string

export type ScenarioRow = {
  id: string
  state: ScenarioState
  day: number
  days: number
  progress: number
  persona: string
  persona_name: string
  seed: number
  students: { count: number; ids?: string[]; tag: Tag }
  line: string
  seconds: number | null
  tag: Tag
}
export type ScenarioList = { title: string; tag: Tag; line: string; scenarios: ScenarioRow[]; empty: string | null }

export type NamedTopic = { topic: string; name: string }
export type PlanChange = {
  version: number
  day: number | null
  why: string
  text: string | null
  has_reason: boolean
  added: string[]
  inserted: string[]
  pruned: string[]
}
export type StudentDiff = {
  week_before: NamedTopic[]
  week_after: NamedTopic[]
  added_to_week: NamedTopic[]
  removed_from_week: NamedTopic[]
  newly_proven: NamedTopic[]
  proven_before: number
  proven_after: number
  plan_version_before: number
  plan_version_after: number
  plan_changes: PlanChange[]
}
export type StudentChecks = Record<string, { count: number; of: number; topics?: string[]; words?: string[]; versions?: number[] }>
export type StudentSeries = Record<string, Point[]>
export type ScenarioStudent = {
  student: string
  copy: string
  persona: string
  persona_name: string
  tag: Tag
  days_studied: number
  answers: number
  accuracy: number | null
  series?: StudentSeries
  diff?: StudentDiff
  checks: StudentChecks
}
export type CohortCheck = {
  id: string
  label: string
  tip: string
  unit: string
  count: number
  of: number
  students_with: number
  of_students: number
  passed: boolean
  tag: Tag
  plain: string
}
export type Cohort = {
  series: Record<string, Point[]>
  checks: CohortCheck[]
  diff: { proven_before: number; proven_after: number; added_to_week: number; removed_from_week: number; newly_proven: number; plan_changes: number }
  answers: number
}
export type Scenario = Omit<ScenarioRow, "line"> & {
  title: string
  line: string
  error: string | null
  created: string
  cohort?: Cohort
  per_student?: ScenarioStudent[]
  empty: string | null
}

export type Ending = { proven: number; newly_proven: number; plan_changes: number; answers: number; accuracy: number | null; days_studied: number; false_proven: number; wheel_spin: number; belief: number | null }
export type CompareRow = {
  student: string
  a: Ending & { persona: string }
  b: Ending & { persona: string }
  difference: Record<string, number | null>
  differs: string[]
  tag: Tag
}
export type Compare = {
  title: string
  tag: Tag
  line: string
  a: { id: string; persona: string; days: number; seed: number }
  b: { id: string; persona: string; days: number; seed: number }
  students: { count: number; tag: Tag }
  rows: CompareRow[]
  checks: { id: string; label: string; a: number; b: number; differs: boolean }[]
  series: { a: Record<string, Point[]>; b: Record<string, Point[]> }
}

export type Digest = {
  title: string
  line: string
  headline: string
  points: string[]
  next_step: string
  why: string
  allowed: { id: string; label: string }[]
  source: "model" | "template"
  label: string
  rejected?: unknown
  tag: Tag
}

export type WeekBlock = { topic: string; name: string; minutes: number; why: string }
export type TwinSide = {
  quality: "strong" | "weak"
  answered: number
  version_from: number
  version_to: number
  right_share: number
  week: WeekBlock[]
  week_before: WeekBlock[]
  change: { text?: string; [k: string]: unknown } | null
  why: string[]
}
export type Twins = {
  title: string
  student: string
  label: string
  tag: Tag
  students: { count: number; copies: number }
  strong: TwinSide
  weak: TwinSide
  diff: { only_strong: NamedTopic[]; only_weak: NamedTopic[]; same: string[] }
  different: boolean
  line: string
}

export type SituationRow = {
  id: string
  name: string
  expected: string
  grader: string
  runnable: boolean
  seen: string | null
  result: "pass" | "fail" | "not_checked" | "not_run" | "needs_simulator" | string
  student?: string
  tag?: Tag
  count?: number
}
export type Situations = { title: string; tag: Tag; line: string; students: Count; rows: SituationRow[] }

export type CheckRow = {
  check: string
  status: string | null
  value: number | null
  note?: string
  count?: number
  last: number | string | null
  move: "up" | "down" | "same" | "new"
  past_tolerance: boolean
}
export type CheckJob = { state: "idle" | "running" | "done" | "error" | string; started?: number; exit?: number; error?: string }
export type Checks = {
  title: string
  line: string
  tag: Tag
  students: Count
  at: string | null
  last_green_at: string | null
  tolerance: number
  rows: CheckRow[]
  job: CheckJob
  empty: string | null
}

export type CostBlock = { cost_usd: number; priced_calls: number; unpriced_calls: number }
export type Tokens = { in: number; out: number; reasoning: number }
export type Cost = {
  title: string
  line: string
  tag: Tag
  calls: { count: number; real: number; cached: number; fake: number; errors: Share } & CostBlock
  by_call_type: ({
    call_type: string
    calls: number
    real: number
    cached: number
    fake: number
    models: string[]
    errors: Share
    fallbacks: Share
    latency_ms: { n: number; p50: number | null; p95: number | null }
    tokens: Tokens
  } & CostBlock)[]
  by_route: {
    method: string
    route: string
    requests: number
    p50_ms: number | null
    p95_ms: number | null
    no_model: Share
    server_errors: number
  }[]
  requests: { count: number; no_model: Share }
  by_student: ({ student: string; tag: Tag; sessions: number; calls: number; real: number; cached: number; tokens: Tokens } & CostBlock)[]
  no_student: { calls: number } & CostBlock
  simulation_copies: { calls: number; note: string } & CostBlock
  projection: {
    usd_per_active_student_per_week: number | null
    complete: boolean
    assumptions: Record<string, number | string>
    why_none?: string
    note?: string
  }
  cap: { daily_cap: number | null; real_calls_today: number; left: number | null; model: string | null }
  quality: {
    side_questions: { asked: number; answered_with_source: number; declined: number; from_model: number; template: number; fell_back: number }
    fallbacks: { count: number; by_reason: { call_type: string; reason: string; count: number }[] }
    e6: { file: string; started?: string; mode?: string; summary?: unknown; gates?: unknown; calls?: unknown } | null
  }
  empty: string | null
}
