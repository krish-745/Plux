/** Talks to the Professor server (stream 6, FastAPI). Set NEXT_PUBLIC_PROFESSOR_API to change where it runs. */

export const API = process.env.NEXT_PUBLIC_PROFESSOR_API ?? 'http://localhost:8000'

export interface ModelsInfo {
  default: string | null
  models: string[]
  fake_mode: boolean
  reasoning_effort: string | null
  tracing: { on: boolean; why: string }
  key_present: boolean
  daily_cap: number
  real_calls_today: number
}

export interface CallResult {
  call_id: number
  call_type: string
  model: string
  text: string
  ok: boolean
  error: string | null
  latency_ms: number
  input_tokens: number | null
  output_tokens: number | null
  cost_usd: number | null
  cached: boolean
  fake: boolean
  attempts: number
  created_at: string
}

export interface CallRow extends Omit<CallResult, 'call_id' | 'ok' | 'cached' | 'fake'> {
  id: number
  ok: number
  cached: number
  fake: number
  system: string
  user: string
}

export interface CallLog {
  calls: CallRow[]
  today: { calls: number; cost_usd: number; avg_latency_ms: number; failures: number }
}

export interface Reference<P = unknown> {
  kind: string
  set_at: string
  payload: P
}

export interface ResetResult {
  scope: string
  done: { step: string; count: number }[]
  references_kept: boolean
  note: string | null
}

export type NodeKind = 'course' | 'topic' | 'skill' | 'goal' | 'question' | 'note'

export interface GraphNode {
  id: string
  kind: NodeKind
  label: string
  course_id?: string
  source?: string
  status?: string
  source_kind?: string
  format?: string
  marks?: number
  semester?: number
  course_type?: string
  w?: number
  depth?: number
  difficulty?: number
}

export interface GraphList {
  count: number
  items: GraphNode[]
  ids: string[]
}

export interface GraphInfo {
  loaded: boolean
  error: string | null
  loaded_at: string | null
  load_ms: number | null
  programmes: { id: string; name: string; counts: Record<NodeKind, number>; edges: number }[]
  source?: 'postgres'
}

/** What only the database holds. Every field is optional: each kind fills its own. */
export interface GraphDetail {
  text?: string
  stem?: string
  difficulty?: number
  source?: string
  format?: string
  options?: string[]
  answer?: string
  solution?: string
  unsolvable?: string
  exam?: string
  year?: number
  number?: string
  marks?: number
  paper_marks?: number
  pages?: number[]
  aliases?: string[]
  course_code?: string
  programmes?: string[]
  semester?: number
  course_type?: string
  credits?: number
  has_lab?: boolean
}

export interface GraphLookup {
  node: GraphNode
  path: GraphNode[]
  lists: Record<string, GraphList>
  by_course?: { course_id: string; skills: number }[]
  by_weight?: { w: number; skills: number }[]
  detail?: GraphDetail
  lookup_ms: number
}

async function call<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response
  try {
    res = await fetch(`${API}${path}`, { ...init, headers: { 'Content-Type': 'application/json', ...init?.headers } })
  } catch {
    throw new Error(`Can't reach the Professor server at ${API}. Is it running?`)
  }
  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    const detail = typeof body.detail === 'string' ? body.detail : `${res.status} ${res.statusText}`
    throw new Error(detail)
  }
  return res.json() as Promise<T>
}

export interface PlanCourse {
  id: string
  name: string
  code: string | null
  semester: number | null
  programmes: string[]
}

export interface PlanOptions {
  ok: boolean
  error?: string
  programmes?: string[]
  goals?: { id: string; name: string; skills: number }[]
  courses?: PlanCourse[]
}

export type StepKind = 'review' | 'unblock' | 'learn' | 'test_out' | 'practise' | 'outside' | 'none'

export interface PlanStep {
  n: number
  kind: StepKind
  reason: string
  minutes: number
  support: 'guided' | 'free'
  facts: Record<string, string>
  topic?: { id: string; name: string }
  course?: string | null
  semester?: number | null
  weight?: 'core' | 'support' | 'stretch' | 'prerequisite'
  skills?: { id: string; name: string }[]
  skill_count?: number
  needs_first?: string[]
  preview?: boolean
  materials?: {
    notes: { id: string; name: string }[]
    questions: { id: string; text: string; difficulty: number | null }[]
  }
}

export interface PlanRequest {
  programme: string
  goal: string
  done_courses: string[]
  minutes: number
  steps: number
  with_materials: number
  explain: boolean
  fake: boolean
}

export interface PlanResult {
  ok: boolean
  error?: string
  programme: string
  goal: { id: string; name: string }
  minutes: number
  journey: { topics: number; by_weight: Record<string, number>; cards_in_programme: number; readiness_now: number }
  claimed_topics: number
  steps: PlanStep[]
  timing: { data_ms: number; map_ms: number; plan_ms: number; materials_ms?: number }
  explanation?: CallResult
}

export interface AskSource {
  ref: string
  id: string
  name: string
  score: number
  matched: string[]
  course: string | null
  pages: number[]
  text: string
  cited: boolean
}

export interface AskTraceStep {
  step: 'search' | 'prompt' | 'model' | 'check'
  label: string
  ms: number
  detail: Record<string, unknown>
}

export interface AskResult {
  ok: boolean
  question: string
  answer: string
  error: string | null
  grounded: boolean
  sources: AskSource[]
  citations: { cited: string[]; unknown: string[]; not_cited: string[]; count: number }
  prompt: { system: string; user: string }
  trace: AskTraceStep[]
  total_ms: number
}

export interface ChatSlots {
  goal?: 'software_engineer' | 'ai_engineer'
  programme?: 'cse' | 'aids'
  semesters_done?: number
}

export interface ChatTraceStep {
  step: string
  label: string
  ms: number
  detail: Record<string, unknown>
}

export interface ChatQuestion {
  attempt_id: number
  question_id: string
  topic_id: string
  topic: string
  course: string | null
  format: string
  source: string
  difficulty: number | null
  text: string
  stem: string | null
  options: string[] | null
  n: number
  of: number
}

export interface Verdict {
  correct: boolean | null
  checked_by: 'code' | 'model' | null
  expected: string | null
  got: string
  reason: string
}

export interface ChatTurnMeta {
  kind?: 'ask_back' | 'plan' | 'answer' | 'other' | 'error' | 'question' | 'checked' | 'check_stopped'
  student_id?: string
  question?: ChatQuestion
  verdict?: Verdict
  session?: { id: number; kind: 'placement' | 'test_out'; result?: Record<string, unknown> }
  plan_id?: number
  agent?: boolean
  tools_used?: string[]
  intent?: string
  slots?: ChatSlots
  asking_for?: string
  missing?: string[]
  plan?: PlanResult
  done_courses?: string[]
  sources?: AskSource[]
  citations?: AskResult['citations']
  grounded?: boolean
  prompt?: AskResult['prompt']
  trace?: ChatTraceStep[]
}

export interface ChatTurn {
  id: number
  created_at: string
  role: 'student' | 'professor'
  text: string
  meta: ChatTurnMeta
}

export interface Conversation {
  id: number
  student_id: string
  summary?: string
  summary_upto?: number
  created_at: string
  updated_at: string
  state: {
    student_id?: string
    slots?: ChatSlots
    pending?: string | null
    asked?: string | null
    mode?: 'placement' | 'test_out' | null
    session_id?: number | null
    attempt_id?: number | null
  }
  turns: ChatTurn[]
}

export interface ConversationRow {
  id: number
  student_id: string
  created_at: string
  updated_at: string
  turns: number
  first: string | null
}

export interface StudentProfile {
  id: string
  label: string
  programme: 'cse' | 'aids' | null
  semesters_done: number | null
  goal_id: string | null
  minutes_per_session: number
  created_at: string
  updated_at: string
}

export interface TopicState {
  id: string
  name: string
  course: string | null
  semester: number | null
  weight: 'core' | 'support' | 'stretch'
  order: number
  proof: 'not_started' | 'you_said_so' | 'practising' | 'proven' | 'review_due'
  leaves_seen: number
  leaves_total: number
  failing: string[]
  test_out_offered: boolean
}

export interface StudentAttempt {
  id: number
  question_id: string
  topic_id: string
  question: string
  answer_text: string | null
  correct: boolean | null
  checked_by: string | null
  check_detail: Partial<Verdict>
  answered_at: string | null
}

export interface StudentSession {
  id: number
  kind: 'placement' | 'test_out'
  topic_ids: string[]
  status: 'open' | 'done' | 'stopped'
  result: Record<string, unknown>
  created_at: string
  attempts: StudentAttempt[]
}

export interface StudentPlan {
  id: number
  goal_id: string
  readiness: number
  steps: { n: number; kind: string; reason: string; topic?: { id: string; name: string }; course?: string | null; preview?: boolean }[]
  graph_loaded_at: string | null
  made_at: string
}

export type MemoryType = 'about' | 'learning' | 'goals' | 'pointers'

export interface StudentMemory {
  id: number
  type: MemoryType
  name: string
  description: string
  body: string
  source: 'professor' | 'student'
  created_at: string
  updated_at: string
}

export interface StudentRecord {
  profile: StudentProfile
  courses_done: { id: string; name: string; semester: number | null }[]
  evidence: { rows: number; by_source: Record<string, number> }
  sessions: StudentSession[]
  plans: StudentPlan[]
  topics: TopicState[] | null
  readiness: number | null
  next_step: PlanStep | null
  memories: StudentMemory[]
}

export const api = {
  health: () => call<{ ok: boolean }>('/api/health'),
  models: () => call<ModelsInfo>('/api/lab/models'),
  send: (body: { user: string; system: string; model: string | null; use_cache: boolean; fake: boolean }) =>
    call<CallResult>('/api/lab/llm', { method: 'POST', body: JSON.stringify(body) }),
  calls: (limit = 30) => call<CallLog>(`/api/lab/calls?limit=${limit}`),
  references: () => call<Record<string, Reference>>('/api/lab/references'),
  setReference: (key: string, kind: string, payload: unknown) =>
    call<Reference>(`/api/lab/references/${encodeURIComponent(key)}`, {
      method: 'PUT',
      body: JSON.stringify({ kind, payload })
    }),
  deleteReference: (key: string) =>
    call<{ deleted: string }>(`/api/lab/references/${encodeURIComponent(key)}`, { method: 'DELETE' }),
  graph: () => call<GraphInfo>('/api/lab/graph'),
  graphReload: () => call<GraphInfo>('/api/lab/graph/reload', { method: 'POST' }),
  graphSearch: (programme: string, q: string, kind?: NodeKind) =>
    call<{ results: GraphNode[] }>(
      `/api/lab/graph/${encodeURIComponent(programme)}/search?q=${encodeURIComponent(q)}${kind ? `&kind=${kind}` : ''}`
    ),
  graphNode: (programme: string, id: string) =>
    call<GraphLookup>(`/api/lab/graph/${encodeURIComponent(programme)}/node/${encodeURIComponent(id)}`),
  ask: (body: { question: string; k: number; fake: boolean; model: string | null; use_cache: boolean }) =>
    call<AskResult>('/api/lab/ask', { method: 'POST', body: JSON.stringify(body) }),
  chat: (body: { conversation_id: number | null; message: string; fake: boolean; use_cache: boolean }) =>
    call<{ conversation: Conversation }>('/api/lab/chat', { method: 'POST', body: JSON.stringify(body) }),
  chats: () => call<{ conversations: ConversationRow[] }>('/api/lab/chats'),
  chatGet: (id: number) => call<{ conversation: Conversation }>(`/api/lab/chats/${id}`),
  students: () => call<{ students: (StudentProfile & { evidence: number; plans: number; courses_done: number })[] }>('/api/lab/students'),
  student: (id: string) => call<StudentRecord>(`/api/lab/students/${encodeURIComponent(id)}`),
  memoryAdd: (sid: string, body: { type: MemoryType; description: string; body?: string }) =>
    call<{ memory: StudentMemory }>(`/api/lab/students/${encodeURIComponent(sid)}/memories`, {
      method: 'POST',
      body: JSON.stringify(body)
    }),
  memoryEdit: (sid: string, id: number, body: { description?: string; body?: string; type?: MemoryType }) =>
    call<{ memory: StudentMemory }>(`/api/lab/students/${encodeURIComponent(sid)}/memories/${id}`, {
      method: 'PUT',
      body: JSON.stringify(body)
    }),
  memoryDelete: (sid: string, id: number) =>
    call<{ deleted: number }>(`/api/lab/students/${encodeURIComponent(sid)}/memories/${id}`, { method: 'DELETE' }),
  planOptions: () => call<PlanOptions>('/api/lab/plan/options'),
  plan: (body: PlanRequest) => call<PlanResult>('/api/lab/plan', { method: 'POST', body: JSON.stringify(body) }),
  reset: (scope: 'students' | 'everything', clear_references: boolean) =>
    call<ResetResult>('/api/lab/reset', {
      method: 'POST',
      body: JSON.stringify({ scope, clear_references, confirm: true })
    })
}
