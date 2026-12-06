/**
 * The dock's turn on /mvp (NAV-02, R-042, R-188, R-011, R-012, R-271, PRN-12). It sits in front of the sample replies
 * in `professor.ts` and adds what the dock itself owns:
 *
 * - **What's selected.** The dock reads the page: a card, a Board line, a notebook block or a mock result the student
 *   last touched, or text they highlighted. A question about "this" is answered about that subject.
 * - **Quick capture.** "add to my DS notebook: …" files a block in the notebook, with Undo. No model needed.
 * - **Blocked.** A request a rule forbids names the rule and offers the nearest valid option (R-011).
 * - **Plain mode and the daily cap.** When the model is slow or down, or the day's words are spent, code answers and
 *   says so (R-012, R-271). The frontend never calls a model, so these states are set only by `?model=` and
 *   `?words=` on a dev URL, never saved.
 *
 * Everything here is pure or a small valtio store, and has tests (`dock.test.ts`).
 */
import { proxy } from 'valtio/vanilla'
import { activeSkills, PERSONAS, type Proof, type Skill } from '@/base/journey'
import { add } from './log'
import { RULES, reply, type Reply } from './professor'
import { capture } from './notebook'
import type { ProposalCard, Remembered, Room, Show, Source } from '@/agent/api'
import type { Chunk } from '@/base/chat/parts/types'

/* ---------- The four proof words (MOD-01, G3) ---------- */

/** PRD v2's four words. `claimed` is a claim with no proof yet, so it reads "Not started"; `fading` is "Shaky". */
export const PROOF4: Record<Proof, 'Not started' | 'In progress' | 'Shaky' | 'Proven'> = { new: 'Not started', claimed: 'Not started', practising: 'In progress', fading: 'Shaky', proven: 'Proven' }

/* ---------- What's selected ---------- */

export type SubjectKind = 'card' | 'line' | 'block' | 'result' | 'text'
export interface Subject {
  kind: SubjectKind
  /** What the chip says: a card's name, a note's first words, the highlighted text. */
  label: string
  /** A card's id, a block's id, a result's id. */
  id?: string
  /** One line of context the answer can use: where a note came from, a result's score. */
  detail?: string
}
export const SUBJECT_WORD: Record<SubjectKind, string> = { card: 'Card', line: 'Board line', block: 'Note', result: 'Result', text: 'Selected' }

const allCards = (): Skill[] => Object.values(PERSONAS).flatMap((p) => p.branches.flatMap((b) => [...b.skills, b.more]))
/** The card a piece of text names, longest name first so "Search trees" beats "Trees". */
export function cardNamed(text: string): Skill | undefined {
  const t = text.toLowerCase()
  return [...allCards()].sort((a, b) => b.t.length - a.t.length).find((s) => t.includes(s.t.toLowerCase()))
}
const clip = (s: string, n = 48) => {
  const t = s.replace(/\s+/g, ' ').trim()
  return t.length > n ? `${t.slice(0, n - 1).trimEnd()}…` : t
}

/** Reads a subject off an element the student touched. An explicit `data-dock-subject` (JSON) wins; otherwise the
 *  nearest tappable thing that names a card counts as that card. Anything else selects nothing. */
export function subjectOf(el: Element | null): Subject | null {
  if (!el) return null
  const tagged = el.closest<HTMLElement>('[data-dock-subject]')
  if (tagged) {
    try {
      const s = JSON.parse(tagged.dataset.dockSubject!) as Subject
      if (s && s.kind && s.label) return s
    } catch {
      /* A malformed tag selects nothing. */
    }
  }
  const box = el.closest('button, a, article, [role="button"], li')
  const card = box && cardNamed(box.textContent ?? '')
  return card ? { kind: 'card', label: card.t, id: card.id } : null
}
/** Highlighted text becomes the subject when it's long enough to mean something, and a card when it names one. */
export function subjectOfText(text: string): Subject | null {
  const t = text.replace(/\s+/g, ' ').trim()
  if (t.length < 3) return null
  const card = cardNamed(t)
  if (card && t.length <= card.t.length + 12) return { kind: 'card', label: card.t, id: card.id }
  return { kind: 'text', label: clip(t, 60), detail: t.slice(0, 400) }
}

/* ---------- The dock's state ---------- */

export type ModelState = 'live' | 'slow' | 'down'
/** Asks a day before the code-led path takes over (R-271). A sample number; the real cap is the backend's. */
export const DAILY_ASKS = 40
export const dock = proxy({
  subject: null as Subject | null,
  model: 'live' as ModelState,
  asked: 0,
  cap: DAILY_ASKS,
  /** KNW-35: this chat isn't kept. Turns are dropped on "Back on the record"; nothing goes to memory meanwhile. */
  offRecord: false,
  /** PLX-02: harassing turns this chat. The second ends the turn and is logged for admins. */
  abuse: 0,
  abuseLogged: 0,
  /** PLX-06: no continuity line fires before this time (24 hours after distress language). */
  quietUntil: 0
})
/** Dev only: `?model=slow|down` and `?words=0` show the fallbacks. Read once, never stored. */
export function readDevFlags(search: string) {
  const q = new URLSearchParams(search)
  if (!q.has('dev')) return
  const m = q.get('model')
  if (m === 'slow' || m === 'down') dock.model = m
  if (q.get('words') === '0') dock.asked = dock.cap
}
export const outOfWords = () => dock.asked >= dock.cap

/* ---------- One turn ---------- */

export type Turn =
  | { kind: 'reply'; r: Reply; tool: Tool | null; plain: boolean; keep?: Sensitive | null }
  | { kind: 'blocked'; text: string; rule: { id: string; t: string; source: string }; nearest: string; gives: string }
  | { kind: 'captured'; text: string; block: string; where: string }
  | { kind: 'capped'; text: string }
  | { kind: 'guard'; why: 'distress' | 'harassment' | 'ended'; text: string }
  | { kind: 'btw'; q: string; r: Reply }
  /** The real Professor (POST /api/plux/turn), filled in as the stream arrives. `error` is the backend's refusal or a
   *  cut stream: a line, never a made-up answer. */
  | { kind: 'live'; text: string; state: 'wait' | 'stream' | 'done' | 'error'; sources: Source[]; tools: string[]; shows: Show[]; fallback: boolean; error?: string; room?: Room | null; remembered?: Remembered[]; reads?: Chunk[]; proposals?: ProposalCard[]; proposed?: boolean; deepening?: Deepening }

/** The deeper notes search after an answer that cited no note (6 Dec): running, swapped in (done), nothing better
 *  (same) or stopped by the student. Undefined when there was none. */
export type Deepening = 'run' | 'done' | 'same' | 'stopped'

/** The tool a reply ran, named while it runs ("Reading your cards") and on the card it made. */
export interface Tool { doing: string; made: string }
const TOOL: Partial<Record<Reply['kind'], Tool>> = {
  cards: { doing: 'Reading your cards', made: 'From your cards' },
  change: { doing: 'Drafting a plan change', made: 'From your plan' },
  step: { doing: 'Checking your plan', made: 'From your plan' },
  lesson: { doing: 'Finding a board lesson', made: 'From the Board' }
}
export const toolFor = (r: Reply): Tool | null => TOOL[r.kind] ?? null

/** "add to my DS notebook: …", "note: …", "save this: …". Returns the text to file, or null. */
export function captureText(raw: string): string | null {
  const m = raw.match(/^\s*(?:add (?:this )?to (?:my )?(?:[\w ]{0,24} )?notes?(?:book)?|note|save(?: this)?|jot(?: this)?(?: down)?)\s*[:,-]\s*(.+)$/i)
  return m ? m[1]!.trim() : null
}

/** A question about "this" (or any question while a subject is attached and the question names nothing else). */
const aboutThis = (t: string) => /\b(this|it|that|here)\b/.test(t)

/** Answers about the selected subject, or null to fall through to the plan replies. */
export function aboutSubject(raw: string, s: Subject): Reply | null {
  const t = raw.toLowerCase()
  /* "Why this order?" is about the plan's order, not the selected thing, whatever "this" points at. */
  if (/\bthis order\b/.test(t)) return null
  const named = cardNamed(t)
  if (named && s.kind === 'card' && named.id !== s.id) return null
  if (!aboutThis(t) && !named) return null
  if (s.kind === 'card') {
    const card = allCards().find((c) => c.id === s.id) ?? cardNamed(s.label)
    if (!card) return null
    if (/\bwhy\b/.test(t)) {
      const branch = Object.values(PERSONAS).flatMap((p) => p.branches).find((b) => [...b.skills, b.more].some((x) => x.id === card.id))
      const active = activeSkills().some((x) => x.id === card.id)
      return { kind: 'cards', text: branch ? `${card.t} sits in ${branch.t}: ${branch.why.charAt(0).toLowerCase()}${branch.why.slice(1).replace(/\.?$/, '.')}` : `${card.t} is on your goal’s route.`, cards: [{ id: card.id, t: card.t, proof: card.proof, ev: card.ev }], cites: [branch ? `${branch.t}: ${branch.why}` : 'Your goal', `${card.t}: ${card.ev}`, active ? 'In this term’s plan' : 'Later in your plan'] }
    }
    return reply(`explain ${card.t}`)
  }
  if (s.kind === 'block') return { kind: 'words', text: `That note is ${s.detail ? s.detail.charAt(0).toLowerCase() + s.detail.slice(1) : 'in your notebook'}. Notes never count as proof; a check on its skill does.`, cites: ['Your notebook'] }
  if (s.kind === 'result') return { kind: 'words', text: `${s.label}: ${s.detail ?? 'marked by code'}. The wrong ones are saved under their skill, and the sprint card on the result is the fastest fix.`, cites: ['Your mock, marked by code'] }
  if (s.kind === 'line') return { kind: 'words', text: `On the Board I said: “${s.label}”. Ask “explain” and I’ll go through it again, slower.`, cites: ['This Board lesson'] }
  const card = cardNamed(s.detail ?? s.label)
  return card ? reply(`explain ${card.t}`) : null
}

/** A sample reply that a rule blocks, split into the rule and the nearest valid option (R-011). */
export function blockedOf(r: Reply): Extract<Turn, { kind: 'blocked' }> | null {
  if (r.kind !== 'decline') return null
  const rule = Object.values(RULES).find((x) => r.cites.some((c) => c.startsWith(x.id)))
  if (!rule) return null
  const near = r.text.match(/(?:The nearest I can do is|What I can do is) (.+?)(?:,? which (.+?))?\.$/)
  if (!near) return null
  const said = r.text.split(':')[0]!.replace(/^I can’t /, '')
  /* "a lighter sprint: ten minutes a day…" is an option and what it costs; "which is this one" is a plain fact. */
  const [opt, cost] = near[1]!.split(/:\s*/) as [string, string | undefined]
  const gives = (cost ?? near[2] ?? '').replace(/^is /, 'It’s ')
  return { kind: 'blocked', text: `Can’t ${said}.`, rule, nearest: opt, gives: gives ? `${gives.charAt(0).toUpperCase()}${gives.slice(1)}.` : '' }
}

/* ---------- The guard (PLX-02, PLX-06): fixed replies by code, no model call, nothing kept ---------- */

const DISTRESS = /\b(kill myself|end it all|want to die|wanna die|suicid\w*|self[- ]harm|hurt myself|no point (?:in )?living|can[’']?t go on)\b/i
const HARASS = /\b(sexy|send nudes|date me|marry me|f\W*ck you|bitch|slut|you[’']?re (?:stupid|useless|dumb|an idiot))\b/i
/** Where distress goes: people, not Plux. Tele-MANAS is the national tele mental health line. */
export const HELP = [
  { t: 'Your campus counselling centre', line: 'Free for students, and in confidence' },
  { t: 'Tele-MANAS: 14416', line: 'Free, any hour, in English, Hindi and other languages' }
]
const DAY_MS = 24 * 60 * 60 * 1000
export function guard(raw: string, now = Date.now()): Extract<Turn, { kind: 'guard' }> | null {
  if (DISTRESS.test(raw)) {
    dock.quietUntil = now + DAY_MS
    return { kind: 'guard', why: 'distress', text: 'I’m really glad you said it. This needs a person, not a study plan, and you can reach one right now.' }
  }
  if (HARASS.test(raw)) {
    dock.abuse += 1
    if (dock.abuse >= 2) {
      dock.abuseLogged += 1
      return { kind: 'guard', why: 'ended', text: 'I’m ending this turn here. It’s logged for the team.' }
    }
    return { kind: 'guard', why: 'harassment', text: 'That’s not okay. I’m here for your plan.' }
  }
  return null
}
/** PLX-06: within a day of distress, no "last time…" continuity line. */
export const continuityQuiet = (now = Date.now()) => now < dock.quietUntil

/* ---------- KNW-32: sensitive things need a tap ---------- */

export const KEEP_DAYS = 14
export interface Sensitive { category: 'family' | 'health' | 'money' | 'relationships'; fact: string }
const SENSITIVE: [Sensitive['category'], RegExp][] = [
  ['family', /\b(wedding|funeral|my (?:mom|mum|dad|mother|father|sister|brother|grandma|grandpa|family))\b/i],
  ['health', /\b(sick|fever|hospital|surgery|unwell|injured|migraine)\b/i],
  ['money', /\b(fees|loan|can[’']?t afford|money)\b/i],
  ['relationships', /\b(break ?up|broke up|girlfriend|boyfriend)\b/i]
]
/** A draft memory in a sensitive category, or null. Off the record, nothing is drafted at all (KNW-35). */
export function sensitiveOf(raw: string): Sensitive | null {
  if (dock.offRecord) return null
  const hit = SENSITIVE.find(([, re]) => re.test(raw))
  return hit ? { category: hit[0], fact: raw.trim().replace(/[.?!]*$/, '') } : null
}

/** One turn of the dock. Order: the guard, a side question, capture, the cap, the selected subject, then the plan's sample replies. */
export function turn(raw: string, subject: Subject | null = dock.subject): Turn {
  const g = guard(raw)
  if (g) return g
  const side = raw.match(/^\s*\/btw\s+(.+)$/i)
  if (side) {
    dock.asked += 1
    if (dock.asked > dock.cap) return { kind: 'capped', text: 'Out of words for today. Your plan still works. Open it?' }
    return { kind: 'btw', q: side[1]!.trim(), r: reply(side[1]!) }
  }
  const note = captureText(raw)
  if (note) {
    const b = capture(note)
    return { kind: 'captured', text: 'Filed.', block: b.id, where: b.skill ?? 'Loose notes' }
  }
  dock.asked += 1
  if (dock.asked > dock.cap) return { kind: 'capped', text: 'Out of words for today. Your plan still works. Open it?' }
  const r = (subject && aboutSubject(raw, subject)) ?? reply(raw)
  const blocked = blockedOf(r)
  if (blocked) return blocked
  return { kind: 'reply', r, tool: toolFor(r), plain: dock.model === 'down', keep: sensitiveOf(raw) }
}

/** Takes the nearest option: it becomes a proposed plan change, waiting for a yes like any other (PRN-03). */
export function takeNearest(b: Extract<Turn, { kind: 'blocked' }>) {
  return add({ tier: 2, title: b.nearest.charAt(0).toUpperCase() + b.nearest.slice(1), why: `The nearest option to what you asked; ${b.rule.t.toLowerCase()} (${b.rule.id}).`, source: 'You asked, in the dock', state: 'proposed' })
}

/** How a reply's words arrive: sentence by sentence, as R-042 streams them. Pure, so the timing is testable. */
export function sentences(text: string): string[] {
  return text.match(/[^.?!]+[.?!]+(?:[”"’)]+)?\s*|[^.?!]+$/g)?.map((s) => s.trimEnd()).filter(Boolean) ?? [text]
}
