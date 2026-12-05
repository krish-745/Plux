/*
 * Notebook riff v1's state, ported from /wires round 3: saved to this browser so a reload keeps what you saved,
 * accepted or made (R-178). Blocks and their versions are live (api.ts, T167 routes); when the server doesn't answer the
 * page falls back to the sample notebook, as before. Books, skills, dots, class notes and proposals are still sample.
 * Nothing here calls a model, and nothing in the notebook ever changes mastery.
 */
import { useSyncExternalStore } from 'react'
import { toast } from '@/base/glass'
import { deleteBlock, fromRow, listBlocks, listHistory, saveBlock, versionsOf } from './api'
import {
  BOOKS, INCOMING, PROPOSALS, START, VERSIONS, afterText, blocksIn, booksFor, draft, fileBook, guessSkill, mixOrder,
  type Blk, type Book, type BookId, type By, type DraftPart, type Version,
} from './data'

type PropState = 'open' | 'accepted' | 'declined'
export interface NbState {
  blocks: Blk[]
  versions: (Version & { blk?: string; blks?: string[]; prop?: string })[]
  props: Record<string, PropState>
  undo: Record<string, { text: string; by: By; skill: string | null }>
  mixes: Book[]
  draft: null | { book: BookId; title: string; parts: DraftPart[] }
  tick: number
  /** loading: asking the server; live: your real notebook; sample: the server did not answer, so the fixtures show. */
  status: 'loading' | 'live' | 'sample'
}

const KEY = 'riff-notebook-v1'
const fresh = (): NbState => ({
  blocks: START.map((b) => ({ ...b })),
  versions: VERSIONS.map((v) => ({ ...v })),
  props: Object.fromEntries(PROPOSALS.map((p) => [p.id, 'open' as PropState])),
  undo: {},
  mixes: [{ id: 'mix-ds-os', title: 'DS and OS', kind: 'mix', code: 'Mix', of: ['ds', 'os'], order: [] }],
  draft: null,
  tick: 0,
  status: 'sample',
})
function load(): NbState {
  try {
    const raw = localStorage.getItem(KEY)
    if (raw) return { ...fresh(), ...JSON.parse(raw) }
  } catch {}
  return fresh()
}

/* Until the server has answered there is nothing to show: no fixtures flash in front of a real notebook. */
let state: NbState = { ...fresh(), blocks: [], versions: [], props: {}, status: typeof window === 'undefined' ? 'sample' : 'loading' }
const subs = new Set<() => void>()
const emit = () => subs.forEach((f) => f())
const MIXES = 'riff-notebook-v1-mixes'
function set(next: NbState) {
  const prev = state
  state = next
  if (state.status === 'live') {
    sync(prev.blocks, next.blocks)
    try { localStorage.setItem(MIXES, JSON.stringify(state.mixes)) } catch {}
  } else if (state.status === 'sample') {
    try { localStorage.setItem(KEY, JSON.stringify(state)) } catch {}
  }
  emit()
}

/* ── Live blocks: every add, edit and remove reaches the server, in order per block ── */
const idMap = new Map<string, string>()
const tail = new Map<string, Promise<unknown>>()
const fail = (e: unknown) => {
  console.warn('[funda] notebook: could not save', e)
  toast('Could not save that to your notebook. It is only on this page for now.')
}
function enqueue(id: string, run: (real: string) => Promise<unknown>) {
  const next = (tail.get(id) ?? Promise.resolve()).then(() => run(idMap.get(id) ?? id)).catch(fail)
  tail.set(id, next)
}
function rename(from: string, to: string) {
  const swap = (id: string) => (id === from ? to : id)
  state = {
    ...state,
    blocks: state.blocks.map((b) => ({ ...b, id: swap(b.id) })),
    versions: state.versions.map((v) => ({ ...v, blk: v.blk ? swap(v.blk) : v.blk, blks: v.blks?.map(swap) })),
  }
  tail.set(to, tail.get(from) ?? Promise.resolve())
  emit()
}
const whatFor = (id: string) => state.versions.find((v) => v.blk === id || v.blks?.includes(id))?.what ?? state.versions[0]?.what ?? 'Saved a note'
function sync(prev: Blk[], next: Blk[]) {
  const before = new Map(prev.map((b) => [b.id, b]))
  const after = new Map(next.map((b) => [b.id, b]))
  for (const b of prev) if (!after.has(b.id)) enqueue(b.id, (real) => deleteBlock(real))
  for (const b of next) {
    const was = before.get(b.id)
    if (!was) {
      const what = whatFor(b.id)
      enqueue(b.id, async (tmp) => {
        const r = await saveBlock(b, what)
        idMap.set(tmp, r.block_id)
        rename(tmp, r.block_id)
      })
    } else if (was.text !== b.text || was.skill !== b.skill || was.by !== b.by) {
      const what = whatFor(b.id)
      enqueue(b.id, (real) => saveBlock(b, what, real))
    }
  }
}

/** Ask the server for the notebook; if it doesn't answer, show the sample one (as every wired page does). */
export async function loadNotebook() {
  try {
    const [rows, hist] = await Promise.all([listBlocks(), listHistory()])
    let mixes = state.mixes
    try { mixes = JSON.parse(localStorage.getItem(MIXES) ?? 'null') ?? mixes } catch {}
    state = { ...fresh(), props: Object.fromEntries(PROPOSALS.map((p) => [p.id, 'open' as PropState])), mixes, blocks: rows.map(fromRow), versions: versionsOf(hist), status: 'live' }
  } catch (e) {
    console.warn('[funda] notebook: using sample data', e)
    state = { ...load(), status: 'sample' }
  }
  emit()
}
/** Every change is acknowledged by the app's one toast stack, with Undo when it can be undone. */
function say(msg: string, undo?: () => void) {
  toast(msg, undo ? { action: { label: 'Undo', onAction: undo } } : undefined)
}

const sub = (f: () => void) => (subs.add(f), () => subs.delete(f))
export const useNb = () => useSyncExternalStore(sub, () => state, () => state)

export const allBooks = (s: NbState) => [...BOOKS, ...s.mixes].map((b) => (b.kind === 'mix' ? { ...b, order: mixOrder(b.of ?? [], BOOKS) } : b))
export const bookById = (s: NbState, id: BookId) => allBooks(s).find((b) => b.id === id) ?? BOOKS[0]!
export const where = (s: NbState, b: Blk) => booksFor(b, allBooks(s)).filter((k) => k.kind !== 'mix')
export const filed = (s: NbState, book: Book) => fileBook(book, s.blocks, allBooks(s))
export const inBook = (s: NbState, book: Book) => blocksIn(book, s.blocks, allBooks(s))
export const newIn = (s: NbState, book: Book) => inBook(s, book).filter((b) => b.fresh).length
export const dueIn = (s: NbState, book: Book) => inBook(s, book).filter((b) => b.due)
export const byNewest = (bs: Blk[]) => [...bs].sort((a, b) => a.at - b.at)

const nextN = () => (state.versions[0]?.n ?? 0) + 1
const placeWord = (b: Blk) => {
  const bs = where(state, b)
  const books = bs.map((k) => k.title).join(' and ')
  return b.skill && bs.length ? `Filed under ${b.skill} in ${books}` : `Kept in Loose in ${bookById(state, b.home).title}, until it has a skill`
}

function add(b: Blk, what: string, who: By) {
  if (state.blocks.some((x) => x.src === b.src)) return say('Already in your notebook. Saving it twice keeps one.')
  const tick = state.tick + 1
  const blk = { ...b, at: -tick, fresh: true }
  set({ ...state, tick, blocks: [...state.blocks, blk], versions: [{ n: nextN(), what, who, when: 'Just now', book: b.home, blk: b.id }, ...state.versions] })
  say(placeWord(blk), () => remove(blk.id))
}
function remove(id: string) {
  set({ ...state, blocks: state.blocks.filter((b) => b.id !== id), versions: state.versions.filter((v) => v.blk !== id) })
}

/** A save arriving from the Board, the deck, a mock review or /btw (fixture buttons in /wires). */
export function receive(i: number) {
  const { label: _l, ...b } = INCOMING[i]!
  add({ ...b, at: 0 }, b.kind === 'scene' ? `Saved the scene “${b.text}”` : `Saved from ${b.from.split(' · ')[0]}`, 'saved')
}
/** Quick capture: your own words, filed by code (NB-03), never proof (NB-06). */
export function capture(text: string, home: BookId) {
  const t = text.trim()
  if (!t) return
  const id = `own-${state.tick + 1}`
  add({ id, kind: 'own', src: id, skill: guessSkill(t), home, by: 'you', text: t, from: 'Typed just now', at: 0 }, 'Added your own line', 'you')
}
export const removeBlock = (id: string) => remove(id)

export function seen(book: Book) {
  const ids = new Set(inBook(state, book).filter((b) => b.fresh).map((b) => b.id))
  if (ids.size) set({ ...state, blocks: state.blocks.map((b) => (ids.has(b.id) ? { ...b, fresh: false } : b)) })
}

/* Proposals (NB-05) */
export function accept(pid: string, edited?: string) {
  const p = PROPOSALS.find((x) => x.id === pid)!
  const b = state.blocks.find((x) => x.id === p.target)
  if (!b || state.props[pid] === 'accepted') return
  const undo = { ...state.undo, [pid]: { text: b.text, by: b.by, skill: b.skill } }
  const nb: Blk = p.kind === 'rewrite' ? { ...b, text: edited ?? afterText(p.pieces!), by: edited ? 'you' : 'plux' } : { ...b, skill: p.skill! }
  const what = edited ? 'Your edit of Plux’s AVL summary' : p.title
  set({ ...state, undo, blocks: state.blocks.map((x) => (x.id === b.id ? nb : x)), props: { ...state.props, [pid]: 'accepted' }, versions: [{ n: nextN(), what, who: edited ? 'you' : 'plux', when: 'Just now', book: p.book, prop: pid }, ...state.versions] })
  say(p.kind === 'home' ? `Moved to ${p.skill}` : 'Accepted. Version saved.', () => revert(pid))
}
export function revert(pid: string) {
  const p = PROPOSALS.find((x) => x.id === pid)!
  const u = state.undo[pid]
  if (!u) return
  const { [pid]: _gone, ...undo } = state.undo
  set({ ...state, undo, blocks: state.blocks.map((x) => (x.id === p.target ? { ...x, ...u } : x)), props: { ...state.props, [pid]: 'open' }, versions: state.versions.filter((v) => v.prop !== pid) })
}
export const decline = (pid: string) => (set({ ...state, props: { ...state.props, [pid]: 'declined' } }), say('Declined. Nothing changed.', () => set({ ...state, props: { ...state.props, [pid]: 'open' } })))

/** Restore an earlier version: everything recorded after it is undone, then the restore is itself a version. */
export function restore(n: number) {
  const later = state.versions.filter((v) => v.n > n)
  if (!later.length) return
  const before = state
  for (const v of later) {
    if (v.prop) revert(v.prop)
    const gone = new Set([...(v.blk ? [v.blk] : []), ...(v.blks ?? [])])
    if (gone.size) state = { ...state, blocks: state.blocks.filter((b) => !gone.has(b.id)) }
  }
  set({ ...state, versions: [{ n: nextN(), what: `Went back to version ${n}`, who: 'you', when: 'Just now', book: later[0]!.book }, ...state.versions.filter((v) => v.n <= n)] })
  say(`Back to version ${n}. ${later.length} change${later.length > 1 ? 's' : ''} undone.`, () => set(before))
}

/* Make me notes (NB-09) */
export function makeNotes(book: Book) {
  set({ ...state, draft: { book: book.id, title: book.kind === 'goal' ? `Notes for your ${book.title} route` : book.kind === 'mix' ? `One set across ${book.title}` : `Notes for ${book.title}`, parts: draft(book.order, state.blocks) } })
}
export function acceptNotes() {
  const d = state.draft
  if (!d) return
  let tick = state.tick
  const add: Blk[] = []
  for (const p of d.parts)
    for (const l of p.lines) {
      const src = `notes-${l.cite}`
      if (state.blocks.some((b) => b.src === src) || state.blocks.some((b) => b.cite === l.cite && b.by === 'plux')) continue
      add.push({ id: src, kind: 'text', src, skill: p.skill, home: d.book, by: 'plux', text: l.text, from: 'Drafted from your class notes', cite: l.cite, at: -++tick, fresh: true })
    }
  const versions = add.length ? [{ n: nextN(), what: d.title, who: 'plux' as By, when: 'Just now', book: d.book, blks: add.map((b) => b.id) }, ...state.versions] : state.versions
  const before = state
  set({ ...state, tick, draft: null, blocks: [...state.blocks, ...add], versions })
  say(add.length ? `${add.length} cited lines filed under their skills` : 'Every line was already in your notebook', add.length ? () => set(before) : undefined)
}
export const declineNotes = () => (set({ ...state, draft: null }), say('Draft declined. Nothing was added.'))

/* Mixes (NB-03): any set of courses or goals, merged in syllabus order */
export function makeMix(of: BookId[]) {
  if (of.length < 2) return
  const names = of.map((id) => BOOKS.find((b) => b.id === id)?.title.split(' ')[0]).join(' + ')
  const m: Book = { id: `mix-${of.join('-')}`, title: names, kind: 'mix', code: 'Mix', of, order: [] }
  if (state.mixes.some((x) => x.id === m.id)) return say('You already have that mix')
  set({ ...state, mixes: [...state.mixes, m] })
  say(`Made the mix ${names}. Nothing was copied; it shows the same blocks.`, () => set({ ...state, mixes: state.mixes.filter((x) => x.id !== m.id) }))
  return m.id
}

export function reset() {
  if (state.status === 'live') {
    void loadNotebook().then(() => say('Notebook reloaded'))
    return
  }
  try { localStorage.removeItem(KEY) } catch {}
  set(fresh())
  say('Notebook fixtures reset')
}

/** Search your own notes (`search_notes`): a keyword match over saved blocks and their cited lines. Code only. */
export function search(q: string, scope: Book | null) {
  const t = q.trim().toLowerCase()
  if (t.length < 2) return []
  const pool = scope ? inBook(state, scope) : state.blocks
  return pool.filter((b) => [b.text, b.right, b.skill, b.from].some((x) => x?.toLowerCase().includes(t)))
}
