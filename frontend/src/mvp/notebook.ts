/**
 * Notebook on /mvp (PRD v2 §3.15, NB-01 to NB-09). Blocks, not a page: each has a kind, a source, a skill and an author,
 * and code files it under its skill in syllabus order (NB-03). Plux's edits arrive as one proposal with a diff, and
 * nothing changes until the student accepts (NB-05). Sample data only; nothing here calls a model.
 */
import { proxy } from 'valtio/vanilla'
import type { Author, Mastery, Piece, Source } from '@/base/ds/Notebook'
import type { MockQ } from './arena'
import { deleteRow, saveExternal, type External } from '@/riffs/notebook/v1/api'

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
  undo: null as null | { text: string; by: Author; version: number },
  /** Lines kept in the student's live notebook from other screens: source → block id on the server. Never persisted. */
  live: {} as Record<string, string>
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

/* ---------- Saving (NB-01, NB-04) ---------- */

/** A wrong or flagged answer from a finished mock. The same item twice keeps one block. Returns false if already there. */
export function saveMistake(q: MockQ, yours: number | undefined) {
  if (notebook.blocks.some((b) => b.src === q.id)) return false
  notebook.blocks.push({
    id: `s-${q.id}`,
    kind: 'question',
    src: q.id,
    skill: q.skill,
    by: 'saved',
    text: q.q,
    yours: yours == null ? 'No answer' : q.options[yours],
    right: q.options[q.right],
    from: 'From your OA mock · just now',
    fresh: true
  })
  return true
}
export const isSaved = (id: string) => notebook.blocks.some((b) => b.src === id)
/** Kept either way: in the live notebook, or (backend down) in this offline store. */
export const isKept = (id: string) => id in notebook.live || isSaved(id)

/**
 * Keep a line for real. Live first (POST /notebook); only when the backend can't be reached does it land in this
 * offline store, which the screens below the notebook never show as the student's. Returns the toast words, or null
 * when nothing was kept. `offline` runs the old local save.
 */
export async function keepLive(b: External, offline: () => boolean): Promise<string | null> {
  if (isKept(b.src)) return null
  const r = await saveExternal(b)
  if (r.state === 'offline') return offline() ? 'Kept on this device. Your notebook can’t be reached, so it isn’t saved there yet.' : null
  if (r.state === 'refused') return r.why
  notebook.live[b.src] = r.blockId
  return r.state === 'already' ? 'Already in your notebook.' : 'Kept in your notebook.'
}
/** A mock-review mistake, kept live (see keepLive). The option index is the student's pick; none means no answer. */
export function keepMistake(q: MockQ, yours: number | undefined) {
  return keepLive(
    { kind: 'question', src: q.id, skill: q.skill, by: 'saved', text: q.q, yours: yours == null ? 'No answer' : q.options[yours], right: q.options[q.right], options: q.options, answer: q.right, from: 'From your mock · just now' },
    () => saveMistake(q, yours)
  )
}
/** Take back what keepLive kept: DELETE on the server, or the offline block. */
export async function unkeep(src: string): Promise<boolean> {
  const id = notebook.live[src]
  if (id) {
    try {
      await deleteRow(id)
    } catch {
      return false
    }
    delete notebook.live[src]
    return true
  }
  notebook.blocks = notebook.blocks.filter((b) => b.src !== src)
  return true
}

/** Quick capture from the dock (NAV-02, NB-01): the student's own words, filed by code under the skill they name, or
 *  Loose when they name none. Never proof (NB-06). */
let captured = 0
export function capture(text: string) {
  const t = text.toLowerCase()
  const skill = SYLLABUS.find((s) => t.includes(s.toLowerCase())) ?? SYLLABUS.find((s) => s.split(' ').some((w) => w.length > 4 && t.includes(w.toLowerCase().replace(/s$/, '')))) ?? null
  const b: NbBlock = { id: `cap-${++captured}`, kind: 'own', src: `dock-${captured}`, skill, by: 'you', text: text.trim(), from: 'You · in the dock, just now', fresh: true }
  notebook.blocks.push(b)
  return b
}
export function uncapture(id: string) {
  notebook.blocks = notebook.blocks.filter((b) => b.id !== id)
}

/** NB-01: a line from the Board, filed under the lesson's skill. The same line twice keeps one block. */
export function saveLine(src: string, text: string, skill: string | null, from = 'Saved from the Board · just now') {
  if (isSaved(src)) return false
  notebook.blocks.push({ id: `l-${src}`, kind: 'text', src, skill, by: 'saved', text, from, fresh: true })
  return true
}
/** NB-02: a whole scene, kept by its card id, so the notebook draws it again from the checked stock scene. */
export function saveScene(card: string, title: string, skill: string | null) {
  const src = `scene-${card}`
  if (isSaved(src)) return false
  notebook.blocks.push({ id: `sc-${card}`, kind: 'scene', src, skill, by: 'saved', text: title, from: 'Saved from the Board · just now', card, fresh: true })
  return true
}
/** NB-04 in the daily deck: a missed recall, saved with its options so it can be asked again. */
export function saveDeckMistake(card: string, title: string, q: { q: string; options: string[]; right: number }, pick: number) {
  const src = `deck-${card}-${q.q}`
  if (isSaved(src)) return false
  notebook.blocks.push({ id: `dm-${card}-${notebook.blocks.length}`, kind: 'question', src, skill: title, by: 'saved', text: q.q, yours: q.options[pick] ?? 'No answer', right: q.options[q.right], from: 'From your daily deck · just now', card, ask: { options: [...q.options], right: q.right }, fresh: true })
  return true
}
/** NB-07: the saved mistake that comes back first when its card is due. Oldest first. */
export const mistakeFor = (card: string) => notebook.blocks.find((b) => b.kind === 'question' && b.card === card && b.ask)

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
      if (isSaved(src)) continue
      notebook.blocks.push({ id: `n-${l.cite}`, kind: 'text', src, skill: p.skill, by: 'plux', text: l.text, from: 'Plux’s notes · from your class notes', cite: l.cite, fresh: true })
      n++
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
}
