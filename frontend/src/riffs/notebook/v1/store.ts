/*
 * Notebook riff v1's state, ported from /wires round 3.
 * Live (T259, T267): `hydrate()` loads the student's notebook from /api/students/{sid}/notebook through liveOr. While
 * live, a save or an edit is POSTed and the screen changes only after a 2xx; a refusal shows as a toast and nothing
 * moves. Live state is never written to this browser.
 * Sample (backend down): the /wires fixtures, saved to this browser so a reload keeps them (R-178). Nothing about a
 * sample item is ever POSTed.
 */
import { useSyncExternalStore } from 'react'
import { liveOr } from '@/api/client'
import { toast } from '@/base/glass'
import { editSave, isServerBlock, fromRow, listRows, loadHistory, saveRow, toSave, whyNot, type Row, type Save } from './api'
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
  /** The blocks and versions came from the server for sid(). */
  live?: boolean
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
})
function load(): NbState {
  try {
    const raw = localStorage.getItem(KEY)
    if (raw) return { ...fresh(), ...JSON.parse(raw), live: false }
  } catch {}
  return fresh()
}

let state: NbState = typeof window === 'undefined' ? fresh() : load()
const subs = new Set<() => void>()
const emit = () => subs.forEach((f) => f())
function set(next: NbState) {
  state = next
  if (!next.live) try { localStorage.setItem(KEY, JSON.stringify(state)) } catch {}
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

/** The rows as the server last returned them, by block id: an edit is built from these, not from the screen's Blk. */
const rows = new Map<string, Row>()
const keep = (r: Row) => (rows.set(r.block_id, r), fromRow(r))

/** Load the student's notebook. Live, even when empty: a new student sees an empty notebook, not the sample. */
export async function hydrate() {
  const r = await liveOr(listRows, null as Row[] | null, 'notebook')
  if (!r.live || !r.data) {
    if (state.live) set({ ...load(), live: false })
    return false
  }
  const versions = await loadHistory(r.data)
  rows.clear()
  set({ ...state, live: true, blocks: r.data.map(keep), versions, draft: null, undo: {} })
  return true
}

/* Live writes: await the POST, read the row back, and only then change the screen. */
async function liveSave(body: Save): Promise<Blk | null> {
  try {
    return keep(await saveRow(body))
  } catch (e) {
    say(whyNot(e))
    return null
  }
}
async function refreshHistory() {
  try {
    const versions = await loadHistory(await listRows())
    set({ ...state, versions })
  } catch {}
}
/** GAP: no DELETE /api/students/{sid}/notebook/{block_id} (T267 B1), so a live block can't be removed yet. */
const NO_REMOVE = 'Removing isn’t saved on the server yet, so the line stays.'

function add(b: Blk, what: string, who: By): Promise<boolean> | void {
  if (state.blocks.some((x) => x.src === b.src)) return say('Already in your notebook. Saving it twice keeps one.')
  if (state.live) return addLive(b)
  const tick = state.tick + 1
  const blk = { ...b, at: -tick, fresh: true }
  set({ ...state, tick, blocks: [...state.blocks, blk], versions: [{ n: nextN(), what, who, when: 'Just now', book: b.home, blk: b.id }, ...state.versions] })
  say(placeWord(blk), () => remove(blk.id))
  return Promise.resolve(true)
}
async function addLive(b: Blk) {
  const row = await liveSave(toSave(b))
  if (!row) return false
  set({ ...state, blocks: [...state.blocks, { ...row, fresh: true }] })
  say(placeWord(row))
  void refreshHistory()
  return true
}
function remove(id: string) {
  if (state.live) return say(NO_REMOVE)
  set({ ...state, blocks: state.blocks.filter((b) => b.id !== id), versions: state.versions.filter((v) => v.blk !== id) })
}

/** A save arriving from the Board, the deck, a mock review or /btw (fixture buttons in /wires). */
// GAP: the Board, deck, mock review and /btw don't POST here yet (A-140, B-46, A-129, A-157); these are dev fixtures.
export function receive(i: number) {
  if (state.live) return say('These are sample saves; they aren’t sent to your real notebook.')
  const { label: _l, ...b } = INCOMING[i]!
  add({ ...b, at: 0 }, b.kind === 'scene' ? `Saved the scene “${b.text}”` : `Saved from ${b.from.split(' · ')[0]}`, 'saved')
}
/** Quick capture: your own words, filed by code (NB-03), never proof (NB-06). */
export async function capture(text: string, home: BookId): Promise<boolean> {
  const t = text.trim()
  if (!t) return false
  const id = state.live ? `own-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 10)}` : `own-${state.tick + 1}`
  const r = add({ id, kind: 'own', src: id, skill: guessSkill(t), home, by: 'you', text: t, from: 'Typed just now', at: 0 }, 'Added your own line', 'you')
  return r ? await r : false
}

/** Edit a live block's words: POSTs the whole block with its block_id, so the server keeps it as the next version. */
export async function editBlock(id: string, text: string): Promise<boolean> {
  const t = text.trim()
  const b = state.blocks.find((x) => x.id === id)
  if (!b || !t || t === b.text) return false
  const held = rows.get(id)
  if (!state.live || !isServerBlock(b) || !held) return (say('Sample lines can’t be edited.'), false)
  const row = await liveSave(editSave(held, t))
  if (!row) return false
  set({ ...state, blocks: state.blocks.map((x) => (x.id === id ? { ...row, fresh: x.fresh } : x)) })
  say('Edited. Version saved.')
  void refreshHistory()
  return true
}
export const canEdit = (s: NbState, b: Blk) => !!s.live && isServerBlock(b) && (b.kind === 'own' || b.kind === 'text' || b.kind === 'side')
export const removeBlock = (id: string) => remove(id)

export function seen(book: Book) {
  const ids = new Set(inBook(state, book).filter((b) => b.fresh).map((b) => b.id))
  if (ids.size) set({ ...state, blocks: state.blocks.map((b) => (ids.has(b.id) ? { ...b, fresh: false } : b)) })
}

/* Proposals (NB-05) */
// GAP: Plux's proposals are sample (PROPOSALS targets sample blocks b9 and b13). No route lists them for the notebook,
// and accepting an edited one needs a body (A-141/A-142 shape gap). Live, no proposal matches a block, so none shows.
// Revert (A-143) needs the restore route (T267 B2).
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
  // GAP: no restore route (T267 B2, POST /api/students/{sid}/notebook/restore {to_version}), and no DELETE for the
  // blocks saved after n. Live, refuse rather than change the screen.
  if (state.live) return say('Going back isn’t saved on the server yet. Nothing changed.')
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
  // GAP: the draft cites sample class notes; the live route (POST /notebook/draft, wbs/6.17) isn't on the base.
  if (state.live) return say('Make me notes isn’t on the server yet.')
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
// GAP: no mix route (T267 B3, POST/GET /api/students/{sid}/notebook/mixes). Mixes stay in this browser; live, they last
// until a reload.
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
  try { localStorage.removeItem(KEY) } catch {}
  if (state.live) return void hydrate().then(() => say('Reloaded from the server'))
  set(fresh())
  say('Notebook fixtures reset')
}

// GAP: no search route (T267 B5, GET /notebook/search); Find filters the blocks already loaded, live or sample.
/** Search your own notes (`search_notes`): a keyword match over saved blocks and their cited lines. Code only. */
export function search(q: string, scope: Book | null) {
  const t = q.trim().toLowerCase()
  if (t.length < 2) return []
  const pool = scope ? inBook(state, scope) : state.blocks
  return pool.filter((b) => [b.text, b.right, b.skill, b.from].some((x) => x?.toLowerCase().includes(t)))
}
