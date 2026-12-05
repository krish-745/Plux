/**
 * You riff v1: the record's store. One valtio proxy the sections read with `useTrack(record)`; every action is a
 * plain function. Nothing persists (a reload starts fresh) and nothing calls a model; `reset()` is for the dev bar.
 * Each action is what a backend route would do (S-YOU.md): a check result moves a belief, a grade edit returns a
 * replan receipt, a forget returns a receipt only once it's done.
 */
import { feel } from '@/base/theme'
import { proxy } from 'valtio/vanilla'
import {
  BELIEFS, CLAIM, GRADE_POINT, IMPORT_READ, KEPT, REPLAN_LINE, ROWS, SHOP, WEEKS, listedModels,
  type Effort, type Grade, type ItemId, type Kept, type Lang, type ProofState, type Row, type Sure, type Tone,
} from './data'

export type SectionId = 'beliefs' | 'proof' | 'keeps' | 'record' | 'rewards' | 'shop' | 'settings'

export interface BeliefState {
  state: ProofState
  line: string
  sure: Sure
  /** the words that changed on the last check, for the re-ink */
  inked: string | null
  /** the date of the proof the last check left */
  provedOn: string | null
  /** the student disagrees and hasn't taken a check: both views stay */
  disputed: { yours: string; on: string } | null
}
export type CheckStep = { id: string; i: number; picked: (number | null)[] } | null

export interface ImportFlow { step: 'idle' | 'consent' | 'reading' | 'review' | 'done'; rows: typeof IMPORT_READ; fixed: Record<string, Grade>; saved: number }

function seedBeliefs(): Record<string, BeliefState> {
  const out: Record<string, BeliefState> = {}
  for (const b of BELIEFS) {
    const base = STATE_OF[b.id] ?? 'not_started'
    out[b.id] = { state: base, line: b.line, sure: b.sure, inked: null, provedOn: null, disputed: null }
  }
  return out
}
/** the Plan riff's states, so the two tabs agree */
const STATE_OF: Record<string, ProofState> = { recursion: 'review_due', bst: 'practising', arrays: 'proven', sched: 'practising', git: 'you_said_so', graphs: 'not_started', project: 'not_started' }

const init = () => ({
  /** set by a section to ask the shell to show another one (a mark opening its day lives inside Proof) */
  jump: null as SectionId | null,
  beliefs: seedBeliefs(),
  check: null as CheckStep,
  claim: 'open' as 'open' | 'later' | 'checking' | 'proved' | 'missed',
  claimPicked: [] as (number | null)[],
  /* proof */
  day: 83 as number | null,
  branch: 'All' as string,
  /* memory */
  kept: KEPT.map((k) => ({ ...k })) as Kept[],
  paused: false,
  pickUps: 'On' as 'On' | 'Fewer' | 'Off',
  stillTrue: 'open' as 'open' | 'true' | 'fixed',
  /** the receipt line, set only after a forget succeeds */
  receipt: null as string | null,
  /* the academic record */
  rows: ROWS.map((r) => ({ ...r, revs: [...r.revs] })) as Row[],
  term: 'Sem 4' as string,
  replan: null as { rowId: string; was: Grade | null; line: string } | null,
  importFlow: { step: 'idle', rows: IMPORT_READ, fixed: {}, saved: 0 } as ImportFlow,
  cgpaKnown: true,
  cgpaTyped: null as number | null,
  /* rewards */
  points: 340,
  spent: 520,
  freezes: WEEKS.freezes,
  packThisWeek: false,
  bought: [] as ItemId[],
  /* settings */
  lang: 'English' as Lang,
  tone: 'Warm' as Tone,
  effort: 'Quick' as Effort,
  model: listedModels()[0]!,
  habits: true,
  habitsReset: false,
  lighter: null as { until: string } | null,
})
export type Record_ = ReturnType<typeof init>
export const record = proxy(init())

export function reset() {
  Object.assign(record, init())
}

/* ── beliefs ── */
export function startCheck(id: string) {
  const b = BELIEFS.find((x) => x.id === id)
  if (!b?.check) return
  record.check = { id, i: 0, picked: b.check.map(() => null) }
}
export function pick(n: number) {
  const c = record.check
  if (!c || c.picked[c.i] != null) return
  c.picked[c.i] = n
}
export function nextQ() {
  const c = record.check
  const b = c && BELIEFS.find((x) => x.id === c.id)
  if (!c || !b?.check) return
  if (c.i < b.check.length - 1) { c.i += 1; return }
  finishCheck()
}
export function cancelCheck() {
  record.check = null
}
/** score the check and move the belief: only what the evidence supports changes, and those words re-ink */
export function finishCheck() {
  const c = record.check
  const b = c && BELIEFS.find((x) => x.id === c.id)
  if (!c || !b?.check) return
  const right = c.picked.filter((p, k) => p === b.check![k]!.ok).length
  const passed = right >= Math.ceil(b.check.length * 0.66)
  const to = passed ? b.pass : b.miss
  const st = record.beliefs[b.id]!
  if (to) {
    st.inked = changed(st.line, to.line)
    st.state = to.state
    st.line = to.line
    st.sure = to.sure
  }
  st.provedOn = passed ? 'today' : null
  st.disputed = null
  record.check = null
}
/** the words of `to` that differ from `from` (common start and end kept), for the amber re-ink */
export function changed(from: string, to: string): string | null {
  const a = from.split(' ')
  const b = to.split(' ')
  let s = 0
  while (s < a.length && s < b.length && a[s] === b[s]) s++
  let e = 0
  while (e < a.length - s && e < b.length - s && a[a.length - 1 - e] === b[b.length - 1 - e]) e++
  const mid = b.slice(s, b.length - e).join(' ')
  return mid || null
}
export function dispute(id: string, yours = 'I know this') {
  const st = record.beliefs[id]
  if (st) st.disputed = { yours, on: 'today' }
}
export function undispute(id: string) {
  const st = record.beliefs[id]
  if (st) st.disputed = null
}

/* the claim offer (YOU-11) */
export function claimLater() { record.claim = 'later' }
export function claimStart() { record.claim = 'checking'; record.claimPicked = CLAIM.qs.map(() => null) }
export function claimPick(k: number, n: number) {
  if (record.claimPicked[k] != null) return
  record.claimPicked[k] = n
  if (record.claimPicked.every((p) => p != null)) {
    const right = record.claimPicked.filter((p, i) => p === CLAIM.qs[i]!.ok).length
    record.claim = right >= 2 ? 'proved' : 'missed'
    feel(right === CLAIM.qs.length ? 'firstTry' : right >= 2 ? 'proven' : 'notYet')
  }
}

/* ── memory (KNW-33..35) ── */
export function forget(id: string) {
  const k = record.kept.find((x) => x.id === id)
  record.kept = record.kept.filter((x) => x.id !== id)
  record.receipt = k ? `Forgot “${k.fact}”. It’s out of every chat and plan.` : null
  feel('forgot')
}
export function forgetAll() {
  const n = record.kept.length
  record.kept = []
  record.receipt = `Forgot all ${n}. Out of every chat, summary and plan.`
  feel('forgot')
}
export function keep(id: string) {
  const k = record.kept.find((x) => x.id === id)
  if (k) (k.status = 'active'), feel('saved')
}
export function decline(id: string) {
  record.kept = record.kept.filter((x) => x.id !== id)
}
export function edit(id: string, fact: string) {
  const k = record.kept.find((x) => x.id === id)
  if (k && fact.trim()) Object.assign(k, { fact: fact.trim(), from: 'You edited it', day: 'today' }), feel('saved')
}
export function answerStillTrue(yes: boolean, fix?: string) {
  record.stillTrue = yes ? 'true' : 'fixed'
  feel(yes ? 'right' : 'sheepish')
  if (!yes && fix) edit('k3', fix)
}
export function download() {
  const body = JSON.stringify({ student: 'you', memories: record.kept.map(({ group, fact, from, day }) => ({ group, fact, from, day })) }, null, 2)
  if (typeof URL === 'undefined' || typeof document === 'undefined' || !URL.createObjectURL) return
  const a = document.createElement('a')
  a.href = URL.createObjectURL(new Blob([body], { type: 'application/json' }))
  a.download = 'what-plux-keeps.json'
  a.click()
  URL.revokeObjectURL(a.href)
}

/* ── the academic record (T198, T199, T205) ── */
export function setGrade(rowId: string, g: Grade) {
  const r = record.rows.find((x) => x.id === rowId)
  if (!r || r.grade === g) return
  r.revs.unshift({ day: 'today', was: r.grade, by: 'You' })
  record.replan = { rowId, was: r.grade, line: REPLAN_LINE(r.code) }
  r.grade = g
  feel('replan')
}
export function undoGrade() {
  const p = record.replan
  const r = p && record.rows.find((x) => x.id === p.rowId)
  if (!p || !r) return
  r.grade = p.was
  r.revs.shift()
  record.replan = null
  feel('replan')
}
export function importStep(step: ImportFlow['step']) {
  record.importFlow.step = step
  if (step === 'reading') feel('looking')
  if (step === 'reading') setTimeout(() => { if (record.importFlow.step === 'reading') record.importFlow.step = 'review' }, 1400)
}
export function importFix(code: string, g: Grade) {
  record.importFlow.fixed[code] = g
}
export function importConfirm() {
  const f = record.importFlow
  for (const x of f.rows) {
    const g = f.fixed[x.code] ?? x.grade
    const r = record.rows.find((y) => y.code === x.code)
    if (r && r.grade !== g) { r.revs.unshift({ day: 'today', was: r.grade, by: 'Transcript' }); r.grade = g; r.source = 'transcript' }
  }
  f.saved = f.rows.length
  f.step = 'done'
  feel('proven')
}
export function addTypedRow(term: string) {
  const n = record.rows.filter((r) => r.term === term).length + 1
  record.rows.push({ id: `${term}-new-${n}`, term, code: 'New', t: 'A course you typed', cr: 6, grade: null, source: 'typed', revs: [] })
}
/** completed CGPA from the rows (credit-weighted), or null when it's unknown and must be asked */
export function cgpa(): number | null {
  if (!record.cgpaKnown) return record.cgpaTyped
  const graded = record.rows.filter((r) => r.grade)
  const cr = graded.reduce((a, r) => a + r.cr, 0)
  if (!cr) return null
  return Math.round((graded.reduce((a, r) => a + GRADE_POINT[r.grade!] * r.cr, 0) / cr) * 100) / 100
}

/* ── rewards (ECO-02, 03d) ── */
export function blockedReason(id: ItemId): string | null {
  const it = SHOP.find((x) => x.id === id)
  if (!it) return 'Not in the shop'
  if (id === 'pack' && record.packThisWeek) return 'One a week. Back on Monday.'
  if (id === 'freeze' && record.freezes >= 2) return 'You hold 2, the most.'
  if ((id === 'theme' || id === 'character') && record.bought.includes(id)) return 'Yours already'
  if (record.points < it.price) return `${it.price - record.points} more points`
  return null
}
export function buy(id: ItemId) {
  const it = SHOP.find((x) => x.id === id)
  if (!it || blockedReason(id)) return false
  record.points -= it.price
  record.spent += it.price
  record.bought.push(id)
  if (id === 'pack') record.packThisWeek = true
  if (id === 'freeze') record.freezes += 1
  return true
}

/* ── habits and the lighter week ── */
export function resetHabits() {
  record.habitsReset = true
}
