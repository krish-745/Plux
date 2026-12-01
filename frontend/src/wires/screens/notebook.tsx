/*
 * Notebook, round 3 (PRD v2 §3.15, NB-01 to NB-09; R-178 to R-186). Five ways to hold several notebooks and the log of
 * everything kept. Each variant carries the same features (notebook-parts.tsx): books that file themselves by code
 * (course, goal, mix), the open book with its pages, one-page and history, scenes that draw again, mistakes you retry
 * as practice, Plux's diffs, Make me notes, Find and search, quick capture, mixes, and saves that survive a reload.
 * Sheets is cut (round 2 feedback). Sample data throughout; the tray bottom-right fakes saves from other places.
 */
import { useEffect, useState, type CSSProperties } from 'react'
import { In, Plux, type Screen } from '../kit'
import { BOOKS, KIND_WORD, SEARCH_HINTS, type Book } from '../fixtures/notebook'
import { allBooks, bookById, dueIn, filed, inBook, makeNotes, newIn, receive, useNb } from './notebook-store'
import { Chrome, MixMaker, MDot, Reader, Results, Retry, Stream, Capture, countLine, g, History } from './notebook-parts'
import './notebook.css'

type Open = { book: Book; blk?: string } | null
const H = (id: string) => ((id.length * 37) % 5) * 14

/* ── 1. Shelf: the log on the left, the books on a shelf on the right ───── */

function Spine({ b, on, onHover, onClick }: { b: Book; on?: boolean; onHover?: (b: Book | null) => void; onClick: () => void }) {
  const s = useNb()
  const due = dueIn(s, b).length
  const nw = newIn(s, b)
  return (
    <button
      className="nb-spine"
      data-on={on ? '' : undefined}
      data-kind={b.kind}
      style={{ ['--h' as string]: `${H(b.id) + 220}px` } as CSSProperties}
      onMouseEnter={() => onHover?.(b)}
      onMouseLeave={() => onHover?.(null)}
      onFocus={() => onHover?.(b)}
      onClick={onClick}
      aria-label={`${b.title}, ${countLine(s, b)}`}
    >
      {due > 0 && <span className="nb-bookmark" title={`${due} mistake${due > 1 ? 's' : ''} coming back`} />}
      {nw > 0 && <span className="nb-spine-new num">{nw}</span>}
      <span className="nb-spine-t">{b.title}</span>
      <span className="nb-spine-k">{b.kind === 'course' ? b.code : KIND_WORD[b.kind]}</span>
    </button>
  )
}

function ShelfRack({ open, onHover, onOpen }: { open?: Book | null; onHover?: (b: Book | null) => void; onOpen: (b: Book) => void }) {
  const s = useNb()
  const [mix, setMix] = useState(false)
  const books = allBooks(s)
  return (
    <aside className="nb-rack col" style={g(16)}>
      <div className="nb-shelf">
        {books.map((b) => <Spine key={b.id} b={b} on={open?.id === b.id} onHover={onHover} onClick={() => onOpen(b)} />)}
        <button className="nb-spine nb-spine-add" style={{ ['--h' as string]: '200px' } as CSSProperties} onClick={() => setMix(!mix)} aria-label="New mix">
          <span className="nb-spine-t">New mix</span>
        </button>
      </div>
      <div className="nb-shelf-board" />
      {mix && <MixMaker onMade={(id) => (setMix(false), onOpen(bookById(s, id)))} onCancel={() => setMix(false)} />}
      <span className="c">A bookmark means a saved mistake comes back in your deck soon.</span>
    </aside>
  )
}

function Shelf() {
  const s = useNb()
  const [lit, setLit] = useState<Book | null>(null)
  const [open, setOpen] = useState<Open>(null)
  return (
    <div className="page nb-wide">
      <div className="nb-shelf-grid">
        <main className="col" style={g(24)}>
          {open ? (
            <In key={open.book.id}><Reader book={open.book} focus={open.blk} spread onBack={() => setOpen(null)} /></In>
          ) : (
            <>
              <In className="col" style={g(6)}>
                <h1 className="h1">Everything you kept</h1>
                <span className="s soft">{s.blocks.length} things, filed into your notebooks by syllabus. Hover a book to see its part of the log; click one to read it.</span>
              </In>
              <In i={1}><Capture home={lit?.kind === 'mix' ? lit.of![0]! : lit?.id ?? 'ds'} label={lit ? `Add a line to ${lit.title}` : undefined} /></In>
              <In i={2}><Stream lit={lit} onOpen={(book, blk) => setOpen({ book, blk })} /></In>
            </>
          )}
        </main>
        <ShelfRack open={open?.book ?? lit} onHover={open ? undefined : setLit} onOpen={(b) => setOpen({ book: b })} />
      </div>
      <Chrome />
    </div>
  )
}

/* ── 2. Library: covers face out; open one to read with a contents rail ─ */

function Cover({ b, onOpen }: { b: Book; onOpen: () => void }) {
  const s = useNb()
  const f = filed(s, b)
  const due = dueIn(s, b).length
  const nw = newIn(s, b)
  const first = f.sections.flatMap((x) => x.blocks).slice(0, 3)
  return (
    <button className="nb-cover-wrap" onClick={onOpen} aria-label={`Open ${b.title}`}>
      <span className="nb-peek col" style={g(8)} aria-hidden>
        {first.length ? first.map((x) => <span key={x.id} className="nb-peek-l"><b>{x.skill}</b> {x.text}</span>) : <span className="nb-peek-l">Empty so far</span>}
      </span>
      <span className="nb-cover col" data-kind={b.kind}>
        <span className="c">{b.kind === 'course' ? b.code : KIND_WORD[b.kind]}</span>
        <span className="h2">{b.title}</span>
        <span className="grow" />
        <span className="row wrap" style={g(4)}>{f.sections.filter((x) => x.blocks.length).slice(0, 5).map((x) => <MDot key={x.skill} skill={x.skill} word={false} />)}</span>
        <span className="c">{f.count} kept{due ? ` · ${due} coming back` : ''}</span>
        {nw > 0 && <span className="nb-new nb-cover-new">{nw} new</span>}
      </span>
    </button>
  )
}

function Contents({ book, onJump }: { book: Book; onJump: (blk: string) => void }) {
  const s = useNb()
  const f = filed(s, book)
  return (
    <nav className="nb-toc col" style={g(2)} aria-label="Contents">
      <span className="c nb-toc-h">Contents</span>
      {f.sections.map((x) => (
        <button key={x.skill} className="nb-toc-i row" disabled={!x.blocks.length} onClick={() => x.blocks[0] && onJump(x.blocks[0].id)}>
          <MDot skill={x.skill} word={false} />
          <span className="grow">{x.skill}</span>
          <span className="c num">{x.blocks.length || '·'}</span>
        </button>
      ))}
      {f.loose.length > 0 && <button className="nb-toc-i row" onClick={() => onJump(f.loose[0]!.id)}><span className="nb-m" /><span className="grow">Loose</span><span className="c num">{f.loose.length}</span></button>}
    </nav>
  )
}

function Library() {
  const s = useNb()
  const [open, setOpen] = useState<Open>(null)
  const [log, setLog] = useState(false)
  const [mix, setMix] = useState(false)
  const books = allBooks(s)
  if (open) {
    return (
      <div className="page nb-wide">
        <div className="nb-lib-read">
          <Contents book={open.book} onJump={(blk) => setOpen({ ...open, blk })} />
          <In key={open.book.id}><Reader book={open.book} focus={open.blk} onBack={() => setOpen(null)} /></In>
        </div>
        <Chrome />
      </div>
    )
  }
  const row = (kind: Book['kind'], label: string) => (
    <section className="col" style={g(14)}>
      <h2 className="h2">{label}</h2>
      <div className="nb-covers">
        {books.filter((b) => b.kind === kind).map((b) => <Cover key={b.id} b={b} onOpen={() => setOpen({ book: b })} />)}
        {kind === 'mix' && (mix ? <MixMaker onMade={(id) => (setMix(false), setOpen({ book: bookById(s, id) }))} onCancel={() => setMix(false)} /> : <button className="nb-cover nb-cover-add" onClick={() => setMix(true)}>New mix</button>)}
      </div>
    </section>
  )
  return (
    <div className="page nb-wide col" style={g(48)}>
      <In className="col" style={g(6)}><h1 className="h1">Your notebooks</h1><span className="s soft">One per course you’ve touched, one per goal, and any mix you make. Hover a cover to peek inside.</span></In>
      <In i={1}>{row('course', 'Courses')}</In>
      <In i={2}>{row('goal', 'Goals')}</In>
      <In i={3}>{row('mix', 'Mixes')}</In>
      <In i={4} className="col" style={g(12)}>
        <div className="row between"><h2 className="h2">Recently kept</h2><button className="btn txt" onClick={() => setLog(!log)}>{log ? 'Show less' : 'The whole log'}</button></div>
        <Stream limit={log ? undefined : 6} onOpen={(book, blk) => setOpen({ book, blk })} />
      </In>
      <Chrome />
    </div>
  )
}

/* ── 3. Binder: one open notebook, the others are index tabs ───────────── */

function Binder() {
  const s = useNb()
  const books = allBooks(s)
  const [tab, setTab] = useState<string>('ds')
  const [focus, setFocus] = useState<string | undefined>()
  const [turn, setTurn] = useState(0)
  const book = books.find((b) => b.id === tab)
  const go = (id: string, blk?: string) => (setTab(id), setFocus(blk), setTurn((t) => t + 1))
  const f = book ? filed(s, book) : null
  return (
    <div className="page nb-wide">
      <div className="nb-binder">
        <div className="nb-rings" aria-hidden>{Array.from({ length: 7 }, (_, i) => <i key={i} />)}</div>
        <div className="nb-sheet" key={turn} data-turn={turn ? '' : undefined}>
          {book && f ? (
            <div className="col" style={g(20)}>
              <nav className="row wrap nb-sectabs" style={g(4)} aria-label="Sections">
                {f.sections.filter((x) => x.blocks.length).map((x) => (
                  <button key={x.skill} className="chip line" onClick={() => setFocus(x.blocks[0]!.id)}><MDot skill={x.skill} word={false} />{x.skill}</button>
                ))}
              </nav>
              <Reader book={book} focus={focus} />
            </div>
          ) : tab === 'log' ? (
            <div className="col" style={g(20)}>
              <h2 className="h1">The log</h2>
              <span className="s soft">Everything you kept, newest first. Each line is filed into its notebook already.</span>
              <Capture home="ds" />
              <Stream onOpen={(b, blk) => go(b.id, blk)} />
            </div>
          ) : (
            <div className="col" style={g(20)}>
              <h2 className="h1">A new tab</h2>
              <MixMaker onMade={(id) => go(id)} />
            </div>
          )}
        </div>
        <nav className="nb-tabs" aria-label="Notebooks">
          {books.map((b) => (
            <button key={b.id} className="nb-tab" data-on={tab === b.id ? '' : undefined} data-kind={b.kind} onClick={() => go(b.id)}>
              {dueIn(s, b).length > 0 && <span className="nb-bookmark" />}
              <span className="grow">{b.title}</span>
              {newIn(s, b) > 0 && <span className="nb-spine-new num">{newIn(s, b)}</span>}
            </button>
          ))}
          <button className="nb-tab" data-on={tab === 'log' ? '' : undefined} onClick={() => go('log')}>Log</button>
          <button className="nb-tab nb-tab-add" data-on={tab === 'new' ? '' : undefined} onClick={() => go('new')}>+ Mix</button>
        </nav>
      </div>
      <Chrome />
    </div>
  )
}

/* ── 4. Ask: find first; the book opens beside the answer ──────────────── */

function Ask() {
  const s = useNb()
  const books = allBooks(s)
  const [q, setQ] = useState('')
  const [scope, setScope] = useState<string | null>(null)
  const [open, setOpen] = useState<Open>(null)
  const [mix, setMix] = useState(false)
  const sc = scope ? books.find((b) => b.id === scope) ?? null : null
  const due = s.blocks.filter((b) => b.due && b.kind === 'question')
  const notesFor = sc ?? BOOKS[1]!
  return (
    <div className="page nb-wide">
      <div className="nb-ask" data-open={open ? '' : undefined}>
        <main className="col" style={g(28)}>
          <In className="col" style={g(16)}>
            <h1 className="h1">What do you want to find?</h1>
            <input className="nb-ask-in" value={q} onChange={(e) => setQ(e.target.value)} placeholder="A word, a skill, something you remember writing" aria-label="Search your notes" />
            <div className="row wrap" style={g(6)}>
              <button className="chip" data-on={!scope ? '' : undefined} onClick={() => setScope(null)}>All notebooks</button>
              {books.map((b) => <button key={b.id} className="chip" data-on={scope === b.id ? '' : undefined} onClick={() => setScope(b.id)}>{b.title}</button>)}
              <button className="chip line" onClick={() => setMix(!mix)}>+ Mix</button>
            </div>
            {mix && <MixMaker onMade={(id) => (setMix(false), setScope(id))} onCancel={() => setMix(false)} />}
          </In>
          {q.trim().length > 1 ? (
            <Results q={q} scope={sc} onOpen={(book, blk) => setOpen({ book, blk })} />
          ) : (
            <>
              <In i={1} className="row wrap" style={g(6)}>
                <span className="c">Try</span>
                {SEARCH_HINTS.map((h) => <button key={h} className="chip line" onClick={() => setQ(h)}>{h}</button>)}
                <button className="chip line" onClick={() => (setOpen({ book: notesFor }), makeNotes(notesFor))}><Plux size={14} />Make me notes for {notesFor.title}</button>
              </In>
              <In i={2} className="col" style={g(12)}>
                <h2 className="h2">Coming back first</h2>
                <span className="c">Your saved mistakes on skills that are due. The deck shows each one before a fresh question.</span>
                <div className="nb-due-grid">{due.map((b) => <div key={b.id} className="card tight"><Retry b={b} /></div>)}</div>
              </In>
              <In i={3} className="col" style={g(12)}>
                <h2 className="h2">Notebooks</h2>
                <div className="row wrap" style={g(8)}>
                  {books.map((b) => <button key={b.id} className="nb-booklet col" style={g(2)} onClick={() => setOpen({ book: b })}><span className="h3">{b.title}</span><span className="c">{countLine(s, b)}</span></button>)}
                </div>
              </In>
              <In i={4} className="col" style={g(12)}><h2 className="h2">Recently kept</h2><Capture home={sc && sc.kind !== 'mix' ? sc.id : 'ds'} /><Stream limit={8} onOpen={(book, blk) => setOpen({ book, blk })} /></In>
            </>
          )}
        </main>
        {open && (
          <aside className="nb-ask-panel" key={open.book.id}>
            <Reader book={open.book} focus={open.blk} onBack={() => setOpen(null)} />
          </aside>
        )}
      </div>
      <Chrome />
    </div>
  )
}

/* ── 5. Margin: the notebook as a pane growing while you work ──────────── */

const WORK: { where: string; what: string; act: string; i: number }[] = [
  { where: 'Board · Search trees, lesson 1', what: 'A new key always lands as a leaf; insert never moves existing nodes.', act: 'Save this line', i: 0 },
  { where: 'Board · AVL lesson, end card', what: 'Scene: Left-left case: 8, 5, 3', act: 'Save this scene', i: 1 },
  { where: '/btw side question', what: 'Open addressing keeps every key in the table itself; chaining hangs a list off each slot.', act: 'Keep as a note', i: 4 },
  { where: 'Daily deck · you missed this', what: 'Merge sort on 1,000 sorted numbers: about how many comparisons?', act: 'Save the mistake', i: 2 },
  { where: 'OS mock · review after submitting', what: 'Q6, wrong: which condition does ordering your locks break?', act: 'Save to notebook', i: 3 },
]

function Margin() {
  const s = useNb()
  const books = allBooks(s)
  const [tab, setTab] = useState<string>('ds')
  const [pane, setPane] = useState<'book' | 'log' | 'history' | 'mix'>('book')
  const [check, setCheck] = useState(false)
  const [focus, setFocus] = useState<string | undefined>()
  const book = books.find((b) => b.id === tab) ?? books[0]!
  const latest = [...s.blocks].sort((a, b) => a.at - b.at)[0]
  /* A new save opens its own notebook in the pane, at the new block: you see where it went. */
  useEffect(() => {
    if (!latest?.fresh) return
    const home = books.find((b) => b.kind !== 'mix' && inBook(s, b).some((x) => x.id === latest.id)) ?? books.find((b) => b.id === latest.home)
    if (home) (setTab(home.id), setPane('book'), setFocus(latest.id))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [latest?.id])
  return (
    <div className="nb-margin">
      <main className="nb-work col" style={g(16)}>
        <In className="col" style={g(6)}>
          <h1 className="h1">Where you are working</h1>
          <span className="c">Sample places you might save from. In the app these buttons live on the Board, the deck, /btw and mock review.</span>
        </In>
        {WORK.map((w, k) => (
          <In key={w.i} i={k + 1} className="nb-work-i col" style={g(8)}>
            <span className="c">{w.where}</span>
            <p className="b">{w.what}</p>
            <div className="row" style={g(8)}>
              <button className="btn sec sm" disabled={check} onClick={() => receive(w.i)}>{w.act}</button>
              {check && <span className="c">Closed during a check</span>}
            </div>
          </In>
        ))}
        <In i={7} className="nb-work-i row between">
          <div className="col" style={g(2)}><span className="h3">A timed check</span><span className="c">The notebook closes during checks, rapid fire and timed mocks, as hints do.</span></div>
          <button className="btn pri sm" onClick={() => setCheck(!check)}>{check ? 'End the check' : 'Start a check'}</button>
        </In>
      </main>
      <aside className="nb-pane" data-closed={check ? '' : undefined}>
        {check ? (
          <div className="nb-pane-shut col" style={g(8)}><span className="h3">Notebook closed</span><span className="c">It opens again when the check ends. Nothing you saved counts as proof.</span></div>
        ) : (
          <div className="col" style={g(20)}>
            <nav className="row wrap" style={g(4)} aria-label="Notebook">
              {books.map((b) => <button key={b.id} className="chip" data-on={tab === b.id && pane === 'book' ? '' : undefined} onClick={() => (setTab(b.id), setPane('book'), setFocus(undefined))}>{b.title}{newIn(s, b) > 0 && <span className="nb-chip-new num">{newIn(s, b)}</span>}</button>)}
              <button className="chip line" data-on={pane === 'mix' ? '' : undefined} onClick={() => setPane('mix')}>+ Mix</button>
              <button className="chip line" data-on={pane === 'log' ? '' : undefined} onClick={() => setPane('log')}>Log</button>
              <button className="chip line" data-on={pane === 'history' ? '' : undefined} onClick={() => setPane('history')}>All versions</button>
            </nav>
            {pane === 'book' && <Reader key={book.id} book={book} focus={focus} />}
            {pane === 'log' && <Stream onOpen={(b, blk) => (setTab(b.id), setPane('book'), setFocus(blk))} />}
            {pane === 'history' && <History />}
            {pane === 'mix' && <MixMaker onMade={(id) => (setTab(id), setPane('book'))} onCancel={() => setPane('book')} />}
          </div>
        )}
      </aside>
      <Chrome />
    </div>
  )
}

export const notebook: Screen = {
  id: 'notebook',
  label: 'Notebook',
  tab: 'Notebook',
  variants: [
    { name: 'Shelf', axis: 'the log on the left, books on a shelf; hover a spine to light its part, open it as a spread', render: () => <Shelf /> },
    { name: 'Library', axis: 'covers face out with a peek; open one to read beside its contents', render: () => <Library /> },
    { name: 'Binder', axis: 'one open notebook; the others, the log and new mixes are index tabs', render: () => <Binder /> },
    { name: 'Ask', axis: 'find first; the book opens beside the answer, at the line', render: () => <Ask /> },
    { name: 'Margin', axis: 'the notebook as a pane that grows while you work, and shuts during checks', render: () => <Margin /> },
  ],
}
