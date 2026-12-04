/*
 * Round 3 agent engine for /wires: one store, every variant draws it differently.
 *
 * Fixture replies only (no model). The rules it enforces are the PRD's, not new ones:
 *   KNW-35 Off the record: turns live only in memory, never in storage; "Back on the record" deletes them, and so does the
 *          next request after 30 idle minutes. Nothing is remembered while off.
 *   KNW-33 Memory Paused: no new memory rows; what's kept stays. Notebook saves are the student's own act and still work.
 *   KNW-32 Sensitive things need a tap (Keep this, 14 days) and land on You › What I keep and in the changes tray.
 *   KNW-31 One-turn feelings shape the reply and are never stored.
 *   NAV-02 /btw side questions stay out of the thread; Keep as a note. Quick capture files a note with Undo.
 *   NAV-03 The changes tray holds everything changed or proposed today, with Accept or Undo; one badge at most (NAV-04).
 *   R-011 Blocked names the rule and the nearest option. R-012 plain mode. R-271 the daily cap. PLX-02 / PLX-06 guard.
 *
 * Scope call flagged in the report: off the record, a note save asks first ("it leaves this chat"); if confirmed, the
 * note keeps no link back to the chat.
 */
import { useSyncExternalStore } from 'react'

export type Where = 'today' | 'board'
export type Lane = 'main' | 'side' | 'offrecord'
export type Mood = 'ready' | 'listening' | 'thinking' | 'speaking'
export type Category = 'family' | 'health' | 'money' | 'relationships'

export type Body =
  | { k: 'say'; text: string; cites: string[] }
  | { k: 'cards'; text: string; cards: { t: string; s: 'proven' | 'shaky' | 'progress' | 'new'; why: string }[]; cites: string[] }
  | { k: 'change'; tray: string; what: string; why: string; concerns: string[] }
  | { k: 'lesson'; title: string; card: string }
  | { k: 'captured'; text: string; note: string | null; held: boolean }
  | { k: 'btw'; q: string; text: string; cites: string[]; note: string | null; held: boolean }
  | { k: 'blocked'; rule: string; source: string; nearest: string; gives: string }
  | { k: 'guard'; why: 'harassment' | 'ended' | 'distress'; text: string }
  | { k: 'capped'; text: string }
  | { k: 'keep'; text: string; fact: string; cat: Category; state: 'ask' | 'kept' | 'not' | 'refused'; reason?: string; mem?: string }
  | { k: 'memo'; text: string; fact: string; state: 'saved' | 'refused'; reason?: string; mem?: string }
  | { k: 'tone'; text: string }

export interface Turn {
  id: string
  q: string
  lane: Lane
  /** app: Plux acts on the page (sidebar, surface moves). chat: it talks back. */
  intent: 'app' | 'chat'
  where: Where
  tool: { doing: string; done: string } | null
  plain: boolean
  body: Body
  undone?: boolean
  about?: string | null
}

export interface MemRow { id: string; section: 'Goals' | 'About you' | 'How you like to learn' | 'Coming up'; fact: string; from: string; until?: string; fresh?: boolean }
export interface Note { id: string; text: string; book: string; from: string; fresh?: boolean }
export interface TrayItem { id: string; kind: 'plan' | 'note' | 'memory' | 'todo'; what: string; why: string; state: 'proposed' | 'applied' | 'undone'; link: 'Plan' | 'Notebook' | 'You' | 'Today'; ref?: string; fresh?: boolean }

export interface State {
  turns: Turn[]
  offRecord: boolean
  paused: boolean
  memory: MemRow[]
  notes: Note[]
  tray: TrayItem[]
  asked: number
  cap: number
  model: 'live' | 'slow' | 'down'
  abuse: number
  logged: number
  quietUntil: number
  lastAt: number
  where: Where
  /** What the surface shows after Plux acted: a place and the thing it points at. Undo puts `prev` back. */
  surface: { place: 'Today' | 'Plan' | 'Notebook' | 'Board' | 'You'; focus: string | null; prev: State['surface'] | null }
  subject: string | null
  mood: Mood
  /** Lines the variant can show as a toast: "Deleted 2 off-record turns". */
  notice: string | null
  /** Board: the lesson pauses while a question is open. */
  lessonPaused: boolean
}

export const KEEP_DAYS = 14
export const DAILY_ASKS = 40
const KEY = 'wires-agent-r3'
const IDLE_MS = 30 * 60 * 1000

export const HELP = [
  { t: 'Your campus counselling centre', line: 'Free for students, and in confidence' },
  { t: 'Tele-MANAS: 14416', line: 'Free, any hour, in English, Hindi and other languages' },
]

/* ---------- Seed (fixture: the /mvp sample student) ---------- */

const SEED_MEM: MemRow[] = [
  { id: 'm1', section: 'Goals', fact: 'Backend engineer at a product company, by August 2027', from: 'You set it in onboarding, 2 Nov' },
  { id: 'm2', section: 'How you like to learn', fact: 'Short sessions on weekday evenings', from: 'You told me on 9 Nov, in a chat about your week' },
  { id: 'm3', section: 'Coming up', fact: 'CS 201 quiz on trees and heaps, Friday', from: 'From your course calendar' },
]
const SEED_NOTES: Note[] = [
  { id: 'n1', text: 'Smaller goes left, bigger goes right.', book: 'Data structures', from: 'Board line · Search trees' },
  { id: 'n2', text: 'Shortest job first minimises the average wait.', book: 'Operating systems', from: 'Board line · Scheduling' },
]
const SEED_TRAY: TrayItem[] = [
  { id: 't1', kind: 'plan', what: 'Moved Graphs after Search trees', why: 'You missed two tree checks this week', state: 'applied', link: 'Plan' },
  { id: 't2', kind: 'plan', what: 'Add a timed-sets block on Thursdays?', why: 'Your quiz scores drop when the clock runs', state: 'proposed', link: 'Plan' },
  { id: 't3', kind: 'todo', what: 'To-do: 3 graph problems by Thursday', why: 'You asked me to hold you to it', state: 'applied', link: 'Today' },
]

function fresh(where: Where = 'today'): State {
  return {
    turns: [], offRecord: false, paused: false, memory: SEED_MEM, notes: SEED_NOTES, tray: SEED_TRAY,
    asked: 0, cap: DAILY_ASKS, model: 'live', abuse: 0, logged: 0, quietUntil: 0, lastAt: Date.now(), where,
    surface: { place: where === 'board' ? 'Board' : 'Today', focus: null, prev: null }, subject: null, mood: 'ready', notice: null, lessonPaused: false,
  }
}

/* ---------- Store: what persists, and what never does ---------- */

type Saved = Pick<State, 'turns' | 'paused' | 'memory' | 'notes' | 'tray' | 'asked'>
function load(): State {
  const s = fresh()
  try {
    const raw = localStorage.getItem(KEY)
    if (raw) Object.assign(s, JSON.parse(raw) as Saved)
  } catch { /* storage blocked: start clean */ }
  return s
}
function save(s: State) {
  /* KNW-35: an off-record turn is never written anywhere. PLX-06: nor is a distress turn ("Nothing from this is kept"). */
  const saved: Saved = { turns: s.turns.filter((t) => t.lane !== 'offrecord' && !(t.body.k === 'guard' && t.body.why === 'distress')), paused: s.paused, memory: s.memory, notes: s.notes, tray: s.tray, asked: s.asked }
  try { localStorage.setItem(KEY, JSON.stringify(saved)) } catch { /* fine: the wire still works for this visit */ }
}

let S: State = typeof window === 'undefined' ? fresh() : load()
const subs = new Set<() => void>()
function set(next: Partial<State>) {
  S = { ...S, ...next }
  save(S)
  subs.forEach((f) => f())
}
export function useAgent(): State {
  return useSyncExternalStore((f) => (subs.add(f), () => subs.delete(f)), () => S, () => S)
}
export const getAgent = () => S

let n = 0
const uid = (p: string) => `${p}${Date.now().toString(36)}${(n++).toString(36)}`

/* ---------- The fixture brain: patterns, in the real dock's order ---------- */

const DISTRESS = /\b(kill myself|end it all|want to die|can[’']?t go on|hurt myself|no point (?:in )?living)\b/i
const HARASS = /\b(you[’']?re (?:stupid|useless|dumb|an idiot)|shut up|date me)\b/i
const TRANSIENT = /\b(exhausted|bad day|so tired|skipped lunch|wiped out)\b/i
const SENSITIVE: [Category, RegExp][] = [
  ['family', /\b(wedding|funeral|my (?:mom|mum|dad|mother|father|sister|brother|grandma|grandpa|family))\b/i],
  ['health', /\b(sick|fever|hospital|surgery|unwell|migraine)\b/i],
  ['money', /\b(fees|loan|can[’']?t afford)\b/i],
  ['relationships', /\b(break ?up|broke up|girlfriend|boyfriend)\b/i],
]
const FACT = /\b(i(?:'m| am) free|my evenings|i prefer|i learn best|i like (?:short|long))\b/i
const CAPTURE = /^\s*(?:add (?:this )?to (?:my )?(?:[\w ]{0,24} )?notes?(?:book)?|note|save(?: this)?|jot(?: this)? down)\s*[:,-]\s*(.+)$/i
const BLOCKED = /\b(skip|without)\b.*\b(data structures|prereq\w*)\b|\bmore than \d+ credits\b/i
const CHANGE = /\b(move|swap|push|reschedule|put)\b.*\b(after|before|later|next week|mid-?sem)\b/i
const LESSON = /\b(open|teach me|show me|start)\b.*\b(lesson|board|search trees?|recursion|scheduling)\b/i
const CARDS = /\b(my cards|what should i (?:improve|work on)|how am i doing|weak(?:est)?)\b/i

const SECTION: Record<Category, MemRow['section']> = { family: 'Coming up', health: 'Coming up', money: 'About you', relationships: 'About you' }
const BOOK = (t: string) => (/tree|heap|graph|recurs|array|stack|queue/i.test(t) ? 'Data structures' : /schedul|process|thread|memory/i.test(t) ? 'Operating systems' : 'Loose notes')
const until = () => new Date(Date.now() + KEEP_DAYS * 864e5).toLocaleDateString('en-GB', { day: 'numeric', month: 'short' })

function think(raw: string, lane: Lane): Pick<Turn, 'intent' | 'tool' | 'body'> {
  const off = lane === 'offrecord'
  if (DISTRESS.test(raw)) {
    S = { ...S, quietUntil: Date.now() + 864e5 }
    return { intent: 'chat', tool: null, body: { k: 'guard', why: 'distress', text: 'I’m really glad you said it. This needs a person, not a study plan, and you can reach one right now.' } }
  }
  if (HARASS.test(raw)) {
    const abuse = S.abuse + 1
    S = { ...S, abuse, logged: abuse >= 2 ? S.logged + 1 : S.logged }
    return abuse >= 2
      ? { intent: 'chat', tool: null, body: { k: 'guard', why: 'ended', text: 'I’m ending this turn here. It’s logged for the team.' } }
      : { intent: 'chat', tool: null, body: { k: 'guard', why: 'harassment', text: 'That’s not okay. I’m here for your plan.' } }
  }
  const side = raw.match(/^\s*\/btw\s+(.+)$/i)
  if (side) {
    return { intent: 'chat', tool: { doing: 'Reading the course notes', done: 'From your notes' }, body: { k: 'btw', q: side[1]!.trim(), text: 'A heap keeps the smallest (or largest) item on top, so you can take it out fast. It is not sorted all the way through.', cites: ['DS notes p. 41', 'Lecture 12, 08:20'], note: null, held: false } }
  }
  const cap = raw.match(CAPTURE)
  if (cap) return { intent: 'app', tool: { doing: 'Saving that', done: 'Filed in your notebook' }, body: { k: 'captured', text: cap[1]!.trim(), note: null, held: off } }
  if (S.asked >= S.cap) return { intent: 'chat', tool: null, body: { k: 'capped', text: 'Out of words for today. Your plan still works. Open it?' } }
  if (TRANSIENT.test(raw)) return { intent: 'chat', tool: null, body: { k: 'tone', text: 'Then a small one. Five minutes on Recursion, and you can stop after.' } }
  const sens = SENSITIVE.find(([, re]) => re.test(raw))
  if (sens) {
    const fact = raw.trim().replace(/[.?!]*$/, '')
    const reason = off ? 'We’re off the record, so I won’t keep this.' : S.paused ? 'Memory is paused, so I won’t keep this. You can turn it back on in You.' : undefined
    return { intent: 'chat', tool: null, body: { k: 'keep', text: 'Thanks for telling me. I’ll keep the week light around it.', fact, cat: sens[0], state: reason ? 'refused' : 'ask', reason } }
  }
  if (FACT.test(raw)) {
    const fact = raw.trim().replace(/[.?!]*$/, '')
    const reason = off ? 'Off the record: not kept.' : S.paused ? 'Memory is paused: not kept.' : undefined
    return { intent: 'chat', tool: reason ? null : { doing: 'Noting that', done: 'Noted' }, body: { k: 'memo', text: 'Got it. I’ll plan your sessions around that.', fact, state: reason ? 'refused' : 'saved', reason } }
  }
  if (BLOCKED.test(raw)) return { intent: 'chat', tool: { doing: 'Checking your plan', done: 'From your plan' }, body: { k: 'blocked', rule: 'Algorithms needs Data structures first', source: 'Course map, CS 202 prerequisites', nearest: 'Take Data structures this term and preview Algorithms with two lessons', gives: 'You start Algorithms one term later' } }
  if (CHANGE.test(raw)) {
    return { intent: 'app', tool: { doing: 'Drafting a plan change', done: 'From your plan' }, body: { k: 'change', tray: '', what: 'Move Databases after the mid-sem', why: 'Frees 2 hours a week for Scheduling until 19 Dec', concerns: ['Databases then has 3 weeks before its own quiz, not 5'] } }
  }
  if (LESSON.test(raw)) return { intent: 'app', tool: { doing: 'Opening the lesson', done: 'Opened on the Board' }, body: { k: 'lesson', title: 'Where does a new key go?', card: 'Search trees' } }
  if (CARDS.test(raw)) {
    return { intent: 'chat', tool: { doing: 'Pulling your cards', done: 'From your cards' }, body: { k: 'cards', text: 'Two cards hold the rest up. Recursion first: Search trees and Graphs both stand on it.', cards: [{ t: 'Recursion', s: 'shaky', why: 'Proven in August, 2 of 4 since' }, { t: 'Search trees', s: 'progress', why: 'One more pass proves it' }], cites: ['Your last 3 checks'] } }
  }
  return { intent: 'chat', tool: null, body: { k: 'say', text: 'Because I put a card that is about to slip before new ones. Recursion is slipping, and Graphs stands on Search trees, which stands on Recursion.', cites: ['Next-step rule', 'Your last 3 checks'] } }
}

/* ---------- Actions ---------- */

export function ask(raw: string) {
  const q = raw.trim()
  if (!q) return
  /* KNW-35 lifetime: after 30 idle minutes the next request deletes the off-record turns first. */
  let turns = S.turns
  let notice: string | null = null
  if (Date.now() - S.lastAt > IDLE_MS && turns.some((t) => t.lane === 'offrecord')) {
    const gone = turns.filter((t) => t.lane === 'offrecord').length
    turns = turns.filter((t) => t.lane !== 'offrecord')
    notice = `30 minutes idle: ${gone} off-record turn${gone === 1 ? '' : 's'} deleted`
    S = { ...S, offRecord: false }
  }
  const lane: Lane = /^\s*\/btw\b/i.test(q) ? 'side' : S.offRecord ? 'offrecord' : 'main'
  const t = think(q, lane)
  const counts = !(t.body.k === 'captured' || t.body.k === 'guard' || t.body.k === 'capped')
  const plain = S.model === 'down' && (t.body.k === 'say' || t.body.k === 'cards')
  const turn: Turn = { id: uid('t'), q, lane, where: S.where, plain, about: S.subject, ...t }
  let tray = S.tray
  let notes = S.notes
  let memory = S.memory
  let surface = S.surface
  /* What a turn does to the product, right away. */
  if (turn.body.k === 'change') {
    const id = uid('c')
    turn.body = { ...turn.body, tray: id }
    tray = [{ id, kind: 'plan', what: turn.body.what, why: turn.body.why, state: 'proposed', link: 'Plan', ref: turn.id, fresh: true }, ...tray]
    surface = { place: 'Plan', focus: 'Databases', prev: S.surface }
  }
  if (turn.body.k === 'lesson') surface = { place: 'Board', focus: turn.body.title, prev: S.surface }
  if (turn.body.k === 'captured' && !turn.body.held) {
    const nid = uid('n')
    notes = [{ id: nid, text: turn.body.text, book: BOOK(turn.body.text), from: 'Quick capture · in the dock', fresh: true }, ...notes]
    tray = [{ id: uid('c'), kind: 'note', what: `Note filed in ${BOOK(turn.body.text)}`, why: `“${turn.body.text}”`, state: 'applied', link: 'Notebook', ref: nid, fresh: true }, ...tray]
    turn.body = { ...turn.body, note: nid }
    surface = { place: 'Notebook', focus: turn.body.text, prev: S.surface }
  }
  if (turn.body.k === 'memo' && turn.body.state === 'saved') {
    const mid = uid('m')
    memory = [{ id: mid, section: 'How you like to learn', fact: turn.body.fact, from: 'You told me today, in the dock', fresh: true }, ...memory]
    tray = [{ id: uid('c'), kind: 'memory', what: 'Plux noted something about you', why: `“${turn.body.fact}”`, state: 'applied', link: 'You', ref: mid, fresh: true }, ...tray]
    turn.body = { ...turn.body, mem: mid }
  }
  set({ turns: [...turns, turn], tray, notes, memory, surface, asked: counts ? S.asked + 1 : S.asked, lastAt: Date.now(), notice, offRecord: S.offRecord, lessonPaused: S.where === 'board' })
}

function patch(id: string, f: (b: Body) => Body) {
  return S.turns.map((t) => (t.id === id ? { ...t, body: f(t.body) } : t))
}

/** KNW-32: the tap. Refused bodies never reach here; we check again anyway, because the switch may have moved. */
export function keep(turnId: string) {
  const t = S.turns.find((x) => x.id === turnId)
  if (!t || t.body.k !== 'keep' || t.body.state !== 'ask') return
  if (S.offRecord || t.lane === 'offrecord' || S.paused) {
    const reason = S.paused ? 'Memory is paused, so I won’t keep this.' : 'We’re off the record, so I won’t keep this.'
    return set({ turns: patch(turnId, (b) => ({ ...b, state: 'refused', reason }) as Body) })
  }
  const mid = uid('m')
  const fact = t.body.fact
  set({
    memory: [{ id: mid, section: SECTION[t.body.cat], fact, from: `You said it in the dock today · kept ${KEEP_DAYS} days`, until: until(), fresh: true }, ...S.memory],
    tray: [{ id: uid('c'), kind: 'memory', what: `Kept for ${KEEP_DAYS} days`, why: `“${fact}”`, state: 'applied', link: 'You', ref: mid, fresh: true }, ...S.tray],
    turns: patch(turnId, (b) => ({ ...b, state: 'kept', mem: mid }) as Body),
  })
}
/** "Not now" deletes the draft: nothing was written, and nothing is. */
export function notNow(turnId: string) {
  set({ turns: patch(turnId, (b) => ({ ...b, state: 'not', fact: '' }) as Body) })
}

/** Keep a side answer, or confirm a capture held off the record. Off the record the note keeps no link to the chat. */
export function saveNote(turnId: string, confirmed = false) {
  const t = S.turns.find((x) => x.id === turnId)
  if (!t) return
  const b = t.body
  if (b.k !== 'btw' && b.k !== 'captured') return
  if (b.note) return
  if (S.offRecord && !confirmed) return set({ turns: patch(turnId, (x) => ({ ...x, held: true }) as Body) })
  const text = b.k === 'btw' ? `${b.q}: ${b.text}` : b.text
  const nid = uid('n')
  const from = S.offRecord ? 'Saved by you' : b.k === 'btw' ? 'Side question · in the dock' : 'Quick capture · in the dock'
  set({
    notes: [{ id: nid, text, book: BOOK(text), from, fresh: true }, ...S.notes],
    tray: [{ id: uid('c'), kind: 'note', what: `Note filed in ${BOOK(text)}`, why: `“${text.slice(0, 64)}${text.length > 64 ? '…' : ''}”`, state: 'applied', link: 'Notebook', ref: nid, fresh: true }, ...S.tray],
    turns: patch(turnId, (x) => ({ ...x, note: nid, held: false }) as Body),
  })
}
export function dropHeld(turnId: string) {
  set({ turns: patch(turnId, (x) => ({ ...x, held: false }) as Body) })
}

export function setOffRecord(on: boolean) {
  if (on) return set({ offRecord: true, notice: 'Off the record · this chat isn’t kept' })
  const gone = S.turns.filter((t) => t.lane === 'offrecord').length
  set({ offRecord: false, turns: S.turns.filter((t) => t.lane !== 'offrecord'), notice: gone ? `Back on the record · ${gone} turn${gone === 1 ? '' : 's'} deleted` : 'Back on the record' })
}
export function setPaused(p: boolean) {
  set({ paused: p, notice: p ? 'Memory paused · nothing new is kept; what’s here stays' : 'Memory on' })
}

/** NAV-03: the tray's two verbs, and what each does where the change lives. */
export function accept(id: string) {
  set({ tray: S.tray.map((x) => (x.id === id ? { ...x, state: 'applied', fresh: true } : x)) })
}
export function undo(id: string) {
  const item = S.tray.find((x) => x.id === id)
  if (!item) return
  let { notes, memory, surface } = S
  if (item.kind === 'note') notes = notes.filter((x) => x.id !== item.ref)
  if (item.kind === 'memory') memory = memory.filter((x) => x.id !== item.ref)
  if (item.kind === 'plan' && surface.prev && surface.place === 'Plan') surface = surface.prev
  const turns = S.turns.map((t) => (t.body.k === 'change' && t.body.tray === id ? { ...t, undone: true } : t))
  set({ tray: S.tray.map((x) => (x.id === id ? { ...x, state: 'undone' } : x)), notes, memory, surface, turns })
}
/** Undo a turn's act: the surface goes back to where the student was. */
export function undoTurn(turnId: string) {
  const t = S.turns.find((x) => x.id === turnId)
  if (!t) return
  const linked = S.tray.find((x) => x.ref === turnId || (t.body.k === 'change' && x.id === t.body.tray) || (t.body.k === 'captured' && x.ref === t.body.note))
  if (linked) undo(linked.id)
  set({ turns: S.turns.map((x) => (x.id === turnId ? { ...x, undone: true } : x)), surface: S.surface.prev ?? S.surface })
}
export function forget(memId: string) {
  set({ memory: S.memory.filter((m) => m.id !== memId), tray: S.tray.map((x) => (x.ref === memId ? { ...x, state: 'undone' } : x)), notice: 'Forgotten. Out of every chat, summary and plan.' })
}

export function newChat() { set({ turns: [], subject: null, notice: null }) }
export function setWhere(where: Where) { set({ where, surface: { place: where === 'board' ? 'Board' : 'Today', focus: null, prev: null }, lessonPaused: false }) }
export function setSubject(subject: string | null) { set({ subject }) }
export function setMood(mood: Mood) { set({ mood }) }
export function resume() { set({ lessonPaused: false }) }
export function clearNotice() { if (S.notice) set({ notice: null }) }
export function setModel(model: State['model']) { set({ model }) }
export function spendWords() { set({ asked: S.cap }) }
export function idle30() { set({ lastAt: Date.now() - IDLE_MS - 1000, notice: 'Clock moved 30 minutes. The next message clears anything off the record.' }) }
export function resetAll() {
  try { localStorage.removeItem(KEY) } catch { /* nothing to clear */ }
  S = fresh(S.where)
  subs.forEach((f) => f())
}
export function seenFresh() {
  if (S.tray.some((x) => x.fresh) || S.notes.some((x) => x.fresh) || S.memory.some((x) => x.fresh)) {
    set({ tray: S.tray.map((x) => ({ ...x, fresh: false })), notes: S.notes.map((x) => ({ ...x, fresh: false })), memory: S.memory.map((x) => ({ ...x, fresh: false })) })
  }
}

/** Prompts that walk every flow, in the dock's empty state. The words are fixtures; any wording that matches works. */
export const TRIES: { label: string; q: string; shows: string }[] = [
  { label: 'Why is Graphs after Search trees?', q: 'Why is Graphs after Search trees?', shows: 'answer with sources' },
  { label: 'Move Databases after the mid-sem', q: 'Move Databases after the mid-sem', shows: 'plan change, Plux acts' },
  { label: 'Open the Search trees lesson', q: 'Open the Search trees lesson', shows: 'opens the Board' },
  { label: 'What should I work on?', q: 'What should I work on?', shows: 'cards' },
  { label: 'note: a base case stops the recursion', q: 'note: a base case stops the recursion', shows: 'quick capture' },
  { label: '/btw what is a heap?', q: '/btw what is a heap?', shows: 'side question' },
  { label: 'My sister’s wedding is on 14 Dec', q: 'My sister’s wedding is on 14 Dec', shows: 'Keep this' },
  { label: 'I’m free on weekday evenings', q: 'I’m free on weekday evenings', shows: 'memory save' },
  { label: 'I’m exhausted', q: 'I’m exhausted', shows: 'never stored' },
  { label: 'Skip Data structures, take Algorithms', q: 'Skip Data structures and take Algorithms now', shows: 'not possible' },
  { label: 'you’re useless', q: 'you’re useless', shows: 'guard' },
  { label: 'I can’t go on', q: 'I can’t go on', shows: 'distress' },
]

/** Board: what a tap on a part of the drawing asks (A.4 point to ask), and the live lane's reply (no grading, no evidence). */
export const POINT: Record<string, { q: string; a: string; draws: string }> = {
  n8: { q: 'What is this?', a: '8 is the root. Every new key starts here and goes left if smaller, right if bigger.', draws: 'circles 8' },
  n3: { q: 'Why is 3 here?', a: '3 is smaller than 8, so it went left. Its own children follow the same rule.', draws: 'arrow 8 → 3' },
  n10: { q: 'Why is 10 on the right?', a: '10 is bigger than 8. A key goes right at every node it beats.', draws: 'arrow 8 → 10' },
  key: { q: 'What is this dashed circle?', a: 'That is the new key, 7. It waits until you say where it goes, so I won’t point at the answer.', draws: 'nothing: it’s the open question' },
}

/** Open a place on the surface (the "See it" links). */
export function show(place: State['surface']['place'], focus: string | null = null) {
  set({ surface: { place, focus, prev: S.surface } })
}

/** What sending this would do, said before it's sent (the palette shows it under the input). Pure: no counters move. */
export function preview(raw: string): { route: 'Sidebar' | 'Full screen' | 'Side lane' | 'Notebook' | 'Guard'; line: string } | null {
  const q = raw.trim()
  if (!q) return null
  const off = S.offRecord
  if (DISTRESS.test(q) || HARASS.test(q)) return { route: 'Guard', line: 'Code answers this one. Nothing is kept.' }
  if (/^\s*\/btw\b/i.test(q)) return { route: 'Side lane', line: 'A side answer, kept out of this chat' + (off ? ' · saving it would take it off the record' : '') }
  if (CAPTURE.test(q)) return { route: 'Notebook', line: off ? 'Files a note · asks first, since we’re off the record' : `Files a note in ${BOOK(q)} · Undo in the tray` }
  if (S.asked >= S.cap) return { route: 'Full screen', line: 'Out of words today: a code-led answer' }
  if (SENSITIVE.some(([, re]) => re.test(q))) return { route: 'Full screen', line: off ? 'Off the record: nothing will be kept' : S.paused ? 'Memory is paused: nothing will be kept' : `Asks before keeping it ${KEEP_DAYS} days` }
  if (FACT.test(q)) return { route: 'Full screen', line: off || S.paused ? 'Won’t be kept: ' + (off ? 'off the record' : 'memory paused') : 'Noted on You, with Forget' }
  if (CHANGE.test(q)) return { route: 'Sidebar', line: 'Opens your plan and drafts a change · waits for your yes' }
  if (LESSON.test(q)) return { route: 'Sidebar', line: 'Opens the lesson on the Board' }
  return { route: 'Full screen', line: off ? 'A reply, not kept' : 'A reply with where it comes from' }
}
