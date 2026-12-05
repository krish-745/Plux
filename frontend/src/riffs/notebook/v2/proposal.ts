/*
 * NB-05, NB-10: edit-by-asking. A request typed in the dock while a notebook is open ("make the trees part shorter")
 * becomes ONE proposal for that notebook: a diff per block it touches, at most MAX_BLOCKS, Accept / Decline / Edit.
 * A proposal whose blocks changed after it was made is dropped as out of date, never applied.
 *
 * GAP: no backend route builds a notebook edit proposal (prototype/api/proposals.py is for plan changes). This file is a
 * labelled sample maker that runs in the browser, in code, never a model; a server route would return the same
 * `EditProposal` shape and nothing else here would change. Only your own words and saved lines are touched (text, own).
 */
import type { Blk, BookId, Piece } from './data'

export const MAX_BLOCKS = 8

export interface EditItem { id: string; before: string; after: string; pieces: Piece[] }
export interface EditProposal {
  id: string
  book: BookId
  title: string
  why: string
  items: EditItem[]
  /** How many blocks could change in all, when more than MAX_BLOCKS: the proposal carries the first MAX_BLOCKS. */
  matched: number
  /** Where it came from. `sample` is made in the browser by code (GAP above). */
  source: 'sample' | 'server'
}
export type Made = { ok: true; proposal: EditProposal } | { ok: false; say: string }

const SHORTER = /\b(shorter|shorten|shrink|trim|cut down|condense|tighten|less wordy)\b/i
const STOP = new Set(['make', 'the', 'a', 'an', 'my', 'this', 'that', 'it', 'in', 'of', 'on', 'part', 'parts', 'section', 'bit', 'notes', 'note', 'notebook', 'please', 'can', 'you', 'be', 'to', 'and', 'for', 'is', 'are', 'more', 'lines', 'line', 'about', 'around', 'all'])
const stem = (w: string) => w.replace(/ies$/, 'y').replace(/s$/, '')

/** Is this dock request one this maker can act on? */
export const asksForEdit = (q: string) => SHORTER.test(q)

/** The words a request names, minus the filler: "make the trees part shorter" names "tree". */
export function targetWords(q: string): string[] {
  return q.toLowerCase().replace(SHORTER, ' ').split(/[^a-z0-9+-]+/).filter((w) => w.length > 1 && !STOP.has(w)).map(stem)
}

const sentences = (t: string) => t.match(/[^.?!]+[.?!]*\s*/g) ?? [t]
const FILLER = /\s*\b(?:kind of|sort of|a lot|really|basically|actually|just|quite)\b/gi

/** Shorter, in code: drop the longest middle sentence (or the longer of two); a single sentence loses its filler words. */
export function shorten(text: string): Piece[] | null {
  const ss = sentences(text.trim())
  if (ss.length >= 2) {
    const cand = ss.length === 2 ? ss.map((s, i) => [s, i] as const) : ss.slice(1, -1).map((s, i) => [s, i + 1] as const)
    const [, drop] = cand.reduce((a, b) => (b[0].length > a[0].length ? b : a))
    if (ss.length === 2 && ss[drop]!.trim().length < 24) return null
    return ss.map((t, i) => (i === drop ? { t, op: 'cut' as const } : { t }))
  }
  const out: Piece[] = []
  let at = 0
  for (const m of text.matchAll(FILLER)) {
    if (m.index > at) out.push({ t: text.slice(at, m.index) })
    out.push({ t: m[0], op: 'cut' })
    at = m.index + m[0].length
  }
  if (!out.length) return null
  if (at < text.length) out.push({ t: text.slice(at) })
  return out
}
const joined = (p: Piece[]) => p.filter((x) => x.op !== 'cut').map((x) => x.t).join('')

let n = 0
/** The editable lines of a notebook that a request names, turned into one proposal, or a reason there isn't one. */
export function propose(q: string, book: { id: BookId; title: string }, blocks: Blk[]): Made {
  if (!asksForEdit(q)) return { ok: false, say: 'I can only make a part shorter here for now. Try “make the trees part shorter”.' }
  const words = targetWords(q)
  const pool = blocks.filter((b) => (b.kind === 'text' || b.kind === 'own') && !b.removed && !b.unsent)
  const hit = pool.filter((b) => words.every((w) => `${b.text} ${b.skill ?? ''}`.toLowerCase().includes(w)))
  if (!hit.length) return { ok: false, say: words.length ? `Nothing in ${book.title} mentions “${words.join(' ')}”, so there’s nothing to shorten.` : `${book.title} has no lines of text to shorten.` }
  const all: EditItem[] = []
  for (const b of hit) {
    const pieces = shorten(b.text)
    if (pieces) all.push({ id: b.id, before: b.text, after: joined(pieces), pieces })
  }
  if (!all.length) return { ok: false, say: 'Those lines are already short. Nothing to cut.' }
  const items = all.slice(0, MAX_BLOCKS)
  return {
    ok: true,
    proposal: { id: `ep-${++n}`, book: book.id, title: items.length === 1 ? 'Shorter line' : `Shorter, ${items.length} lines`, why: `You asked: “${q.trim()}”`, items, matched: all.length, source: 'sample' },
  }
}

/** Any block it touches is gone, or its words are no longer the ones the proposal was made from: out of date. */
export const staleOf = (p: EditProposal, blocks: Pick<Blk, 'id' | 'text' | 'removed'>[]) =>
  p.items.some((it) => {
    const b = blocks.find((x) => x.id === it.id)
    return !b || b.removed || b.text !== it.before
  })
