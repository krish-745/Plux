/*
 * Notebook parts for /wires round 3. Every variant is built from these, so every variant carries every feature:
 * the open book (filed by code, NB-03), blocks of every kind (NB-02), scenes that draw again with their own title
 * and drawing, mistakes you can retry as practice (NB-06), Plux's diffs (NB-05), Make me notes (NB-09), the one-page
 * (NB-08), version history, search, quick capture, mixes, the log of everything kept, and the fixture tray.
 */
import { useEffect, useMemo, useRef, useState, type CSSProperties, type ReactNode } from 'react'
import { Plux } from '../kit'
import {
  BOOKS, BY_WORD, KIND_WORD, MASTERY_WORD, PAPER, PROPOSALS, SCENES, INCOMING, masteryOf, noteById,
  type Blk, type Book, type BookId, type SceneId,
} from '../fixtures/notebook'
import {
  accept, acceptNotes, allBooks, bookById, byNewest, capture, decline, declineNotes, dismissToast, filed, makeMix,
  makeNotes, receive, removeBlock, reset, restore, revert, search, seen, useNb, useToast, where, type NbState,
} from './notebook-store'

export const g = (px: number) => ({ ['--g' as string]: `${px}px` }) as CSSProperties
const cx = (...c: (string | false | undefined | null)[]) => c.filter(Boolean).join(' ')

/* ── Small marks ────────────────────────────────────────────────────────── */

/** The engine's proof word for a skill. The notebook never sets it (NB-06). */
export function MDot({ skill, word = true }: { skill: string; word?: boolean }) {
  const m = masteryOf(skill)
  return (
    <span className="nb-m" data-m={m} title={`${MASTERY_WORD[m]}, from your checks`}>
      <i aria-hidden />
      {word && MASTERY_WORD[m]}
    </span>
  )
}

/** A citation chip: built from a source id, never a model-written link (NB-02). Click shows the class note. */
export function Cite({ id }: { id?: string }) {
  const [open, setOpen] = useState(false)
  const n = noteById(id)
  if (!n) return null
  return (
    <span className="nb-cite-wrap">
      <button className="nb-cite" aria-expanded={open} onClick={() => setOpen(!open)}>{n.label}</button>
      {open && <span className="nb-cite-pop s" role="note">{n.line}</span>}
    </span>
  )
}

export const ProofLine = () => <p className="c nb-proof">Saving or reading notes never counts as proof. The dots come from your checks.</p>

/* ── Scenes: drawn again from their own id ──────────────────────────────── */

function Node({ x, y, v, k = 0, hot }: { x: number; y: number; v: string; k?: number; hot?: boolean }) {
  return (
    <g className="nb-node" style={{ ['--k' as string]: k } as CSSProperties} data-hot={hot ? '' : undefined}>
      <circle cx={x} cy={y} r={15} />
      <text x={x} y={y + 5} textAnchor="middle">{v}</text>
    </g>
  )
}
const Edge = ({ d, k = 0 }: { d: string; k?: number }) => <path className="nb-edge" d={d} pathLength={1} style={{ ['--k' as string]: k } as CSSProperties} />

export function SceneArt({ id, play }: { id: SceneId; play: number }) {
  if (id === 'rr-q4') {
    const runs: [string, number, number][] = [['A', 0, 4], ['B', 4, 7], ['C', 7, 11], ['A', 11, 12], ['C', 12, 16]]
    return (
      <svg key={play} className="nb-art" viewBox="0 0 340 120" role="img" aria-label="Round robin timeline">
        {['A', 'B', 'C'].map((j, r) => <text key={j} x={8} y={30 + r * 30} className="nb-lab">{j}</text>)}
        {runs.map(([j, s, e], i) => (
          <rect key={i} className="nb-run" style={{ ['--k' as string]: i } as CSSProperties} x={30 + s * 18} y={16 + 'ABC'.indexOf(j) * 30} width={(e - s) * 18 - 2} height={20} rx={5} />
        ))}
        {[0, 4, 8, 12, 16].map((t) => <text key={t} x={30 + t * 18} y={112} className="nb-lab" textAnchor="middle">{t}</text>)}
      </svg>
    )
  }
  if (id === 'avl-ll') {
    return (
      <svg key={play} className="nb-art" viewBox="0 0 340 150" role="img" aria-label="Left-left chain 8, 5, 3">
        <Edge d="M170 30 L120 75" /><Edge d="M120 75 L80 120" k={1} />
        <Node x={170} y={30} v="8" hot /><Node x={120} y={75} v="5" k={1} /><Node x={80} y={120} v="3" k={2} />
        <text x={200} y={34} className="nb-lab">balance +2</text>
      </svg>
    )
  }
  return (
    <svg key={play} className="nb-art" viewBox="0 0 340 150" role="img" aria-label="Search tree with 8 at the root">
      <Edge d="M170 28 L110 72" /><Edge d="M170 28 L235 72" /><Edge d="M110 72 L75 118" k={1} /><Edge d="M110 72 L145 118" k={1} />
      <Node x={170} y={28} v="8" /><Node x={110} y={72} v="5" k={1} /><Node x={235} y={72} v="10" k={1} /><Node x={75} y={118} v="3" k={2} /><Node x={145} y={118} v="7" k={2} />
    </svg>
  )
}

/** A saved scene: its own title, and "Draw it again" draws that drawing with its check, as practice. */
export function SceneBlock({ b }: { b: Blk }) {
  const sc = SCENES[b.scene!]
  const [play, setPlay] = useState(0)
  const [pick, setPick] = useState<number | null>(null)
  return (
    <div className="nb-scene col" style={g(10)}>
      <div className="row between">
        <span className="h3">{b.text}</span>
        <button className="btn sec sm" onClick={() => (setPlay(play + 1), setPick(null))}>{play ? 'Draw it again' : 'Draw it'}</button>
      </div>
      <div className="nb-scene-stage" data-on={play ? '' : undefined}>
        {play ? <SceneArt id={sc.id} play={play} /> : <span className="c">The scene you saved. Draw it to see it live and try its check.</span>}
      </div>
      {play > 0 && (
        <div className="col" style={g(8)}>
          <span className="s">{sc.check.q}</span>
          <div className="row wrap" style={g(6)}>
            {sc.check.options.map((o, i) => (
              <button key={o} className="chip" data-on={pick === i ? '' : undefined} data-right={pick !== null && i === sc.check.right ? '' : undefined} onClick={() => setPick(i)}>{o}</button>
            ))}
          </div>
          {pick !== null && <span className="c">{pick === sc.check.right ? 'Right.' : `Not quite: ${sc.check.options[sc.check.right]}.`} Practice: nothing logged as proof.</span>}
        </div>
      )}
    </div>
  )
}

/** A saved mistake. Think before reveal: try it, then see what you said and the right answer. Practice only. */
export function Retry({ b }: { b: Blk }) {
  const [trying, setTrying] = useState(false)
  const [pick, setPick] = useState<number | null>(null)
  return (
    <div className="nb-q col" style={g(10)}>
      <div className="row wrap" style={g(8)}>
        <span className="tag">Mistake</span>
        {b.due && <span className="tag nb-due">Comes back first · {b.due}</span>}
      </div>
      <span className="h3">{b.text}</span>
      {!trying && pick === null && (
        <div className="row" style={g(8)}>
          <button className="btn sec sm" onClick={() => setTrying(true)}>Try it again</button>
          <span className="c">Answer hidden until you try</span>
        </div>
      )}
      {trying && pick === null && (
        <div className="row wrap" style={g(6)}>
          {b.options?.map((o, i) => <button key={o} className="chip line" onClick={() => setPick(i)}>{o}</button>)}
        </div>
      )}
      {pick !== null && (
        <div className="col nb-reveal" style={g(4)}>
          <span className="s">{pick === b.answer ? 'Right this time.' : `You picked ${b.options?.[pick]} again.`} The answer is {b.right}.</span>
          <span className="c">Last time you said {b.yours}. Practice: nothing logged as proof.</span>
        </div>
      )}
    </div>
  )
}

/** Plux's rewrite as one diff (NB-05): Accept, Edit, Decline; accepted ones can be undone. */
export function DiffCard({ pid }: { pid: string }) {
  const s = useNb()
  const p = PROPOSALS.find((x) => x.id === pid)!
  const [edit, setEdit] = useState<string | null>(null)
  const st = s.props[pid]
  if (st === 'declined') return null
  if (st === 'accepted') return (
    <div className="row nb-diff-done c" style={g(8)}>Plux’s change accepted <button className="btn txt" onClick={() => revert(pid)}>Undo</button></div>
  )
  return (
    <div className="nb-diff col" style={g(10)}>
      <div className="row" style={g(8)}><Plux size={20} /><span className="s"><b>{p.title}.</b> {p.why}.</span></div>
      {edit === null ? (
        <p className="b nb-diff-text">{p.pieces!.map((x, i) => <span key={i} data-op={x.op}>{x.t}</span>)}</p>
      ) : (
        <textarea className="nb-edit" value={edit} onChange={(e) => setEdit(e.target.value)} rows={3} />
      )}
      <div className="row" style={g(8)}>
        {edit === null ? (
          <>
            <button className="btn pri sm" onClick={() => accept(pid)}>Accept</button>
            <button className="btn sec sm" onClick={() => setEdit(p.pieces!.filter((x) => x.op !== 'cut').map((x) => x.t).join(''))}>Edit</button>
            <button className="btn txt" onClick={() => decline(pid)}>Decline</button>
          </>
        ) : (
          <>
            <button className="btn pri sm" onClick={() => accept(pid, edit)}>Save my version</button>
            <button className="btn txt" onClick={() => setEdit(null)}>Cancel</button>
          </>
        )}
      </div>
    </div>
  )
}

function HomeProposal({ pid }: { pid: string }) {
  const s = useNb()
  const p = PROPOSALS.find((x) => x.id === pid)!
  if (s.props[pid] !== 'open') return null
  return (
    <div className="nb-diff row" style={g(10)}>
      <Plux size={20} />
      <span className="s grow">{p.title}? {p.why}.</span>
      <button className="btn pri sm" onClick={() => accept(pid)}>Move it</button>
      <button className="btn txt" onClick={() => decline(pid)}>Keep in Loose</button>
    </div>
  )
}

/* ── One block, any kind ───────────────────────────────────────────────── */

export function BlockView({ b, focus, books }: { b: Blk; focus?: boolean; books?: boolean }) {
  const s = useNb()
  const ref = useRef<HTMLDivElement>(null)
  useEffect(() => { if (focus) ref.current?.scrollIntoView({ block: 'center', behavior: 'smooth' }) }, [focus])
  const rewrite = PROPOSALS.find((p) => p.kind === 'rewrite' && p.target === b.id)
  const body: ReactNode =
    b.kind === 'scene' ? <SceneBlock b={b} /> :
    b.kind === 'question' ? <Retry b={b} /> :
    b.kind === 'citation' ? <p className="b nb-quote">“{b.text}”</p> :
    b.kind === 'own' ? <p className="nb-hand">{b.text}</p> :
    b.kind === 'side' ? <div className="nb-side col" style={g(4)}><span className="c">Side answer, kept as a note</span><p className="b">{b.text}</p></div> :
    <p className="b">{b.text}</p>
  return (
    <div ref={ref} className="nb-blk col" data-kind={b.kind} data-focus={focus ? '' : undefined} data-fresh={b.fresh ? '' : undefined} style={g(8)}>
      {body}
      <div className="row nb-meta" style={g(8)}>
        {b.fresh && <span className="nb-new">New</span>}
        <span className="c">{b.kind === 'citation' ? 'Word for word' : BY_WORD[b.by]} · {b.from}</span>
        <Cite id={b.cite} />
        {books && where(s, b).map((k) => <span key={k.id} className="tag">{k.title}</span>)}
        <span className="grow" />
        <button className="btn txt nb-rm" onClick={() => removeBlock(b.id)}>Remove</button>
      </div>
      {rewrite && <DiffCard pid={rewrite.id} />}
    </div>
  )
}

/* ── The open book ─────────────────────────────────────────────────────── */

export type View = 'pages' | 'one' | 'history'
export function BookHead({ book, view, setView, right }: { book: Book; view: View; setView: (v: View) => void; right?: ReactNode }) {
  const s = useNb()
  const f = filed(s, book)
  return (
    <div className="col nb-head" style={g(12)}>
      <div className="row between" style={g(16)}>
        <div className="col" style={g(4)}>
          <h2 className="h1">{book.title}</h2>
          <span className="c">
            {KIND_WORD[book.kind]}
            {book.kind === 'mix' && ` of ${book.of?.map((id) => bookById(s, id).title).join(' and ')}`}
            {book.kind === 'goal' && ', only the skills on your route, in route order'}
            {book.kind === 'course' && `, ${book.code}, in syllabus order`}
            {` · ${f.count} block${f.count === 1 ? '' : 's'}`}
            {book.exam && ` · ${book.exam}`}
          </span>
        </div>
        {right}
      </div>
      <div className="row" style={g(6)} role="tablist" aria-label="View">
        {(['pages', 'one', 'history'] as View[]).map((v) => (
          <button key={v} role="tab" aria-selected={view === v} className="chip" data-on={view === v ? '' : undefined} onClick={() => setView(v)}>
            {v === 'pages' ? 'Pages' : v === 'one' ? 'One page for exams' : 'History'}
          </button>
        ))}
        <span className="grow" />
        <button className="btn sec sm" onClick={() => makeNotes(book)}><Plux size={16} />Make me notes</button>
      </div>
    </div>
  )
}

/** A book's pages: sections in its order, each with the engine's dot, then Loose. Find narrows the pages. */
export function Pages({ book, focus, find = '', spread }: { book: Book; focus?: string; find?: string; spread?: boolean }) {
  const s = useNb()
  const f = filed(s, book)
  const hits = find.trim().length > 1 ? new Set(search(find, book).map((b) => b.id)) : null
  const sections = f.sections.map((x) => ({ ...x, blocks: hits ? x.blocks.filter((b) => hits.has(b.id)) : x.blocks })).filter((x) => !hits || x.blocks.length)
  const [page, setPage] = useState(0)
  const [dir, setDir] = useState(1)
  if (f.count === 0) return <Empty book={book} />
  const sec = (x: (typeof sections)[number]) => (
    <section key={x.skill} className="nb-sec col" style={g(14)}>
      <div className="row between"><h3 className="h2">{x.skill}</h3><MDot skill={x.skill} /></div>
      {x.blocks.length ? x.blocks.map((b) => <BlockView key={b.id} b={b} focus={focus === b.id} />) : <p className="c">Nothing saved on {x.skill} yet.</p>}
    </section>
  )
  const loose = !hits && f.loose.length > 0 && (
    <section className="nb-sec col" style={g(14)}>
      <div className="row between"><h3 className="h2">Loose</h3><span className="c">No skill yet</span></div>
      {f.loose.map((b) => <BlockView key={b.id} b={b} focus={focus === b.id} />)}
      {PROPOSALS.filter((p) => p.kind === 'home' && f.loose.some((b) => b.id === p.target)).map((p) => <HomeProposal key={p.id} pid={p.id} />)}
    </section>
  )
  if (!spread) return <div className="col" style={g(40)}>{sections.map(sec)}{loose}{hits && !sections.length && <p className="c">Nothing in {book.title} matches “{find}”.</p>}</div>
  const all = [...sections.map(sec), ...(loose ? [loose] : [])]
  const last = Math.max(0, Math.ceil(all.length / 2) - 1)
  const at = Math.min(page, last)
  const turn = (d: number) => (setDir(d), setPage(Math.max(0, Math.min(last, at + d))))
  return (
    <div className="col" style={g(16)}>
      <div className="nb-spread" key={at} data-dir={dir}>
        <div className="nb-leaf">{all[at * 2] ?? null}</div>
        <div className="nb-leaf">{all[at * 2 + 1] ?? <p className="c">End of the book.</p>}</div>
      </div>
      <div className="row between">
        <button className="btn sec sm" disabled={at === 0} onClick={() => turn(-1)}>Previous page</button>
        <span className="c num">Pages {at * 2 + 1}–{at * 2 + 2} of {all.length}</span>
        <button className="btn sec sm" disabled={at === last} onClick={() => turn(1)}>Next page</button>
      </div>
    </div>
  )
}

function Empty({ book }: { book: Book }) {
  return (
    <div className="ghost col" style={{ ...g(12), alignItems: 'flex-start' }}>
      <span className="h2">Nothing kept in {book.title} yet</span>
      <span className="s soft">Save a line or a scene on the Board, keep a side answer, or miss a deck card. It files itself here by syllabus. Or have Plux draft notes from your class notes.</span>
      <button className="btn pri sm" onClick={() => makeNotes(book)}>Make me notes for {book.title}</button>
    </div>
  )
}

/** Make me notes (NB-09): one proposal. Weak skills first, every line cited, no notes says so. */
export function Draft() {
  const s = useNb()
  const d = s.draft
  if (!d) return null
  return (
    <div className="nb-draft col" style={g(16)}>
      <div className="row between">
        <div className="row" style={g(10)}><Plux size={28} /><div className="col" style={g(2)}><span className="h2">{d.title}</span><span className="c">A draft from your class notes. Weak skills first. Nothing is added until you accept.</span></div></div>
      </div>
      <ol className="col" style={g(14)}>
        {d.parts.map((p) => (
          <li key={p.skill} className="col" style={g(6)}>
            <div className="row" style={g(10)}><span className="h3">{p.skill}</span><MDot skill={p.skill} />{p.saved > 0 && <span className="c">{p.saved} of your saves already here</span>}</div>
            {p.lines.length ? p.lines.map((l) => <p key={l.cite} className="s nb-add">{l.text} <Cite id={l.cite} /></p>) : <p className="c">No class notes on {p.skill} yet, so Plux leaves it empty rather than make something up.</p>}
          </li>
        ))}
      </ol>
      <div className="row" style={g(8)}>
        <button className="btn pri" onClick={acceptNotes}>Accept and file</button>
        <button className="btn txt" onClick={declineNotes}>Decline</button>
      </div>
    </div>
  )
}

/** One page for exams (NB-08): weak spots, how often papers ask them, your key line on each, your mistakes. */
export function OnePage({ book }: { book: Book }) {
  const s = useNb()
  const f = filed(s, book)
  const weak = f.sections.filter((x) => masteryOf(x.skill) !== 'proven')
  const key = (sk: string) => f.sections.find((x) => x.skill === sk)?.blocks.find((b) => b.kind === 'text' || b.kind === 'citation' || b.kind === 'side')
  const misses = f.sections.flatMap((x) => x.blocks).filter((b) => b.kind === 'question')
  function download() {
    const md = [`# ${book.title}: one page`, '', ...weak.map((x) => `- **${x.skill}** (${MASTERY_WORD[masteryOf(x.skill)]}${PAPER[x.skill] ? `, asked ${PAPER[x.skill]} times` : ''}): ${key(x.skill)?.text ?? 'nothing saved yet'}`), '', '## Your mistakes', ...misses.map((b) => `- ${b.text} → ${b.right}`)].join('\n')
    const a = document.createElement('a')
    a.href = URL.createObjectURL(new Blob([md], { type: 'text/markdown' }))
    a.download = `${book.title.toLowerCase().replace(/\s+/g, '-')}-one-page.md`
    a.click()
  }
  return (
    <div className="nb-one col" style={g(20)}>
      <div className="row between">
        <span className="c">Your weak spots in {book.title}, in order. Past-paper counts are sample data.</span>
        <button className="btn pri sm" onClick={download}>Download the page</button>
      </div>
      <div className="nb-one-grid">
        {weak.map((x) => (
          <div key={x.skill} className="col" style={g(6)}>
            <div className="row" style={g(8)}><span className="h3">{x.skill}</span><MDot skill={x.skill} word={false} />{PAPER[x.skill] && <span className="c num">asked {PAPER[x.skill]}×</span>}</div>
            <p className="s soft">{key(x.skill)?.text ?? 'Nothing saved yet. Make me notes can fill this from class notes.'}</p>
          </div>
        ))}
      </div>
      {misses.length > 0 && (
        <div className="col" style={g(8)}>
          <span className="h3">Your mistakes</span>
          {misses.map((b) => <p key={b.id} className="s">{b.text} <span className="soft">→ {b.right}</span></p>)}
        </div>
      )}
      <span className="c">Downloads to this computer. Nothing leaves it.</span>
    </div>
  )
}

export function History({ book }: { book?: Book }) {
  const s = useNb()
  const vs = book ? s.versions.filter((v) => v.book === book.id || book.of?.includes(v.book)) : s.versions
  return (
    <ol className="nb-hist col" style={g(2)}>
      {vs.map((v, i) => (
        <li key={`${v.n}-${i}`} className="row" style={g(12)}>
          <span className="num nb-vn">v{v.n}</span>
          <span className="grow s">{v.what}</span>
          <span className="c">{v.who === 'plux' ? 'Plux' : v.who === 'you' ? 'You' : 'Saved'} · {v.when}</span>
          {i > 0 && <button className="btn txt" onClick={() => restore(v.n)}>Go back to this</button>}
        </li>
      ))}
    </ol>
  )
}

/** The whole open book, with its three views and Find. `spread` turns pages two at a time. */
export function Reader({ book, focus, spread, right, onBack }: { book: Book; focus?: string; spread?: boolean; right?: ReactNode; onBack?: () => void }) {
  const [view, setView] = useState<View>('pages')
  const [find, setFind] = useState('')
  useEffect(() => () => seen(book), [book])
  return (
    <div className="nb-reader col" style={g(28)}>
      {onBack && <button className="btn txt nb-back" onClick={onBack}>← Back</button>}
      <BookHead book={book} view={view} setView={setView} right={right} />
      <Draft />
      {view === 'pages' && (
        <>
          <div className="row" style={g(12)}>
            <input className="nb-find grow" value={find} onChange={(e) => setFind(e.target.value)} placeholder={`Find in ${book.title}`} aria-label={`Find in ${book.title}`} />
          </div>
          <Pages book={book} focus={focus} find={find} spread={spread} />
          <Capture home={book.kind === 'mix' ? book.of![0]! : book.id} />
          <ProofLine />
        </>
      )}
      {view === 'one' && <OnePage book={book} />}
      {view === 'history' && <History book={book} />}
    </div>
  )
}

/* ── Capture, log, search, mixes, tray, toast ──────────────────────────── */

export function Capture({ home, label }: { home: BookId; label?: string }) {
  const [t, setT] = useState('')
  return (
    <form className="nb-capture row" style={g(8)} onSubmit={(e) => (e.preventDefault(), capture(t, home), setT(''))}>
      <input className="grow" value={t} onChange={(e) => setT(e.target.value)} placeholder={label ?? 'Add a line in your own words. Name a skill and it files itself.'} aria-label="Add a line" />
      <button className="btn sec sm" disabled={!t.trim()}>Add</button>
    </form>
  )
}

const dayOf = (b: Blk) => (b.at < 600 ? 'Today' : b.at < 3000 ? 'Earlier this week' : b.at < 7000 ? 'Last week' : 'Before that')
const KIND_LINE: Record<Blk['kind'], string> = { text: 'Line', own: 'Your words', scene: 'Scene', question: 'Mistake', citation: 'Quote', side: 'Side answer' }

/** The log of everything kept, newest first. `lit` dims what isn't in that book. */
export function Stream({ lit, onOpen, limit }: { lit?: Book | null; onOpen: (book: Book, blk: string) => void; limit?: number }) {
  const s = useNb()
  const items = byNewest(s.blocks).slice(0, limit)
  const litIds = useMemo(() => (lit ? new Set(filed(s, lit).sections.flatMap((x) => x.blocks).concat(filed(s, lit).loose).map((b) => b.id)) : null), [s, lit])
  let day = ''
  return (
    <ol className="nb-stream col" style={g(2)}>
      {items.map((b) => {
        const d = dayOf(b)
        const head = d !== day ? ((day = d), <li key={`d-${d}`} className="c nb-day">{d}</li>) : null
        const ks = where(s, b)
        const home = ks[0] ?? bookById(s, b.home)
        return [
          head,
          <li key={b.id}>
            <button className="nb-row" data-dim={litIds && !litIds.has(b.id) ? '' : undefined} data-fresh={b.fresh ? '' : undefined} onClick={() => onOpen(home, b.id)}>
              <span className="nb-kind" data-kind={b.kind}>{KIND_LINE[b.kind]}</span>
              <span className="grow nb-row-t">{b.kind === 'scene' ? b.text : b.text}</span>
              <span className="c nb-row-w">{b.skill ?? 'Loose'} · {ks.map((k) => k.title).join(', ') || bookById(s, b.home).title}</span>
            </button>
          </li>,
        ]
      })}
    </ol>
  )
}

export function Results({ q, scope, onOpen }: { q: string; scope: Book | null; onOpen: (book: Book, blk: string) => void }) {
  const s = useNb()
  const hits = search(q, scope)
  if (q.trim().length < 2) return null
  if (!hits.length) return <p className="c">Nothing you kept says “{q}”{scope ? ` in ${scope.title}` : ''}. Search reads your notes only.</p>
  const groups = allBooks(s).filter((k) => k.kind !== 'mix').map((k) => ({ k, bs: hits.filter((b) => where(s, b)[0]?.id === k.id || (!where(s, b).length && b.home === k.id)) })).filter((x) => x.bs.length)
  const mark = (t: string) => {
    const i = t.toLowerCase().indexOf(q.trim().toLowerCase())
    return i < 0 ? t : <>{t.slice(0, i)}<mark>{t.slice(i, i + q.trim().length)}</mark>{t.slice(i + q.trim().length)}</>
  }
  return (
    <div className="col" style={g(24)}>
      <span className="c">{hits.length} from your notes. Keyword match on sample data; the real search is search_notes.</span>
      {groups.map(({ k, bs }) => (
        <div key={k.id} className="col" style={g(8)}>
          <span className="h3">{k.title}</span>
          {bs.map((b) => (
            <button key={b.id} className="nb-hit col" style={g(4)} onClick={() => onOpen(k, b.id)}>
              <span className="b">{mark(b.kind === 'question' ? `${b.text} → ${b.right}` : b.text)}</span>
              <span className="c">{b.skill ?? 'Loose'} · {b.from}</span>
            </button>
          ))}
        </div>
      ))}
    </div>
  )
}

export function MixMaker({ onMade, onCancel }: { onMade?: (id: string) => void; onCancel?: () => void }) {
  const [pick, setPick] = useState<BookId[]>([])
  return (
    <div className="nb-mix col" style={g(12)}>
      <span className="h3">One notebook across several</span>
      <span className="c">Pick two or more. It shows the same blocks, merged in syllabus order; nothing is copied.</span>
      <div className="row wrap" style={g(6)}>
        {BOOKS.map((b) => (
          <button key={b.id} className="chip" data-on={pick.includes(b.id) ? '' : undefined} onClick={() => setPick(pick.includes(b.id) ? pick.filter((x) => x !== b.id) : [...pick, b.id])}>{b.title}</button>
        ))}
      </div>
      <div className="row" style={g(8)}>
        <button className="btn pri sm" disabled={pick.length < 2} onClick={() => { const id = makeMix(pick); if (id) onMade?.(id) }}>Make the mix</button>
        {onCancel && <button className="btn txt" onClick={onCancel}>Cancel</button>}
      </div>
    </div>
  )
}

/** Saves that arrive from other places. Labelled as fixtures: in the app they come from the Board, deck, mocks and /btw. */
export function Tray() {
  const [open, setOpen] = useState(false)
  return (
    <div className="nb-tray" data-open={open ? '' : undefined}>
      <button className="nb-tray-btn" onClick={() => setOpen(!open)}>Fixture: save from elsewhere</button>
      {open && (
        <div className="col" style={g(4)}>
          <span className="c">Pretend you saved this in another place. Each files itself; the same one twice keeps one.</span>
          {INCOMING.map((x, i) => <button key={x.id} className="nb-tray-item" onClick={() => receive(i)}>{x.label}</button>)}
          <button className="nb-tray-item soft" onClick={reset}>Reset the notebook fixtures</button>
        </div>
      )}
    </div>
  )
}

export function ToastView() {
  const t = useToast()
  if (!t) return null
  return (
    <div className="nb-toast row" role="status" key={t.id}>
      <span className="grow">{t.msg}</span>
      {t.undo && <button className="btn txt" onClick={() => (t.undo!(), dismissToast())}>Undo</button>}
    </div>
  )
}

/** The frame every variant shares: the toast and the fixture tray. */
export const Chrome = () => <><ToastView /><Tray /></>

export const countLine = (s: NbState, b: Book) => {
  const f = filed(s, b)
  const due = f.sections.flatMap((x) => x.blocks).filter((x) => x.due).length
  return `${f.count} kept${due ? ` · ${due} mistake${due > 1 ? 's' : ''} coming back` : ''}`
}
export { cx }
