'use client'
/**
 * Notebook's parts (PRD v2 §3.15 NB-01 to NB-09; R-178 to R-186). Blocks are drawn by code from typed data:
 * no HTML from a model, no links (R-179). Pure components with a state prop, for the Studio lab.
 */
import { useLayoutEffect, useRef, useState, type ReactNode } from 'react'
import { Popover, PopoverContent, PopoverTrigger } from '@ui-sdk/react/popover'
import { MascotIcon } from '@/base/Icon'
import { GlassBadge } from '@/base/glass'
import { cx } from '@/base/cx'
import { Book, Down, Lock, Undo } from './glyphs'
import './arena-notebook.css'
import { EmptyState } from '@/base/motion/EmptyState'
import NoteText from '@/base/NoteText'

/* ---------- Mastery dot: the engine's, never the notebook's (NB-06) ---------- */

export type Mastery = 'new' | 'practised' | 'shaky' | 'proven'
/** PRD v2's four proof words (MOD-08). The keys stay the engine's; only what the student reads changed. */
export const MASTERY_WORD: Record<Mastery, string> = { new: 'Not started', practised: 'In progress', shaky: 'Shaky', proven: 'Proven' }
/** `word={false}` draws the dot alone (a cover, a contents rail); the word stays as its label for screen readers. */
export function MasteryDot({ m, word = true }: { m: Mastery; word?: boolean }) {
  return (
    <span className={cx('an-mastery', `is-${m}`)} title={word ? undefined : `${MASTERY_WORD[m]}, from your checks`}>
      <i aria-hidden="true" />
      {word ? MASTERY_WORD[m] : <span className="sr-only">{MASTERY_WORD[m]}</span>}
    </span>
  )
}

/* ---------- Citation ---------- */

export type Source = { id: string; label: string; title: string; line: string }

export function Cite({ src, open }: { src: Source | null; open?: boolean }) {
  if (!src) return <span className="an-cite is-none">No class notes</span>
  return (
    <Popover defaultOpen={open}>
      <PopoverTrigger className="an-cite" aria-label={`Source: ${src.title}`}>
        <Book />
        {src.label}
      </PopoverTrigger>
      <PopoverContent className="ui-pop an-cite-pop" sideOffset={8}>
        <CiteCard src={src} />
      </PopoverContent>
    </Popover>
  )
}

/** The open citation, drawn on its own so the lab can show it without a click. */
export function CiteCard({ src, standalone }: { src: Source; standalone?: boolean }) {
  return (
    <div className={cx('an', standalone ? 'an-cite-card an-raised' : 'an-cite-card')} style={standalone ? undefined : { width: 'auto', padding: 0 }}>
      <span className="an-meta">{src.title}</span>
      <blockquote>{src.line}</blockquote>
      <button type="button" className="pill small ghosted" style={{ justifySelf: 'start' }}>
        Open the notes
      </button>
    </div>
  )
}

/** A sentence with its source: hovering the chip lights the sentence (pointer); the lab can pin it lit. */
export function Claim({ children, src, lit }: { children: ReactNode; src: Source | null; lit?: boolean }) {
  return (
    <span className={cx('an-claim', { 'is-lit': lit })}>
      {children} <Cite src={src} />
    </span>
  )
}

/* ---------- Blocks (NB-02) ---------- */

export type Author = 'you' | 'plux' | 'saved'
/** A scene's own check, asked after it draws again. Practice only: nothing it says counts as proof (NB-06). */
export type SceneCheck = { q: string; options: string[]; right: number }
export type Block =
  | { kind: 'text'; by: Author; text: ReactNode; from: string }
  | { kind: 'own'; text: string; from: string }
  /** `art` draws the saved scene again from its own id (`play` restarts its drawing); with it, the block offers "Draw it". */
  | { kind: 'scene'; title: string; from: string; replayable?: boolean; art?: (play: number) => ReactNode; check?: SceneCheck }
  /** With `options`, the answer stays hidden until the student tries again (think before reveal). `due`: when the deck brings it back. */
  | { kind: 'question'; q: string; yours: string; right: string; from: string; options?: string[]; answer?: number; due?: string }
  | { kind: 'citation'; line: string; from: string }
  /** A side answer (/btw) kept as a note. */
  | { kind: 'side'; text: ReactNode; from: string }

function By({ by }: { by: Author }) {
  if (by === 'plux') return <MascotIcon size={18} className="an-plux" />
  return (
    <span className={cx('an-block-by', by === 'you' ? 'is-you' : 'is-saved')} title={by === 'you' ? 'You wrote this' : 'Saved word for word'}>
      {by === 'you' ? 'Y' : '“'}
    </span>
  )
}

/** A small search tree, drawn by code: what a saved Board scene redraws as (the real one is the Board's component). */
export function TreeScene({ hot = 4 }: { hot?: number }) {
  const n: [number, number, number][] = [
    [110, 18, 8],
    [60, 58, 4],
    [160, 58, 12],
    [35, 100, 2],
    [85, 100, 6],
    [185, 100, 14]
  ]
  const e: [number, number][] = [
    [0, 1],
    [0, 2],
    [1, 3],
    [1, 4],
    [2, 5]
  ]
  return (
    <svg viewBox="0 0 220 120" aria-label="A binary search tree, 8 at the root">
      {e.map(([a, b]) => {
        const [x1, y1] = n[a] ?? [0, 0]
        const [x2, y2] = n[b] ?? [0, 0]
        return <line key={`${a}-${b}`} x1={x1} y1={y1} x2={x2} y2={y2} />
      })}
      {n.map(([x, y, v]) => (
        <g key={v}>
          <circle cx={x} cy={y} r="13" className={cx({ 'is-hot': v === hot })} />
          <text x={x} y={y}>
            {v}
          </text>
        </g>
      ))}
    </svg>
  )
}

/**
 * One block, any kind. `tag` sits before it (New), `meta` joins its source line (a citation chip, Remove), and
 * `after` hangs under it (Plux's diff for this block). `id` lets a contents rail or the log scroll to it.
 */
export function BlockView({ b, className, tag, meta, after, id }: { b: Block; className?: string; tag?: ReactNode; meta?: ReactNode; after?: ReactNode; id?: string }) {
  const author: Author = b.kind === 'text' ? b.by : b.kind === 'own' ? 'you' : 'saved'
  const live = (b.kind === 'question' && b.options) || (b.kind === 'scene' && b.art)
  return (
    <li id={id} className={cx('an-block', { 'is-own': b.kind === 'own' }, className)}>
      <By by={author} />
      <div className="an-block-body">
        {tag}
        {b.kind === 'text' && <p>{b.text}</p>}
        {b.kind === 'own' && <p>{b.text}</p>}
        {b.kind === 'side' && <p>{b.text}</p>}
        {b.kind === 'scene' && (b.art ? (
          <SceneAgain title={b.title} art={b.art} check={b.check} />
        ) : b.replayable ? (
          <p>{b.title}</p>
        ) : (
          <div className="an-scene an-sunk">
            <TreeScene />
          </div>
        ))}
        {b.kind === 'question' && (b.options ? (
          <Retry q={b.q} yours={b.yours} right={b.right} options={b.options} answer={b.answer} due={b.due} />
        ) : (
          <div className="an-q an-sunk">
            <p>{b.q}</p>
            <div className="an-q-ans">
              <span>
                You said <s>{b.yours}</s>
              </span>
              <span>
                Right: <b>{b.right}</b>
              </span>
            </div>
          </div>
        ))}
        {b.kind === 'citation' && <blockquote className="an-quote an-sunk"><NoteText text={b.line} /></blockquote>}
        <span className="an-block-meta">
          {b.kind === 'side' ? `Side answer · ${b.from}` : b.kind === 'citation' ? `Word for word · ${b.from}` : b.from}
          {b.kind === 'question' && !live && (
            <button type="button" className="pill small ghosted">
              Try again
            </button>
          )}
          {b.kind === 'scene' && !live && <span>· live drawing</span>}
          {meta}
        </span>
        {after}
      </div>
    </li>
  )
}

/** A saved mistake, tried again: the answer stays hidden until a pick, then both answers show. Practice only (NB-06). */
export function Retry({ q, yours, right, options, answer, due }: { q: string; yours: string; right: string; options: string[]; answer?: number; due?: string }) {
  const [trying, setTrying] = useState(false)
  const [pick, setPick] = useState<number | null>(null)
  return (
    <div className="an-q an-sunk">
      {due && <span className="ui-status an-q-due" data-state="needs">Comes back first · {due}</span>}
      <p>{q}</p>
      {pick === null ? (
        trying ? (
          <div className="an-q-opts" role="group" aria-label="Pick one">
            {options.map((o, i) => (
              <button key={o} type="button" className="pill small ghosted" onClick={() => setPick(i)}>
                {o}
              </button>
            ))}
          </div>
        ) : (
          <div className="an-q-opts">
            <button type="button" className="pill small" onClick={() => setTrying(true)}>
              Try it again
            </button>
            <span className="an-meta">The answer stays hidden till you pick</span>
          </div>
        )
      ) : (
        <div className="an-q-ans" role="status">
          <span>{pick === answer ? 'Right this time.' : <>You picked <s>{options[pick]}</s></>}</span>
          <span>
            Right: <b>{right}</b>
          </span>
          <span className="an-meta">Last time you said {yours}. Practice, so it isn’t counted.</span>
        </div>
      )}
    </div>
  )
}

/** A saved scene that draws again from its own id, then asks its own check (R-179). Practice only. */
export function SceneAgain({ title, art, check }: { title: string; art: (play: number) => ReactNode; check?: SceneCheck }) {
  const [play, setPlay] = useState(0)
  const [pick, setPick] = useState<number | null>(null)
  return (
    <div className="an-scene-again">
      <div className="an-scene-head">
        <b>{title}</b>
        <button type="button" className="pill small ghosted" onClick={() => (setPlay(play + 1), setPick(null))}>
          {play ? 'Draw it again' : 'Draw it'}
        </button>
      </div>
      {play > 0 && (
        <>
          <div className="an-scene an-sunk">{art(play)}</div>
          {check && (
            <div className="an-q-opts" role="group" aria-label={check.q}>
              <span className="an-scene-q">{check.q}</span>
              {check.options.map((o, i) => (
                <button key={o} type="button" className={cx('pill small ghosted', { picked: pick === i })} onClick={() => setPick(i)}>
                  {o}
                </button>
              ))}
              {pick !== null && <span className="an-meta" role="status">{pick === check.right ? 'Right.' : `Not quite: ${check.options[check.right]}.`} Practice, so it isn’t counted.</span>}
            </div>
          )}
        </>
      )}
    </div>
  )
}

export type Section = { skill: string; mastery: Mastery; blocks: Block[] }

export function NotebookPage({ course, unit, sections, loose }: { course: string; unit: string; sections: Section[]; loose?: Block[] }) {
  return (
    <article className="an an-page an-raised" aria-label={`${course} notebook`}>
      <header className="an-page-head">
        <div>
          <p className="an-eyebrow">{course}</p>
          <h3>{unit}</h3>
        </div>
        <span className="an-meta">Sorted by syllabus</span>
      </header>
      {sections.map((s) => (
        <section key={s.skill} aria-label={s.skill}>
          <h4 className="an-skill">
            {s.skill} <MasteryDot m={s.mastery} />
          </h4>
          <ul className="an-blocks" style={{ marginTop: 14 }}>
            {s.blocks.map((b, i) => (
              <BlockView key={i} b={b} />
            ))}
          </ul>
        </section>
      ))}
      {loose && loose.length > 0 && (
        <section className="an-loose" aria-label="Loose">
          <div className="an-loose-head">
            <b>Loose · {loose.length}</b>
            <span className="an-meta">No skill yet. Plux will suggest a home</span>
          </div>
          <ul className="an-blocks">
            {loose.map((b, i) => (
              <BlockView key={i} b={b} />
            ))}
          </ul>
        </section>
      )}
    </article>
  )
}

/* ---------- Plux's edit as a diff (NB-05, R-182) ---------- */

/** A mark covers the words only: the spaces around a change sit outside its highlight. */
function Edge({ t, as: Tag }: { t: string; as: 'ins' | 'del' }) {
  const m = /^(\s*)([\s\S]*?)(\s*)$/.exec(t)
  return (
    <>
      {m?.[1]}
      <Tag>{m?.[2]}</Tag>
      {m?.[3]}
    </>
  )
}
const Ins = ({ t }: { t: string }) => <Edge t={t} as="ins" />
const Del = ({ t }: { t: string }) => <Edge t={t} as="del" />

export type DiffView = 'inline' | 'split' | 'margin'
export type DiffState = 'proposed' | 'accepted' | 'declined' | 'editing'
export type Piece = { t: string; op?: 'add' | 'cut' }

export function DiffProposal({ title, pieces, view = 'margin', state = 'proposed', ownBlock, when = 'Just now', version = 7, onAccept, onDecline, onEdit, onCancel, onUndo }: {
  title: string
  pieces: Piece[]
  view?: DiffView
  state?: DiffState
  ownBlock?: boolean
  when?: string
  onAccept?: () => void
  onDecline?: () => void
  onEdit?: () => void
  onCancel?: () => void
  onUndo?: () => void
  version?: number
}) {
  const [parked, setParked] = useState<number[]>([])
  if (state === 'accepted' || state === 'declined') {
    return (
      <div className="an an-diff is-done an-raised" role="status">
        <MascotIcon size={20} className="an-plux" />
        <b>{state === 'accepted' ? `Accepted. Saved as version ${version}` : 'Declined. Nothing changed'}</b>
        {state === 'accepted' && (
          <button type="button" className="pill small ghosted" onClick={onUndo}>
            <Undo /> Undo
          </button>
        )}
      </div>
    )
  }
  const after = pieces.filter((p) => p.op !== 'cut').map((p) => p.t).join('')
  const before = pieces.filter((p) => p.op !== 'add').map((p) => p.t).join('')
  const adds = pieces.filter((p) => p.op === 'add').length
  const cuts = pieces.filter((p, i) => p.op === 'cut' && !parked.includes(i)).length
  return (
    <section className="an an-diff an-raised" aria-label={`Proposal: ${title}`}>
      <header className="an-diff-head">
        <MascotIcon size={22} className="an-plux" />
        <b>{title}</b>
        <span className="an-meta">
          {adds} added · {cuts} cut
        </span>
      </header>
      {ownBlock && (
        <div className="an-diff-own an-quiet">
          <Lock /> This changes words you wrote. Nothing moves without your yes.
        </div>
      )}
      {state === 'editing' ? (
        <textarea className="ui-textarea" aria-label="Edit Plux's version" defaultValue={after} />
      ) : view === 'split' ? (
        <div className="an-diff-split">
          <div className="an-sunk">
            <span className="an-eyebrow">Now</span>
            <p className="an-diff-text">
              {pieces.map((p, i) => (p.op === 'add' ? null : p.op === 'cut' ? <Del key={i} t={p.t} /> : <span key={i}>{p.t}</span>))}
            </p>
          </div>
          <div className="an-sunk">
            <span className="an-eyebrow">Plux’s version</span>
            <p className="an-diff-text">
              {pieces.map((p, i) => (p.op === 'cut' ? null : p.op === 'add' ? <Ins key={i} t={p.t} /> : <span key={i}>{p.t}</span>))}
            </p>
          </div>
        </div>
      ) : view === 'margin' ? (
        <div className="an-diff-margin">
          <p className="an-diff-text">
            {pieces.map((p, i) => (p.op === 'cut' ? (parked.includes(i) ? <span key={i}>{p.t}</span> : null) : p.op === 'add' ? <Ins key={i} t={p.t} /> : <span key={i}>{p.t}</span>))}
          </p>
          <aside aria-label="Cut, waiting in the margin">
            <span className="an-eyebrow">Cut</span>
            {pieces.map((p, i) =>
              p.op === 'cut' && !parked.includes(i) ? (
                <div key={i} className="an-parked an-quiet">
                  {p.t.trim()}
                  <button type="button" className="pill small ghosted" onClick={() => setParked((x) => [...x, i])}>
                    Put back
                  </button>
                </div>
              ) : null
            )}
          </aside>
        </div>
      ) : (
        <p className="an-diff-text">
          {pieces.map((p, i) => (p.op === 'add' ? <Ins key={i} t={p.t} /> : p.op === 'cut' ? <Del key={i} t={p.t} /> : <span key={i}>{p.t}</span>))}
        </p>
      )}
      <footer className="an-diff-foot">
        <button type="button" className="pill small accent" onClick={onAccept}>
          {state === 'editing' ? 'Save mine' : 'Accept'}
        </button>
        {state !== 'editing' && (
          <button type="button" className="pill small ghosted" onClick={onEdit}>
            Edit
          </button>
        )}
        <button type="button" className="pill small ghosted" onClick={state === 'editing' ? onCancel : onDecline}>
          {state === 'editing' ? 'Cancel' : 'Decline'}
        </button>
        <span className="an-meta" title={before}>
          {when}
        </span>
      </footer>
    </section>
  )
}

/* ---------- Version history ---------- */

export type Version = { n: number; what: string; who: 'you' | 'plux' | 'saved'; when: string }

/** Restoring makes a new version on top; nothing is lost. */
export function VersionHistory({ versions, picked, onRestore }: { versions: Version[]; picked?: number; onRestore?: (n: number) => void }) {
  if (!versions.length) {
    return (
      <EmptyState scene="list" size="inline">
        No versions yet. Each save or edit adds one here, and Restore brings it back.
      </EmptyState>
    )
  }
  return (
    <ol className="an an-history" aria-label="Version history">
      {versions.map((v, i) => (
        <li key={v.n} className={cx('an-ver', { 'is-now': i === 0, 'is-plux': v.who === 'plux', 'is-picked': picked === v.n })}>
          <i aria-hidden="true">{v.who === 'plux' && <MascotIcon size={12} />}</i>
          <div>
            <b>{v.what}</b>
            <small>
              v{v.n} · {v.who === 'plux' ? 'Plux, accepted by you' : v.who === 'saved' ? 'Saved' : 'You'} · {v.when}
            </small>
          </div>
          {i === 0 ? (
            <span className="an-meta">Now</span>
          ) : (
            <button type="button" className="pill small" onClick={() => onRestore?.(v.n)}>
              Restore
            </button>
          )}
        </li>
      ))}
    </ol>
  )
}

/* ---------- Cheat sheet (NB-08): one page, laid out by code, downloaded locally ---------- */

/** One line of the page: a weak skill, how often papers ask it, and the student's own key line on it. */
export type SheetSection = { skill: string; line: ReactNode; asked?: number }

export function CheatSheet({ course, exam, onDownload, sections, misses }: {
  course: string
  exam: string
  onDownload?: () => void
  /** The student's own page. Left out, the lab's sample page shows. */
  sections?: SheetSection[]
  misses?: { q: string; right: string }[]
}) {
  return (
    <div className="an an-sheet-wrap">
      <div className="an-sheet" role="img" aria-label={`One-page cheat sheet for ${course}, ${exam}`}>
        <h4>
          {course} · {exam}
        </h4>
        <p className="an-sheet-sub">Your weak spots first, then what past papers ask</p>
        {sections && !sections.length && !misses?.length ? (
          <EmptyState scene="clear" size="inline">Nothing to catch: every skill here is proven. Past papers still count.</EmptyState>
        ) : sections ? (
          <div className="an-sheet-cols">
            {sections.map((s) => (
              <section key={s.skill}>
                <b>{s.skill}</b>
                <p>
                  {s.line}
                  {s.asked ? <> Asked <em>{s.asked}×</em>.</> : null}
                </p>
              </section>
            ))}
            {misses && misses.length > 0 && (
              <section className="an-sheet-misses">
                <b>Your mistakes</b>
                {misses.map((m) => (
                  <p key={m.q}>
                    {m.q} <em>{m.right}</em>
                  </p>
                ))}
              </section>
            )}
          </div>
        ) : (
        <div className="an-sheet-cols">
          <section>
            <b>AVL rotations</b>
            <p>
              Left-left: <em>rotate right</em> at the first unbalanced node. Missed twice.
            </p>
            <svg viewBox="0 0 80 34" aria-hidden="true">
              <line x1="40" y1="7" x2="22" y2="26" />
              <line x1="40" y1="7" x2="58" y2="26" />
              <circle cx="40" cy="7" r="5" />
              <circle cx="22" cy="26" r="5" />
              <circle cx="58" cy="26" r="5" />
            </svg>
          </section>
          <section>
            <b>Heaps</b>
            <p>
              Build is <em>O(n)</em>, not n log n. Asked in 4 of 6 papers.
            </p>
          </section>
          <section>
            <b>BST delete</b>
            <p>Two children: swap with the in-order successor, then delete that.</p>
          </section>
          <section>
            <b>Hashing</b>
            <p>
              Load factor above <em>0.7</em>: resize. Past paper, 2025.
            </p>
          </section>
          <section>
            <b>Traversals</b>
            <p>In-order of a BST is sorted. Pre-order copies the tree.</p>
          </section>
          <section>
            <b>Tries</b>
            <p>Prefix search in O(length). Asked once.</p>
          </section>
        </div>
        )}
      </div>
      <div className="an-sheet-side">
        <p>One page from your own notes and past papers. It downloads to this computer and goes nowhere else.</p>
        <button type="button" className="pill small" onClick={onDownload} style={{ justifySelf: 'start' }}>
          <Down /> Download page
        </button>
      </div>
    </div>
  )
}

/* ---------- Empty, and closed during a check (NB-06) ---------- */

/** `action` replaces the default "Open a lesson" (a book can offer Make me notes instead). `failed`: the notebook didn't load, with
 *  Try again; `nomatch`: a Find with no hits, with Clear. */
export function NotebookEmpty({ state = 'empty', onOpen, action, onRetry, onClear, query, book, reason }: {
  state?: 'empty' | 'closed' | 'failed' | 'nomatch'
  onOpen?: () => void
  action?: ReactNode
  onRetry?: () => void
  onClear?: () => void
  query?: string
  book?: string
  reason?: string
}) {
  if (state === 'closed') {
    return (
      <EmptyState scene="lock" title="Closed during the check" live>
        Your notes open again when it ends.
      </EmptyState>
    )
  }
  if (state === 'failed') {
    return (
      <EmptyState scene="offline" title={reason ?? 'Your notebook didn’t load'} live action={<button type="button" className="pill small" onClick={onRetry}>Try again</button>}>
        Nothing can be saved until it loads.
      </EmptyState>
    )
  }
  if (state === 'nomatch') {
    return (
      <EmptyState scene="search" title={`Nothing matched “${query ?? ''}”`} live action={<button type="button" className="pill small" onClick={onClear}>Clear</button>}>
        Find reads {book ? `${book}, ` : ''}your notes only.
      </EmptyState>
    )
  }
  return (
    <EmptyState
      scene="tray"
      title="Nothing saved yet"
      action={
        action ?? (
          <button type="button" className="pill small" onClick={onOpen}>
            Open a lesson
          </button>
        )
      }
    >
      Save a line from any lesson and it files itself here.
    </EmptyState>
  )
}

/* ---------- The log: everything kept, newest first, by day (NB-01) ---------- */

export type LogItem = {
  id: string
  /** What kind of thing it is, in a word: Mistake, Line, Scene, Your words, Quote, Side answer. */
  kind: string
  text: string
  /** Its skill and book, e.g. "BST delete · Data Structures". */
  where: string
  /** The day heading it falls under: Today, Earlier this week, … */
  day: string
  /** A mistake reads at full strength; the rest are quieter. */
  loud?: boolean
  /** Not in the book being looked at (the shelf's hover lights one book's part). */
  dim?: boolean
  fresh?: boolean
}

/** A row's whole width is its button; hover fills it, no hairlines between rows. */
export function NotebookLog({ items, onOpen, label = 'Everything you kept' }: { items: LogItem[]; onOpen: (id: string) => void; label?: string }) {
  let day = ''
  return (
    <ol className="an an-log" aria-label={label}>
      {items.flatMap((it) => {
        const head = it.day !== day ? ((day = it.day), <li key={`d-${it.day}`} className="an-log-day">{it.day}</li>) : null
        return [
          head,
          <li key={it.id}>
            <button type="button" className={cx('an-log-row', { 'is-dim': it.dim, 'is-loud': it.loud })} onClick={() => onOpen(it.id)}>
              <span className="an-log-kind">{it.kind}</span>
              <span className="an-log-text">
                {it.text}
                {it.fresh && <GlassBadge className="an-log-new">New</GlassBadge>}
              </span>
              <span className="an-log-where">{it.where}</span>
            </button>
          </li>
        ]
      })}
    </ol>
  )
}

/* ---------- Contents: a book's skills in its order, each with the engine's dot and a count ---------- */

export type ContentsItem = { id: string; skill: string; m?: Mastery; n: number }

export function NotebookContents({ items, onJump, current, label = 'Contents' }: { items: ContentsItem[]; onJump: (id: string) => void; current?: string; label?: string }) {
  /* A rail down the left edge. Its marker rests on the section you're reading and slides to whichever row you point at. */
  const nav = useRef<HTMLElement>(null)
  const [point, setPoint] = useState<string | null>(null)
  const [bar, setBar] = useState<{ y: number; h: number } | null>(null)
  const at = point ?? current ?? null
  useLayoutEffect(() => {
    const row = at ? nav.current?.querySelector<HTMLElement>(`[data-id="${CSS.escape(at)}"]`) : null
    setBar(row ? { y: row.offsetTop, h: row.offsetHeight } : null)
  }, [at, items])
  return (
    <nav ref={nav} className="an an-toc" aria-label={label} onPointerLeave={() => setPoint(null)}>
      <span className="an-toc-track" aria-hidden="true">
        <i className={cx('an-toc-bar', { 'is-point': !!point && point !== current })} style={bar ? { transform: `translateY(${bar.y}px)`, height: bar.h } : { opacity: 0 }} />
      </span>
      {items.map((x) => (
        <button
          key={x.id}
          type="button"
          data-id={x.id}
          className={cx('an-toc-row', { 'is-on': current === x.id })}
          aria-current={current === x.id ? 'location' : undefined}
          disabled={!x.n}
          onPointerEnter={() => setPoint(x.n ? x.id : null)}
          onFocus={() => setPoint(x.id)}
          onBlur={() => setPoint(null)}
          onClick={() => onJump(x.id)}
        >
          {x.m ? <MasteryDot m={x.m} word={false} /> : <i className="an-toc-none" aria-hidden="true" />}
          <span className="an-toc-skill">{x.skill}</span>
          <span className="an-toc-n">{x.n || <span className="sr-only">nothing yet</span>}</span>
        </button>
      ))}
    </nav>
  )
}

/* ---------- Make me notes (NB-09): one proposal, weak skills first, every line cited ---------- */

export type DraftPart = { skill: string; m: Mastery; saved: number; lines: { text: string; src: Source | null }[] }

export function DraftNotes({ title, parts, onAccept, onDecline }: { title: string; parts: DraftPart[]; onAccept?: () => void; onDecline?: () => void }) {
  return (
    <section className="an an-draft an-raised" aria-label={`Draft: ${title}`}>
      <header className="an-diff-head">
        <MascotIcon size={22} className="an-plux" />
        <b>{title}</b>
        <span className="an-meta">Nothing is added till you accept</span>
      </header>
      <ol className="an-draft-parts">
        {parts.map((p) => (
          <li key={p.skill}>
            <h4 className="an-skill">
              {p.skill} <MasteryDot m={p.m} />
              {p.saved > 0 && <span className="an-meta">{p.saved} of your saves already here</span>}
            </h4>
            {p.lines.length ? (
              p.lines.map((l) => (
                <div key={l.text} className="an-draft-line an-claim">
                  <NoteText text={l.text} />
                  <Cite src={l.src} />
                </div>
              ))
            ) : (
              <p className="an-meta">No class notes on {p.skill} yet, so this stays empty rather than made up.</p>
            )}
          </li>
        ))}
      </ol>
      <footer className="an-diff-foot">
        <button type="button" className="pill small accent" onClick={onAccept}>
          Accept and file
        </button>
        <button type="button" className="pill small ghosted" onClick={onDecline}>
          Decline
        </button>
      </footer>
    </section>
  )
}
