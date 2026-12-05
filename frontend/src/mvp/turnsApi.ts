import { get } from '@/api/client'

export interface TurnToolCall { name: string; args?: unknown; result?: unknown; ok?: boolean; error?: string | null; ms?: number | null }
export interface TurnModelCall {
  id: number; call_type: string; model: string; ok: boolean; error?: string | null; cached?: boolean; fake?: boolean
  latency_ms: number | null; input_tokens: number | null; output_tokens: number | null; reasoning_tokens?: number | null; cost_usd: number | null
}
export interface TurnSource { label: string; pages?: unknown }
export interface Turn {
  id: number; turn_id: string; at: string; asked: string; answer: string; intent?: string | null; source?: string | null
  latency_ms?: number | null; cites?: string[]; sources?: TurnSource[]; memory_used?: unknown[]; checks?: Record<string, unknown>
  tool_calls?: TurnToolCall[]; model_calls?: TurnModelCall[]
  totals?: { calls: number; ms: number; usd: number; input_tokens: number; output_tokens: number }
}
export interface TurnsPage { student_id: string; turns: Turn[]; next_before: number | null }
export interface CallPrompt { system?: string; user?: string; text?: string; thinking?: string; sections?: unknown }

const base = (sid: string) => `/api/admin/students/${encodeURIComponent(sid)}/turns`
export const turns = (sid: string, before?: number | null) =>
  get<TurnsPage>(`${base(sid)}?limit=20${before != null ? `&before=${before}` : ''}`)
export const callPrompt = (sid: string, turnId: string, callId: number) =>
  get<CallPrompt>(`${base(sid)}/${encodeURIComponent(turnId)}/calls/${callId}`)
