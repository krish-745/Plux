/**
 * Notebook on /mvp (PRD v2 §3.15, NB-01 to NB-09). Blocks, not a page: each has a kind, a source, a skill and an author,
 * and code files it under its skill in syllabus order (NB-03). Plux's edits arrive as one proposal with a diff, and
 * nothing changes until the student accepts (NB-05). Sample data only; nothing here calls a model.
 */
import { proxy } from 'valtio/vanilla'
import type { Author, Mastery, Piece, Source } from '@/base/ds/Notebook'
import type { MockQ } from './arena'
import { edits, noteRemoval, onRemoval, recordEdit, type NbEdit } from './notebook-edits'
import { DOWN, deleteRow, editSave, isRemoved, keepLine, keepRow, listOrDown, saveRow, versionRows, type Save } from '@/riffs/notebook/v2/api'

export type NbKind = 'text' | 'own' | 'scene' | 'question' | 'citation'
export interface NbBlock {
  id: string
  kind: NbKind
  /** The source it came from (card, scene, item, citation or turn id). Saving the same source twice keeps one block. */
  src: string
  skill: string | null
  by: Author
  text: string
  from: string
  cite?: string
  /** Questions only. */
  yours?: string
  right?: string
  /** Saved during this visit, so it's marked until seen. */
  fresh?: boolean
  /** The engine's card id: a scene block redraws that card's checked scene (NB-02); a question comes back on it (NB-07). */
  card?: string
  /** A saved question's options, so it can be asked again exactly. */
  ask?: { options: string[]; right: number }
  /** A lesson's line: saved through POST notebook/line, which files it under its skill and home book (7.21). */
  line?: boolean
  /** A question's worked solution, when the check had one. */
  says?: string
  /**
   * T297 / NB-10: where a save made on a screen stands. `unsent` is the browser's queue (shown "Not saved yet", retried);
   * `sent` means the server holds it (`server` is its block id). Sample blocks have neither and are never sent.
   */
  sync?: 'unsent' | 'sent'
  server?: string
  /** Any other fields a screen's save carries (a Plux answer's citations, a book home); sent in the block's content as they are. */
  extra?: Record<string, unknown>
}

export interface Notebook {
  id: string
  title: string
  kind: 'course' | 'goal' | 'mix'
  sub: string
}
export const NOTEBOOKS: Notebook[] = [
  { id: 'ds', title: 'Data Structures', kind: 'course', sub: 'Unit 3 · Trees and hashing' },
  { id: 'algo', title: 'Algorithms', kind: 'course', sub: 'Nothing saved yet' },
  { id: 'goal', title: 'Backend engineer', kind: 'goal', sub: 'Your goal’s route, in order' },
  { id: 'mix', title: 'DS and Algorithms', kind: 'mix', sub: 'Two courses, one syllabus order' }
]

/** The course's syllabus order: the graph's, not the notebook's. */
export const SYLLABUS = ['BST insert', 'BST delete', 'Traversals', 'AVL rotations', 'Heaps', 'Hashing']
/** The engine's state for each skill. The notebook never sets it (NB-06). */
export const MASTERY: Record<string, Mastery> = { 'BST insert': 'practised', 'BST delete': 'proven', Traversals: 'proven', 'AVL rotations': 'practised', Heaps: 'proven', Hashing: 'new' }

export const SOURCES: Record<string, Source> = {
  'cn-ds-14': { id: 'cn-ds-14', label: 'Lec 14', title: 'Class notes · Lecture 14, AVL trees', line: 'After an insert, walk up from the new node; the first node whose balance is ±2 is where you rotate.' },
  'cn-ds-15': { id: 'cn-ds-15', label: 'Lec 15', title: 'Class notes · Lecture 15, heaps', line: 'Building a heap bottom-up costs O(n): most nodes sit near the leaves and barely move.' },
  'cn-ds-12': { id: 'cn-ds-12', label: 'Lec 12', title: 'Class notes · Lecture 12, BST operations', line: 'To delete a node with two children, replace it with its in-order successor, then delete that node.' },
  'cn-ds-13': { id: 'cn-ds-13', label: 'Lec 13', title: 'Class notes · Lecture 13, traversals', line: 'In-order visits left, node, right; on a search tree that is sorted order.' },
  'cn-ds-11': { id: 'cn-ds-11', label: 'Lec 11', title: 'Class notes · Lecture 11, search trees', line: 'A new key walks down from the root, left when smaller, right when bigger, and lands in the first empty slot.' }
}

const START: NbBlock[] = [
  { id: 'b1', kind: 'text', src: 'cn-ds-12', skill: 'BST delete', by: 'saved', text: 'Two children: swap with the in-order successor, then delete that one.', from: 'Saved from the Board · Lesson 2', cite: 'cn-ds-12' },
  { id: 'b2', kind: 'own', src: 'turn-881', skill: null, by: 'you', text: 'ask about tries in the tutorial', from: 'You · Monday' },
  { id: 'b3', kind: 'text', src: 'sum-avl', skill: 'AVL rotations', by: 'plux', text: 'An AVL tree rebalances with rotations. Rotations are kind of tricky and there are four of them which is a lot to remember. Left-left needs a right rotation.', from: 'Plux’s summary · from your saves', cite: 'cn-ds-14' },
  { id: 'b4', kind: 'scene', src: 'scene-bst-3', skill: 'AVL rotations', by: 'saved', text: 'Search tree, 8 at the root', from: 'Saved from the Board · Lesson 3', card: 'bst' },
  { id: 'b5', kind: 'citation', src: 'cn-ds-15', skill: 'Heaps', by: 'saved', text: 'Building a heap bottom-up costs O(n): most nodes sit near the leaves and barely move.', from: 'Saved word for word · Lecture 15' },
  { id: 'b6', kind: 'own', src: 'turn-902', skill: 'Heaps', by: 'you', text: 'heapify goes bottom-up. like settling sand', from: 'You · in the dock' },
  { id: 'b7', kind: 'text', src: 'side-trav', skill: 'Traversals', by: 'saved', text: 'In-order on a BST gives the keys sorted. Pre-order copies the tree.', from: 'Side question · Thursday' }
]

/** NB-03: every block under its skill, skills in syllabus order, blocks in the order they were saved; no skill → Loose. */
export function file(blocks: NbBlock[], syllabus: string[] = SYLLABUS) {
  const sections = syllabus.map((skill) => ({ skill, blocks: blocks.filter((b) => b.skill === skill) })).filter((s) => s.blocks.length)
  const known = new Set(syllabus)
  const loose = blocks.filter((b) => !b.skill || !known.has(b.skill))
  return { sections, loose }
}

/* ---------- Plux's proposal (NB-05): one diff, Accept, Decline or Edit ---------- */

export type PropState = 'proposed' | 'accepted' | 'declined' | 'editing'
export interface Proposal {
  id: string
  title: string
  target: string
  why: string
  pieces: Piece[]
  state: PropState
}
const PROPOSAL: Proposal = {
  id: 'p1',
  title: 'Shorter AVL summary',
  target: 'b3',
  why: 'You got the left-left case wrong twice',
  pieces: [
    { t: 'An AVL tree rebalances with rotations. ' },
    { t: 'Rotations are kind of tricky and there are four of them which is a lot to remember. ', op: 'cut' },
    { t: 'Walk up from the new node and rotate at the first one whose balance is ±2. ', op: 'add' },
    { t: 'Left-left needs a right rotation.' },
    { t: ' You got this wrong twice.', op: 'add' }
  ],
  state: 'proposed'
}
export const after = (p: Piece[]) => p.filter((x) => x.op !== 'cut').map((x) => x.t).join('')
export const before = (p: Piece[]) => p.filter((x) => x.op !== 'add').map((x) => x.t).join('')

export interface NbVersion {
  n: number
  what: string
  who: 'you' | 'plux'
  when: string
  summary?: { text: string; by: Author }
}
const VERSIONS: NbVersion[] = [
  { n: 6, what: 'Saved a heap fact from Lecture 15', who: 'you', when: 'Yesterday' },
  { n: 5, what: 'Merged two BST delete notes', who: 'plux', when: 'Monday' },
  { n: 4, what: 'Added your own line on heapify', who: 'you', when: 'Monday' }
]

export const notebook = proxy({
  blocks: START.map((b) => ({ ...b })),
  proposal: { ...PROPOSAL, pieces: PROPOSAL.pieces.map((p) => ({ ...p })) } as Proposal,
  versions: VERSIONS.map((v) => ({ ...v })),
  /** The text the student typed in Edit, if they saved their own version. */
  edited: '' as string,
  /** What the target said before Accept, for Undo. */
  undo: null as null | { text: string; by: Author; version: number }
})

const nextVersion = () => (notebook.versions[0]?.n ?? 0) + 1
const summary = () => notebook.blocks.find((b) => b.id === notebook.proposal.target)
const originalSummary = START.find((b) => b.id === PROPOSAL.target)!

function recordVersion(what: string, who: NbVersion['who']) {
  const block = summary()
  notebook.versions.unshift({
    n: nextVersion(), what, who, when: 'Just now',
    summary: block ? { text: block.text, by: block.by } : undefined
  })
}

export function accept(text?: string) {
  const p = notebook.proposal
  const b = summary()
  if (!b || p.state === 'accepted') return
  const current = notebook.versions[0]
  if (current && !current.summary) current.summary = { text: b.text, by: b.by }
  notebook.undo = { text: b.text, by: b.by, version: nextVersion() }
  b.text = text ?? after(p.pieces)
  /* Your own edit of its proposal is yours; its accepted words stay its (NB-02's author field). */
  b.by = text ? 'you' : 'plux'
  p.state = 'accepted'
  recordVersion(text ? 'Your edit of the AVL summary' : p.title, text ? 'you' : 'plux')
}
export function undo() {
  const p = notebook.proposal
  const b = notebook.blocks.find((x) => x.id === p.target)
  if (!b || !notebook.undo) return
  const previous = notebook.undo
  b.text = previous.text
  b.by = previous.by
  notebook.undo = null
  p.state = 'proposed'
  if (notebook.versions[0]?.n === previous.version) notebook.versions.shift()
  else recordVersion('Undid the AVL summary edit', 'you')
}
export function decline() {
  notebook.proposal.state = 'declined'
}
/** The prototype versions the AVL summary. A restore keeps both versions and leaves independent saves in place. */
export function restore(n: number) {
  const current = notebook.versions[0]
  const version = notebook.versions.find((v) => v.n === n)
  const block = summary()
  if (!current || current.n === n || !version || !block) return
  if (!current.summary) current.summary = { text: block.text, by: block.by }
  const previous = version.summary ?? originalSummary
  block.text = previous.text
  block.by = previous.by
  notebook.undo = null
  notebook.proposal.state = previous.text === originalSummary.text && previous.by === originalSummary.by ? 'proposed' : 'accepted'
  recordVersion(`Restored v${n}`, 'you')
}

/* ---------- Saving (NB-01, NB-04, NB-10, T297) ----------
 * One store: the server's notebook (`/api/students/{sid}/notebook`, the same one the Notebook riff reads). Every save
 * below goes through `keep`, which puts the block on screen at once and writes it to the server. `notebook.blocks` is
 * this browser's copy: an optimistic view and the unsent queue, never a second source of truth. A block that could not
 * be written stays `unsent`, shows "Not saved yet" and retries until the server takes it. */

const KIND_OUT: Record<NbKind, Save['kind']> = { text: 'text', own: 'own words', scene: 'scene', question: 'question', citation: 'citation' }
const AUTHOR_OUT: Record<Author, Save['author']> = { you: 'student', saved: 'verbatim', plux: 'plux' }

/** The POST body for a block (notebook.py BlockSave). Kinds map to the backend's five; content keeps the screen's own kind. */
export function toBody(b: NbBlock): Save {
  const content: Record<string, unknown> = { ...b.extra, kind: b.kind, text: b.text, from: b.from }
  if (b.cite) content.cite = b.cite
  if (b.kind === 'scene' && b.card) content.scene = b.card
  if (b.card) content.card = b.card
  if (b.yours !== undefined) content.yours = b.yours
  if (b.right !== undefined) content.right = b.right
  if (b.ask) { content.options = b.ask.options; content.answer = b.ask.right }
  if (b.says) content.solution = b.says
  return { kind: KIND_OUT[b.kind], source_id: b.src, skill_id: b.skill, author: AUTHOR_OUT[b.by], content }
}

const inflight = new Set<string>()
let retryTimer: ReturnType<typeof setTimeout> | null = null
const RETRY_MS = 20000

/** Write one unsent block: true once the server holds it. A refusal also stays unsent, so the student sees it. */
export const send = async (src: string) => (await sendState(src)) !== 'unsent'

/** `already`: the server held this source before (a reload, another screen); `unsent`: it did not reach the server. */
async function sendState(src: string): Promise<'saved' | 'already' | 'unsent'> {
  const b = notebook.blocks.find((x) => x.src === src)
  if (!b || b.sync !== 'unsent' || inflight.has(src)) return 'unsent'
  inflight.add(src)
  try {
    const r = b.line ? await keepLine({ source_id: b.src, skill_id: b.skill, text: b.text, from: 'A lesson on the Board' }) : await keepRow(toBody(b))
    const now = notebook.blocks.find((x) => x.src === src)
    if (r.state === 'saved' || r.state === 'already') {
      if (now) { now.sync = 'sent'; now.server = r.blockId }
      else void deleteRow(r.blockId).catch(() => {}) // taken back while it was on its way
      return r.state
    }
    return 'unsent'
  } finally {
    inflight.delete(src)
  }
}

/** Retry every block still "Not saved yet". Runs on a timer while any remain, when the browser comes back online, and at start. */
export async function retryUnsent(): Promise<number> {
  if (retryTimer) { clearTimeout(retryTimer); retryTimer = null }
  const waiting = notebook.blocks.filter((b) => b.sync === 'unsent').map((b) => b.src)
  const done = await Promise.all(waiting.map((src) => send(src)))
  if (notebook.blocks.some((b) => b.sync === 'unsent') && typeof window !== 'undefined') retryTimer = setTimeout(() => void retryUnsent(), RETRY_MS)
  return done.filter(Boolean).length
}
if (typeof window !== 'undefined') window.addEventListener('online', () => void retryUnsent())

/** Put a new block on screen and write it. The same source twice keeps one block. Returns false when it was already there. */
function keep(b: NbBlock): boolean {
  if (isSaved(b.src)) return false
  notebook.blocks.push({ ...b, fresh: true, sync: 'unsent' })
  void send(b.src).then(() => retryUnsent())
  return true
}
/**
 * The one save the shared "Save to notebook" control (base/notebookSave.ts) uses: the same queue as every other save here,
 * but it waits for the server's word. `queued`: it did not reach the server; it stays "Not saved yet" and retries.
 */
export async function keepAndWait(b: NbBlock): Promise<'saved' | 'already' | 'queued'> {
  const had = notebook.blocks.find((x) => x.src === b.src)
  if (had?.sync === 'sent') return 'already'
  if (!had) notebook.blocks.push({ ...b, fresh: true, sync: 'unsent' })
  const r = await sendState(b.src)
  void retryUnsent()
  return r === 'unsent' ? 'queued' : r
}
/** The Notebook screen removed a block: it stops counting as saved here, so saving it again brings it back. */
onRemoval((src, gone) => { if (gone) notebook.blocks = notebook.blocks.filter((b) => b.src !== src) })
export const isSaved = (id: string) => notebook.blocks.some((b) => b.src === id)
/** True once the server holds it. "Saved" in a screen's words means this, never just "on screen". */
export const isStored = (id: string) => notebook.blocks.some((b) => b.src === id && b.sync !== 'unsent')
export const isUnsent = (id: string) => notebook.blocks.some((b) => b.src === id && b.sync === 'unsent')
export const unsentBlocks = () => notebook.blocks.filter((b) => b.sync === 'unsent')

/** Take a block back out (Undo): off the screen and off the server. A server that refuses puts it back. */
export async function unkeep(src: string): Promise<boolean> {
  const b = notebook.blocks.find((x) => x.src === src)
  if (!b) return false
  notebook.blocks = notebook.blocks.filter((x) => x.src !== src)
  if (b.sync === 'sent' && b.server) {
    try {
      await deleteRow(b.server)
    } catch {
      notebook.blocks.push(b)
      return false
    }
  }
  noteRemoval(src, true)
  return true
}

/** A wrong or flagged answer from a finished mock. The same item twice keeps one block. Returns false if already there. */
export function saveMistake(q: MockQ, yours: number | undefined) {
  return keep({
    id: `s-${q.id}`,
    kind: 'question',
    src: q.id,
    skill: q.skill,
    by: 'saved',
    text: q.q,
    yours: yours == null ? 'No answer' : q.options[yours],
    right: q.options[q.right],
    ask: { options: [...q.options], right: q.right },
    from: 'From your OA mock · just now'
  })
}
/** A mock answer the student typed or that has no option list: the words are saved as they are. */
export function saveTypedMistake(q: { id: string; q: string; skill: string | null }, yours: string | undefined, right: string | undefined) {
  return keep({ id: `s-${q.id}`, kind: 'question', src: q.id, skill: q.skill, by: 'saved', text: q.q, yours: yours?.trim() ? yours : 'No answer', right, from: 'From your OA mock · just now' })
}

/** Quick capture from the dock (NAV-02, NB-01): the student's own words, filed by code under the skill they name, or
 *  Loose when they name none. Never proof (NB-06). */
let captured = 0
export function capture(text: string) {
  const t = text.toLowerCase()
  const skill = SYLLABUS.find((s) => t.includes(s.toLowerCase())) ?? SYLLABUS.find((s) => s.split(' ').some((w) => w.length > 4 && t.includes(w.toLowerCase().replace(/s$/, '')))) ?? null
  const n = ++captured
  const stamp = `${Date.now().toString(36)}${n}`
  const b: NbBlock = { id: `cap-${stamp}`, kind: 'own', src: `dock-${stamp}`, skill, by: 'you', text: text.trim(), from: 'You · in the dock, just now' }
  keep(b)
  return notebook.blocks.find((x) => x.id === b.id) ?? b
}
export function uncapture(id: string) {
  const b = notebook.blocks.find((x) => x.id === id)
  if (b) void unkeep(b.src)
}

/** NB-10: a Plux main-lane turn, saved word for word. Citation when it cited class notes, text when not; the source is
 *  the turn id; the turn's citations come with it; filed under the first skill the turn retrieved, else Loose. */
export function saveTurn(turn: { id: string; text: string; cites?: string[]; skills?: string[]; side?: boolean }) {
  const cites = (turn.cites ?? []).filter(Boolean)
  return keep({
    id: `t-${turn.id}`,
    kind: cites.length || turn.side ? 'citation' : 'text',
    src: turn.id,
    skill: turn.skills?.[0] ?? null,
    by: 'saved',
    text: turn.text,
    from: 'Saved from the dock · word for word',
    cite: cites.length ? cites.join('; ') : undefined
  })
}

/** NB-01: a line from the Board, filed under the lesson's skill. The same line twice keeps one block.
 *  A `/btw` side answer is a `citation` saved word for word (NB-10). */
export function saveLine(src: string, text: string, skill: string | null, from = 'Saved from the Board · just now', kind: NbKind = 'text') {
  return keep({ id: `l-${src}`, kind, src, skill, by: 'saved', text, from })
}
/** A Board lesson's "Save to notes" (7.21): the same block, sent through POST notebook/line so the server files it
 *  under the lesson's skill and its home book. */
export function saveLessonLine(src: string, text: string, skill: string | null) {
  return keep({ id: `l-${src}`, kind: 'text', src, skill, by: 'saved', text, from: 'Saved from the Board · just now', line: true })
}
/** A side answer from /btw (NB-10): kind citation, word for word. */
export const saveSide = (src: string, text: string, skill: string | null) => saveLine(src, text, skill, 'Side question · just now', 'citation')
/** NB-02: a whole scene, kept by its card id, so the notebook draws it again from the checked stock scene. */
export function saveScene(card: string, title: string, skill: string | null) {
  return keep({ id: `sc-${card}`, kind: 'scene', src: `scene-${card}`, skill, by: 'saved', text: title, from: 'Saved from the Board · just now', card })
}
/** NB-04 in the daily deck: a missed recall, saved with its options so it can be asked again. */
export function saveDeckMistake(card: string, title: string, q: { q: string; options: string[]; right: number }, pick: number) {
  return keep({ id: `dm-${card}-${notebook.blocks.length}`, kind: 'question', src: `deck-${card}-${q.q}`, skill: title, by: 'saved', text: q.q, yours: q.options[pick] ?? 'No answer', right: q.options[q.right], from: 'From your daily deck · just now', card, ask: { options: [...q.options], right: q.right } })
}
/**
 * A wrong answer in Today v2 (T297, NB-04): the item id is the source, so a second miss on the same item keeps one block.
 * `skill` is the card the deck files it under; `card` is the same key, so it comes back first when that skill is due (NB-07).
 */
export function saveItemMistake(m: { item: string; skill: string | null; text: string; yours: string; right: string; options?: string[]; says?: string; from?: string }) {
  const ask = m.options && m.options.includes(m.right) ? { options: m.options.filter((o) => o !== 'Don’t know'), right: m.options.filter((o) => o !== 'Don’t know').indexOf(m.right) } : undefined
  return keep({ id: `it-${m.item}`, kind: 'question', src: `item-${m.item}`, skill: m.skill, by: 'saved', text: m.text, yours: m.yours, right: m.right, says: m.says || undefined, from: m.from ?? 'From your daily deck · just now', card: m.skill ?? undefined, ask })
}
/** The student's saved questions as the server holds them, read once per deck (NB-07). Read-only: a read of the one store. */
let remote: NbBlock[] = []
let pulled: string | null = null
export async function pullMistakes(key: string, force = false): Promise<boolean> {
  if (!force && pulled === key) return false
  pulled = key
  try {
    const rows = await listOrDown()
    if (rows === DOWN) return false // offline: the local copy answers
    // a block whose newest version is removed is gone: not dealt as a reminder, not kept as "saved" here
    const gone = new Set(rows.filter(isRemoved).map((r) => r.source_id ?? r.block_id))
    notebook.blocks = notebook.blocks.filter((b) => !(b.sync === 'sent' && gone.has(b.src)))
    remote = rows.filter((r) => !isRemoved(r) && r.kind === 'question' && Array.isArray(r.content?.options) && typeof r.content?.answer === 'number').map((r) => {
      const c = r.content as Record<string, unknown>
      const text = (k: string) => (typeof c[k] === 'string' ? (c[k] as string) : undefined)
      return { id: r.block_id, kind: 'question' as const, src: r.source_id ?? r.block_id, skill: r.skill_id, by: 'saved' as const, text: text('text') ?? '', yours: text('yours'), right: text('right'), says: text('solution'), from: text('from') ?? 'Saved', card: text('card') ?? r.skill_id ?? undefined, ask: { options: (c.options as unknown[]).filter((o): o is string => typeof o === 'string'), right: c.answer as number }, sync: 'sent' as const, server: r.block_id }
    })
    return true
  } catch {
    return false
  }
}
/** NB-07: the saved mistake that comes back first when its card is due. Local blocks (including unsent ones) and the
 *  server's are merged by source id, the local one winning. Oldest first. */
export function mistakeFor(card: string) {
  const local = notebook.blocks.filter((b) => b.kind === 'question' && b.card === card && b.ask)
  const have = new Set(local.map((b) => b.src))
  return [...local, ...remote.filter((b) => b.card === card && !have.has(b.src))][0]
}

/* ---------- Edits made on the Notebook screen, for the changes tray (NAV-03) ---------- */

export { edits, recordEdit, type NbEdit }
/** Undo an edit: a new version with the old words (history keeps both). */
export async function undoEdit(id: string): Promise<boolean> {
  const e = edits.list.find((x) => x.id === id)
  if (!e || e.state !== 'done') return false
  try {
    const latest = (await versionRows(e.block)).at(-1)
    if (!latest) return false
    await saveRow(editSave(latest, e.before))
  } catch {
    return false
  }
  e.state = 'undone'
  return true
}

/* ---------- Make me notes (NB-09): a draft from class notes, one proposal ---------- */

/** Which skill each class note is about (the course graph's tag on the note). */
export const NOTE_SKILL: Record<string, string> = { 'cn-ds-12': 'BST delete', 'cn-ds-14': 'AVL rotations', 'cn-ds-15': 'Heaps', 'cn-ds-13': 'Traversals', 'cn-ds-11': 'BST insert' }

export interface DraftPart { skill: string; mastery: Mastery; lines: { text: string; cite: string }[] }
/**
 * R-186: notes for the skills in `order`, weak skills first (not yet proven), then the rest in syllabus order. Every
 * line is a class note, cited; a skill with no notes stays in the draft with no lines, so the page says so. Code only.
 */
export function draftNotes(order: string[] = SYLLABUS): DraftPart[] {
  const rank = (m: Mastery) => (m === 'proven' ? 1 : 0)
  return order
    .map((skill, i) => ({ skill, i, mastery: MASTERY[skill] ?? ('new' as Mastery) }))
    .sort((a, b) => rank(a.mastery) - rank(b.mastery) || a.i - b.i)
    .map(({ skill, mastery }) => ({ skill, mastery, lines: Object.entries(NOTE_SKILL).filter(([, s]) => s === skill).map(([cite]) => ({ text: SOURCES[cite]!.line, cite })) }))
}
export const notes = proxy({ draft: null as null | { title: string; parts: DraftPart[] } })
export function makeNotes(title: string, order: string[] = SYLLABUS) {
  notes.draft = { title, parts: draftNotes(order) }
}
/** Accept files each cited line under its skill, as Plux's, and makes one version. Lines already there are skipped. */
export function acceptNotes() {
  const d = notes.draft
  if (!d) return 0
  let n = 0
  for (const p of d.parts)
    for (const l of p.lines) {
      const src = `notes-${l.cite}`
      if (keep({ id: `n-${l.cite}`, kind: 'text', src, skill: p.skill, by: 'plux', text: l.text, from: 'Plux’s notes · from your class notes', cite: l.cite })) n++
    }
  if (n) recordVersion(d.title, 'plux')
  notes.draft = null
  return n
}
/** Decline leaves nothing behind. */
export const declineNotes = () => (notes.draft = null)

export function resetNotebook() {
  notes.draft = null
  notebook.blocks = START.map((b) => ({ ...b }))
  notebook.proposal = { ...PROPOSAL, pieces: PROPOSAL.pieces.map((p) => ({ ...p })) }
  notebook.versions = VERSIONS.map((v) => ({ ...v }))
  notebook.undo = null
  notebook.edited = ''
  edits.list = []
  remote = []
  pulled = null
}
