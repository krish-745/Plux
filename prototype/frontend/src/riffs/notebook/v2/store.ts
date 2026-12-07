/*
 * Notebook riff v2's state, ported from /wires round 3.
 * Live (T259, T267, and the tech lead's riffs-all routes): `hydrate()` loads the student's blocks from
 * /api/students/{sid}/notebook and the History from /notebook/history, one GET each. While live, a save, an edit or a
 * remove is sent and the screen changes only after a 2xx; a refusal shows as a toast and nothing moves. Live blocks
 * are never written to this browser. Restore, mixes and Find go to /notebook/restore, /mixes and /search (T267 B2, B3, B5).
 * status: loading (asking; nothing can be written yet), live, sample (the backend can't be reached, so the /wires
 * fixtures show, saved to this browser, R-178), failed (the backend answered with an error: no fixtures, nothing written).
 * Nothing about a sample item is ever sent. Nothing here calls a model, and nothing in the notebook changes mastery.
 *
 * v2 (T298, PRD v2 NB-10): Remove asks first and is a new version (`removed`), never a DELETE, so History keeps it and
 * "Bring back" returns it. A save that fails stays on screen as "Not saved yet" and retries. One dock request with a notebook
 * open makes one edit proposal (proposal.ts). Only courses with a saved block are books. The notebook closes during checks.
 */
import { loadBooks, loadMastery } from './mastery'
import { ApiError, noteHit, noteMiss, sid, strictLive } from '@/api/client'
import { studentClock } from '@/api/student-clock'
import { useSyncExternalStore } from 'react'
import { feel } from '@/base/theme'
import { toast } from '@/base/glass'
import {
  DOWN, bringBackSave, deleteMixRow, draftRows, editSave, fromRow, historyOf, historyRows, isServerBlock, listOrDown, listRows, makeMixRow, mixBook,
  mixBooks, mixRows, removeSave, restoreRows, saveRow, searchRows, toSave, versionRows, whyNot,
  type Row, type Save,
} from './api'
import {
  BOOKS, booksLive, setLiveBooks, INCOMING, NOTES, PROPOSALS, START, VERSIONS, afterText, blocksIn, booksFor, draft, fileBook, guessSkill, masteryOf, mixOrder,
  type Blk, type Book, type BookId, type By, type DraftPart, type Version,
} from './data'
import { isNotebookLocked } from '@/mvp/notebook-lock'
import { noteRemoval, recordEdit } from '@/mvp/notebook-edits'
import { propose, staleOf, type EditProposal } from './proposal'
import { turnToBlk, type PluxTurn } from './turn'

type PropState = 'open' | 'accepted' | 'declined'
export type NbStatus = 'loading' | 'live' | 'sample' | 'failed'
export interface NbState {
  blocks: Blk[]
  versions: (Version & { blk?: string; blks?: string[]; prop?: string })[]
  props: Record<string, PropState>
  undo: Record<string, { text: string; by: By; skill: string | null }>
  mixes: Book[]
  draft: null | { book: BookId; title: string; parts: DraftPart[] }
  /** Blocks the student removed (with their yes): out of the books, kept in History, brought back with one tap. */
  removed: Blk[]
  /** The one edit proposal a dock request made, for the notebook that was open (NB-05, NB-10). */
  proposal: EditProposal | null
  /** Books Make me notes found no class notes for: it can't draft them (NB-10). */
  noNotes: BookId[]
  /** Live: books checked when the notebook loads and found to have class notes. Make me notes shows on these only. */
  hasNotes: BookId[]
  /** The engine's due skills, by skill: when the deck brings that skill's mistakes back (NB-07). Null until the engine's route is wired. */
  due: Record<string, string> | null
  tick: number
  status: NbStatus
  /** Why the notebook didn't load, when status is failed. */
  error?: string
}

const KEY = 'riff-notebook-v2'
const UNSENT = 'riff-notebook-v2-unsent'
const fresh = (): NbState => ({
  blocks: START.map((b) => ({ ...b })),
  versions: VERSIONS.map((v) => ({ ...v })),
  props: Object.fromEntries(PROPOSALS.map((p) => [p.id, 'open' as PropState])),
  undo: {},
  mixes: [{ id: 'mix-ds-os', title: 'DS and OS', kind: 'mix', code: 'Mix', of: ['ds', 'os'], order: [] }],
  draft: null,
  removed: [],
  proposal: null,
  noNotes: [],
  hasNotes: [],
  due: null,
  tick: 0,
  status: 'sample',
})
function load(): NbState {
  try {
    const raw = localStorage.getItem(KEY)
    if (raw) return { ...fresh(), ...JSON.parse(raw), status: 'sample', error: undefined }
  } catch {}
  return fresh()
}
const empty = (status: NbStatus, error?: string): NbState => ({ ...fresh(), blocks: [], versions: [], props: {}, status, error })

/* In a browser nothing shows until the server has answered, so no fixtures flash in front of a real notebook. */
let state: NbState = typeof window === 'undefined' ? fresh() : empty('loading')
const subs = new Set<() => void>()
const emit = () => subs.forEach((f) => f())
/** While an accepted proposal is being written, its own edits must not make it look out of date. */
let applying = false
function set(next: NbState) {
  state = next
  if (state.proposal && !applying && staleOf(state.proposal, state.blocks)) {
    state = { ...state, proposal: null }
    queueMicrotask(() => say('That edit is out of date, so it was dropped. Ask again if you still want it.'))
  }
  if (state.status === 'sample') try { localStorage.setItem(KEY, JSON.stringify(state)) } catch {}
  if (state.status === 'live') keepUnsent()
  emit()
}
const unsentKey = () => `${UNSENT}:${sid()}`
/** The unsent queue lives in this browser until the server has kept each save (NB-10). */
function keepUnsent() {
  try {
    const u = state.blocks.filter((b) => b.unsent)
    if (u.length) localStorage.setItem(unsentKey(), JSON.stringify(u))
    else localStorage.removeItem(unsentKey())
  } catch {}
}
function readUnsent(): Blk[] {
  try {
    const raw = JSON.parse(localStorage.getItem(unsentKey()) ?? '[]')
    return Array.isArray(raw) ? raw.filter((b): b is Blk => typeof b?.id === 'string' && typeof b?.text === 'string').map((b) => ({ ...b, unsent: true })) : []
  } catch {
    return []
  }
}
const short = (t: string) => (t.length > 40 ? `${t.slice(0, 39)}…` : t)
/** Every change is acknowledged by the app's one toast stack, with Undo when it can be undone. */
function say(msg: string, undo?: () => void) {
  toast(msg, undo ? { action: { label: 'Undo', onAction: undo } } : undefined)
}

const sub = (f: () => void) => (subs.add(f), () => subs.delete(f))
export const useNb = () => useSyncExternalStore(sub, () => state, () => state)

export const allBooks = (s: NbState) => [...BOOKS, ...s.mixes].map((b) => (b.kind === 'mix' ? { ...b, order: mixOrder(b.of ?? [], BOOKS) } : b))
/** The books on the shelf: a course appears only once something is saved to it (NB-10); goals and mixes the student made stay.
 *  Live, the student's own courses this semester all stand on the shelf, kept in or not (demo, 6 Dec: the shelf is never bare). */
export const shelfBooks = (s: NbState) => allBooks(s).filter((b) => b.kind !== 'course' || booksLive || inBook(s, b).length > 0)
export const bookById = (s: NbState, id: BookId) => allBooks(s).find((b) => b.id === id) ?? BOOKS[0]!
export const where = (s: NbState, b: Blk) => booksFor(b, allBooks(s)).filter((k) => k.kind !== 'mix')
export const filed = (s: NbState, book: Book) => fileBook(book, s.blocks, allBooks(s))
export const inBook = (s: NbState, book: Book) => blocksIn(book, s.blocks, allBooks(s))
export const newIn = (s: NbState, book: Book) => inBook(s, book).filter((b) => b.fresh).length
/**
 * NB-07: when the deck brings a saved mistake back is the engine's call. Live, it comes from `state.due` (the engine's due
 * skills) and shows nothing until that is wired; the sample's fixture labels show only in the sample.
 */
export const dueOf = (s: NbState, b: Blk): string | undefined =>
  b.kind !== 'question' ? undefined : (b.skill ? s.due?.[b.skill] : undefined) ?? (s.status === 'sample' ? b.due : undefined)
export const dueIn = (s: NbState, book: Book) => inBook(s, book).filter((b) => dueOf(s, b))
/** The engine's due data, by skill, when a route gives it. */
export const setEngineDue = (due: Record<string, string> | null) => set({ ...state, due })
export const byNewest = (bs: Blk[]) => [...bs].sort((a, b) => a.at - b.at)

const nextN = () => (state.versions[0]?.n ?? 0) + 1
const placeWord = (b: Blk) => {
  const bs = where(state, b)
  const books = bs.map((k) => k.title).join(' and ')
  return b.skill && bs.length ? `Filed under ${b.skill} in ${books}` : `Kept in Loose in ${bookById(state, b.home).title}, until it has a skill`
}

/** The rows as the server last returned them, by block id: an edit is built from these, not from the screen's Blk. */
const rows = new Map<string, Row>()
/** Every version row (GET /history), kept so a write updates History without another GET. */
let hist: Row[] = []
let clockOffset = 0
const notebookNow = () => Date.now() + clockOffset
/** Find's server answers, by scope and words: the block ids the server matched. Cleared whenever the notebook changes. */
const found = new Map<string, Set<string>>()
const keep = (r: Row) => (rows.set(r.block_id, r), fromRow(r, notebookNow()))
/** The newest version of each block: the ones whose newest version is `removed` leave the books and wait in History. */
function split(r: Row[]) {
  const blocks: Blk[] = []
  const removed: Blk[] = []
  for (const x of r) {
    const b = keep(x)
    ;(b.removed ? removed : blocks).push(b)
  }
  return { blocks, removed }
}

/** Writes wait until the load has settled: a line typed while loading would land in the sample, then vanish. */
export const ready = (s: NbState) => s.status === 'live' || s.status === 'sample'
const NOT_READY = () =>
  state.status === 'loading' ? 'Your notebook is still opening. Try again in a moment.' : 'Your notebook didn’t load, so nothing can be saved right now.'

/**
 * Load the student's notebook. Live, even when empty: a new student sees an empty notebook, not the sample.
 * The sample shows only when the backend can't be reached; an error answer stays live-empty with an error line.
 */
export async function hydrate() {
  const clock = studentClock().catch(() => Date.now())
  let r: Row[] | typeof DOWN
  try {
    r = await listOrDown()
  } catch (e) {
    rows.clear()
    hist = []
    noteMiss('notebook')
    set(empty('failed', whyNot(e, 'Your notebook didn’t load')))
    return false
  }
  if (r === DOWN) {
    noteMiss('notebook')
    /* strict live mode: no sample notebook, <LoadError> shows instead */
    set(strictLive() ? empty('failed', 'Your notebook didn’t load') : load())
    return false
  }
  clockOffset = (await clock) - Date.now()
  noteHit('notebook')
  /* The dots read the student's own levels and the shelf their own courses and goal, both ready before the first draw.
   * Books wait for mastery (the goal's book is built from its route). Either failing (strict mode throws) costs only
   * its own part: the dots read new, the shelf keeps the books it has, and the notebook still opens with its blocks. */
  const shelf = loadMastery()
    .catch(() => noteMiss('notebook: model'))
    .then(() => loadBooks())
    .then(setLiveBooks, () => noteMiss('notebook: courses'))
  // One GET for the whole History; if it fails, each block's latest row stands in, so the blocks still show.
  const [h, m] = await Promise.all([historyRows().catch(() => r), mixRows().catch(() => []), shelf])
  rows.clear()
  hist = h
  found.clear()
  const mixes = mixBooks(m)
  const { blocks, removed } = split(r)
  const pending = readUnsent().filter((u) => !blocks.some((b) => b.src === u.src))
  set({ ...fresh(), status: 'live', mixes, blocks: [...blocks, ...pending], removed, versions: historyOf(hist, notebookNow()) })
  if (pending.length) armRetry()
  checked = null
  return true
}
export const loadNotebook = hydrate

/* Live writes: await the request, read the row back, and only then change the screen. */
async function liveSave(body: Save): Promise<Row | null> {
  try {
    const row = await saveRow(body)
    rows.set(row.block_id, row)
    hist = [...hist, row]
    found.clear()
    return row
  } catch (e) {
    say(whyNot(e))
    return null
  }
}

function add(b: Blk, what: string, who: By): Promise<boolean> | void {
  if (!ready(state)) return say(NOT_READY())
  if (state.blocks.some((x) => x.src === b.src)) return say('Already in your notebook. Saving it twice keeps one.')
  if (state.status === 'live') return addLive(b).then((ok) => { if (ok) feel(who === 'you' ? 'listening' : 'saved'); return ok })
  const tick = state.tick + 1
  const blk = { ...b, at: -tick, fresh: true }
  set({ ...state, tick, blocks: [...state.blocks, blk], versions: [{ n: nextN(), what, who, when: 'Just now', book: b.home, blk: b.id }, ...state.versions] })
  say(placeWord(blk), () => void removeBlock(blk.id))
  feel(who === 'you' ? 'listening' : 'saved')
  return Promise.resolve(true)
}
/** A refusal (a 4xx) is final; a dropped connection or a 5xx is worth trying again. */
const retryable = (e: unknown) => !(e instanceof ApiError) || e.status >= 500 || e.status === 408 || e.status === 429
let retryTimer: ReturnType<typeof setInterval> | undefined
let onlineBound = false
function armRetry() {
  if (typeof window === 'undefined') return
  if (!retryTimer) retryTimer = setInterval(() => void flushUnsent(), 20000)
  if (!onlineBound) (onlineBound = true, window.addEventListener('online', () => void flushUnsent()))
}
/** Sends every block marked "Not saved yet"; the ones the server keeps lose the mark. */
export async function flushUnsent() {
  if (state.status !== 'live') return
  for (const b of state.blocks.filter((x) => x.unsent)) {
    try {
      const row = await saveRow(toSave(b))
      rows.set(row.block_id, row)
      hist = [...hist, row]
      found.clear()
      set({ ...state, blocks: state.blocks.map((x) => (x.id === b.id ? { ...fromRow(row, notebookNow()), fresh: true } : x)), versions: historyOf(hist, notebookNow()) })
    } catch (e) {
      if (!retryable(e)) {
        set({ ...state, blocks: state.blocks.filter((x) => x.id !== b.id) })
        say(whyNot(e))
      }
    }
  }
  if (!state.blocks.some((x) => x.unsent) && retryTimer) (clearInterval(retryTimer), (retryTimer = undefined))
}
/** Gives up on one unsent line. Only ever a line that never reached the server. */
export function discardUnsent(id: string) {
  if (state.blocks.find((b) => b.id === id)?.unsent) set({ ...state, blocks: state.blocks.filter((b) => b.id !== id) })
}
async function addLive(b: Blk) {
  try {
    const row = await saveRow(toSave(b))
    rows.set(row.block_id, row)
    hist = [...hist, row]
    found.clear()
    const blk = fromRow(row, notebookNow())
    set({ ...state, blocks: [...state.blocks, { ...blk, fresh: true }], versions: historyOf(hist, notebookNow()) })
    say(placeWord(blk), () => void removeBlock(blk.id))
    return true
  } catch (e) {
    if (!retryable(e)) return (say(whyNot(e)), false)
    /* the save stays on screen, marked, and is sent again (NB-10) */
    set({ ...state, blocks: [...state.blocks, { ...b, at: 0, fresh: true, unsent: true }] })
    say('Not saved yet. It stays here and the app tries again.')
    armRetry()
    return true
  }
}
/**
 * Remove a block the student asked to remove (the screen has already asked for the yes). It is a new version marked
 * `removed`, never a DELETE: History keeps every version and `bringBack` returns it (NB-05, NB-10).
 */
export async function removeBlock(id: string): Promise<boolean> {
  if (!ready(state)) return (say(NOT_READY()), false)
  const b = state.blocks.find((x) => x.id === id)
  if (!b) return false
  const what = `Removed “${short(b.text)}”`
  if (state.status === 'live') {
    const held = rows.get(id)
    if (!isServerBlock(b) || !held) return false
    const row = await liveSave(removeSave(held, what))
    if (!row) return false
    set({ ...state, blocks: state.blocks.filter((x) => x.id !== id), removed: [{ ...fromRow(row, notebookNow()), removed: true }, ...state.removed], versions: historyOf(hist, notebookNow()) })
  } else {
    set({ ...state, blocks: state.blocks.filter((x) => x.id !== id), removed: [b, ...state.removed], versions: [{ n: nextN(), what, who: 'you', when: 'Just now', book: b.home, blk: id }, ...state.versions] })
  }
  noteRemoval(b.src, true)
  say('Removed. It’s kept in History, and you can bring it back.', () => void bringBack(id))
  return true
}
/** Undo of a removal: the same words as the next version, no `removed` flag. */
export async function bringBack(id: string): Promise<boolean> {
  const g = state.removed.find((x) => x.id === id)
  if (!g || !ready(state)) return false
  const what = `Brought back “${short(g.text)}”`
  if (state.status === 'live') {
    const held = rows.get(id)
    if (!held) return false
    const row = await liveSave(bringBackSave(held, what))
    if (!row) return false
    set({ ...state, blocks: [...state.blocks, { ...fromRow(row, notebookNow()), removed: undefined }], removed: state.removed.filter((x) => x.id !== id), versions: historyOf(hist, notebookNow()) })
  } else {
    set({ ...state, blocks: [...state.blocks, { ...g, removed: undefined }], removed: state.removed.filter((x) => x.id !== id), versions: [{ n: nextN(), what, who: 'you', when: 'Just now', book: g.home, blk: id }, ...state.versions] })
  }
  noteRemoval(g.src, false)
  say('Brought back.')
  return true
}

/** A save arriving from the Board, the deck, a mock review or /btw (fixture buttons in /wires). */
// GAP: the Board, deck, mock review and /btw don't POST here yet (A-140, B-46, A-129, A-157); these are dev fixtures.
export function receive(i: number) {
  if (state.status !== 'sample') return say('These are sample saves; they aren’t sent to your real notebook.')
  const { label: _l, ...b } = INCOMING[i]!
  add({ ...b, at: 0 }, b.kind === 'scene' ? `Saved the scene “${b.text}”` : `Saved from ${b.from.split(' · ')[0]}`, 'saved')
}
/** Quick capture: your own words, filed by code (NB-03), never proof (NB-06). */
export async function capture(text: string, home: BookId): Promise<boolean> {
  const t = text.trim()
  if (!t) return false
  const id = state.status === 'live' ? `own-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 10)}` : `own-${state.tick + 1}`
  const r = add({ id, kind: 'own', src: id, skill: guessSkill(t), home, by: 'you', text: t, from: 'Typed just now', at: 0 }, 'Added your own line', 'you')
  return r ? await r : false
}

/**
 * Edit a live block's words: POSTs the whole block with its block_id, so the server keeps it as the next version.
 * The server writes latest+1 with no version check, so the block's versions are re-read first: if someone saved a
 * newer one (another tab, another screen), the edit is refused and the newer words are shown instead.
 */
export async function editBlock(id: string, text: string, who: 'you' | 'plux' = 'you'): Promise<boolean> {
  const t = text.trim()
  const b = state.blocks.find((x) => x.id === id)
  if (!b || !t || t === b.text) return false
  if (!ready(state)) return (say(NOT_READY()), false)
  const held = rows.get(id)
  if (state.status !== 'live' || !isServerBlock(b) || !held) return (say('Sample lines can’t be edited.'), false)
  let latest: Row | undefined
  try {
    latest = (await versionRows(id)).at(-1)
  } catch (e) {
    return (say(whyNot(e)), false)
  }
  if (!latest || latest.version !== held.version) {
    if (latest) {
      rows.set(id, latest)
      if (!hist.some((r) => r.block_id === id && r.version === latest!.version)) hist = [...hist, latest]
      set({ ...state, blocks: state.blocks.map((x) => (x.id === id ? { ...fromRow(latest!, notebookNow()), fresh: x.fresh } : x)), versions: historyOf(hist, notebookNow()) })
    }
    return (say('This line changed somewhere else since it loaded. Here are the newer words; edit again if you still want to.'), false)
  }
  const row = await liveSave(editSave(held, t, who === 'plux' ? 'plux' : 'student'))
  if (!row) return false
  set({ ...state, blocks: state.blocks.map((x) => (x.id === id ? { ...fromRow(row, notebookNow()), fresh: x.fresh } : x)), versions: historyOf(hist, notebookNow()) })
  recordEdit(id, b.text, t) // the changes tray lists it with Undo (T297, NAV-03)
  say('Edited. Version saved.')
  return true
}
export const canEdit = (s: NbState, b: Blk) => s.status === 'live' && isServerBlock(b) && (b.kind === 'own' || b.kind === 'text')
/** Remove shows on sample lines, and on live lines the server holds. It always asks first. */
export const canRemove = (s: NbState, b: Blk) => (s.status === 'live' ? isServerBlock(b) : s.status === 'sample')

export function seen(book: Book) {
  const ids = new Set(inBook(state, book).filter((b) => b.fresh).map((b) => b.id))
  if (ids.size) set({ ...state, blocks: state.blocks.map((b) => (ids.has(b.id) ? { ...b, fresh: false } : b)) })
}

/* Proposals (NB-05) */
// GAP: Plux's proposals are sample (PROPOSALS targets sample blocks b9 and b13). No route lists them for the notebook,
// and accepting an edited one needs a body (A-141/A-142 shape gap). Live, no proposal matches a block, so none shows.
// Revert (A-143) of a proposal waits on those proposals; going back to a version is live (restore, below).
export function accept(pid: string, edited?: string) {
  const p = PROPOSALS.find((x) => x.id === pid)!
  const b = state.blocks.find((x) => x.id === p.target)
  if (!b || state.props[pid] === 'accepted') return
  const undo = { ...state.undo, [pid]: { text: b.text, by: b.by, skill: b.skill } }
  const nb: Blk = p.kind === 'rewrite' ? { ...b, text: edited ?? afterText(p.pieces!), by: edited ? 'you' : 'plux' } : { ...b, skill: p.skill! }
  const what = edited ? 'Your edit of Plux’s AVL summary' : p.title
  set({ ...state, undo, blocks: state.blocks.map((x) => (x.id === b.id ? nb : x)), props: { ...state.props, [pid]: 'accepted' }, versions: [{ n: nextN(), what, who: edited ? 'you' : 'plux', when: 'Just now', book: p.book, prop: pid }, ...state.versions] })
  say(p.kind === 'home' ? `Moved to ${p.skill}` : 'Accepted. Version saved.', () => revert(pid))
  feel(p.kind === 'home' ? 'replan' : 'right')
}
export function revert(pid: string) {
  const p = PROPOSALS.find((x) => x.id === pid)!
  const u = state.undo[pid]
  if (!u) return
  const { [pid]: _gone, ...undo } = state.undo
  set({ ...state, undo, blocks: state.blocks.map((x) => (x.id === p.target ? { ...x, ...u } : x)), props: { ...state.props, [pid]: 'open' }, versions: state.versions.filter((v) => v.prop !== pid) })
}
export const decline = (pid: string) => (feel('sheepish'), set({ ...state, props: { ...state.props, [pid]: 'declined' } }), say('Declined. Nothing changed.', () => set({ ...state, props: { ...state.props, [pid]: 'open' } })))

/** Restore an earlier version: everything recorded after it is undone, then the restore is itself a version. */
export function restore(n: number) {
  if (state.status === 'live') return void restoreLive(n)
  if (state.status !== 'sample') return say(NOT_READY())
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
  feel('replan')
}
/** Live: POST /notebook/restore appends the old versions and takes out later blocks; the screen then re-reads the server. */
async function restoreLive(n: number) {
  const later = state.versions.filter((v) => v.n > n)
  if (!later.length) return
  try {
    await restoreRows(n)
    const r = await listRows()
    hist = await historyRows().catch(() => r)
    rows.clear()
    found.clear()
    set({ ...state, ...split(r), versions: historyOf(hist, notebookNow()) })
  } catch (e) {
    return say(whyNot(e, 'Not restored'))
  }
  say(`Back to version ${n}. ${later.length} change${later.length > 1 ? 's' : ''} undone.`)
  feel('replan')
}

/* Make me notes (NB-09) */
/** Does this book have class notes to draft from? Sample: the fixture class notes. Live: unknown until the server is asked. */
export const noClassNotes = (s: NbState, b: Book) => s.noNotes.includes(b.id) || (s.status === 'sample' && !(b.kind === 'mix' ? mixOrder(b.of ?? [], BOOKS) : b.order).some((k) => NOTES.some((n) => n.skill === k)))
export function makeNotes(book: Book) {
  if (state.status === 'live') return void makeNotesLive(book)
  if (state.status !== 'sample') return say(NOT_READY())
  if (noClassNotes(state, book)) return say(`${book.title} has no class notes yet, so Make me notes can’t draft it.`)
  feel('note')
  set({ ...state, draft: { book: book.id, title: book.kind === 'goal' ? `Notes for your ${book.title} route` : book.kind === 'mix' ? `One set across ${book.title}` : `Notes for ${book.title}`, parts: draft(book.order, state.blocks) } })
}
/** Live: POST /notebook/draft (the server's own cited passages). No notes for the book's skills: it says it can't draft it. */
/** What Make me notes asks the server for: the book's first twelve topics, by id (the server drafts by topic id; the
    book files by name, and carries both index for index). */
function notesQuery(book: Book) {
  const order = book.kind === 'mix' ? mixOrder(book.of ?? [], allBooks(state)) : book.order
  const idOf = new Map<string, string>()
  for (const b of allBooks(state)) b.order.forEach((name, i) => b.ids?.[i] && idOf.set(name, b.ids[i]!))
  return { order, idOf, ids: order.slice(0, 12).map((name) => idOf.get(name) ?? name) }
}
/* the draft each book's check fetched, by its query, so pressing Make me notes after the check doesn't ask again */
const drafted = new Map<string, Promise<Awaited<ReturnType<typeof draftRows>>>>()
const draftFor = (ids: string[]) => {
  const key = `${sid()}|${ids.join(',')}`
  let p = drafted.get(key)
  if (!p) {
    p = draftRows(ids)
    drafted.set(key, p)
    p.catch(() => drafted.delete(key)) // a failed ask is asked again next time
  }
  return p
}
/** Live: once the books are on the shelf, ask which have class notes, so Make me notes shows only where it can draft.
    One book at a time, course books first; a mix has notes when any of its books has. */
let checked: string | null = null
export async function checkNotes() {
  if (state.status !== 'live' || checked === sid()) return
  checked = sid()
  const books = allBooks(state).filter((b) => b.kind !== 'mix')
  for (const b of books) {
    if (state.status !== 'live') return
    try {
      const out = await draftFor(notesQuery(b).ids)
      const has = out.status !== 'no_notes' && out.blocks.length > 0
      set({ ...state, hasNotes: has ? [...new Set([...state.hasNotes, b.id])] : state.hasNotes.filter((id) => id !== b.id), noNotes: has ? state.noNotes.filter((id) => id !== b.id) : [...new Set([...state.noNotes, b.id])] })
    } catch {
      /* the server didn't answer: the book stays unchecked, and its button stays hidden rather than promise a draft */
    }
  }
  const mixes = allBooks(state).filter((b) => b.kind === 'mix' && (b.of ?? []).some((id) => state.hasNotes.includes(id)))
  if (mixes.length) set({ ...state, hasNotes: [...new Set([...state.hasNotes, ...mixes.map((m) => m.id)])] })
}
/** Live: the button shows only on a book the load-time check found class notes for. Sample: the fixture notes. */
export const canMakeNotes = (s: NbState, b: Book) => (s.status === 'live' ? s.hasNotes.includes(b.id) : !noClassNotes(s, b))
async function makeNotesLive(book: Book) {
  const { order, idOf, ids } = notesQuery(book)
  const nameOf = new Map([...idOf].map(([name, id]) => [id, name]))
  try {
    const out = await draftFor(ids)
    if (out.status === 'no_notes' || !out.blocks.length) {
      set({ ...state, noNotes: [...new Set([...state.noNotes, book.id])], hasNotes: state.hasNotes.filter((id) => id !== book.id) })
      return say(`${book.title} has no class notes yet, so Make me notes can’t draft it.`)
    }
    const text = (b: (typeof out.blocks)[number]) => (typeof b.content.text === 'string' ? b.content.text : '')
    const parts: DraftPart[] = order
      .map((skill) => ({
        skill,
        mastery: masteryOf(skill),
        saved: state.blocks.filter((b) => b.skill === skill).length,
        lines: out.blocks.filter((b) => (b.skill_id ? nameOf.get(b.skill_id) ?? b.skill_id : null) === skill && text(b)).map((b) => ({ text: text(b), cite: String(b.content.passage_id ?? b.source_id ?? skill), label: typeof b.content.citation === 'string' ? b.content.citation : 'Class notes' })),
      }))
      .filter((p) => p.lines.length)
    feel('note')
    /* drafted: a "no class notes" left from an earlier try (the server was down, or had none then) no longer holds */
    set({ ...state, noNotes: state.noNotes.filter((id) => id !== book.id), draft: { book: book.id, title: `Notes for ${book.title}`, parts } })
  } catch (e) {
    say(whyNot(e, 'No draft made'))
  }
}
async function acceptNotesLive(d: NonNullable<NbState['draft']>) {
  set({ ...state, draft: null })
  let n = 0
  for (const p of d.parts)
    for (const l of p.lines) {
      const src = `notes-${l.cite}`
      if (state.blocks.some((b) => b.src === src)) continue
      if (await addLive({ id: src, kind: 'citation', src, skill: p.skill, home: d.book, by: 'saved', text: l.text, from: `Class notes · ${l.label}`, cite: l.cite, at: 0 })) n++
    }
  feel(n ? 'proven' : 'bored')
  say(n ? `${n} cited lines filed under their skills` : 'Every line was already in your notebook')
}
export function acceptNotes() {
  const d = state.draft
  if (!d) return
  if (state.status === 'live') return void acceptNotesLive(d)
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
  feel(add.length ? 'proven' : 'bored')
  say(add.length ? `${add.length} cited lines filed under their skills` : 'Every line was already in your notebook', add.length ? () => set(before) : undefined)
}
export const declineNotes = () => (feel('sheepish'), set({ ...state, draft: null }), say('Draft declined. Nothing was added.'))

/* Mixes (NB-03): any set of courses or goals, merged in syllabus order */
// Live, a mix is a membership row on the server (POST/GET/DELETE /notebook/mixes); sample mixes stay in the sample state.
export function makeMix(of: BookId[]): string | undefined | Promise<string | undefined> {
  if (of.length < 2) return
  if (state.status === 'live') return makeMixLive(of)
  if (state.status !== 'sample') return void say(NOT_READY())
  const names = of.map((id) => BOOKS.find((b) => b.id === id)?.title.split(' ')[0]).join(' + ')
  const m: Book = { id: `mix-${of.join('-')}`, title: names, kind: 'mix', code: 'Mix', of, order: [] }
  if (state.mixes.some((x) => x.id === m.id)) return void say('You already have that mix')
  set({ ...state, mixes: [...state.mixes, m] })
  say(`Made the mix ${names}. Nothing was copied; it shows the same blocks.`, () => set({ ...state, mixes: state.mixes.filter((x) => x.id !== m.id) }))
  return m.id
}
async function makeMixLive(of: BookId[]) {
  let m: Book
  try {
    m = mixBook(await makeMixRow(of))
  } catch (e) {
    return void say(e instanceof ApiError && e.status === 409 ? 'You already have that mix' : whyNot(e, 'No mix made'))
  }
  set({ ...state, mixes: [...state.mixes.filter((x) => x.id !== m.id), m] })
  say(`Made the mix ${m.title}. Nothing was copied; it shows the same blocks.`, () => {
    deleteMixRow(m.id).then(
      () => set({ ...state, mixes: state.mixes.filter((x) => x.id !== m.id) }),
      (e) => say(whyNot(e, 'Mix not removed')),
    )
  })
  return m.id
}

export function reset() {
  if (state.status !== 'sample') return void hydrate().then(() => say('Reloaded from the server'))
  try { localStorage.removeItem(KEY) } catch {}
  set(fresh())
  say('Notebook fixtures reset')
}

/**
 * Search your own notes (`search_notes`): a keyword match over saved blocks and their cited lines. Code only.
 * Live, the server's own match (GET /notebook/search, T267 B5) is added to what the loaded blocks match; it is asked once
 * per scope and words, and the screen redraws when it answers.
 */
export function search(q: string, scope: Book | null) {
  const t = q.trim().toLowerCase()
  if (t.length < 2) return []
  const pool = scope ? inBook(state, scope) : state.blocks
  const local = pool.filter((b) => [b.text, b.right, b.skill, b.from].some((x) => x?.toLowerCase().includes(t)))
  if (state.status !== 'live') return local
  const key = `${scope?.id ?? ''}|${t}`
  const ids = found.get(key)
  if (!ids) {
    found.set(key, new Set())
    searchRows(t, scope?.id).then(
      (r) => {
        if (!found.has(key)) return
        found.set(key, new Set(r.results.map((x) => x.block_id)))
        emit()
      },
      () => {}, // the loaded blocks still answer
    )
    return local
  }
  const have = new Set(local.map((b) => b.id))
  return [...local, ...state.blocks.filter((b) => ids.has(b.id) && !have.has(b.id))]
}

/* ── Edit by asking (NB-05, NB-10) ─────────────────────────────────────── */

/** The notebook open on the screen or in the pane: a dock request edits this one and no other. */
let openBook: BookId | null = null
export const setOpenBook = (id: BookId | null) => { openBook = id }

/** A request typed in the dock. With a notebook open it becomes ONE proposal for that notebook; nothing is applied. */
export function askFromDock(q: string) {
  if (!openBook || isNotebookLocked() || !ready(state)) return
  const book = bookById(state, openBook)
  const r = propose(q, book, inBook(state, book))
  if (!r.ok) return void say(r.say)
  set({ ...state, proposal: r.proposal })
}
async function applyText(id: string, text: string, who: 'you' | 'plux'): Promise<boolean> {
  if (state.status === 'live') return editBlock(id, text, who)
  const b = state.blocks.find((x) => x.id === id)
  if (!b || !text.trim()) return false
  set({ ...state, blocks: state.blocks.map((x) => (x.id === id ? { ...x, text, by: who } : x)), versions: [{ n: nextN(), what: `Edited “${short(text)}”`, who, when: 'Just now', book: b.home, blk: id }, ...state.versions] })
  return true
}
/** Accept writes every line as a new version. `edits` are the student's own words per block; those are theirs, not Plux's. */
export async function acceptProposal(edits: Record<string, string> = {}) {
  const p = state.proposal
  if (!p) return
  if (staleOf(p, state.blocks)) return (set({ ...state, proposal: null }), void say('That edit is out of date, so it was dropped. Ask again if you still want it.'))
  const before = p.items.map((it) => ({ id: it.id, text: it.before }))
  applying = true
  let done = 0
  try {
    for (const it of p.items) {
      const mine = edits[it.id] !== undefined && edits[it.id]!.trim() !== it.after.trim()
      if (!(await applyText(it.id, (mine ? edits[it.id]! : it.after).trim(), mine ? 'you' : 'plux'))) break
      done++
    }
  } finally {
    applying = false
  }
  set({ ...state, proposal: null })
  if (done < p.items.length) return void say(done ? `${done} of ${p.items.length} lines changed; the rest didn’t save.` : 'Nothing changed.')
  feel('right')
  say('Accepted. Saved as a new version.', () => {
    applying = true
    void Promise.all(before.map((b) => applyText(b.id, b.text, 'you'))).finally(() => (applying = false))
  })
}
export function declineProposal() {
  if (!state.proposal) return
  feel('sheepish')
  set({ ...state, proposal: null })
  say('Declined. Nothing changed.')
}

/** For tests: put the store back to a known state. */
export function __setState(next: Partial<NbState>) {
  set({ ...state, ...next })
}

/* ── Saving what Plux said (NB-01, NB-10) ──────────────────────────────── */

/** One dock turn becomes one block (turn.ts): citation if it cited class notes, else text; word for word. */
export function saveTurn(t: PluxTurn, home?: BookId) {
  return add({ ...turnToBlk(t, home), at: 0 }, 'Saved what Plux said', 'saved')
}
// GAP: the dock's Save on a turn belongs to the write paths another lane rewires; this fixture stands in for it.
export function receiveTurn() {
  if (state.status !== 'sample') return say('These are sample saves; they aren’t sent to your real notebook.')
  saveTurn({ id: 'dock-heap', text: 'A heap keeps the smallest key at the root, so the next one out is always on top.', cites: ['cn-15'], skills: ['Heaps'] })
}
