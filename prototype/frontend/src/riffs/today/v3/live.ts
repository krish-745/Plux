/**
 * Today riff v3: the adapters (copied from v2) from the backend's answers to the shapes the screen draws (Step, Card, Todo, Pack,
 * WeekCard). Pure: no fetch, no store. A live answer that is empty stays empty (an empty deck is an empty deck, never
 * the sample); the sample only shows while the backend has not answered at all (state.ts, api.ts `live`).
 */
import type { Card, Kind, Pack, Step, Tier, Todo, WeekCard, WeekDay } from './data'

/* ── raw shapes (only the fields read here) ── */
export type RawBlock = { topic?: string; topic_name?: string; reason?: string; reason_words?: string; why?: string; minutes?: number; assessed?: number; checks_left?: number | null }
export type RawChange = { version: number; initial?: boolean; trigger_words?: string; inserted?: string[] }
export type RawToday = { step?: RawBlock | null; alternatives?: RawBlock[]; holiday_off?: boolean; exam_week?: boolean; calendar_reminders?: { kind?: string; message?: string }[]; week_minutes?: number; blocks_open?: number; blocks_total?: number; status?: string; changes?: RawChange[] }
export type RawDeckCard = { question_id: string; topic: string; topic_name?: string; kind: 'recall' | 'chocolate' | 'practice'; format?: string; text?: string; stem?: string | null; options?: string[] | null }
export type RawDeck = { day?: number; status?: string; cards?: RawDeckCard[]; results?: { question_id: string; correct: boolean }[] }
export type RawTodoCard = { id: number; kind?: string; status?: string; title?: string; action?: string; minutes?: number; by?: string; why?: { goal?: string; card?: string }; source?: { label?: string; citation?: string }; check?: string }
export type RawTodos = { status?: string; coming_up?: RawTodoCard[] }
export type RawPack = { tier: Tier; word: string; every: string; have: number; need: number; ready: boolean; contents: string[] }
export type RawDay = { on: string; d: string; date: string; label: { word: string; kind: 'event' | 'exam' | 'holiday' } | null; sessions: { id: string; t: string; kind: 'review' | 'practice' | 'new' | 'revision'; m: number; card?: string; at?: string; course?: string | null; course_code?: string | null }[] }
export type RawDays = { today?: string; days?: RawDay[]; budget_minutes?: number; minutes?: number; unscheduled?: { topic: string; name: string; reason?: string }[] }
export type RawCalendar = {
  today?: string; exams?: { id: string; exam_date: string; course_id: string }[]
  days?: { on: string; holiday?: string | { name?: string; label?: string } | null; assessments?: { kind?: string }[]; events?: { label?: string; event?: string }[] }[]
  busy?: KeptDay[]
}

const cap = (s: string) => (s ? s[0]!.toUpperCase() + s.slice(1) : s)

/** A day the student keeps free (calendar_busy): the day's own `busy` on /plan/days, or the calendar's busy[]. */
export type KeptDay = { on?: string; label?: string | null; word?: string | null; minutes_free?: number | null }

/** The week with each kept-free day named by its label ("Hackathon"), the way a holiday is, so the wheel and the week
 *  row say it instead of showing an empty, free day. A day the calendar already labels keeps its label. */
export function withKept(raw: RawDays | undefined, kept: KeptDay[] = []): RawDays | undefined {
  if (!raw?.days) return raw
  return {
    ...raw,
    days: raw.days.map((d) => {
      const own = (d as { busy?: unknown; kept_free?: KeptDay | null })
      const b = own.kept_free ?? (own.busy && typeof own.busy === 'object' ? (own.busy as KeptDay) : kept.find((x) => x.on === d.on))
      const word = b?.word?.trim() || b?.label?.trim()
      return d.label || !word ? d : { ...d, label: { word: cap(word), kind: 'event' as const } }
    }),
  }
}

/** The step for the minutes asked: the planner's first open block. null when there is nothing open (a holiday, or every check done). */
export function liveStep(raw: RawToday | undefined): Step | null {
  const b = raw?.step
  if (!b) return null
  return { id: `blk-${b.topic ?? 'step'}`, title: b.topic_name ?? b.topic ?? 'Your step', why: b.why ?? '', rule: cap(b.reason_words ?? 'Next on your plan'), min: b.minutes ?? 0, topic: b.topic, line: stepLine(b, raw) }
}

export const liveAlts = (raw: RawToday | undefined): Step[] =>
  (raw?.alternatives ?? []).map((b) => ({ id: `blk-${b.topic ?? ''}`, title: b.topic_name ?? b.topic ?? 'Another step', why: b.why ?? '', rule: cap(b.reason_words ?? 'Another way in'), min: b.minutes ?? 0, topic: b.topic, line: stepLine(b, raw) }))

/** The checks a topic takes to count as proven (the planner's GATE_N). GAP: /today doesn't send it, so it's assumed. */
const CHECKS = 3
const qs = (n: number) => `${n} question${n === 1 ? '' : 's'}`
/** The line under the step's title: where this student is on this topic and what tonight does about it (the sample's
 *  "You stopped at the base case. Tonight starts one step after it."). Never the reason sentence, which "Why this"
 *  already shows. Empty when the block carries nothing to say, and the week's numbers stand in. */
export function stepLine(b: RawBlock, raw?: RawToday): string {
  const n = b.assessed ?? 0
  const out: string[] = []
  if (b.checks_left != null) {
    const taken = Math.max(0, CHECKS - b.checks_left)
    out.push(taken ? `You’ve taken ${taken} of its ${CHECKS} checks.` : 'First check on this one.')
    if (n) out.push(n >= b.checks_left ? `Get tonight’s ${qs(n)} right and it’s proven.` : `Tonight asks ${n} more question${n === 1 ? '' : 's'}.`)
    return out.join(' ')
  }
  const change = raw?.changes?.find((c) => !c.initial && !!b.topic && c.inserted?.includes(b.topic))
  if (change) out.push(`New in your plan at version ${change.version}${change.trigger_words ? `, after ${change.trigger_words}` : ''}.`)
  if (n) out.push(`${b.minutes ?? 0} minutes, then ${qs(n)} to show it.`)
  return out.join(' ')
}

/** What the page says when no step is open. */
export const noStepWords = (raw: RawToday | undefined) =>
  raw?.holiday_off ? 'Today is a holiday, so nothing is asked of you.' : 'Every check on this week’s plan is done.'

/** The line under the step: the calendar's own reminder when there is one, else the week's numbers. */
export function liveLine(raw: RawToday | undefined): string {
  const r = raw?.calendar_reminders?.[0]?.message
  if (r) return r
  if (raw?.blocks_total) return `${raw.blocks_open ?? 0} of ${raw.blocks_total} blocks are still open this week.`
  return 'Nothing is planned yet.'
}

const KINDS: Record<RawDeckCard['kind'], { kind: Kind; line: (t: string) => string }> = {
  recall: { kind: 'recall', line: (t) => `${t} is due a refresh. Asked again, as practice.` },
  practice: { kind: 'recall', line: (t) => `A practice question on ${t}.` },
  chocolate: { kind: 'chocolate', line: () => 'A hard one. Optional.' },
}

/** The deck's cards. Only multiple-choice cards can be drawn as buttons, so the rest are left out (the server still counts them). */
export function adaptDeck(raw: RawDeck | undefined): { cards: Card[]; answered: Record<string, 'right' | 'wrong'>; day: number | null } {
  const results = new Map((raw?.results ?? []).map((r) => [r.question_id, r.correct]))
  const cards: Card[] = []
  const answered: Record<string, 'right' | 'wrong'> = {}
  for (const c of raw?.cards ?? []) {
    if (c.format !== 'mcq' || !c.options?.length) continue
    const name = c.topic_name ?? c.topic
    const k = KINDS[c.kind] ?? KINDS.practice
    const ask = [c.stem, c.text].filter(Boolean).join(' ')
    cards.push({ id: `dk-${c.question_id}`, kind: k.kind, title: name, line: k.line(name), optional: c.kind === 'chocolate', q: { ask, options: [...c.options, 'Don’t know'], right: '', says: '' }, live: { questionId: c.question_id }, topic: c.topic, skill: c.topic })
    const r = results.get(c.question_id)
    if (r !== undefined) answered[`dk-${c.question_id}`] = r ? 'right' : 'wrong'
  }
  return { cards, answered, day: raw?.day ?? null }
}

/** "2026-10-25" → "Sun 25 Oct"; anything else as it came. */
export function dayWords(iso: string): string {
  const d = /^\d{4}-\d{2}-\d{2}$/.test(iso) ? new Date(`${iso}T12:00:00`) : null
  if (!d || Number.isNaN(d.getTime())) return iso
  return `${['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][d.getDay()]} ${d.getDate()} ${['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][d.getMonth()]}`
}
const TODO_TYPE: Record<string, Todo['type']> = { Join: 'campus', Visit: 'campus', Attend: 'campus', Meet: 'campus' }
/** The route's action without its trailing time ("Read: Class Five, Iterating, about 10 minutes" → "Read: Class Five,
 *  Iterating"): the minutes are said once, in the row's meta. */
export const todoTitle = (action: string) => action.replace(/[,;(\s–—-]*\b(?:about|around|roughly|~)?\s*\d+\s*(?:minutes?|mins?)\b\)?\.?\s*$/i, '').trim() || action
/** A to-do card as the row draws it. The planner gives a title, an action, minutes and a date; the rest is said plainly. */
export function adaptTodos(raw: RawTodos | undefined): Todo[] {
  if (raw?.status !== 'ready') return []
  return (raw.coming_up ?? []).map((c) => ({
    id: `td-${c.id}`, liveId: c.id, liveStatus: c.status, type: TODO_TYPE[c.kind ?? ''] ?? 'plux', kind: cap(c.kind ?? 'To do'), t: todoTitle(c.action ?? c.title ?? 'A step outside'),
    path: [c.why?.goal, c.why?.card].filter((x): x is string => !!x), source: c.source?.citation ?? c.source?.label ?? 'Your plan',
    where: `Anywhere, ${c.minutes ?? 20} min`, when: c.by ? `By ${dayWords(c.by)}` : 'This week', check: `A 2-minute check on ${c.why?.card ?? 'it'}`,
  }))
}
export const todoStatus = (s?: string): 'open' | 'added' | 'skipped' | 'proven' =>
  s === 'accepted' ? 'added' : s === 'skipped' ? 'skipped' : s === 'done' ? 'proven' : 'open'
/** The to-do skip reasons the server takes, for the words the sheet offers. */
export const SKIP_REASON: Record<string, 'not_relevant' | 'no_time' | 'not_interested' | 'already_done' | 'other'> = {
  'Not this week': 'no_time', 'Not my goal': 'not_relevant', 'Already done': 'already_done', 'Something else': 'other',
}

export const adaptPacks = (raw: { packs?: RawPack[] } | undefined): Pack[] =>
  (raw?.packs ?? []).map((p) => ({ tier: p.tier, word: p.word, every: p.every, have: p.have, need: p.need, contents: p.contents }))

const SHORT: WeekDay[] = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
const SESSION_KIND: Record<string, Kind> = { review: 'recall', practice: 'checkin', new: 'recap', revision: 'recall' }
const ART_BY_KIND: Record<Kind, string> = { step: 'rocket', warm: 'chai', recall: 'loop', recap: 'book', teach: 'pencil', insider: 'megaphone', chocolate: 'bolt', quest: 'flag', checkin: 'exam' }

/**
 * The week's other days as wheel cards. `todayIdx` is today's weekday (0 = Monday), what the proof strip rings.
 * `ahead` are the days after today and `behind` the days before it, each in date order: the planner sends a rolling
 * week (today, then the six days after it, 6 Dec), and a Monday-aligned one still works.
 * One face per thing: days off in a row under one word are one card ("Holiday · Mon and Tue"), and a topic planned on
 * two days (or already in today's deck, `shown`) is one card that names its days, never the same face twice. Two
 * sessions a day; a short week takes more of its real sessions, a day at a time, until the wheel's loop is full (`min`).
 */
export function weekCards(raw: RawDays | undefined, min = 0, shown: ReadonlySet<string> = new Set()): { cards: WeekCard[]; ahead: WeekCard[]; behind: WeekCard[]; todayIdx: number } {
  const days = raw?.days ?? []
  const today = raw?.today
  const todayIdx = today ? weekdayOf(today) : 4
  const others = days.filter((d) => d.on !== today)
  type Built = WeekCard & { word?: string; on?: string; back: boolean }
  const build = (take: ReadonlyMap<string, number>) => {
    const cards: Built[] = []
    const byTopic = new Map<string, Built>()
    days.forEach((d, i) => {
      if (d.on === today) return
      const back = !!today && d.on < today
      const wd = SHORT[weekdayOf(d.on)]!
      const ss = d.sessions.slice(0, take.get(d.on))
      const word = d.label?.word ?? 'Free'
      const prev = cards[cards.length - 1]
      if (!ss.length && prev?.id.endsWith('-free') && prev.word === word && prev.back === back && days[i - 1]?.on === prev.on) {
        prev.days!.push(wd)
        prev.title = `${word} · ${prev.days!.length > 2 ? prev.days!.join(', ') : prev.days!.join(' and ')}`
        prev.on = d.on
        return
      }
      if (!ss.length) cards.push({ id: `wk-${d.on}-free`, day: wd, kind: 'warm', title: word, art: 'chai', word, days: [wd], on: d.on, back })
      for (const s of ss) {
        const key = s.card ?? s.t
        if (shown.has(key)) continue
        const seen = byTopic.get(key)
        if (seen) { seen.days!.push(wd); continue }
        const kind = SESSION_KIND[s.kind] ?? 'recall'
        const c: Built = { id: `wk-${d.on}-${s.id}`, day: wd, days: [wd], kind, title: s.t, art: ART_BY_KIND[kind], topic: s.card, back }
        byTopic.set(key, c)
        cards.push(c)
      }
    })
    return cards
  }
  const take = new Map(others.map((d) => [d.on, Math.min(2, d.sessions.length)]))
  let cards = build(take)
  for (let grew = true; grew && cards.length < min;) {
    grew = false
    for (const d of others) {
      if (cards.length >= min) break
      if (take.get(d.on)! < d.sessions.length) { take.set(d.on, take.get(d.on)! + 1); grew = true; cards = build(take) }
    }
  }
  const strip = ({ word: _w, on: _o, back: _b, ...c }: Built): WeekCard => c
  const behind = cards.filter((c) => c.back).map(strip)
  const ahead = cards.filter((c) => !c.back).map(strip)
  return { cards: [...behind, ...ahead], ahead, behind, todayIdx }
}

/** The week's sessions as the courses that teach them (each session names its course), for a card-less topic's
 *  subject (base/cards/family.ts): a course per session, feeding that session's topic by name and by id. */
export function sessionCourses(raw: RawDays | undefined): { code?: string | null; name?: string | null; feeds: string[] }[] {
  return (raw?.days ?? []).flatMap((d) => d.sessions.filter((x) => x.course || x.course_code).map((x) => ({ code: x.course_code, name: x.course, feeds: [x.t, ...(x.card ? [x.card] : [])] })))
}
const weekdayOf = (on: string) => (new Date(`${on}T12:00:00`).getDay() + 6) % 7
/** the Monday of the week a date falls in, as an ISO date */
function mondayOf(on: string) {
  const d = new Date(`${on}T12:00:00`)
  d.setDate(d.getDate() - weekdayOf(on))
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

/** The proof-days of this week, by weekday index (0 = Monday): days the student passed a check, from the heatmap. */
export function proofWeek(progress: { heatmap?: { day: number; checks: number }[] } | undefined, clockDay: number | undefined, weekdayIdx: number): number[] {
  if (!progress?.heatmap || clockDay === undefined) return []
  const monday = Math.floor(clockDay) - weekdayIdx
  return progress.heatmap.filter((h) => h.checks > 0 && h.day >= monday && h.day <= Math.floor(clockDay)).map((h) => h.day - monday)
}

const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
/** The student's own dated exams, soonest first, with days to go from the calendar's today. */
export function liveExams(cal: RawCalendar | undefined): { id: string; course: string; what: string; when: string; inDays: number }[] {
  if (!cal?.today) return []
  const t0 = new Date(`${cal.today}T12:00:00`).getTime()
  return (cal.exams ?? []).map((e) => {
    const d = new Date(`${e.exam_date}T12:00:00`)
    return { id: e.id, course: e.course_id, what: 'Exam', when: `${SHORT[(d.getDay() + 6) % 7]} ${d.getDate()} ${MONTHS[d.getMonth()]}`, inDays: Math.round((d.getTime() - t0) / 86400000) }
  }).filter((e) => e.inDays >= 0).sort((a, b) => a.inDays - b.inDays)
}

/** The calendar's word for each day of the week (0 = Monday): a fest, an exam, a holiday. */
export function dayLabels(raw: RawDays | undefined): Record<number, { word: string; kind: 'event' | 'exam' | 'holiday' }> {
  /* keyed by weekday (0 = Monday) for this calendar week's strip; a rolling week's days past Sunday are next week's */
  const out: Record<number, { word: string; kind: 'event' | 'exam' | 'holiday' }> = {}
  const week = raw?.today ? mondayOf(raw.today) : null
  ;(raw?.days ?? []).forEach((d) => { if (d.label && (!week || mondayOf(d.on) === week)) out[weekdayOf(d.on)] = d.label })
  return out
}

/** The plan's days with this calendar week's earlier days added from the calendar (GET /calendar/student), as days
 *  with their word and no sessions. The planner's week rolls from today, so Monday's holiday would drop off the week
 *  strip and the "nothing placed" row on a Wednesday; the calendar still has it. Same words as the planner's labels. */
export function withCalendarWeek(raw: RawDays | undefined, cal: RawCalendar | undefined): RawDays | undefined {
  if (!raw?.today || !cal?.days?.length) return raw
  const have = new Set((raw.days ?? []).map((d) => d.on))
  const week = mondayOf(raw.today)
  const extra: RawDay[] = cal.days.filter((d) => !have.has(d.on) && d.on < raw.today! && mondayOf(d.on) === week).map((d) => ({
    on: d.on, d: SHORT[weekdayOf(d.on)]!, date: String(Number(d.on.slice(8))), label: calendarLabel(d), sessions: [],
  }))
  return extra.length ? { ...raw, days: [...extra, ...(raw.days ?? [])].sort((a, b) => a.on.localeCompare(b.on)) } : raw
}
/** prototype/api/riff_pages.py _label: a holiday, else an exam, else the first event */
function calendarLabel(d: NonNullable<RawCalendar['days']>[number]): RawDay['label'] {
  const h = d.holiday
  if (h) return { word: typeof h === 'string' ? h : h.name ?? h.label ?? 'Holiday', kind: 'holiday' }
  if ((d.assessments ?? []).some((a) => a.kind === 'exam')) return { word: 'Exam', kind: 'exam' }
  const e = (d.events ?? []).map((x) => x.label ?? x.event).find((w): w is string => !!w)
  return e ? { word: e, kind: 'event' } : null
}

/** The planner's week in numbers, for the "This week's plan" row: sessions placed, their minutes against the budget,
 *  what didn't fit (and why), tonight's first slot, and the days labelled (holidays, fests) with nothing on them. */
export function weekPlan(raw: RawDays | undefined) {
  const days = raw?.days ?? []
  const sessions = days.reduce((n, d) => n + d.sessions.length, 0)
  const tonight = days.find((d) => d.on === raw?.today)?.sessions ?? []
  const off = days.filter((d) => d.label && !d.sessions.length).map((d) => ({ day: `${SHORT[weekdayOf(d.on)]!} ${Number(d.on.slice(8))}`, word: d.label!.word, kind: d.label!.kind }))
  return {
    sessions, minutes: raw?.minutes ?? 0, budget: raw?.budget_minutes ?? 0,
    unfit: raw?.unscheduled ?? [],
    tonight: tonight[0]?.at ? { at: tonight[0].at, n: tonight.length } : null,
    off,
  }
}

/** Today's deck by topic, in dealt order: two questions on one topic are one face. The face stands for the picked
 *  question, else the next open one, else the first, so the play order inside stays as dealt. */
export function byTopic<T extends { id: string; topic?: string }>(cards: readonly T[], sel: string, done: (id: string) => boolean): { card: T; all: T[] }[] {
  const groups = new Map<string, T[]>()
  for (const c of cards) { const k = c.topic ?? c.id; groups.set(k, [...(groups.get(k) ?? []), c]) }
  return [...groups.values()].map((all) => ({ card: all.find((x) => x.id === sel) ?? all.find((x) => !done(x.id)) ?? all[0]!, all }))
}
