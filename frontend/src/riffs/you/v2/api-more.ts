/**
 * You v1, lane B (integration first draft, wbs/3.14-integration): the live calls behind Record, Rewards and Settings.
 * Fetchers and pure adapters live here, plus `more`, a small
 * proxy of what only the live backend knows (stamp counts, the habit line, the model list). Every loader writes
 * only when the call was live; otherwise the sample in data.ts stays on screen.
 * Import direction: record.ts and the sections import this file; this file never imports record.ts.
 */
import { proxy } from 'valtio/vanilla'
import { ApiError, api, get, liveOr, post, sid } from '@/api/client'
import { GRADE_POINT, HOWTOS, SHOP, type Grade, type ItemId, type Row } from './data'

const S = () => `/api/students/${encodeURIComponent(sid())}`

/* ── backend shapes (prototype/api/*.py) ── */
/** habits.py GET /{sid}/habits */
export interface HabitsApi { opted_in: boolean; weeks: unknown[]; line: string | null; offer?: string | null; kind?: string | null }
/** main.py GET /api/models */
export interface ModelsApi { models: { id: string; efforts: string[]; tools: boolean }[]; default: string | null; show_picker: boolean }
/** rewards.py compute(): GET /rewards and POST /rewards/shop/{item} */
export interface RewardsApi {
  stamps: Record<string, number>
  chalk: { total: number; tier: number; to_next: number }
  wallet: number
  streak: { streak: number; kept_weeks: number; this_week: { proof_days: number; target: number; kept: boolean } }
  comeback: { count: number }
  shop: { id: string; price: number; blocked_reason: string | null }[]
  bought: { item: string; price: number; day: number }[]
}
/** progress.py compute(): GET /progress */
export interface ProgressApi { points: number; streak: number; heatmap: { day: number; checks: number }[]; this_week: { checks: number; topics: number } }
/** views.change_cards: GET /history */
export interface ChangeCardApi { version: number; why: string | null; trigger_words?: string }
/** academic_record.py RecordSnapshot (AcademicRecordRow in experiments/prototype_1_3/academic_record.py) */
export interface RecordRowApi {
  term: number; course_code: string; credits: number; grade_scale: number; grade: number
  result: 'passed' | 'failed'; backlog: boolean; repeat: boolean; source: 'student' | 'transcript' | 'admin'; revision: number
}
export interface RecordApi { records: RecordRowApi[]; credits_done_by_term: Record<string, number> }
export interface RecordWriteApi { row: RecordRowApi; replan: { status: 'replanned' | 'unchanged'; version: number } }
/** support_data/howtos.json via GET /api/howtos */
export interface HowtoApi { id: string; task: string; steps: string[]; documents: string[] }

/* ── what only the live backend knows ── */
export const more = proxy({
  habits: { live: false, line: null as string | null, weeks: 0 },
  models: { live: false, list: null as string[] | null, showPicker: false },
  rewards: { live: false, stamps: null as Record<string, number> | null, blocked: {} as Partial<Record<ItemId, string | null>> },
  /** proof-days this week and the run of kept weeks: from rewards when live, else this week from progress */
  week: { live: false, thisWeek: null as number | null, target: null as number | null, kept: null as number | null, comebacks: null as number | null },
  record: { live: false, revision: {} as Record<string, number>, creditsDone: null as number | null },
  history: { live: false, latest: null as string | null },
  howtos: { live: false, list: null as typeof HOWTOS | null },
})

/* ── adapters (pure; tested without a backend) ── */
export function toHabits(r: HabitsApi) {
  return { optedIn: r.opted_in, line: r.line, weeks: r.weeks.length }
}
/** an empty list (no model configured) is not live: the sample stays */
export function toModels(r: ModelsApi): { list: string[]; showPicker: boolean } | null {
  if (!r.models.length) return null
  const ids = r.models.map((m) => m.id)
  const list = r.default && ids.includes(r.default) ? [r.default, ...ids.filter((x) => x !== r.default)] : ids
  return { list, showPicker: r.show_picker }
}
const SHOP_IDS = new Set<string>(SHOP.map((x) => x.id))
const isItem = (x: string): x is ItemId => SHOP_IDS.has(x)
/** rewards.cant_buy codes in the screen's words */
export function reasonWords(code: string | null, price: number, wallet: number): string | null {
  if (!code) return null
  if (code === 'holding_max') return 'You hold 2, the most.'
  if (code === 'weekly_limit') return 'One a week. Back on Monday.'
  if (code === 'short') return `${Math.max(0, price - wallet)} more points`
  return 'Not in the shop'
}
export function toRewards(r: RewardsApi) {
  const bought = r.bought.map((b) => b.item).filter(isItem)
  const blocked: Partial<Record<ItemId, string | null>> = {}
  for (const it of r.shop) if (isItem(it.id)) blocked[it.id] = reasonWords(it.blocked_reason, it.price, r.wallet)
  return {
    points: r.wallet,
    spent: r.bought.reduce((a, b) => a + b.price, 0),
    // GAP: rewards has no freeze-used ledger, so "held" is the count bought (the same count cant_buy limits).
    freezes: bought.filter((x) => x === 'freeze').length,
    packThisWeek: r.shop.find((x) => x.id === 'pack')?.blocked_reason === 'weekly_limit',
    bought,
    blocked,
    stamps: r.stamps,
    week: { thisWeek: r.streak.this_week.proof_days, target: r.streak.this_week.target, kept: r.streak.streak, comebacks: r.comeback.count },
  }
}
/** proof-days this week from progress: heatmap ends today, weeks are day // 7 buckets (the same as rewards) */
export function thisWeekFromProgress(p: ProgressApi): number | null {
  const today = p.heatmap.at(-1)?.day
  if (today == null) return null
  const week0 = Math.floor(today / 7) * 7
  return p.heatmap.filter((h) => h.day >= week0 && h.checks > 0).length
}
const LETTERS = (Object.entries(GRADE_POINT) as [Grade, number][]).sort((a, b) => b[1] - a[1])
/** a grade on any scale, as the nearest letter on the 10-point scale */
export function toLetter(grade: number, scale: number): Grade {
  const p = (grade / scale) * 10
  return LETTERS.reduce((best, cur) => (Math.abs(cur[1] - p) < Math.abs(best[1] - p) ? cur : best))[0]
}
export const rowId = (term: number, code: string) => `Sem ${term}-${code}`
export function toRows(r: RecordApi): { rows: Row[]; revision: Record<string, number>; creditsDone: number } {
  const revision: Record<string, number> = {}
  const rows = r.records.map((x): Row => {
    const id = rowId(x.term, x.course_code)
    revision[id] = x.revision
    return {
      id, term: `Sem ${x.term}`, code: x.course_code,
      t: '', // GAP: the record has no course title; GET /record would need a name per course_code.
      cr: x.credits, grade: toLetter(x.grade, x.grade_scale),
      backlog: x.backlog || undefined, repeat: x.repeat || undefined,
      source: x.source === 'student' ? 'typed' : x.source,
      revs: [], // GAP: past revisions need GET /record?term=&course_code= per row; not loaded in this draft.
    }
  })
  const creditsDone = Object.values(r.credits_done_by_term).reduce((a, b) => a + Number(b), 0)
  return { rows, revision, creditsDone }
}
export function toHowtos(list: HowtoApi[]): typeof HOWTOS {
  return list.map((h) => ({ id: h.id, t: h.task, steps: h.steps, docs: h.documents.join(', ') }))
}

/* ── loaders: each writes `more` only when live and returns the adapted value (or null) for the caller to apply ── */
export async function loadHabits() {
  const { data, live } = await liveOr(async () => toHabits(await get<HabitsApi>(`${S()}/habits`)), null, 'you habits')
  if (live && data) Object.assign(more.habits, { live: true, line: data.line, weeks: data.weeks })
  return live ? data : null
}
export async function setHabitsOptIn(on: boolean): Promise<boolean> {
  try { await post(`${S()}/habits/opt-in`, { on }); return true } catch { return false }
}
export async function loadModels() {
  const { data, live } = await liveOr(async () => toModels(await get<ModelsApi>('/api/models')), null, 'you models')
  if (live && data) Object.assign(more.models, { live: true, list: data.list, showPicker: data.showPicker })
  return live ? data : null
}
export async function loadRewards() {
  const { data, live } = await liveOr(async () => toRewards(await get<RewardsApi>(`${S()}/rewards`)), null, 'you rewards')
  if (live && data) applyRewardsMore(data)
  return live ? data : null
}
function applyRewardsMore(d: ReturnType<typeof toRewards>) {
  Object.assign(more.rewards, { live: true, stamps: d.stamps, blocked: d.blocked })
  Object.assign(more.week, { live: true, ...d.week })
}
/** the server's answer to a buy (the whole rewards view), or null when it refused or wasn't reached */
/** POST the buy. The answer is the new wallet, or the server's refusal in words (its `detail`, when it sends one). */
export async function buyLive(item: ItemId): Promise<{ d: ReturnType<typeof toRewards> } | { refused: string }> {
  try {
    const d = toRewards(await post<RewardsApi>(`${S()}/rewards/shop/${encodeURIComponent(item)}`))
    applyRewardsMore(d)
    return { d }
  } catch (e) {
    console.warn('[funda] you shop buy', e)
    let why = 'The shop didn’t answer. Nothing was spent; try again in a moment.'
    if (e instanceof ApiError) {
      try { const b = JSON.parse(e.body) as { detail?: unknown }; if (typeof b.detail === 'string') why = `${b.detail} Nothing was spent.` } catch { /* not JSON */ }
      if (e.status >= 400 && e.status < 500 && why.startsWith('The shop')) why = 'The shop said no. Nothing was spent.'
    }
    return { refused: why }
  }
}
export async function loadProgress() {
  const { data, live } = await liveOr(() => get<ProgressApi>(`${S()}/progress`), null, 'you progress')
  // rewards, when live, already set the week; progress only fills this week's proof-days
  if (live && data && !more.rewards.live) {
    const n = thisWeekFromProgress(data)
    if (n != null) Object.assign(more.week, { live: true, thisWeek: n })
  }
  return live ? data : null
}
export async function loadHistory() {
  const { data, live } = await liveOr(() => get<ChangeCardApi[]>(`${S()}/history?limit=1`), null, 'you history')
  if (live && data?.[0]) Object.assign(more.history, { live: true, latest: data[0].why ?? null })
  return live ? data : null
}
export async function loadRecord() {
  const { data, live } = await liveOr(async () => toRows(await get<RecordApi>(`${S()}/record`)), null, 'you record')
  if (live && data && data.rows.length) Object.assign(more.record, { live: true, revision: data.revision, creditsDone: data.creditsDone })
  return live && data && data.rows.length ? data : null
}
/** PATCH one grade; on success the replan line comes from the newest change card. Null when not live or refused. */
export async function patchGrade(r: Row, g: Grade): Promise<{ line: string } | null> {
  const expected = more.record.revision[r.id]
  if (!more.record.live || expected == null) return null
  const term = Number(r.term.replace(/\D/g, ''))
  try {
    const w = await api<RecordWriteApi>(`${S()}/record`, {
      method: 'PATCH', json: { term, course_code: r.code, expected_revision: expected, grade: GRADE_POINT[g], grade_scale: 10, result: g === 'FF' ? 'failed' : 'passed' },
    })
    more.record.revision[r.id] = w.row.revision
    if (w.replan.status === 'unchanged') return { line: 'Your plan didn’t need to move.' }
    await loadHistory()
    return { line: more.history.latest ?? `Your plan moved to version ${w.replan.version}.` }
  } catch (e) {
    console.warn('[funda] you record patch', e)
    return null
  }
}
/** POST one typed row (RecordAdd needs credits, grade and result, so a grade is required). Returns an error line or null. */
export async function addRecordRow(row: { term: number; code: string; credits: number; grade: Grade }): Promise<string | null> {
  if (underTest() && !seam.sendUnderTest) return 'Not available here.'
  try {
    await api<RecordWriteApi>(`${S()}/record`, {
      method: 'POST', json: { term: row.term, course_code: row.code.trim(), credits: row.credits, grade: GRADE_POINT[row.grade], grade_scale: 10, result: row.grade === 'FF' ? 'failed' : 'passed' },
    })
    return null
  } catch (e) {
    console.warn('[funda] you record add', e)
    return e instanceof ApiError && e.status === 409 ? 'That course is already in this term. Change its grade there instead.' : 'Couldn’t save that row. Nothing changed; try again.'
  }
}
/** the CGPA the student typed (onboarding.ProfileUpdate.cgpa); the plan is rebuilt as a student change */
/** Sent only when the record view itself is live, so a sample view never rebuilds a real student's plan. A blocked or
 *  planning answer (outcomes.blocked_answer / planning_answer: 200 with error) is not a success. */
/** test seam: lets one vitest drive saveCgpa against a mocked client (nothing else reads it) */
export const seam = { sendUnderTest: false }
export async function saveCgpa(cgpa: number, force = false): Promise<boolean> {
  if ((!more.record.live && !force) || (underTest() && !seam.sendUnderTest)) return false
  try {
    const r = await post<{ error?: string; detail?: unknown }>(`${S()}/profile`, { cgpa })
    if (r && typeof r === 'object' && 'error' in r) { console.warn('[funda] you cgpa blocked', r); return false }
    return true
  } catch (e) { console.warn('[funda] you cgpa', e); return false }
}
export async function loadHowtos() {
  const { data, live } = await liveOr(async () => toHowtos(await get<HowtoApi[]>('/api/howtos')), null, 'you howtos')
  if (live && data?.length) Object.assign(more.howtos, { live: true, list: data })
  return live ? data : null
}

/* Memory pause, export and forget-all are wired by lane A in api.ts (pauseK, downloadK, forgetAllK); not duplicated here. */

/** the sections start their loaders on mount; not under vitest, so the sample-data tests stay offline */
export const underTest = () => typeof process !== 'undefined' && !!process.env?.VITEST
