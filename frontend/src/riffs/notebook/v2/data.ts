/*
 * Notebook riff v2's sample data, ported from /wires round 3 (PRD v2 §3.15, NB-01 to NB-09; R-178 to R-186).
 * Everything here is sample data for one student. Filing, search, drafts and the one-page are code, never a model call.
 * Mastery comes from the engine's sample table and nothing in the notebook ever changes it (NB-06, R-185).
 */

import type { Mastery } from '@/base/ds/Notebook'
import { chosenSid } from '@/api/client'
import { hideUnbuilt } from '@/base/demoFlags'
import { liveMastery } from './mastery'
export type { Mastery }
export { MASTERY_WORD } from '@/base/ds/Notebook'

export type BookId = string
export interface Book {
  id: BookId
  title: string
  kind: 'course' | 'goal' | 'mix'
  code: string
  /** Course: its syllabus in order. Goal: its route in order. Mix: built from `of`. */
  order: string[]
  /** Mix only: the books it merges. */
  of?: BookId[]
  exam?: string
}

export interface Skill { id: string; course: BookId | null; mastery: Mastery; unit?: string }
export const SKILLS: Skill[] = [
  { id: 'BST insert', course: 'ds', mastery: 'practised', unit: 'Unit 3' },
  { id: 'BST delete', course: 'ds', mastery: 'shaky', unit: 'Unit 3' },
  { id: 'Traversals', course: 'ds', mastery: 'proven', unit: 'Unit 3' },
  { id: 'AVL rotations', course: 'ds', mastery: 'shaky', unit: 'Unit 3' },
  { id: 'Heaps', course: 'ds', mastery: 'proven', unit: 'Unit 4' },
  { id: 'Hashing', course: 'ds', mastery: 'new', unit: 'Unit 4' },
  { id: 'Processes', course: 'os', mastery: 'proven', unit: 'Unit 1' },
  { id: 'Scheduling', course: 'os', mastery: 'shaky', unit: 'Unit 2' },
  { id: 'Deadlocks', course: 'os', mastery: 'practised', unit: 'Unit 2' },
  { id: 'Paging', course: 'os', mastery: 'new', unit: 'Unit 3' },
  { id: 'Recursion', course: 'algo', mastery: 'shaky', unit: 'Unit 1' },
  { id: 'Sorting', course: 'algo', mastery: 'practised', unit: 'Unit 1' },
  { id: 'Graphs', course: 'algo', mastery: 'new', unit: 'Unit 2' },
  { id: 'ER models', course: 'db', mastery: 'new', unit: 'Unit 1' },
  { id: 'Joins', course: 'db', mastery: 'new', unit: 'Unit 1' },
  { id: 'Indexes', course: 'db', mastery: 'new', unit: 'Unit 2' },
  { id: 'Rate limiting', course: null, mastery: 'practised' },
  { id: 'Caching', course: null, mastery: 'new' },
]
/** NB-03, NB-10: a skill's parent unit in the course graph; a skill with none is filed under "Other". */
export const OTHER_UNIT = 'Other'
export const unitOf = (skill: string | null) => (skill ? skillOf(skill)?.unit : undefined) ?? OTHER_UNIT
export const skillOf = (id: string | null) => (id ? SKILLS.find((s) => s.id === id) : undefined)
/* the student's own proof levels (mastery.ts) win; the sample states are not theirs, so in the demo build (hideUnbuilt) an unknown skill reads Not started */
/* the sample's mastery only with no student chosen: a real student's skill named like a sample one (Recursion) got a
   sample dot (6 Dec, audit) */
export const masteryOf = (id: string): Mastery => liveMastery(id) ?? (hideUnbuilt || chosenSid() ? 'new' : skillOf(id)?.mastery ?? 'new')

// GAP: books, skills, mastery and exam lines are sample. The notebook router stores blocks only; the student's own
// courses, goal route and mastery would come from their plan and engine routes (a product call: which books show).
// Live blocks are filed into these books by skill_id and content.home.
export const BOOKS: Book[] = [
  { id: 'ds', title: 'Data Structures', kind: 'course', code: 'CS 201', exam: 'End-sem in 19 days', order: ['BST insert', 'BST delete', 'Traversals', 'AVL rotations', 'Heaps', 'Hashing'] },
  { id: 'os', title: 'Operating Systems', kind: 'course', code: 'CS 202', exam: 'Mid-sem in 6 days', order: ['Processes', 'Scheduling', 'Deadlocks', 'Paging'] },
  { id: 'algo', title: 'Algorithms', kind: 'course', code: 'CS 203', order: ['Recursion', 'Sorting', 'Graphs'] },
  { id: 'db', title: 'Databases', kind: 'course', code: 'CS 204', order: ['ER models', 'Joins', 'Indexes'] },
  { id: 'goal', title: 'Backend engineer', kind: 'goal', code: 'Goal', order: ['Recursion', 'Hashing', 'Scheduling', 'Rate limiting', 'Caching'] },
]
export const KIND_WORD = { course: 'Course', goal: 'Goal', mix: 'Mix' } as const

/** Live: the student's own courses are the books (store.courses), and this one holds whatever none of them does (a save
 *  from elsewhere, a topic past a course's first six), so no live block ever drops off the shelf (audit fix, 6 Dec). */
export const OTHER_BOOK: Book = { id: 'other', title: 'Everything else', kind: 'course', code: 'Other', order: [] }

/** A mix's order: its books' orders, merged, each skill once, in the order the books were picked (NB-03). */
export function mixOrder(of: BookId[], books: Book[]) {
  const seen = new Set<string>()
  const out: string[] = []
  for (const id of of) for (const s of books.find((b) => b.id === id)?.order ?? []) if (!seen.has(s)) (seen.add(s), out.push(s))
  return out
}

/** NB-02's five kinds. A side answer (/btw) is a `citation` (NB-10); there is no sixth kind. */
export type Kind = 'text' | 'own' | 'scene' | 'question' | 'citation'
export type By = 'you' | 'saved' | 'plux'
export const BY_WORD: Record<By, string> = { you: 'Yours', saved: 'Saved', plux: 'Plux wrote this' }
export interface Blk {
  id: string
  kind: Kind
  /** Source id: the same source twice keeps one block (R-178). */
  src: string
  skill: string | null
  /** Where an unfiled block was kept, so Loose shows in the right book. */
  home: BookId
  by: By
  text: string
  from: string
  /** Minutes since the fixture "now", for the stream's order and its day labels. */
  at: number
  cite?: string
  /** Every class note a saved dock turn cited (NB-10); `cite` is the first. */
  cites?: string[]
  scene?: SceneId
  yours?: string
  right?: string
  options?: string[]
  answer?: number
  /** A saved question's worked solution (server `content.solution`), shown collapsed under it. */
  solution?: string
  /** The engine's review ladder has this skill due: the deck shows this mistake first (NB-07). Fixture flag. */
  due?: string
  fresh?: boolean
  /** The save failed or hasn't gone yet: it stays on screen marked "Not saved yet" and retries (NB-10). */
  unsent?: boolean
  /** Removed with the student's yes: kept in History, hidden from the book, brought back with one tap (NB-05). */
  removed?: boolean
}

/* Class notes: the only source Make me notes may cite (NB-09). Hashing, Paging, Graphs and Caching have none. */
// GAP: class notes for citations and Make me notes are sample (A-148: /items/{id}/teaching-sources and
// /skills/{id}/passages are on wbs/6.17, not on the base).
export const NOTES: { id: string; skill: string; label: string; line: string }[] = [
  { id: 'cn-11', skill: 'BST insert', label: 'Lec 11', line: 'A new key walks down from the root, left when smaller, right when bigger, and lands in the first empty slot.' },
  { id: 'cn-12', skill: 'BST delete', label: 'Lec 12', line: 'To delete a node with two children, replace it with its in-order successor, then delete that node.' },
  { id: 'cn-13', skill: 'Traversals', label: 'Lec 13', line: 'In-order visits left, node, right; on a search tree that is sorted order.' },
  { id: 'cn-14', skill: 'AVL rotations', label: 'Lec 14', line: 'After an insert, walk up from the new node; the first node whose balance is ±2 is where you rotate.' },
  { id: 'cn-15', skill: 'Heaps', label: 'Lec 15', line: 'Building a heap bottom-up costs O(n): most nodes sit near the leaves and barely move.' },
  { id: 'os-04', skill: 'Processes', label: 'OS Lec 4', line: 'A process is a program in execution: its code, its stack, its open files and its registers.' },
  { id: 'os-07', skill: 'Scheduling', label: 'OS Lec 7', line: 'Round robin gives each process one time slice, then sends it to the back of the ready queue.' },
  { id: 'os-09', skill: 'Deadlocks', label: 'OS Lec 9', line: 'Deadlock needs all four: mutual exclusion, hold and wait, no preemption, and a circular wait.' },
  { id: 'al-02', skill: 'Recursion', label: 'Algo Lec 2', line: 'Every recursive call must move toward a base case, or the stack never unwinds.' },
  { id: 'al-04', skill: 'Sorting', label: 'Algo Lec 4', line: 'Merge sort splits in half, sorts each half, and merges in linear time: O(n log n) always.' },
  { id: 'rd-rl', skill: 'Rate limiting', label: 'Reading 3', line: 'A token bucket allows short bursts while capping the average rate per key.' },
]
export const noteById = (id?: string) => NOTES.find((n) => n.id === id)

/** Past-paper counts for the one-page (EXM-01). Fixture: labelled as such wherever shown. */
// GAP: past-paper counts have no route (A-149 one-page export, T267 B4).
export const PAPER: Record<string, number> = { 'BST delete': 4, 'AVL rotations': 3, Heaps: 2, Hashing: 3, Scheduling: 5, Deadlocks: 3, Paging: 2, Recursion: 4 }

/* Scenes: each saved scene keeps its card and drawing id, so "Draw it again" draws that drawing, not a stock one (NB-02). */
export type SceneId = 'bst-8' | 'rr-q4' | 'avl-ll'
export interface Scene { id: SceneId; title: string; skill: string; check: { q: string; options: string[]; right: number } }
export const SCENES: Record<SceneId, Scene> = {
  'bst-8': { id: 'bst-8', title: 'Search tree, 8 at the root', skill: 'BST insert', check: { q: 'Insert 6. Where does it land?', options: ['Left of 7', 'Right of 3', 'Left of 10'], right: 0 } },
  'avl-ll': { id: 'avl-ll', title: 'Left-left case: 8, 5, 3', skill: 'AVL rotations', check: { q: 'Which rotation fixes it?', options: ['Left at 5', 'Right at 8', 'Left-right at 8'], right: 1 } },
  'rr-q4': { id: 'rr-q4', title: 'Round robin, quantum 4: jobs of 5, 3 and 8 ms', skill: 'Scheduling', check: { q: 'When does job B finish?', options: ['7 ms', '8 ms', '11 ms'], right: 0 } },
}

export const START: Blk[] = [
  { id: 'b1', kind: 'question', src: 'mock-ds-q4', skill: 'BST delete', home: 'ds', by: 'saved', text: 'Delete 8 from this tree. What takes its place?', yours: '7', right: '9, the in-order successor', options: ['7', '9', '10'], answer: 1, from: 'CS 201 mock · Q4, flagged', at: 40, due: 'Tomorrow’s deck' },
  { id: 'b2', kind: 'question', src: 'chk-os-q2', skill: 'Scheduling', home: 'os', by: 'saved', text: 'Jobs of 5, 3 and 8 ms, quantum 4. When does job B finish?', yours: '8 ms', right: '7 ms: it runs from 4 to 7 in the first round', options: ['7 ms', '8 ms', '11 ms'], answer: 0, from: 'Scheduling check · Q2', at: 95, due: 'Tonight’s deck' },
  { id: 'b3', kind: 'citation', src: 'btw-trav', skill: 'Traversals', home: 'ds', by: 'saved', text: 'In-order on a BST gives the keys sorted. Pre-order copies the tree.', from: '/btw side question · Thursday', cite: 'cn-13', at: 1500 },
  { id: 'b4', kind: 'text', src: 'board-os-rr', skill: 'Scheduling', home: 'os', by: 'saved', text: 'Round robin: each process gets a fixed slice, then goes to the back of the queue.', from: 'Board · Scheduling lesson', cite: 'os-07', at: 1560 },
  { id: 'b5', kind: 'scene', src: 'scene-rr-q4', skill: 'Scheduling', home: 'os', by: 'saved', text: SCENES['rr-q4'].title, scene: 'rr-q4', from: 'Board · Scheduling lesson', at: 1565 },
  { id: 'b6', kind: 'text', src: 'board-ds-l2', skill: 'BST delete', home: 'ds', by: 'saved', text: 'Two children: swap with the in-order successor, then delete that one.', from: 'Board · Search trees, lesson 2', cite: 'cn-12', at: 2900 },
  { id: 'b7', kind: 'own', src: 'turn-rl', skill: 'Rate limiting', home: 'goal', by: 'you', text: 'token bucket per key, refill every second. bursts ok, average capped', from: 'After the Arena mock', at: 2950 },
  { id: 'b8', kind: 'question', src: 'arena-rl-q', skill: 'Rate limiting', home: 'goal', by: 'saved', text: 'Why a token bucket and not a fixed window?', yours: 'It’s faster', right: 'It allows bursts while capping the average rate', options: ['It’s faster', 'It allows bursts while capping the average', 'It needs no memory'], answer: 1, from: 'Arena · technical round review', at: 2960 },
  { id: 'b9', kind: 'text', src: 'sum-avl', skill: 'AVL rotations', home: 'ds', by: 'plux', text: 'An AVL tree rebalances with rotations. Rotations are kind of tricky and there are four of them which is a lot to remember. Left-left needs a right rotation.', from: 'A summary of your saves', cite: 'cn-14', at: 4300 },
  { id: 'b10', kind: 'scene', src: 'scene-bst-8', skill: 'BST insert', home: 'ds', by: 'saved', text: SCENES['bst-8'].title, scene: 'bst-8', from: 'Board · Search trees, lesson 1', at: 4320 },
  { id: 'b11', kind: 'citation', src: 'cn-15', skill: 'Heaps', home: 'ds', by: 'saved', text: 'Building a heap bottom-up costs O(n): most nodes sit near the leaves and barely move.', from: 'Lecture 15', cite: 'cn-15', at: 5800 },
  { id: 'b12', kind: 'own', src: 'turn-heap', skill: 'Heaps', home: 'ds', by: 'you', text: 'heapify goes bottom-up. like settling sand', from: 'Typed in the dock', at: 5810 },
  { id: 'b13', kind: 'own', src: 'turn-tries', skill: null, home: 'ds', by: 'you', text: 'ask about tries in the tutorial', from: 'Monday', at: 5900 },
  { id: 'b14', kind: 'question', src: 'deck-rec-1', skill: 'Recursion', home: 'algo', by: 'saved', text: 'What stops a recursive function from calling itself forever?', yours: 'A global counter', right: 'A base case', options: ['A base case', 'A global counter', 'The compiler'], answer: 0, from: 'Daily deck · last week', at: 9000, due: 'Friday’s deck' },
]

/** NB-03: a book's sections in its order, with Loose last. Code only. */
export function fileBook(book: Book, blocks: Blk[], books: Book[]) {
  if (book.id === OTHER_BOOK.id) {
    /* placed = what a course book files: a section by its skill, or its Loose (its home, a skill the sample doesn't know) */
    const courses = books.filter((k) => k.kind === 'course' && k.id !== OTHER_BOOK.id)
    const placed = (b: Blk) => courses.some((k) => (!!b.skill && k.order.includes(b.skill)) || (b.home === k.id && (!b.skill || !skillOf(b.skill))))
    const loose = blocks.filter((b) => !placed(b)).sort((a, b) => b.at - a.at)
    return { order: [] as string[], sections: [] as { skill: string; blocks: Blk[] }[], loose, count: loose.length }
  }
  const order = book.kind === 'mix' ? mixOrder(book.of ?? [], books) : book.order
  const inOrder = new Set(order)
  const sections = order.map((skill) => ({ skill, blocks: blocks.filter((b) => b.skill === skill).sort((a, b) => b.at - a.at) }))
  const homes = book.kind === 'mix' ? new Set(book.of) : new Set([book.id])
  const loose = blocks.filter((b) => (!b.skill || (!skillOf(b.skill) && !inOrder.has(b.skill))) && homes.has(b.home))
  const count = sections.reduce((n, s) => n + s.blocks.length, 0) + loose.length
  return { order, sections, loose, count }
}
export const blocksIn = (book: Book, blocks: Blk[], books: Book[]) => {
  const f = fileBook(book, blocks, books)
  return [...f.sections.flatMap((s) => s.blocks), ...f.loose]
}

/** Which books a block shows in. One block can sit in a course and a goal at once; it is still one block. */
export function booksFor(b: Blk, books: Book[]) {
  return books.filter((k) => blocksIn(k, [b], books).length > 0)
}

/** Quick capture: filed by code under the skill it names, else Loose in the book it was typed into. */
export function guessSkill(text: string) {
  const t = text.toLowerCase()
  return SKILLS.find((s) => t.includes(s.id.toLowerCase()))?.id ?? SKILLS.find((s) => s.id.split(' ').some((w) => w.length > 4 && t.includes(w.toLowerCase().replace(/s$/, ''))))?.id ?? null
}

/* Make me notes (NB-09, R-186): weak skills first, then the rest in order; every line a class note; no notes, say so. */
export interface DraftPart { skill: string; mastery: Mastery; lines: { text: string; cite: string; label: string }[]; saved: number }
export function draft(order: string[], blocks: Blk[]): DraftPart[] {
  const weak = (m: Mastery) => (m === 'proven' ? 1 : 0)
  return order
    .map((skill, i) => ({ skill, i, mastery: masteryOf(skill) }))
    .sort((a, b) => weak(a.mastery) - weak(b.mastery) || a.i - b.i)
    .map(({ skill, mastery }) => ({
      skill,
      mastery,
      lines: NOTES.filter((n) => n.skill === skill).map((n) => ({ text: n.line, cite: n.id, label: n.label })),
      saved: blocks.filter((b) => b.skill === skill).length,
    }))
}

/* Plux's proposals (NB-05): one diff each. Accept, Decline, Edit, Undo. */
export type Piece = { t: string; op?: 'add' | 'cut' }
export interface Proposal { id: string; kind: 'rewrite' | 'home'; book: BookId; target: string; title: string; why: string; pieces?: Piece[]; skill?: string }
export const PROPOSALS: Proposal[] = [
  {
    id: 'p-avl', kind: 'rewrite', book: 'ds', target: 'b9', title: 'Shorter AVL summary', why: 'You got the left-left case wrong twice',
    pieces: [
      { t: 'An AVL tree rebalances with rotations. ' },
      { t: 'Rotations are kind of tricky and there are four of them which is a lot to remember. ', op: 'cut' },
      { t: 'Walk up from the new node and rotate at the first one whose balance is ±2. ', op: 'add' },
      { t: 'Left-left needs a right rotation.' },
      { t: ' You got this wrong twice.', op: 'add' },
    ],
  },
  { id: 'p-home', kind: 'home', book: 'ds', target: 'b13', title: 'File “ask about tries” under Hashing', why: 'Tries come up next to hashing in Unit 4', skill: 'Hashing' },
]
export const afterText = (p: Piece[]) => p.filter((x) => x.op !== 'cut').map((x) => x.t).join('')

export interface Version { n: number; what: string; who: By; when: string; book: BookId }
export const VERSIONS: Version[] = [
  { n: 6, what: 'Saved a heap fact from Lecture 15', who: 'you', when: 'Yesterday', book: 'ds' },
  { n: 5, what: 'Merged two BST delete notes', who: 'plux', when: 'Monday', book: 'ds' },
  { n: 4, what: 'Added your own line on heapify', who: 'you', when: 'Monday', book: 'ds' },
  { n: 3, what: 'Saved the round-robin scene', who: 'saved', when: 'Thursday', book: 'os' },
]

/* Saves that arrive from elsewhere in the app. In /wires they're buttons in a labelled fixture tray (R-178). */
export const INCOMING: (Omit<Blk, 'at' | 'fresh'> & { label: string })[] = [
  { label: 'Board: save a line', id: 'in-1', kind: 'text', src: 'board-ds-l1-line3', skill: 'BST insert', home: 'ds', by: 'saved', text: 'A new key always lands as a leaf; insert never moves existing nodes.', from: 'Board · Search trees, lesson 1', cite: 'cn-11' },
  { label: 'Board: save this scene', id: 'in-2', kind: 'scene', src: 'scene-avl-ll', skill: 'AVL rotations', home: 'ds', by: 'saved', text: SCENES['avl-ll'].title, scene: 'avl-ll', from: 'Board · AVL lesson' },
  { label: 'Deck: save the mistake', id: 'in-3', kind: 'question', src: 'deck-sort-2', skill: 'Sorting', home: 'algo', by: 'saved', text: 'Merge sort on 1,000 sorted numbers. How many comparisons, roughly?', yours: 'About 1,000', right: 'About 10,000: n log n, sorted or not', options: ['About 1,000', 'About 10,000', 'About 1,000,000'], answer: 1, from: 'Daily deck · just now', due: 'Next time Sorting is due' },
  { label: 'Mock review: save a wrong answer', id: 'in-4', kind: 'question', src: 'mock-os-q6', skill: 'Deadlocks', home: 'os', by: 'saved', text: 'Which condition does ordering your locks break?', yours: 'Hold and wait', right: 'Circular wait', options: ['Hold and wait', 'Circular wait', 'No preemption'], answer: 1, from: 'OS mock review · Q6' },
  { label: '/btw: keep the side answer', id: 'in-5', kind: 'citation', src: 'btw-hash', skill: 'Hashing', home: 'ds', by: 'saved', text: 'Open addressing keeps every key in the table itself; chaining hangs a list off each slot.', from: '/btw side question · just now' },
]

export const SEARCH_HINTS = ['in-order successor', 'round robin', 'bursts', 'base case', 'rotation']
