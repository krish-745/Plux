/**
 * Compare a run with its saved reference: number deltas and a word-level text diff. Pure, so it's tested on its own.
 */

export interface RunSnapshot {
  model: string
  system: string
  user: string
  text: string
  latency_ms: number | null
  input_tokens: number | null
  output_tokens: number | null
  cost_usd: number | null
}

export interface Delta {
  label: string
  before: number | null
  after: number | null
  change: string
  worse: boolean | null // null = no direction (unknown or equal)
}

function pct(before: number, after: number): string {
  if (before === 0) return after === 0 ? 'same' : 'new'
  const p = Math.round(((after - before) / before) * 100)
  return p === 0 ? 'same' : `${p > 0 ? '+' : ''}${p}%`
}

function delta(label: string, before: number | null, after: number | null, higherIsWorse: boolean): Delta {
  if (before == null || after == null) return { label, before, after, change: '—', worse: null }
  const change = pct(before, after)
  return { label, before, after, change, worse: before === after ? null : (after > before) === higherIsWorse }
}

export function deltas(ref: RunSnapshot, run: RunSnapshot): Delta[] {
  const words = (s: string) => (s.trim() ? s.trim().split(/\s+/).length : 0)
  return [
    delta('Time (ms)', ref.latency_ms, run.latency_ms, true),
    delta('Tokens in', ref.input_tokens, run.input_tokens, true),
    delta('Tokens out', ref.output_tokens, run.output_tokens, true),
    delta('Cost (USD)', ref.cost_usd, run.cost_usd, true),
    delta('Reply length (words)', words(ref.text), words(run.text), false)
  ]
}

/** What differs besides the reply itself: a different model or prompt explains most changes. */
export function settingChanges(ref: RunSnapshot, run: RunSnapshot): string[] {
  const out: string[] = []
  if (ref.model !== run.model) out.push(`Model: ${ref.model} → ${run.model}`)
  if (ref.system !== run.system) out.push('System prompt changed')
  if (ref.user !== run.user) out.push('Prompt changed')
  return out
}

export type DiffPart = { kind: 'same' | 'added' | 'removed'; text: string }

const MAX_WORDS = 1500

/** Word diff by longest common subsequence. Very long texts fall back to a plain before/after. */
export function wordDiff(before: string, after: string): DiffPart[] {
  const a = before.split(/(\s+)/).filter((t) => t !== '')
  const b = after.split(/(\s+)/).filter((t) => t !== '')
  if (a.length > MAX_WORDS || b.length > MAX_WORDS) {
    return [
      { kind: 'removed', text: before },
      { kind: 'added', text: after }
    ]
  }
  const n = a.length
  const m = b.length
  // Flat table: lcs[i * w + j] is the longest common run of a[i..] and b[j..].
  const w = m + 1
  const lcs = new Int32Array((n + 1) * w)
  for (let i = n - 1; i >= 0; i--)
    for (let j = m - 1; j >= 0; j--)
      lcs[i * w + j] = a[i] === b[j] ? lcs[(i + 1) * w + j + 1]! + 1 : Math.max(lcs[(i + 1) * w + j]!, lcs[i * w + j + 1]!)
  const parts: DiffPart[] = []
  const push = (kind: DiffPart['kind'], text: string) => {
    const last = parts[parts.length - 1]
    if (last && last.kind === kind) last.text += text
    else parts.push({ kind, text })
  }
  let i = 0
  let j = 0
  while (i < n && j < m) {
    if (a[i] === b[j]) {
      push('same', a[i]!)
      i++
      j++
    } else if (lcs[(i + 1) * w + j]! >= lcs[i * w + j + 1]!) push('removed', a[i++]!)
    else push('added', b[j++]!)
  }
  while (i < n) push('removed', a[i++]!)
  while (j < m) push('added', b[j++]!)
  return parts
}

/** A graph lookup as saved for a reference: every list's full id list. */
export interface GraphSnapshot {
  programme: string
  id: string
  label: string
  lists: Record<string, string[]>
}

export interface ListChange {
  list: string
  before: number | null // null = the list is new
  after: number | null // null = the list is gone
  added: string[]
  removed: string[]
}

/** Per list: counts then and now, and which ids came or went. Lists in neither order stay in the reference's order. */
export function graphChanges(ref: GraphSnapshot, now: GraphSnapshot): ListChange[] {
  const names = [...Object.keys(ref.lists), ...Object.keys(now.lists).filter((n) => !(n in ref.lists))]
  return names.map((list) => {
    const a = ref.lists[list]
    const b = now.lists[list]
    const before = new Set(a ?? [])
    const after = new Set(b ?? [])
    return {
      list,
      before: a ? a.length : null,
      after: b ? b.length : null,
      added: (b ?? []).filter((id) => !before.has(id)),
      removed: (a ?? []).filter((id) => !after.has(id))
    }
  })
}

/** A plan as saved for a reference: its inputs and each step as "kind:topic". */
export interface PlanSnapshot {
  inputs: string
  steps: string[]
}

export interface StepChange {
  n: number
  before: string | null // null = the plan is longer now
  after: string | null // null = the plan is shorter now
  same: boolean
}

/** Step by step, what the reference said and what the plan says now. */
export function planChanges(ref: PlanSnapshot, now: PlanSnapshot): StepChange[] {
  const n = Math.max(ref.steps.length, now.steps.length)
  return Array.from({ length: n }, (_, i) => {
    const before = ref.steps[i] ?? null
    const after = now.steps[i] ?? null
    return { n: i + 1, before, after, same: before === after }
  })
}
