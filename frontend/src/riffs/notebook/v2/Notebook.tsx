/**
 * Notebook riff v2 (T298, PRD v2 NB-10; the Notebook side pane is Pane.tsx). Changes from v1: Remove asks first and keeps
 * history, the page closes while a check runs, a course's contents run unit by unit, a side answer is a citation, Plux-turn
 * blocks show word for word with their citations, one dock request makes one edit proposal, empty states say where the
 * button is, a failed save is marked "Not saved yet", and "Download my notebook" writes one Markdown file. Below is v1's text.
 *
 * Notebook riff v2, inside the real /mvp shell (TopBar, agent sidebar, ground, toaster). Only the page is new.
 *
 * Layout is the /wires Notebook's Shelf + Library (round 3, `?s=notebook&v=1` and `v=2`): the log of everything kept
 * on the left and the shelf on the right; open a book and its pages take the left while its contents sit under the
 * shelf. The shelf follows the product lead's drawing (4 Dec): hover a book and it slides out and turns its cover to
 * you, its part of the log lights up; leave and it turns back; click and it opens.
 *
 * Every feature from the wires carries over: books that file themselves (course, goal, mix), blocks of every kind,
 * scenes that draw again, mistakes you try again, Plux's diffs, Make me notes, One page for exams, History with
 * restore, Find, quick capture, mixes, Loose with a suggested home, and saves arriving from elsewhere (the dev bar).
 * Blocks and History are live on `/api/students/{sid}/notebook` (store.ts, api.ts): loaded on mount, and a save, edit or
 * remove changes the screen only after the server keeps it. The sample shows only when the backend can't be reached.
 * The shelf's books, dots and class notes are sample; what has no route yet (Make me notes) is GAP.
 */
import LoadError from '@/api/LoadError'
import '@/funda/register'
import '@/funda/tokens.css'
import '@fontsource-variable/gabarito'
import '@fontsource-variable/geist'
import '@fontsource-variable/onest'
import '@/base/transitions.css'
import '@/base/base.css'
import '@/base/ui.css'
import '@/base/look-ascii.css'
import '@/base/assets.css'
import '@/base/glass/glass.tw.css'
import '@/base/glass/glass.css'
import '@/base/look'
import '@/base/theme'
import '@/mvp/mvp.css'
import './notebook.css'
import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react'
import type React from 'react'
import Sky from '@/base/Sky'
import Icon, { MascotIcon } from '@/base/Icon'
import TopBar from '@/base/TopBar'
import { usePluxArrive } from '@/base/pluxCues'
import { cx } from '@/base/cx'
import { GlassButton, GlassPills, GlassTabs, Toaster } from '@/base/glass'
import { useDials } from '@/base/dials'
import { logo } from '@/base/logoStore'
import { subscribe } from 'valtio/vanilla'
import '@/base/chat/chat.css'
import { Mvp } from '@/mvp/edition'
import { mvpDials } from '@/mvp/mvpDials'
import Surface from '@/agent/Surface'
import AgentLayer from '@/agent/AgentLayer'
import { Shelf, ShelfBookStand, type ShelfBook } from '@/base/ds/Shelf'
import {
  BlockView, CheatSheet, Cite, DiffProposal, DraftNotes, MasteryDot, NotebookContents, NotebookEmpty, NotebookLog, VersionHistory,
  type Block, type LogItem, type Source,
} from '@/base/ds/Notebook'
import { INCOMING, KIND_WORD, PAPER, PROPOSALS, SCENES, afterText, blocksIn, masteryOf, noteById, type Blk, type Book } from './data'
import {
  accept, acceptNotes, acceptProposal, allBooks, bookById, bringBack, byNewest, canEdit, canRemove, capture, decline, declineNotes,
  declineProposal, discardUnsent, dueIn, dueOf, editBlock, filed, flushUnsent, hydrate, makeMix, makeNotes, newIn, noClassNotes, ready,
  receive, receiveTurn, removeBlock, reset, restore, revert, search, seen, setOpenBook, shelfBooks, useNb, where,
  type NbState,
} from './store'
import { useNotebookLocked } from '@/mvp/notebook-lock'
import { EmptyState } from '@/base/motion/EmptyState'
import { watchDock } from './dock-watch'
import { unitsOf } from './units'
import { downloadMarkdown, notebookMarkdown } from './export'
import type { EditProposal } from './proposal'
import { SceneArt } from './scenes'
import { hideUnbuilt } from '@/base/demoFlags'
import { giveConsent, uploadNote, UploadError } from './api'
import { shrinkPhoto } from './compress'

type View = 'pages' | 'one' | 'history'
type Open = { id: string; blk?: string }

const VIEWS = [
  { value: 'pages', label: 'Pages' },
  { value: 'one', label: 'One page for exams' },
  { value: 'history', label: 'History' },
] as const

const KIND_LINE: Record<Blk['kind'], string> = { text: 'Line', own: 'Your words', scene: 'Scene', question: 'Mistake', citation: 'Quote' }
const dayOf = (b: Blk) => (b.at < 600 ? 'Today' : b.at < 3000 ? 'Earlier this week' : b.at < 7000 ? 'Last week' : 'Before that')
const src = (id?: string): Source | null => {
  const n = noteById(id)
  return n ? { id: n.id, label: n.label, title: n.label, line: n.line } : null
}
const plural = (n: number, w: string) => `${n} ${w}${n === 1 ? '' : 's'}`

/** The store's block, drawn by the design system's block: no HTML from a model (NB-02). */
function toBlock(b: Blk, due?: string): Block {
  if (b.kind === 'question') return { kind: 'question', q: b.text, yours: b.yours ?? '', right: b.right ?? '', from: b.from, options: b.options, answer: b.answer, due }
  if (b.kind === 'scene') {
    const sc = b.scene ? SCENES[b.scene] : undefined
    return { kind: 'scene', title: b.text, from: b.from, art: sc ? (play) => <SceneArt id={sc.id} play={play} /> : undefined, check: sc?.check }
  }
  if (b.kind === 'citation') return { kind: 'citation', line: b.text, from: b.from }
  if (b.kind === 'own') return { kind: 'own', text: b.text, from: b.from }
  return { kind: 'text', by: b.by, text: b.text, from: b.from }
}

/** What the shelf needs to know about a book: its spine, and what its cover shows when it turns. */
function shelfBook(s: NbState, b: Book): ShelfBook {
  const f = filed(s, b)
  const kept = f.sections.flatMap((x) => x.blocks)
  const coming = dueIn(s, b).length
  return {
    id: b.id,
    title: b.title,
    code: b.kind === 'course' ? b.code : KIND_WORD[b.kind],
    kind: b.kind,
    coming,
    fresh: newIn(s, b),
    peek: {
      lines: kept.slice(0, 3).map((x) => ({ skill: x.skill ?? 'Loose', text: x.text })),
      dots: f.sections.filter((x) => x.blocks.length).map((x) => masteryOf(x.skill)),
      count: f.count ? `${f.count} kept` : '',
    },
  }
}

/* ── The page ──────────────────────────────────────────────────────────── */

function Page() {
  const s = useNb()
  const locked = useNotebookLocked()
  useEffect(() => void hydrate(), [])
  useEffect(() => watchDock(), [])
  const [open, setOpen] = useState<Open | null>(null)
  const [lit, setLit] = useState<string | null>(null)
  const [mix, setMix] = useState(false)
  const books = allBooks(s)
  const book = open ? bookById(s, open.id) : null
  /* Where the picked book's cover was on the shelf, so its small copy can fly from there to the head of the contents. */
  const from = useRef<DOMRect | null>(null)
  /* Taking a book down: the others drop away first (220 ms), then the page turns to it and the book settles in place. */
  const [leaving, setLeaving] = useState(false)
  const go = useCallback((id: string | null, blk?: string) => {
    const el = id ? document.querySelector<HTMLElement>(`.ds-book[data-id="${id}"]`) : null
    const swap = () => {
      const cover = el?.hasAttribute('data-face') ? el.querySelector('.ds-cover-front') : el
      from.current = cover ? cover.getBoundingClientRect() : null
      setLeaving(false)
      setOpen(id ? { id, blk } : null)
      window.scrollTo({ top: 0, behavior: 'smooth' })
    }
    if (!el || matchMedia('(prefers-reduced-motion: reduce)').matches) return swap()
    setLeaving(true)
    window.setTimeout(swap, 220)
  }, [])
  const i = book ? books.findIndex((b) => b.id === book.id) : -1
  const shelf = shelfBooks(s)
  /* NB-06: closed during rapid fire, a check or a timed mock. Nothing of the notebook shows until it ends. */
  if (locked) return <main className="nbr-page"><div className="nbr-closed"><NotebookEmpty state="closed" /></div></main>
  return (
    <main className="nbr-page">
      <div className={cx('nbr-grid', { 'is-open': !!book })}>
        <section className="nbr-main" key={book?.id ?? 'home'}>
          {book ? <Reader book={book} focus={open?.blk} onBack={() => go(null)} /> : <Home lit={lit ? bookById(s, lit) : null} onOpen={go} />}
        </section>
        {book && (
          <aside className="nbr-rail" aria-label="This notebook" key={`rail-${book.id}`}>
            <FlyIn from={from}>
              <ShelfBookStand b={shelfBook(s, book)} i={i} />
            </FlyIn>
            <Contents book={book} onJump={(blk) => setOpen({ id: book.id, blk })} />
          </aside>
        )}
        {!book && (
          <aside className={cx('nbr-lib', { 'is-leaving': leaving })} aria-label="Library">
            <Shelf
              books={shelf.map((b) => shelfBook(s, b))}
              onOpen={(id) => go(id)}
              onFace={setLit}
              add={{ label: 'New mix', onClick: () => setMix((m) => !m) }}
            />
            {mix && <MixMaker books={shelf.filter((b) => b.kind !== 'mix')} onMade={(id) => (setMix(false), go(id))} onCancel={() => setMix(false)} />}
            {!mix && <Peek book={lit ? bookById(s, lit) : null} />}
          </aside>
        )}
      </div>
    </main>
  )
}

/**
 * The picked book's cover glides from its place on the shelf to where it stands above the contents (FLIP: measure the
 * shelf cover, render in place, play the difference back). Transform and opacity only; skipped under reduced motion.
 */
function FlyIn({ from, children }: { from: React.MutableRefObject<DOMRect | null>; children: React.ReactNode }) {
  const el = useRef<HTMLDivElement>(null)
  useLayoutEffect(() => {
    const a = from.current
    from.current = null
    const node = el.current
    if (!a || !node || matchMedia('(prefers-reduced-motion: reduce)').matches) return
    /* Match cover to cover: the stand's own cover is the target, the wrapper moves and scales about its corner. */
    const n = node.getBoundingClientRect()
    const b = (node.querySelector('.ds-cover-front') ?? node).getBoundingClientRect()
    const k = a.width / b.width
    node.style.transformOrigin = `${b.left - n.left}px ${b.top - n.top}px`
    node.animate(
      [
        { transform: `translate(${a.left - b.left}px, ${a.top - b.top}px) scale(${k})` },
        { transform: 'none' },
      ],
      { duration: 560, easing: 'cubic-bezier(0.22, 1, 0.36, 1)' },
    )
  }, [from])
  return <div ref={el} className="nbr-fly">{children}</div>
}

/** Under the shelf while a book is turned to you: what's inside it, skill by skill, settling in row by row. */
function Peek({ book }: { book: Book | null }) {
  const s = useNb()
  if (!book) {
    return (
      hideUnbuilt ? null : <p className="nbr-key">
        <span className="ui-status" data-state="needs" /> A saved mistake comes back soon
      </p>
    )
  }
  const f = filed(s, book)
  const rows = [
    ...f.sections.map((x) => ({ skill: x.skill, m: masteryOf(x.skill), n: x.blocks.length })),
    ...(f.loose.length ? [{ skill: 'Loose', m: undefined, n: f.loose.length }] : []),
  ]
  return (
    <div className="nbr-peek" key={book.id} aria-live="polite">
      <span className="nbr-label">Inside {book.title}</span>
      <ol>
        {rows.map((r, k) => (
          <li key={r.skill} className={cx({ 'is-none': !r.n })} style={{ '--k': k } as React.CSSProperties}>
            {r.m ? <MasteryDot m={r.m} word={false} /> : <i className="an-toc-none" aria-hidden="true" />}
            <span>{r.skill}</span>
            <em>{r.n || ''}</em>
          </li>
        ))}
      </ol>
    </div>
  )
}

/* ── Home: everything you kept ─────────────────────────────────────────── */

function Home({ lit, onOpen }: { lit: Book | null; onOpen: (id: string, blk?: string) => void }) {
  const s = useNb()
  const litIds = useMemo(() => {
    if (!lit) return null
    const f = filed(s, lit)
    return new Set([...f.sections.flatMap((x) => x.blocks), ...f.loose].map((b) => b.id))
  }, [s, lit])
  const fresh = s.blocks.filter((b) => b.fresh)
  const items: LogItem[] = byNewest(s.blocks).map((b) => {
    const ks = where(s, b)
    return {
      id: b.id,
      kind: KIND_LINE[b.kind],
      text: b.text,
      where: `${b.skill ?? 'Loose'} · ${(ks[0] ?? bookById(s, b.home)).title}`,
      day: dayOf(b),
      loud: b.kind === 'question',
      dim: !!litIds && !litIds.has(b.id),
      fresh: b.fresh,
    }
  })
  const openBlock = (id: string) => {
    const b = s.blocks.find((x) => x.id === id)
    if (b) onOpen((where(s, b)[0] ?? bookById(s, b.home)).id, id)
  }
  return (
    <div className="nbr-home">
      <header className="nbr-head">
        <h1>Everything you kept</h1>
        <p>{plural(s.blocks.length, 'thing')}, filed into your notebooks by syllabus</p>
        {s.status === 'loading' && <p className="nbr-key" role="status">Opening your notebook</p>}
        {s.status === 'sample' && <p className="nbr-key" role="status">Couldn’t reach the server, so this is a sample notebook.</p>}
        {s.status === 'failed' && <p className="nbr-key" role="alert">{s.error}. Nothing can be saved until it loads.</p>}
        {s.status === 'live' && <p className="nbr-key" role="note">The books, skills and dots on the shelf are a preview. What you keep below is real.</p>}
      </header>
      <Capture home={lit ? (lit.kind === 'mix' ? lit.of![0]! : lit.id) : 'ds'} label={lit ? `Add a line to ${lit.title}` : undefined} />
      <Download />
      {fresh.length > 0 && (
        <p className="nbr-fresh ui-status" data-state="done" role="status">
          {plural(fresh.length, 'new save')} filed under {[...new Set(fresh.map((b) => b.skill ?? 'Loose'))].join(' and ')}
        </p>
      )}
      {s.status === 'live' && <Upload />}
      {ready(s) && s.blocks.length === 0 ? <NotebookEmpty onOpen={() => { location.href = '/mvp#board' }} /> : <NotebookLog items={items} onOpen={openBlock} />}
    </div>
  )
}

/** NB-10: every block, one Markdown file, saved on this machine. No request is made. */
function Download() {
  const s = useNb()
  return (
    <div className="nbr-dl">
      <button type="button" className="pill small ghosted" disabled={!s.blocks.length} onClick={() => downloadMarkdown('my-notebook.md', notebookMarkdown(s.blocks, allBooks(s)))}>
        <Icon name="tray-down" size={14} /> Download my notebook
      </button>
    </div>
  )
}

const CONSENT_KEY = 'nbr-upload-consent'
const consented = () => { try { return localStorage.getItem(CONSENT_KEY) === '1' } catch { return false } }
const KB = (n: number) => `${Math.round(n / 1024)} KB`

/** Photo or file of your notes: asks first, shrinks a photo to fit, shows progress, then shows what was read as a note. */
function Upload() {
  const input = useRef<HTMLInputElement>(null)
  const [ask, setAsk] = useState<File | null>(null)
  const [busy, setBusy] = useState<string | null>(null)
  const [line, setLine] = useState<{ text: string; ok: boolean } | null>(null)
  const [read, setRead] = useState<{ name: string; text: string } | null>(null)

  const send = async (picked: File) => {
    setLine(null)
    setRead(null)
    try {
      let file = picked
      if (picked.type.startsWith('image/')) {
        setBusy('Shrinking the photo to fit')
        const small = await shrinkPhoto(picked)
        if (!small) {
          setLine({ ok: false, text: `That photo is ${KB(picked.size)} and still doesn’t fit in 192 KB after shrinking it. Try a closer crop or a plainer photo.` })
          return
        }
        file = small
      }
      setBusy('Uploading')
      const out = await uploadNote(file, (f) => setBusy(f >= 1 ? 'Reading it' : `Uploading ${Math.round(f * 100)}%`))
      await hydrate()
      if (out.message) setLine({ ok: false, text: out.message })
      else setLine({ ok: true, text: `Added ${out.filename ?? file.name} to your notebook.` })
      if (out.text) setRead({ name: out.filename ?? file.name, text: out.text })
    } catch (e) {
      if (e instanceof UploadError && e.code === 'consent') {
        try { localStorage.removeItem(CONSENT_KEY) } catch {}
        setAsk(picked)
      } else setLine({ ok: false, text: e instanceof Error ? e.message : 'The upload did not go through.' })
    } finally {
      setBusy(null)
    }
  }
  const pick = (f: File | undefined) => {
    if (!f) return
    if (consented()) void send(f)
    else setAsk(f)
  }
  const allow = async () => {
    const f = ask
    if (!f) return
    try {
      await giveConsent(true)
      try { localStorage.setItem(CONSENT_KEY, '1') } catch {}
      setAsk(null)
      await send(f)
    } catch {
      setAsk(null)
      setLine({ ok: false, text: 'Couldn’t reach the server, so your OK was not saved. Nothing was uploaded.' })
    }
  }
  return (
    <div className="nbr-upload">
      <input ref={input} type="file" hidden accept="image/png,image/jpeg,image/webp,text/plain,text/markdown,.txt,.md" onChange={(e) => { pick(e.target.files?.[0]); e.target.value = '' }} />
      <button type="button" className="pill small ghosted" disabled={!!busy || !!ask} onClick={() => input.current?.click()}>
        <Icon name="plus" size={14} /> Add a photo or file of your notes
      </button>
      {busy && <span className="nbr-key" role="status">{busy}</span>}
      {ask && (
        <div className="an an-raised nbr-consent" role="group" aria-label="Before you upload">
          <b>Send this to be read?</b>
          <p>The file goes to this app’s server{ask.type.startsWith('image/') ? ' and a model reads the text off the photo' : ''}. It is kept as your own note only. It never counts as proof and never changes your plan or levels.</p>
          <div className="nbr-mix-foot">
            <button type="button" className="pill small accent" onClick={() => void allow()}>Yes, upload it</button>
            <button type="button" className="pill small ghosted" onClick={() => setAsk(null)}>Not now</button>
          </div>
        </div>
      )}
      {line && <p className="nbr-key" role="status" data-ok={line.ok}>{line.text}</p>}
      {read && (
        <div className="an an-raised nbr-read" aria-label={`Read from ${read.name}`}>
          <b>Read from {read.name}</b>
          <p>{read.text}</p>
        </div>
      )}
    </div>
  )
}

/** Quick capture: your own words, filed by code under the skill they name, else Loose (NB-03). Never proof (NB-06). */
function Capture({ home, label }: { home: string; label?: string }) {
  /* Nothing can be typed in until the notebook has loaded: a line added while loading would be lost. */
  const on = ready(useNb())
  const [t, setT] = useState('')
  const [busy, setBusy] = useState(false)
  /* Live, the line clears only once the server has kept it; a refusal leaves your words in the box. */
  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (busy || !on) return
    setBusy(true)
    try {
      if (await capture(t, home)) setT('')
    } finally {
      setBusy(false)
    }
  }
  return (
    <form className="nbr-capture" onSubmit={submit} aria-busy={busy}>
      <Icon name="pen" size={18} className="nbr-capture-ic" />
      <input className="ui-input" value={t} onChange={(e) => setT(e.target.value)} placeholder={label ?? 'Add a line; name a skill to file it'} aria-label={label ?? 'Add a line in your own words'} disabled={!on} />
      <GlassButton type="submit" material="tinted" size="sm" className="cht-key cht-key-round nbr-capture-key" aria-label="Add the line" disabled={!t.trim() || busy || !on} icon={<Icon name="plus" size={16} />} />
    </form>
  )
}

/* ── The open book ─────────────────────────────────────────────────────── */

function Reader({ book, focus, onBack }: { book: Book; focus?: string; onBack: () => void }) {
  const s = useNb()
  const [view, setView] = useState<View>('pages')
  const [find, setFind] = useState('')
  const f = filed(s, book)
  useEffect(() => () => seen(book), [book])
  /* a dock request edits the notebook that is open, and no other */
  useEffect(() => (setOpenBook(book.id), () => setOpenBook(null)), [book.id])
  const noNotes = noClassNotes(s, book)
  const removedHere = blocksIn(book, s.removed, allBooks(s))
  const rewrite = PROPOSALS.find((p) => p.kind === 'rewrite' && s.props[p.id] === 'open' && f.sections.some((x) => x.blocks.some((b) => b.id === p.target)))
  const waitsUnder = rewrite ? s.blocks.find((b) => b.id === rewrite.target)?.skill : null
  const kind = book.kind === 'course' ? `Course, ${book.code}, in syllabus order` : book.kind === 'goal' ? 'Goal, in your route’s order' : `Mix of ${book.of?.map((id) => bookById(s, id).title).join(' and ')}`
  return (
    <div className="nbr-reader">
      <button type="button" className="pill small ghosted nbr-back" onClick={onBack}>
        <Icon name="chev" size={16} className="nbr-back-ic" /> Everything you kept
      </button>
      <header className="nbr-head">
        <h1>{book.title}</h1>
        <p>
          {kind} · {f.count} kept{book.exam && !hideUnbuilt ? ` · ${book.exam}` : ''}
        </p>
        {f.count > 0 && view === 'pages' && !find && !s.proposal && <p className="nbr-key">Ask in the dock: <q>make the trees part shorter</q></p>}
        {noNotes && <p className="nbr-key" role="note">{book.title} has no class notes, so Make me notes can’t draft it.</p>}
        {waitsUnder && view === 'pages' && !find && (
          <button type="button" className="nbr-waits" onClick={() => document.getElementById(`blk-${rewrite!.target}`)?.scrollIntoView({ behavior: 'smooth', block: 'center' })}>
            <MascotIcon size={16} /> Plux has one edit for {waitsUnder}. <span>See it</span>
          </button>
        )}
      </header>
      {f.count > 0 && (
        <div className="nbr-tools">
          <GlassTabs aria-label="View" size="sm" options={VIEWS} value={view} onValueChange={(v) => setView(v as View)} />
          <div className="nbr-tools-end">
            {view === 'pages' && (
              <label className={cx('nbr-find', { 'is-on': !!find })}>
                <Icon name="magnifier" size={16} className="nbr-find-ic" />
                <input className="ui-input" value={find} onChange={(e) => setFind(e.target.value)} placeholder="Find" aria-label={`Find in ${book.title}`} />
              </label>
            )}
            <button type="button" className="pill small ghosted nbr-ask" disabled={!!s.draft || noNotes} onClick={() => makeNotes(book)}>
              <MascotIcon size={18} /> Make me notes
            </button>
          </div>
        </div>
      )}
      {s.proposal && s.proposal.book === book.id && <ProposalCard p={s.proposal} />}
      {s.draft && s.draft.book === book.id && (
        <DraftNotes
          title={s.draft.title}
          parts={s.draft.parts.map((p) => ({ skill: p.skill, m: p.mastery, saved: p.saved, lines: p.lines.map((l) => ({ text: l.text, src: src(l.cite) })) }))}
          onAccept={acceptNotes}
          onDecline={declineNotes}
        />
      )}
      {f.count === 0 ? (
        <div className="nbr-empty">
          <EmptyState
            scene="tray"
            title={`Nothing in ${book.title} yet`}
            action={
              <button type="button" className="pill small nbr-ask" disabled={!!s.draft || noNotes} onClick={() => makeNotes(book)}>
                <MascotIcon size={18} /> Make me notes
              </button>
            }
          >
            Save a line or a scene from the Board, a mistake from a check, or an answer from the dock. Each has a Save button where it shows up. Or type a line in the box below.
          </EmptyState>
          <Capture home={book.kind === 'mix' ? book.of![0]! : book.id} />
        </div>
      ) : view === 'pages' ? (
        <>
          <Pages book={book} focus={focus} find={find} onClear={() => setFind('')} />
          <Capture home={book.kind === 'mix' ? book.of![0]! : book.id} />
          <p className="nbr-proof">Saving or reading notes never counts as proof. The dots come from your checks.</p>
        </>
      ) : view === 'one' ? (
        <OnePage book={book} />
      ) : (
        <div className="nbr-history">
          <VersionHistory versions={s.versions.filter((v) => v.book === book.id || book.of?.includes(v.book))} onRestore={restore} />
          {removedHere.length > 0 && (
            <div className="an an-raised nbr-removed" role="group" aria-label="Removed from this notebook">
              <b>Removed</b>
              <ul>
                {removedHere.map((b) => (
                  <li key={b.id}>
                    <span>{b.text}</span>
                    <button type="button" className="pill small ghosted" onClick={() => void bringBack(b.id)}>Bring back</button>
                  </li>
                ))}
              </ul>
            </div>
          )}
          <p className="nbr-proof">Every change is kept. Going back makes a new version, so nothing is lost.</p>
        </div>
      )}
    </div>
  )
}

/** A book's pages: sections in its order, each with the engine's dot, then Loose. Find narrows them. */
function Pages({ book, focus, find, onClear }: { book: Book; focus?: string; find: string; onClear: () => void }) {
  const s = useNb()
  const f = filed(s, book)
  const hits = find.trim().length > 1 ? new Set(search(find, book).map((b) => b.id)) : null
  const sections = f.sections.map((x) => ({ ...x, blocks: hits ? x.blocks.filter((b) => hits.has(b.id)) : x.blocks })).filter((x) => !hits || x.blocks.length)
  useEffect(() => {
    if (focus) requestAnimationFrame(() => document.getElementById(`blk-${focus}`)?.scrollIntoView({ behavior: 'smooth', block: 'center' }))
  }, [focus])
  if (hits && !sections.length) {
    return (
      <p className="nbr-none" role="status">
        Nothing matched “{find.trim()}” in {book.title}. Find reads your notes only.{' '}
        <button type="button" className="pill small ghosted" onClick={onClear}>Clear</button>
      </p>
    )
  }
  return (
    <article className="an an-read nbr-doc" aria-label={`${book.title} pages`}>
      {unitsOf(book, sections).map((g) => (
        <div key={g.unit ?? 'all'} className="nbr-unit">
          {g.unit && <h2 className="nbr-unit-h" id={`un-${g.unit}`}>{g.unit}</h2>}
          {g.sections.map((x) => (
            <section key={x.skill} id={`sk-${x.skill}`} className="nbr-sec" aria-label={x.skill}>
              <h2 className="an-skill">
                {x.skill} <MasteryDot m={masteryOf(x.skill)} />
              </h2>
              {x.blocks.length ? (
                <ul className="an-blocks">
                  {x.blocks.map((b) => <Filed key={b.id} b={b} focus={focus === b.id} />)}
                </ul>
              ) : (
                <p className="nbr-none">Nothing kept on {x.skill} yet.</p>
              )}
            </section>
          ))}
        </div>
      ))}
      {!hits && f.loose.length > 0 && (
        <section id="sk-Loose" className="an-loose" aria-label="Loose">
          <div className="an-loose-head">
            <b>Loose · {f.loose.length}</b>
            <span className="an-meta">No skill yet</span>
          </div>
          <ul className="an-blocks">
            {f.loose.map((b) => <Filed key={b.id} b={b} focus={focus === b.id} />)}
          </ul>
          {PROPOSALS.filter((p) => p.kind === 'home' && s.props[p.id] === 'open' && f.loose.some((b) => b.id === p.target)).map((p) => (
            <div key={p.id} className="an an-diff is-done an-raised nbr-home-prop">
              <MascotIcon size={20} className="an-plux" />
              <span>
                <b>{p.title}?</b> {p.why}.
              </span>
              <button type="button" className="pill small accent" onClick={() => accept(p.id)}>Move it</button>
              <button type="button" className="pill small ghosted" onClick={() => decline(p.id)}>Keep in Loose</button>
            </div>
          ))}
        </section>
      )}
    </article>
  )
}

/** NB-07: the engine's due label; the sample's fixture label says it is a sample. */
const dueLabel = (s: NbState, b: Blk) => {
  const d = dueOf(s, b)
  return d && s.status === 'sample' ? `${d} (sample)` : d
}

/** One block, with Plux's pending rewrite for it hung underneath; while the diff is open it stands in for the block. */
function Filed({ b, focus }: { b: Blk; focus: boolean }) {
  const s = useNb()
  const p = PROPOSALS.find((x) => x.kind === 'rewrite' && x.target === b.id)
  const st = p ? s.props[p.id] : undefined
  const [editing, setEditing] = useState(false)
  const [words, setWords] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  /* Remove always asks first (NB-10). It keeps every version, so History can bring the line back. */
  const [sure, setSure] = useState(false)
  const wrap = useRef<HTMLDivElement>(null)
  const save = async (e: React.FormEvent) => {
    e.preventDefault()
    if (busy || words === null) return
    setBusy(true)
    try {
      if (await editBlock(b.id, words)) setWords(null)
    } finally {
      setBusy(false)
    }
  }
  const cited = b.cites?.length ? b.cites : b.cite ? [b.cite] : []
  const meta = (
    <>
      {cited.map((id) => <Cite key={id} src={src(id) ?? { id, label: 'Class notes', title: 'Class notes', line: b.text }} />)}
      {b.unsent && (
        <>
          <span className="ui-status nbr-unsent" data-state="needs" role="status">Not saved yet</span>
          <button type="button" className="pill small ghosted" onClick={() => void flushUnsent()}>Try again</button>
          <button type="button" className="pill small ghosted" onClick={() => discardUnsent(b.id)}>Discard</button>
        </>
      )}
      {canEdit(s, b) && words === null && !sure && <button type="button" className="pill small ghosted nbr-rm" onClick={() => setWords(b.text)}>Edit</button>}
      {canRemove(s, b) && !b.unsent && !sure && <button type="button" className="pill small ghosted nbr-rm" onClick={() => setSure(true)}>Remove</button>}
      {sure && (
        <span className="nbr-sure" role="group" aria-label="Remove this line?" onKeyDown={(e) => e.key === 'Escape' && setSure(false)}>
          <span>Remove this line? History keeps it.</span>
          <button type="button" className="pill small accent" disabled={busy} autoFocus onClick={async () => {
            setBusy(true)
            try { await removeBlock(b.id) } finally { setBusy(false); setSure(false) }
          }}>Yes, remove</button>
          <button type="button" className="pill small ghosted" disabled={busy} onClick={() => setSure(false)}>Keep it</button>
        </span>
      )}
    </>
  )
  if (words !== null) {
    return (
      <li id={`blk-${b.id}`} className={cx({ 'is-focus': focus })}>
        <form className="nbr-capture" onSubmit={save} aria-busy={busy}>
          <Icon name="pen" size={18} className="nbr-capture-ic" />
          <input className="ui-input" value={words} onChange={(e) => setWords(e.target.value)} aria-label="Edit this line" autoFocus />
          <button type="submit" className="pill small accent" disabled={busy || !words.trim() || words.trim() === b.text}>Save</button>
          <button type="button" className="pill small ghosted" disabled={busy} onClick={() => setWords(null)}>Cancel</button>
        </form>
      </li>
    )
  }
  if (p && (st === 'open' || editing)) {
    return (
      <li id={`blk-${b.id}`} className={cx('nbr-pending', { 'is-focus': focus })}>
        <div ref={wrap}>
          <DiffProposal
            title={p.title}
            pieces={p.pieces!}
            view="margin"
            state={editing ? 'editing' : 'proposed'}
            when={p.why}
            version={(s.versions[0]?.n ?? 0) + 1}
            ownBlock={b.by === 'you'}
            onAccept={() => {
              const t = wrap.current?.querySelector('textarea')?.value.trim()
              accept(p.id, editing && t && t !== afterText(p.pieces!).trim() ? t : undefined)
              setEditing(false)
            }}
            onEdit={() => setEditing(true)}
            onCancel={() => setEditing(false)}
            onDecline={() => decline(p.id)}
          />
        </div>
      </li>
    )
  }
  return (
    <BlockView
      id={`blk-${b.id}`}
      b={toBlock(b, dueLabel(s, b))}
      className={cx({ 'is-focus': focus, 'is-fresh': b.fresh, 'is-unsent': b.unsent })}
      tag={b.unsent ? undefined : b.fresh ? <span className="ui-status nbr-new" data-state="done">New</span> : undefined}
      meta={meta}
      after={p && st === 'accepted' ? <DiffProposal title={p.title} pieces={p.pieces!} state="accepted" version={s.versions.find((v) => v.prop === p.id)?.n} onUndo={() => revert(p.id)} /> : undefined}
    />
  )
}

/** One page for exams (NB-08): weak spots first, how often papers ask them, your key line on each, your mistakes. */
function OnePage({ book }: { book: Book }) {
  const s = useNb()
  const f = filed(s, book)
  const weak = f.sections.filter((x) => masteryOf(x.skill) !== 'proven')
  const key = (sk: string) => f.sections.find((x) => x.skill === sk)?.blocks.find((b) => b.kind === 'text' || b.kind === 'citation' || b.kind === 'own')
  const misses = f.sections.flatMap((x) => x.blocks).filter((b) => b.kind === 'question')
  // GAP: download builds the page here from sample PAPER counts; no export route (A-149, T267 B4).
  const download = () => {
    const md = [`# ${book.title}: one page`, '', ...weak.map((x) => `- **${x.skill}**${PAPER[x.skill] ? ` (asked ${PAPER[x.skill]}×)` : ''}: ${key(x.skill)?.text ?? 'nothing kept yet'}`), '', '## Your mistakes', ...misses.map((b) => `- ${b.text} → ${b.right}`)].join('\n')
    const url = URL.createObjectURL(new Blob([md], { type: 'text/markdown' }))
    const a = document.createElement('a')
    a.href = url
    a.download = `${book.title.toLowerCase().replace(/\s+/g, '-')}-one-page.md`
    a.click()
    setTimeout(() => URL.revokeObjectURL(url), 1000)
  }
  return (
    <CheatSheet
      course={book.title}
      exam={book.exam?.split(' in ')[0] ?? 'Next exam'}
      sections={weak.map((x) => ({ skill: x.skill, line: key(x.skill)?.text ?? 'Nothing kept yet. Make me notes can fill this from class notes.', asked: hideUnbuilt ? undefined : PAPER[x.skill] }))}
      misses={misses.map((b) => ({ q: b.text, right: b.right ?? '' }))}
      onDownload={download}
    />
  )
}

/** Under the shelf while a book is open: its skills in order, a dot and a count each, then Loose. */
function Contents({ book, onJump }: { book: Book; onJump: (blk: string) => void }) {
  const s = useNb()
  const f = filed(s, book)
  const items = [
    ...f.sections.map((x) => ({ id: x.skill, skill: x.skill, m: masteryOf(x.skill), n: x.blocks.length })),
    ...(f.loose.length ? [{ id: 'Loose', skill: 'Loose', n: f.loose.length }] : []),
  ]
  const first = (id: string) => (id === 'Loose' ? f.loose[0] : f.sections.find((x) => x.skill === id)?.blocks[0])?.id
  /* Where you are reading: the last section whose top has passed a third of the way down the window. */
  const [here, setHere] = useState<string | undefined>(items[0]?.id)
  useEffect(() => {
    const read = () => {
      let at = items[0]?.id
      for (const x of items) {
        const el = document.getElementById(`sk-${x.id}`)
        if (el && el.getBoundingClientRect().top < innerHeight * 0.34) at = x.id
      }
      setHere(at)
    }
    read()
    addEventListener('scroll', read, { passive: true })
    return () => removeEventListener('scroll', read)
  }, [items.map((x) => x.id).join('|')]) // eslint-disable-line react-hooks/exhaustive-deps
  const jump = (id: string) => { const b = first(id); if (b) onJump(b); else document.getElementById(`sk-${id}`)?.scrollIntoView({ behavior: 'smooth', block: 'start' }) }
  const bySkill = items.filter((x) => x.id !== 'Loose')
  const loose = items.find((x) => x.id === 'Loose')
  return (
    <div className="nbr-contents">
      {unitsOf(book, bySkill).map((g) => (
        <div key={g.unit ?? 'all'} className="nbr-cunit">
          {g.unit && <button type="button" className="nbr-cunit-h" onClick={() => document.getElementById(`un-${g.unit}`)?.scrollIntoView({ behavior: 'smooth', block: 'start' })}>{g.unit}</button>}
          <NotebookContents items={g.sections} current={here} onJump={jump} />
        </div>
      ))}
      {loose && <NotebookContents items={[loose]} current={here} onJump={jump} />}
    </div>
  )
}

/** A mix (NB-03): two or more books, merged in syllabus order. Nothing is copied. */
function MixMaker({ books, onMade, onCancel }: { books: Book[]; onMade: (id: string) => void; onCancel: () => void }) {
  const [pick, setPick] = useState<string[]>([])
  return (
    <div className="an an-raised nbr-mix" role="group" aria-label="New mix">
      <b>One notebook across several</b>
      <p>Pick two or more. It shows the same saves in syllabus order; nothing is copied.</p>
      <div className="nbr-mix-pick">
        {books.map((b) => (
          <button key={b.id} type="button" aria-pressed={pick.includes(b.id)} className={cx('pill small ghosted', { picked: pick.includes(b.id) })} onClick={() => setPick(pick.includes(b.id) ? pick.filter((x) => x !== b.id) : [...pick, b.id])}>
            {b.title}
          </button>
        ))}
      </div>
      <div className="nbr-mix-foot">
        <button type="button" className="pill small accent" disabled={pick.length < 2} onClick={() => void Promise.resolve(makeMix(pick)).then((id) => { if (id) onMade(id) })}>Make the mix</button>
        <button type="button" className="pill small ghosted" onClick={onCancel}>Cancel</button>
      </div>
    </div>
  )
}

/**
 * ONE proposal for this notebook, from a request in the dock (NB-05, NB-10): a diff per line it touches, at most 8, with
 * Accept, Decline and Edit. Nothing is written until Accept. The sample maker runs in the browser (proposal.ts GAP).
 */
function ProposalCard({ p }: { p: EditProposal }) {
  const [editing, setEditing] = useState(false)
  const [words, setWords] = useState<Record<string, string>>({})
  const [busy, setBusy] = useState(false)
  return (
    <section className="an an-diff an-raised nbr-prop" aria-label={`Proposal: ${p.title}`}>
      <header className="an-diff-head">
        <MascotIcon size={22} className="an-plux" />
        <b>{p.title}</b>
        <span className="an-meta">{p.source === 'sample' ? 'Sample edit, made on this page' : 'From the server'}</span>
      </header>
      <p className="an-meta">{p.why}</p>
      {p.matched > p.items.length && <p className="an-meta">Showing the first {p.items.length} of {p.matched} lines. Ask again for the rest.</p>}
      <ol className="nbr-prop-list">
        {p.items.map((it) => (
          <li key={it.id}>
            {editing ? (
              <textarea className="ui-textarea" aria-label="Edit Plux’s version" value={words[it.id] ?? it.after} onChange={(e) => setWords({ ...words, [it.id]: e.target.value })} />
            ) : (
              <p className="an-diff-text">
                {it.pieces.map((x, k) => (x.op === 'cut' ? <del key={k}>{x.t}</del> : x.op === 'add' ? <ins key={k}>{x.t}</ins> : <span key={k}>{x.t}</span>))}
              </p>
            )}
          </li>
        ))}
      </ol>
      <div className="nbr-mix-foot">
        <button type="button" className="pill small accent" disabled={busy} onClick={async () => { setBusy(true); try { await acceptProposal(editing ? words : {}) } finally { setBusy(false) } }}>Accept</button>
        {editing
          ? <button type="button" className="pill small ghosted" disabled={busy} onClick={() => setEditing(false)}>Back</button>
          : <button type="button" className="pill small ghosted" disabled={busy} onClick={() => setEditing(true)}>Edit</button>}
        <button type="button" className="pill small ghosted" disabled={busy} onClick={declineProposal}>Decline</button>
      </div>
    </section>
  )
}

/** The riff's own controls (dev only): saves arriving from the Board, the deck, a mock review and /btw. Folded by default. */
function Dev() {
  const [open, setOpen] = useState(false)
  return (
    <div className="nbr-dev" aria-label="Riff controls">
      {open && (
        <>
          {INCOMING.map((x, i) => (
            <button key={x.id} type="button" className="pill small ghosted" onClick={() => receive(i)}>{x.label}</button>
          ))}
          <button type="button" className="pill small ghosted" onClick={receiveTurn}>Dock: save what Plux said</button>
          <button type="button" className="pill small ghosted" onClick={reset}><Icon name="undo" size={14} />Reset</button>
          <i />
        </>
      )}
      <button type="button" className="pill small ghosted" aria-expanded={open} onClick={() => setOpen(!open)}>{open ? 'Fold away' : 'Save from elsewhere'}</button>
    </div>
  )
}

/* ── The shell ─────────────────────────────────────────────────────────── */

export default function NotebookRiff() {
  /* /mvp's own dial defaults (palette, logo, type, sky), as App and Today v2 apply them. */
  useDials(true)
  useEffect(() => {
    const d = document.documentElement.dataset
    d.edition = 'mvp'
    d.screen = 'notebook'
  }, [])
  /* The braced wordmark, as on Today: Plux itself sits at the top right, not beside the name. The dials reset the logo
   * to 'auto' whenever they apply, so hold it here. */
  useEffect(() => {
    const brace = () => { if (logo.override === 'auto') logo.override = 'braced' }
    brace()
    return subscribe(logo, brace)
  }, [])
  /* new lines waiting in the notebook: Plux has a note for the student the first time it opens */
  const nb = useNb()
  usePluxArrive('notebook', nb.blocks.some((b) => b.fresh) ? 'note' : null)
  return (
    <Mvp.Provider value>
      <div className="app-stage" aria-hidden="true"><Sky /></div>
      <Surface top={<TopBar screen="notebook" />} look={mvpDials.surfaceLook}>
        <Page />
      </Surface>
      <AgentLayer look={mvpDials.surfaceLook} setLook={(l) => (mvpDials.surfaceLook = l)} />
      <GlassPills />
      <Toaster />
      <LoadError what="your notebook" onRetry={() => void hydrate()} />
      {!hideUnbuilt && <Dev />}
    </Mvp.Provider>
  )
}
