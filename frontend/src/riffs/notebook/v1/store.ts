/*
 * Notebook riff v1's state, ported from /wires round 3.
 * Live (T259, T267, and the tech lead's riffs-all routes): `hydrate()` loads the student's blocks from
 * /api/students/{sid}/notebook and the History from /notebook/history, one GET each. While live, a save, an edit or a
 * remove is sent and the screen changes only after a 2xx; a refusal shows as a toast and nothing moves. Live blocks
 * are never written to this browser. Restore, mixes and Find go to /notebook/restore, /mixes and /search (T267 B2, B3, B5).
 * status: loading (asking; nothing can be written yet), live, sample (the backend can't be reached, so the /wires
 * fixtures show, saved to this browser, R-178), failed (the backend answered with an error: no fixtures, nothing written).
 * Nothing about a sample item is ever sent. Nothing here calls a model, and nothing in the notebook changes mastery.
 */
import { ApiError, noteHit, noteMiss, strictLive } from '@/api/client'
import { useSyncExternalStore } from 'react'
import { feel } from '@/base/theme'
import { recordEdit } from '@/mvp/notebook-edits'
import { toast } from '@/base/glass'
import {
  DOWN, deleteMixRow, deleteRow, draftRows, editSave, fromRow, historyOf, historyRows, isServerBlock, listOrDown, listRows, makeMixRow, mixBook,
  mixBooks, mixRows, restoreRows, saveRow, searchRows, toSave, versionRows, whyNot,
  type Row, type Save,
} from './api'
import {
  BOOKS, INCOMING, PROPOSALS, SKILLS, START, VERSIONS, afterText, blocksIn, booksFor, draft, fileBook, guessSkill, mixOrder,
  type Blk, type Book, type BookId, type By, type DraftPart, type Version,
} from './data'

type PropState = 'open' | 'accepted' | 'declined'
export type NbStatus = 'loading' | 'live' | 'sample' | 'failed'
export interface NbState {
  blocks: Blk[]
  versions: (Version & { blk?: string; blks?: string[]; prop?: string })[]
  props: Record<string, PropState>
  undo: Record<string, { text: string; by: By; skill: string | null }>
  mixes: Book[]
  /** `saves` is set on a live draft: the server's cited passages, saved as blocks only on Accept. */
  draft: null | { book: BookId; title: string; parts: DraftPart[]; saves?: Save[] }
  tick: number
  status: NbStatus
  /** Why the notebook didn't load, when status is failed. */
  error?: string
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
    if (raw) return { ...fresh(), ...JSON.parse(raw), status: 'sample', error: undefined }
  } catch {}
  return fresh()
}
const empty = (status: NbStatus, error?: string): NbState => ({ ...fresh(), blocks: [], versions: [], props: {}, status, error })

/* In a browser nothing shows until the server has answered, so no fixtures flash in front of a real notebook. */
let state: NbState = typeof window === 'undefined' ? fresh() : empty('loading')
const subs = new Set<() => void>()
const emit = () => subs.forEach((f) => f())
function set(next: NbState) {
  state = next
  if (next.status === 'sample') try { localStorage.setItem(KEY, JSON.stringify(state)) } catch {}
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
/** Every version row (GET /history), kept so a write updates History without another GET. */
let hist: Row[] = []
/** Find's server answers, by scope and words: the block ids the server matched. Cleared whenever the notebook changes. */
const found = new Map<string, Set<string>>()
const keep = (r: Row) => (rows.set(r.block_id, r), fromRow(r))

/** Writes wait until the load has settled: a line typed while loading would land in the sample, then vanish. */
export const ready = (s: NbState) => s.status === 'live' || s.status === 'sample'
const NOT_READY = () =>
  state.status === 'loading' ? 'Your notebook is still opening. Try again in a moment.' : 'Your notebook didn’t load, so nothing can be saved right now.'

/**
 * Load the student's notebook. Live, even when empty: a new student sees an empty notebook, not the sample.
 * The sample shows only when the backend can't be reached; an error answer stays live-empty with an error line.
 */
export async function hydrate() {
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
  noteHit('notebook')
  rows.clear()
  // One GET for the whole History; if it fails, each block's latest row stands in, so the blocks still show.
  hist = await historyRows().catch(() => r)
  found.clear()
  const mixes = mixBooks(await mixRows().catch(() => []))
  set({ ...fresh(), status: 'live', mixes, blocks: r.map(keep), versions: historyOf(hist) })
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
  say(placeWord(blk), () => void remove(blk.id))
  feel(who === 'you' ? 'listening' : 'saved')
  return Promise.resolve(true)
}
async function addLive(b: Blk) {
  const row = await liveSave(toSave(b))
  if (!row) return false
  const blk = fromRow(row)
  set({ ...state, blocks: [...state.blocks, { ...blk, fresh: true }], versions: historyOf(hist) })
  say(placeWord(blk), () => void remove(blk.id))
  return true
}
/** Remove a block. Live: DELETE takes it and all its versions off the server, and the screen changes after a 2xx. */
async function remove(id: string): Promise<boolean> {
  if (!ready(state)) return (say(NOT_READY()), false)
  if (state.status === 'live') {
    if (!isServerBlock({ id })) return false
    try {
      await deleteRow(id)
    } catch (e) {
      say(whyNot(e, 'Not removed'))
      return false
    }
    rows.delete(id)
    found.clear()
    hist = hist.filter((r) => r.block_id !== id)
    set({ ...state, blocks: state.blocks.filter((b) => b.id !== id), versions: historyOf(hist) })
    say('Removed from your notebook, with its versions.')
    return true
  }
  set({ ...state, blocks: state.blocks.filter((b) => b.id !== id), versions: state.versions.filter((v) => v.blk !== id) })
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
export async function editBlock(id: string, text: string): Promise<boolean> {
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
      set({ ...state, blocks: state.blocks.map((x) => (x.id === id ? { ...fromRow(latest!), fresh: x.fresh } : x)), versions: historyOf(hist) })
    }
    return (say('This line changed somewhere else since it loaded. Here are the newer words; edit again if you still want to.'), false)
  }
  const row = await liveSave(editSave(held, t))
  if (!row) return false
  set({ ...state, blocks: state.blocks.map((x) => (x.id === id ? { ...fromRow(row), fresh: x.fresh } : x)), versions: historyOf(hist) })
  recordEdit(id, b.text, t) // the changes tray lists it with Undo (T297, NAV-03)
  say('Edited. Version saved.')
  return true
}
export const canEdit = (s: NbState, b: Blk) => s.status === 'live' && isServerBlock(b) && (b.kind === 'own' || b.kind === 'text' || b.kind === 'side')
/** Remove shows on sample lines, and on live lines the server holds (DELETE /notebook/{block_id}). */
export const canRemove = (s: NbState, b: Blk) => (s.status === 'live' ? isServerBlock(b) : s.status === 'sample')
export const removeBlock = (id: string) => remove(id)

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
    set({ ...state, blocks: r.map(keep), versions: historyOf(hist) })
  } catch (e) {
    return say(whyNot(e, 'Not restored'))
  }
  say(`Back to version ${n}. ${later.length} change${later.length > 1 ? 's' : ''} undone.`)
  feel('replan')
}

/* Make me notes (NB-09) */
const draftTitle = (book: Book) => (book.kind === 'goal' ? `Notes for your ${book.title} route` : book.kind === 'mix' ? `One set across ${book.title}` : `Notes for ${book.title}`)
/** The real skill ids the student already keeps lines under in this book (the sample books' own skill names are not ids). */
const keptSkillIds = (book: Book) => [...new Set(inBook(state, book).map((b) => b.skill).filter((k): k is string => !!k && !SKILLS.some((x) => x.id === k)))].slice(0, 12)
/**
 * Live: POST /notebook/draft for the skills this book keeps. The reply is verbatim, cited class-note passages; they are
 * shown for Accept or Decline and saved as blocks only on Accept. Sample: the fixture draft.
 */
export async function makeNotes(book: Book) {
  if (!ready(state)) return say(NOT_READY())
  if (state.status === 'live') {
    const ids = keptSkillIds(book)
    if (!ids.length) return say('Keep a line under a skill in this book first. Make me notes drafts from the class notes for the skills you keep.')
    let d
    try {
      d = await draftRows(ids)
    } catch (e) {
      return say(whyNot(e, 'No draft'))
    }
    const have = new Set(state.blocks.map((b) => String(rows.get(b.id)?.content?.passage_id ?? '')))
    const fresh = d.blocks.filter((b) => !have.has(String(b.content.passage_id ?? '')))
    if (d.status === 'no_notes' || !fresh.length) return say(d.blocks.length ? 'Every passage is already in your notebook.' : 'There are no class notes for those skills yet, so nothing was made up.')
    const home = book.kind === 'mix' ? undefined : book.id
    const saves: Save[] = fresh.map((b) => {
      const cite = typeof b.content.citation === 'string' ? b.content.citation : undefined
      return {
        kind: 'citation', source_id: b.source_id ?? null, skill_id: b.skill_id ?? null, author: 'verbatim',
        content: { ...b.content, from: 'Drafted from your class notes', ...(cite ? { cite } : {}), ...(home ? { home } : {}) },
      }
    })
    const parts: DraftPart[] = ids.filter((k) => saves.some((x) => x.skill_id === k)).map((k) => ({
      skill: k,
      // GAP: the draft route carries no mastery; 'new' is a neutral dot, not a claim.
      mastery: 'new',
      saved: state.blocks.filter((b) => b.skill === k).length,
      lines: saves.filter((x) => x.skill_id === k).map((x) => {
        const label = String(x.content.citation ?? 'Class notes')
        const text = String(x.content.text ?? '')
        return { text, cite: String(x.content.passage_id ?? ''), label, src: { id: String(x.content.passage_id ?? label), label, title: label, line: text } }
      }),
    }))
    feel('note')
    set({ ...state, draft: { book: book.id, title: draftTitle(book), parts, saves } })
    return
  }
  feel('note')
  set({ ...state, draft: { book: book.id, title: draftTitle(book), parts: draft(book.order, state.blocks) } })
}
export function acceptNotes(): void | Promise<void> {
  const d = state.draft
  if (!d) return
  if (d.saves) return acceptLive(d.saves)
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
/** Accept, live: each passage goes through the same save route as any block; one refusal stops the rest and keeps what landed. */
async function acceptLive(saves: Save[]) {
  const made: Row[] = []
  for (const body of saves) {
    const row = await liveSave(body)
    if (!row) break
    made.push(row)
  }
  if (made.length) set({ ...state, draft: made.length === saves.length ? null : state.draft, blocks: [...state.blocks, ...made.map((r) => ({ ...fromRow(r), fresh: true }))], versions: historyOf(hist) })
  if (!made.length) return
  feel('proven')
  say(`${made.length} cited line${made.length > 1 ? 's' : ''} filed under their skills`, () => void Promise.all(made.map((r) => remove(r.block_id))))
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
