/*
 * Notebook, round 2 (PRD v2 §3.15, NB-01 to NB-09). Notebooks are books: one per course, one per goal. Everything
 * you keep lands in one stream; code files each block into its book by syllabus (NB-03), so a book is the stream
 * seen through one course. Mistakes come back first (NB-07), Plux's edits wait as a diff (NB-05), saving is never
 * proof (NB-06), and every book compresses to one page for end-sems (NB-08).
 * Five structures, each a different answer to "how do I hold several notebooks and move between them".
 */
import { useState, type CSSProperties } from 'react'
import { Dots, In, Ph, Pin, Plux, type Screen } from '../kit'
import './notebook.css'

type BookId = 'ds' | 'os' | 'db' | 'iv' | 'pf'
interface Book { id: BookId; code: string; title: string; kind: 'Course' | 'Goal'; shade: string; skills: { s: string; m: number }[]; exam?: string }
const BOOKS: Book[] = [
  { id: 'ds', code: 'CS 201', title: 'Data Structures', kind: 'Course', shade: '#3a3a3a', exam: 'End-sem in 19 days', skills: [{ s: 'Traversals', m: 4 }, { s: 'BST delete', m: 2 }, { s: 'AVL rotations', m: 1 }, { s: 'Heaps', m: 3 }] },
  { id: 'os', code: 'CS 202', title: 'Operating Systems', kind: 'Course', shade: '#2e2e2e', exam: 'Mid-sem in 6 days', skills: [{ s: 'Processes', m: 3 }, { s: 'Scheduling', m: 2 }, { s: 'Deadlocks', m: 1 }, { s: 'Paging', m: 0 }] },
  { id: 'db', code: 'CS 204', title: 'Databases', kind: 'Course', shade: '#262626', skills: [{ s: 'ER models', m: 1 }, { s: 'Joins', m: 1 }, { s: 'Indexes', m: 0 }] },
  { id: 'iv', code: 'GOAL', title: 'Backend interviews', kind: 'Goal', shade: '#444', skills: [{ s: 'Rate limiting', m: 2 }, { s: 'Caching', m: 1 }, { s: 'Recursion', m: 2 }] },
  { id: 'pf', code: 'GOAL', title: 'Product founder', kind: 'Goal', shade: '#323232', skills: [{ s: 'Talking to users', m: 1 }, { s: 'Pricing', m: 0 }] },
]
const bookOf = (id: BookId) => BOOKS.find((b) => b.id === id)!

type By = 'you' | 'saved' | 'plux'
interface Blk { id: string; book: BookId; skill: string; by: By; kind: 'text' | 'own' | 'scene' | 'quote' | 'mistake'; text: string; from: string; when: string; yours?: string; right?: string }
const B: Blk[] = [
  { id: 'm1', book: 'ds', skill: 'BST delete', by: 'saved', kind: 'mistake', text: 'Delete 8 from this tree. What takes its place?', yours: '7', right: '9, the in-order successor', from: 'CS 201 mock · Q4', when: 'Today' },
  { id: 'm3', book: 'os', skill: 'Scheduling', by: 'saved', kind: 'mistake', text: 'Jobs of 5, 3 and 8 ms, quantum 4. When does job 2 finish?', yours: '8 ms', right: '7 ms: it runs 4–7 in the first round', from: 'Scheduling check · Q2', when: 'Today' },
  { id: 'b7', book: 'ds', skill: 'Traversals', by: 'saved', kind: 'text', text: 'In-order on a BST gives the keys sorted. Pre-order copies the tree.', from: 'Side question', when: 'Thu' },
  { id: 'o1', book: 'os', skill: 'Scheduling', by: 'saved', kind: 'text', text: 'Round robin: each process gets a fixed slice, then goes to the back of the queue.', from: 'Board · Scheduling · Lec 9', when: 'Thu' },
  { id: 'b1', book: 'ds', skill: 'BST delete', by: 'saved', kind: 'text', text: 'Two children: swap with the in-order successor, then delete that one.', from: 'Board · Lesson 2 · Lec 12', when: 'Wed' },
  { id: 'i1', book: 'iv', skill: 'Rate limiting', by: 'you', kind: 'own', text: 'token bucket per key, refill every second. bursts ok, average capped', from: 'You, after the mock', when: 'Wed' },
  { id: 'm4', book: 'iv', skill: 'Rate limiting', by: 'saved', kind: 'mistake', text: 'Why a bucket and not a sliding window?', yours: 'It’s faster', right: 'It allows bursts while capping the average rate', from: 'Arena · Technical round', when: 'Wed' },
  { id: 'b3', book: 'ds', skill: 'AVL rotations', by: 'plux', kind: 'text', text: 'An AVL tree rebalances with rotations. Left-left needs a right rotation at the unbalanced node.', from: 'Plux’s summary · Lec 14', when: 'Tue' },
  { id: 'm2', book: 'ds', skill: 'AVL rotations', by: 'saved', kind: 'mistake', text: 'Insert 3 into 8 → 5. Which rotation fixes it?', yours: 'Left rotation at 5', right: 'Right rotation at 8 (left-left)', from: 'CS 201 mock · Q7', when: 'Tue' },
  { id: 'b4', book: 'ds', skill: 'AVL rotations', by: 'saved', kind: 'scene', text: 'Search tree, 8 at the root', from: 'Board · Lesson 3', when: 'Tue' },
  { id: 'd1', book: 'db', skill: 'Joins', by: 'saved', kind: 'text', text: 'A LEFT JOIN keeps every row from the left table, even with no match on the right.', from: 'Side question', when: 'Mon' },
  { id: 'b5', book: 'ds', skill: 'Heaps', by: 'saved', kind: 'quote', text: 'Building a heap bottom-up costs O(n): most nodes sit near the leaves and barely move.', from: 'Word for word · Lec 15', when: 'Mon' },
  { id: 'b6', book: 'ds', skill: 'Heaps', by: 'you', kind: 'own', text: 'heapify goes bottom-up. like settling sand', from: 'You, in the dock', when: 'Mon' },
  { id: 'p1', book: 'pf', skill: 'Talking to users', by: 'saved', kind: 'quote', text: 'Ask about the last time it happened, not whether they would use it.', from: 'Word for word · Reading', when: 'Mon' },
]
const inBook = (id: BookId) => B.filter((b) => b.book === id)
const mistakesIn = (id: BookId) => B.filter((b) => b.book === id && b.kind === 'mistake')
const BY: Record<By, string> = { you: 'You', saved: 'Saved', plux: 'Plux' }
const MASTERY = ['Not started', 'Shaky', 'Getting there', 'Solid', 'Proven']
const DIFF = { why: 'You got the left-left case wrong twice', del: 'An AVL tree rebalances with rotations. ', add: 'Walk up from the new node; rotate at the first one whose balance is ±2. ' }
const g = (px: number) => ({ ['--g' as string]: `${px}px` }) as CSSProperties
const shade = (b: Book) => ({ ['--sc' as string]: b.shade }) as CSSProperties

/* ── Shared pieces ─────────────────────────────────────────────────────── */
function Block({ b, wide }: { b: Blk; wide?: boolean }) {
  if (b.kind === 'scene') return <div className="col" style={g(6)}><Ph label={b.text} h={wide ? 150 : 104} /><span className="c">{b.from}</span></div>
  if (b.kind === 'mistake') {
    return (
      <div className="card sunk tight col" style={g(6)}>
        <span className="k">Mistake · {b.from}</span>
        <span className="s">{b.text}</span>
        <span className="c">You said {b.yours}. It’s {b.right}.</span>
      </div>
    )
  }
  return (
    <div className="col" style={g(4)}>
      <p className={b.kind === 'quote' ? 'b soft' : 'b'} style={b.kind === 'quote' ? { fontStyle: 'italic' } : b.kind === 'own' ? { fontFamily: 'Virgil, Allo, system-ui', color: 'var(--w-soft)', fontSize: 17 } : undefined}>
        {b.kind === 'quote' ? `“${b.text}”` : b.text}
      </p>
      <span className="c">{BY[b.by]} · {b.from}</span>
    </div>
  )
}

/** One mistake, answer hidden until you try (think before reveal) */
function TryAgain({ b }: { b: Blk }) {
  const [shown, setShown] = useState(false)
  return (
    <div className="card up tight col" style={g(10)}>
      <div className="row between"><span className="k">{b.skill}</span><span className="c">{b.from}</span></div>
      <span className="h3">{b.text}</span>
      {shown ? (
        <span className="nb-swap s soft">You said {b.yours}. It’s {b.right}.</span>
      ) : (
        <div className="row" style={g(8)}>
          <span className="card sunk s faint grow" style={{ padding: '9px 14px', borderRadius: 999 }}>Your answer…</span>
          <button className="btn sec sm" onClick={() => setShown(true)}>Show me</button>
        </div>
      )}
    </div>
  )
}

/** A book read in syllabus order, mistakes first (NB-03, NB-07) */
function BookBody({ book }: { book: Book }) {
  const ms = mistakesIn(book.id)
  return (
    <div className="col" style={g(28)}>
      {ms.length > 0 && (
        <section className="col" style={g(10)}>
          <div className="row between"><h2 className="h2">{ms.length === 1 ? 'One mistake' : `${ms.length} mistakes`} to try again</h2><span className="c">Practice, not proof</span></div>
          {ms.map((m) => <TryAgain key={m.id} b={m} />)}
        </section>
      )}
      {book.skills.map((s) => {
        const blocks = inBook(book.id).filter((b) => b.skill === s.s && b.kind !== 'mistake')
        return (
          <section key={s.s} className="col" style={g(12)}>
            <div className="row between"><h3 className="h3">{s.s}</h3><span className="row" style={g(8)}><Dots n={s.m} /><span className="c">{MASTERY[s.m]}</span></span></div>
            {blocks.length ? blocks.map((b) => <Block key={b.id} b={b} />) : <p className="c">Nothing kept yet. It fills as you learn.</p>}
          </section>
        )
      })}
    </div>
  )
}

function Spine({ b, on, h, onEnter, onLeave, onClick }: { b: Book; on?: boolean; h?: number; onEnter?: () => void; onLeave?: () => void; onClick?: () => void }) {
  const n = inBook(b.id).length
  const ms = mistakesIn(b.id).length
  return (
    <button
      className="nb-spine"
      data-on={on ? '' : undefined}
      aria-pressed={on}
      aria-label={`${b.code} ${b.title}, ${n} kept`}
      style={{ ...shade(b), ['--sh' as string]: `${h ?? 230 + n * 12}px`, ['--sw' as string]: `${40 + n * 3}px` }}
      onPointerEnter={onEnter}
      onPointerLeave={onLeave}
      onFocus={onEnter}
      onBlur={onLeave}
      onClick={onClick}
    >
      {ms > 0 && <span className="nb-flag" aria-hidden />}
      <span className="nb-code">{b.code === 'GOAL' ? 'GOAL' : b.code.replace(' ', '')}</span>
      <span className="nb-title">{b.title}</span>
      <span className="col" style={{ ...g(6), alignItems: 'center' }}><span className="nb-band" /><span className="nb-count">{n}</span></span>
    </button>
  )
}

/* 1 ─ Shelf: the stream is the inbox; the books stand on a shelf beside it. Hover a spine and the stream shows
       only that book; click and the book opens in the stream's place. */
function Shelf() {
  const [peek, setPeek] = useState<BookId | null>(null)
  const [open, setOpen] = useState<BookId | null>(null)
  const [f, setF] = useState('All')
  const lit = peek ?? open
  const book = open ? bookOf(open) : null
  const days = ['Today', 'Thu', 'Wed', 'Tue', 'Mon']
  const pass = (b: Blk) => f === 'All' || (f === 'Mistakes' && b.kind === 'mistake') || (f === 'Mine' && b.by === 'you') || (f === 'From Plux' && b.by === 'plux')
  return (
    <div className="page" style={{ display: 'grid', gridTemplateColumns: 'minmax(0, 1fr) 400px', gap: 72, alignItems: 'start' }}>
      <div className="col" style={g(24)}>
        {book ? (
          <div key={book.id} className="nb-swap col" style={g(24)}>
            <div className="col" style={g(8)}>
              <button className="btn txt" style={{ alignSelf: 'flex-start', paddingLeft: 0 }} onClick={() => setOpen(null)}>Everything you kept</button>
              <h1 className="d2">{book.title}</h1>
              <p className="s soft">{book.code === 'GOAL' ? 'Goal notebook' : `${book.code} · course notebook`} · in the syllabus order{book.exam ? ` · ${book.exam}` : ''}</p>
            </div>
            <BookBody book={book} />
          </div>
        ) : (
          <>
            <In i={0} className="col" style={g(8)}>
              <h1 className="d2">Everything you kept</h1>
              <p className="s soft">Newest first. Each line is already filed in its notebook.</p>
            </In>
            <In i={1} className="row wrap" style={g(6)}>
              {['All', 'Mistakes', 'Mine', 'From Plux'].map((x) => <button key={x} className="chip" data-on={x === f ? '' : undefined} onClick={() => setF(x)}>{x}</button>)}
            </In>
            {days.map((d, k) => {
              const items = B.filter((b) => b.when === d && pass(b))
              if (!items.length) return null
              return (
                <In key={d} i={k + 2} as="section" style={{ display: 'grid', gridTemplateColumns: '72px minmax(0, 1fr)', gap: 12 }}>
                  <span className="s soft" style={{ paddingTop: 14 }}>{d}</span>
                  <div>
                    {items.map((b) => {
                      const bk = bookOf(b.book)
                      return (
                        <div key={b.id} className="nb-entry" data-dim={lit && lit !== b.book ? '' : undefined} style={shade(bk)}>
                          <span className="nb-dot" />
                          <Block b={b} />
                          <span className="c" style={{ whiteSpace: 'nowrap' }}>{bk.code === 'GOAL' ? bk.title : bk.code} · {b.skill}</span>
                        </div>
                      )
                    })}
                  </div>
                </In>
              )
            })}
          </>
        )}
      </div>
      <In i={2} className="col" style={{ ...g(16), position: 'sticky', top: 96 }}>
        <div className="row between"><h2 className="h2">Your notebooks</h2><span className="c">{BOOKS.length}</span></div>
        <div className="col" style={g(0)}>
          <div className="nb-shelf" onPointerLeave={() => setPeek(null)}>
            {BOOKS.map((b) => <Spine key={b.id} b={b} on={open === b.id} onEnter={() => setPeek(b.id)} onLeave={() => setPeek(null)} onClick={() => setOpen(open === b.id ? null : b.id)} />)}
            <span className="col" style={{ ...g(6), alignSelf: 'flex-end', paddingBottom: 6, marginLeft: 8 }}>
              <span className="c" style={{ writingMode: 'vertical-rl', transform: 'rotate(180deg)' }}>+ New notebook</span>
            </span>
          </div>
          <div className="nb-shelf-board" />
        </div>
        <p className="c" style={{ minHeight: 40 }}>
          {lit ? (() => { const b = bookOf(lit); const m = mistakesIn(lit).length; return `${b.title}: ${inBook(lit).length} kept${m ? `, ${m} to try again` : ''}. ${open === lit ? 'Click again to close.' : 'Click to open.'}` })() : 'Hover a notebook to see its pages in the stream. A tab on top means a mistake is waiting.'}
        </p>
        <div className="card sunk tight row" style={g(12)}>
          <span className="tag">1 loose page</span>
          <span className="c grow">No skill yet. Plux will suggest a home.</span>
        </div>
      </In>
      <Pin n={1} float style={{ left: 40, top: 60 }}>The stream is the inbox; a book is the stream seen through one course. Hovering a spine previews that filter, clicking commits it.</Pin>
    </div>
  )
}

/* 2 ─ Library: books face out. Hover swings the cover open on its spine to show the first page; click opens
       the book as a spread below, contents on the left, pages on the right. */
function Library() {
  const [open, setOpen] = useState<BookId>('ds')
  const [skill, setSkill] = useState('AVL rotations')
  const book = bookOf(open)
  const pages = inBook(open).filter((b) => b.skill === skill)
  const ms = mistakesIn(open)
  return (
    <div className="page" style={{ maxWidth: 1160 }}>
      <In i={0} className="row between" style={{ alignItems: 'flex-end', marginBottom: 32 }}>
        <h1 className="d2">Your notebooks</h1>
        <span className="row" style={g(8)}><button className="btn sec sm">Everything, newest first</button><button className="btn sec sm">+ New notebook</button></span>
      </In>
      <In i={1} className="nb-row" style={{ marginBottom: 44 }}>
        {BOOKS.map((b) => {
          const m = mistakesIn(b.id).length
          return (
            <button key={b.id} className="nb-book" data-on={open === b.id ? '' : undefined} style={{ ...shade(b), ['--bw' as string]: '168px', ['--bh' as string]: '212px' }} onClick={() => { setOpen(b.id); setSkill(b.skills[0]!.s) }} aria-pressed={open === b.id}>
              <span className="nb-pages">
                <span className="k">Inside</span>
                {m > 0 && <span className="s">{m} to try again</span>}
                {b.skills.slice(0, 3).map((s) => <span key={s.s} className="row between c" style={g(6)}>{s.s}<Dots n={s.m} /></span>)}
              </span>
              <span className="nb-cover">
                <span className="nb-label"><span className="c">{b.code === 'GOAL' ? 'Goal' : b.code}</span><span className="h3">{b.title}</span></span>
                <span className="row between"><span className="c">{inBook(b.id).length} kept</span>{m > 0 && <span className="tag">{m} mistake{m > 1 ? 's' : ''}</span>}</span>
              </span>
            </button>
          )
        })}
      </In>
      <div key={open} className="nb-swap nb-spread">
        <div className="nb-page">
          <div className="col" style={g(4)}><span className="c">{book.code === 'GOAL' ? 'Goal notebook' : `${book.code} · in the syllabus order`}</span><h2 className="h1">{book.title}</h2>{book.exam && <span className="c">{book.exam}</span>}</div>
          {ms.length > 0 && <button className="card up tight row" style={{ ...g(12), textAlign: 'start' }}><span className="h3 grow">Try the {ms.length === 1 ? 'mistake' : `${ms.length} mistakes`} again first</span><span className="c">2 min</span></button>}
          <ol className="col" style={g(2)}>
            {book.skills.map((s, i) => (
              <li key={s.s}><button className="row" onClick={() => setSkill(s.s)} style={{ ...g(12), width: '100%', padding: '10px 12px', borderRadius: 10, background: s.s === skill ? 'var(--w-3)' : 'transparent', transition: 'background 150ms ease' }}>
                <span className="c num" style={{ width: 18 }}>{i + 1}</span><span className="s grow" style={{ textAlign: 'start' }}>{s.s}</span><Dots n={s.m} />
              </button></li>
            ))}
          </ol>
          <button className="btn txt" style={{ alignSelf: 'flex-start', paddingLeft: 0, marginTop: 'auto' }}>One page for end-sems</button>
        </div>
        <div key={skill} className="nb-page nb-ruled nb-swap">
          <div className="row between"><h3 className="h2">{skill}</h3><span className="c">{pages.length} kept</span></div>
          {pages.length ? pages.map((b) => <Block key={b.id} b={b} wide />) : <p className="c">Nothing kept yet. It fills as you learn.</p>}
        </div>
      </div>
      <Pin n={1} float style={{ right: 40, top: 60 }}>Hover a book: the cover swings open on its spine to show what’s inside. Click: it opens below as a spread.</Pin>
    </div>
  )
}

/* 3 ─ Binder: one open notebook, the others are index tabs down its edge. Changing tab turns the page. */
function Binder() {
  const [open, setOpen] = useState<BookId>('ds')
  const [turn, setTurn] = useState(0)
  const book = bookOf(open)
  const ms = mistakesIn(open)
  const go = (id: BookId) => { if (id !== open) { setOpen(id); setTurn((t) => t + 1) } }
  const blocks = inBook(open).filter((b) => b.kind !== 'mistake')
  return (
    <div className="page" style={{ maxWidth: 1120, paddingRight: 96 }}>
      <In i={0} className="nb-spread" style={{ minHeight: 640 }}>
        <div key={`l${open}`} className="nb-page nb-swap">
          <div className="row between" style={{ alignItems: 'flex-start' }}>
            <div className="col" style={g(4)}><span className="c">{book.code === 'GOAL' ? 'Goal notebook' : book.code}</span><h1 className="h1">{book.title}</h1></div>
            {book.exam && <span className="tag">{book.exam}</span>}
          </div>
          {ms.length > 0 ? (
            <section className="col" style={g(10)}>
              <span className="h3">Before you read: try {ms.length === 1 ? 'this one' : `these ${ms.length}`} again</span>
              {ms.map((m) => <TryAgain key={m.id} b={m} />)}
              <span className="c">Practice, not proof: this won’t change your card strength.</span>
            </section>
          ) : <p className="s soft">No mistakes waiting in this notebook.</p>}
          <section className="col" style={{ ...g(0), marginTop: 'auto' }}>
            <span className="k" style={{ marginBottom: 8 }}>Contents</span>
            {book.skills.map((s) => <div key={s.s} className="row hair" style={{ ...g(10), padding: '9px 0' }}><span className="s grow">{s.s}</span><Dots n={s.m} /></div>)}
          </section>
        </div>
        <div key={`r${open}`} className="nb-page nb-ruled nb-swap" style={{ position: 'relative' }}>
          <span className="c">Pages · syllabus order</span>
          {blocks.slice(0, 4).map((b) => (
            <div key={b.id} className="col" style={g(6)}>
              <span className="k">{b.skill}</span>
              {open === 'ds' && b.id === 'b3' ? (
                <div className="col" style={g(6)}>
                  <p className="b"><s className="faint">{DIFF.del}</s><span className="nb-hl">{DIFF.add}</span>Left-left needs a right rotation at the unbalanced node.</p>
                  <div className="row" style={g(8)}><Plux size={20} /><span className="c grow">Plux’s edit · {DIFF.why}</span><button className="btn sec sm">Keep</button><button className="btn txt">Not this</button></div>
                </div>
              ) : <Block b={b} />}
            </div>
          ))}
          {blocks.length === 0 && <p className="c">Nothing kept yet. It fills as you learn.</p>}
        </div>
        <span key={turn} className="nb-leaf" data-turn={turn ? '' : undefined} aria-hidden />
        <nav className="nb-tabs" aria-label="Notebooks">
          {BOOKS.map((b) => (
            <button key={b.id} className="nb-tab" data-on={open === b.id ? '' : undefined} aria-current={open === b.id} onClick={() => go(b.id)} style={open === b.id ? undefined : { background: b.shade }}>
              <span>{b.code === 'GOAL' ? b.title.split(' ')[0] : b.code}</span>
            </button>
          ))}
        </nav>
      </In>
      <Pin n={1} float style={{ left: 40, top: 60 }}>One binder, a tab per notebook. Mistakes sit on the first page you see, before any notes (NB-07).</Pin>
    </div>
  )
}

/* 4 ─ Sheets: every notebook compressed to its one page for end-sems, fanned on the desk. Nearest exam on top. */
function Sheets() {
  const order: BookId[] = ['pf', 'db', 'iv', 'os', 'ds']
  const [on, setOn] = useState<BookId>('ds')
  const book = bookOf(on)
  const ms = mistakesIn(on)
  return (
    <div className="page" style={{ display: 'grid', gridTemplateColumns: '340px minmax(0, 1fr)', gap: 56, alignItems: 'center', minHeight: '100dvh', paddingTop: 72 }}>
      <In i={0} key={on} className="col nb-swap" style={g(20)}>
        <div className="col" style={g(8)}>
          <span className="c">{book.code === 'GOAL' ? 'Goal notebook' : book.code}{book.exam ? ` · ${book.exam}` : ''}</span>
          <h1 className="d2">{book.title} on one page</h1>
          <p className="b soft">Weakest skills first, built from what you kept and past papers.</p>
        </div>
        <div className="col" style={g(8)}>
          {ms.length > 0 && <button className="btn pri" style={{ alignSelf: 'flex-start' }}>Try {ms.length === 1 ? 'the mistake' : `the ${ms.length} mistakes`} first</button>}
          <span className="row" style={g(4)}><button className="btn sec sm">Open the full notebook</button><button className="btn txt">Download</button></span>
        </div>
      </In>
      <In i={1} className="nb-fan">
        {order.map((id, i) => {
          const b = bookOf(id)
          const weak = [...b.skills].sort((x, y) => x.m - y.m)
          const m = mistakesIn(id).length
          return (
            <button key={id} className="nb-sheet" data-on={on === id ? '' : undefined} onClick={() => setOn(id)} aria-pressed={on === id} style={{ ['--x' as string]: `${40 + i * 100}px`, ['--r' as string]: `${(i - 4) * 3.5}deg`, zIndex: on === id ? 8 : i }}>
              <span className="row between"><span className="h3">{b.title}</span><span className="c">{b.code === 'GOAL' ? 'Goal' : b.code}</span></span>
              {m > 0 && <span className="tag" style={{ alignSelf: 'flex-start' }}>{m} to try again</span>}
              {weak.map((s) => (
                <span key={s.s} className="col" style={g(5)}>
                  <span className="row between"><span className="c" style={{ color: 'var(--w-text)' }}>{s.s}</span><Dots n={s.m} /></span>
                  <span className="line-ph" style={{ width: '94%' }} />
                  <span className="line-ph" style={{ width: `${50 + s.m * 10}%` }} />
                </span>
              ))}
            </button>
          )
        })}
      </In>
      <Pin n={1} float style={{ right: 40, top: 60 }}>The desk the night before: each notebook is already one page. Hover lifts a sheet, click brings it forward.</Pin>
    </div>
  )
}

/* 5 ─ Ask: the notebooks answer a question. Spines scope the search; results are pages, with the book they’re in. */
function Ask() {
  const [scope, setScope] = useState<BookId | null>(null)
  const [q, setQ] = useState('avl rotation')
  const hits = B.filter((b) => (scope ? b.book === scope : true) && (b.skill + b.text).toLowerCase().includes(q.toLowerCase().split(' ')[0] ?? ''))
  return (
    <div className="page" style={{ maxWidth: 980 }}>
      <In i={0} className="col" style={{ ...g(18), alignItems: 'center', textAlign: 'center', marginBottom: 36 }}>
        <h1 className="d2">What did you write about…</h1>
        <label className="nb-search" style={{ width: '100%' }}>
          <span className="ico round" aria-hidden />
          <input value={q} onChange={(e) => setQ(e.target.value)} aria-label="Search your notebooks" placeholder="a topic, a mistake, a lecture" />
          <span className="kbd">↵</span>
        </label>
      </In>
      <In i={1} className="col" style={{ ...g(0), marginBottom: 40 }}>
        <div className="nb-flat" role="group" aria-label="Search in">
          {BOOKS.map((b, i) => (
            <button key={b.id} className="nb-flatbook" data-on={scope === b.id ? '' : undefined} aria-pressed={scope === b.id} onClick={() => setScope(scope === b.id ? null : b.id)} style={{ ...shade(b), ['--fh' as string]: `${[44, 40, 34, 42, 36][i]}px` }}>
              <span className="nb-code">{b.code}</span>{b.title}
            </button>
          ))}
        </div>
        <div className="nb-shelf-board" />
        <p className="c" style={{ textAlign: 'center', marginTop: 12 }}>{scope ? `Only ${bookOf(scope).title}. Click it again for all notebooks.` : 'Searching all five notebooks. Pull one out to search only that one.'}</p>
      </In>
      {q.toLowerCase().startsWith('avl') && (
        <In i={2} className="card up" style={{ marginBottom: 28 }}>
          <div className="row" style={{ ...g(14), alignItems: 'flex-start' }}>
            <Plux size={32} />
            <div className="col grow" style={g(8)}>
              <p className="b">From your own notes: walk up from the inserted node and rotate at the first node whose balance is ±2. The left-left case needs a <span className="nb-hl">right</span> rotation. You chose left on the mock, twice.</p>
              <span className="row wrap" style={g(6)}><span className="tag">CS 201 · Lec 14</span><span className="tag">CS 201 mock · Q7</span><span className="tag">Board · Lesson 3</span></span>
            </div>
          </div>
        </In>
      )}
      <In i={3} className="col" style={g(0)}>
        <div className="row between" style={{ marginBottom: 8 }}><span className="h3">{hits.length} page{hits.length === 1 ? '' : 's'}</span><span className="c">Mistakes first</span></div>
        {[...hits].sort((a, b) => Number(b.kind === 'mistake') - Number(a.kind === 'mistake')).map((b) => {
          const bk = bookOf(b.book)
          return (
            <div key={b.id} className="nb-entry" style={shade(bk)}>
              <span className="nb-dot" />
              <Block b={b} />
              <span className="c" style={{ whiteSpace: 'nowrap' }}>{bk.title} · {b.skill}</span>
            </div>
          )
        })}
        {hits.length === 0 && <p className="c" style={{ padding: '16px 0' }}>Nothing in your notebooks yet. Ask Plux instead.</p>}
      </In>
      <Pin n={1} float style={{ left: 40, top: 60 }}>Finding by question: Plux answers only from what you kept, and cites the pages.</Pin>
    </div>
  )
}

export const notebook: Screen = {
  id: 'notebook',
  label: 'Notebook',
  tab: 'Notebook',
  variants: [
    { name: 'Shelf', axis: 'stream as the inbox, books on a shelf as its filters', render: () => <Shelf /> },
    { name: 'Library', axis: 'books face out, cover opens on hover, spread below', render: () => <Library /> },
    { name: 'Binder', axis: 'one open notebook, the rest are index tabs; pages turn', render: () => <Binder /> },
    { name: 'Sheets', axis: 'every notebook as its one page for end-sems, fanned', render: () => <Sheets /> },
    { name: 'Ask', axis: 'finding by question, spines scope the search', render: () => <Ask /> },
  ],
}
