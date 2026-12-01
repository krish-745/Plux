'use client'
/**
 * Notebook's parts (PRD v2 §3.15 NB-01 to NB-09; R-178 to R-186). Blocks are drawn by code from typed data:
 * no HTML from a model, no links (R-179). Pure components with a state prop, for the Studio lab.
 */
import { useState, type ReactNode } from 'react'
import { Popover, PopoverContent, PopoverTrigger } from '@ui-sdk/react/popover'
import { MascotIcon } from '@/base/Icon'
import { cx } from '@/base/cx'
import { Book, Down, Lock, Undo } from './glyphs'
import './arena-notebook.css'

/* ---------- Mastery dot: the engine's, never the notebook's (NB-06) ---------- */

export type Mastery = 'new' | 'practised' | 'shaky' | 'proven'
/** PRD v2's four proof words (MOD-08). The keys stay the engine's; only what the student reads changed. */
export const MASTERY_WORD: Record<Mastery, string> = { new: 'Not started', practised: 'In progress', shaky: 'Shaky', proven: 'Proven' }
export function MasteryDot({ m }: { m: Mastery }) {
  return (
    <span className={cx('an-mastery', `is-${m}`)}>
      <i aria-hidden="true" />
      {MASTERY_WORD[m]}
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
export type Block =
  | { kind: 'text'; by: Author; text: ReactNode; from: string }
  | { kind: 'own'; text: string; from: string }
  | { kind: 'scene'; title: string; from: string; replayable?: boolean }
  | { kind: 'question'; q: string; yours: string; right: string; from: string }
  | { kind: 'citation'; line: string; from: string }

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

export function BlockView({ b, className, tag }: { b: Block; className?: string; tag?: ReactNode }) {
  const author: Author = b.kind === 'text' ? b.by : b.kind === 'own' ? 'you' : 'saved'
  return (
    <li className={cx('an-block', { 'is-own': b.kind === 'own' }, className)}>
      {tag}
      <By by={author} />
      <div className="an-block-body">
        {b.kind === 'text' && <p>{b.text}</p>}
        {b.kind === 'own' && <p>{b.text}</p>}
        {b.kind === 'scene' && (b.replayable ? (
          <p>{b.title}</p>
        ) : (
          <div className="an-scene an-sunk">
            <TreeScene />
          </div>
        ))}
        {b.kind === 'question' && (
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
        )}
        {b.kind === 'citation' && <blockquote className="an-quote an-sunk">{b.line}</blockquote>}
        <span className="an-block-meta">
          {b.from}
          {b.kind === 'question' && (
            <button type="button" className="pill small ghosted">
              Try again
            </button>
          )}
          {b.kind === 'scene' && <span>· live drawing</span>}
        </span>
      </div>
    </li>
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

export type Version = { n: number; what: string; who: 'you' | 'plux'; when: string }

export function VersionHistory({ versions, picked }: { versions: Version[]; picked?: number }) {
  return (
    <ol className="an an-history" aria-label="Version history">
      {versions.map((v, i) => (
        <li key={v.n} className={cx('an-ver', { 'is-now': i === 0, 'is-plux': v.who === 'plux', 'is-picked': picked === v.n })}>
          <i aria-hidden="true">{v.who === 'plux' && <MascotIcon size={12} />}</i>
          <div>
            <b>{v.what}</b>
            <small>
              v{v.n} · {v.who === 'plux' ? 'Plux, accepted by you' : 'You'} · {v.when}
            </small>
          </div>
          {i === 0 ? (
            <span className="an-meta">Now</span>
          ) : (
            <button type="button" className="pill small">
              Restore
            </button>
          )}
        </li>
      ))}
    </ol>
  )
}

/* ---------- Cheat sheet (NB-08): one page, laid out by code, downloaded locally ---------- */

export function CheatSheet({ course, exam, onDownload }: { course: string; exam: string; onDownload?: () => void }) {
  return (
    <div className="an an-sheet-wrap">
      <div className="an-sheet" role="img" aria-label={`One-page cheat sheet for ${course}, ${exam}`}>
        <h4>
          {course} · {exam}
        </h4>
        <p className="an-sheet-sub">Your weak spots first, then what past papers ask</p>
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

export function NotebookEmpty({ state = 'empty', onOpen }: { state?: 'empty' | 'closed'; onOpen?: () => void }) {
  if (state === 'closed') {
    return (
      <div className="an an-empty an-quiet" role="status">
        <svg viewBox="0 0 96 72" aria-hidden="true">
          <rect x="30" y="20" width="36" height="44" rx="5" />
          <path d="M40 20v-4a8 8 0 0 1 16 0v4M48 38v8" />
        </svg>
        <b>Closed during the check</b>
        <p>Your notes open again when it ends.</p>
      </div>
    )
  }
  return (
    <div className="an an-empty an-quiet" data-enter>
      <svg viewBox="0 0 96 72" aria-hidden="true">
        <path d="M14 58h68" />
        <rect x="22" y="36" width="52" height="22" rx="4" />
        <rect className="is-card is-drop" x="34" y="12" width="28" height="20" rx="4" />
      </svg>
      <b>Nothing saved yet</b>
      <p>Save a line from any lesson and it files itself here.</p>
      <button type="button" className="pill small" onClick={onOpen}>
        Open a lesson
      </button>
    </div>
  )
}
