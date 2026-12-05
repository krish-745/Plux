'use client'
/**
 * The shelf (Notebook, PRD v2 §3.15 NB-03; the product lead's drawing, 4 Dec): books stand spine out on a board.
 * Hover or focus one and it slides forward and turns its cover to you, showing what's inside, while the books after
 * it step aside; leave and it turns back. Click opens it. The open book stays turned out, its cover a little ajar, so
 * the shelf always says which one you're reading.
 *
 * Each book is a box in CSS 3D: the spine is its front face, the cover is hinged on the spine's right edge and turned
 * back into the shelf. Turning the box -90° about that hinge brings the cover round to face you. Transform only, no
 * canvas, no GPU needed. Pure: data in, two callbacks out.
 */
import { useEffect, useRef, useState, type CSSProperties, type ReactNode } from 'react'
import Icon from '@/base/Icon'
import { GlassBadge } from '@/base/glass'
import { MasteryDot, type Mastery } from './Notebook'
import './shelf.css'

export type ShelfBook = {
  id: string
  title: string
  /** The small line under the title: a course code, "Goal" or "Mix". */
  code: string
  kind: 'course' | 'goal' | 'mix'
  /** Spine height in px. Real shelves are uneven; the default steps through a few heights by position. */
  height?: number
  /** Spine thickness in px; the default steps through a few by position. */
  thick?: number
  /** The cloth it's bound in, from the system palette. Goals default to pistachio, mixes to lavender, courses take turns. */
  tone?: ShelfTone
  /** Saved mistakes the deck brings back soon. */
  coming?: number
  /** Saves since the book was last opened. */
  fresh?: number
  /** What the cover shows when it turns: a few first lines, the engine's dots and one count line. */
  peek: { lines: { skill: string; text: string }[]; dots: Mastery[]; count: string }
}

export type ShelfTone = 'blue' | 'paper' | 'pistachio' | 'lavender' | 'marigold' | 'sand' | 'ink'
const HEIGHTS = [240, 254, 230, 248, 226, 238, 250]
const THICK = [40, 37, 43, 38, 42, 36, 41]
/* Courses take the card tints in turn (the same four as Today's cards); a goal is pistachio and a mix lavender. */
const COURSE_TONES: ShelfTone[] = ['blue', 'paper', 'lavender']
/** The cloth a book is bound in: its own, else by kind, else courses take turns by position. */
export const shelfTone = (b: ShelfBook, i: number): ShelfTone => b.tone ?? (b.kind === 'goal' ? 'pistachio' : b.kind === 'mix' ? 'lavender' : COURSE_TONES[i % COURSE_TONES.length]!)
/** How long the pointer rests on a spine before it turns. Sweeping across the shelf doesn't set every book spinning. */
const INTENT_MS = 70

export function Shelf({ books, open, onOpen, onFace, add, label = 'Your notebooks' }: {
  books: ShelfBook[]
  /** The book being read, if any: it stays turned out. */
  open?: string | null
  onOpen: (id: string) => void
  /** The book turned toward you right now (hover or focus), or null when none is. */
  onFace?: (id: string | null) => void
  /** One more spine at the end, for making a new book. */
  add?: { label: string; onClick: () => void }
  label?: string
}) {
  const [hover, setHover] = useState<string | null>(null)
  const timer = useRef<number | undefined>(undefined)
  const face = hover ?? open ?? null
  useEffect(() => onFace?.(hover), [hover, onFace])
  useEffect(() => () => window.clearTimeout(timer.current), [])
  const enter = (id: string) => {
    window.clearTimeout(timer.current)
    timer.current = window.setTimeout(() => setHover(id), hover ? 0 : INTENT_MS)
  }
  const leave = () => {
    window.clearTimeout(timer.current)
    setHover(null)
  }
  const thick = (b: ShelfBook, i: number) => b.thick ?? THICK[i % THICK.length]!
  const fi = books.findIndex((b) => b.id === face)
  /* The books after the turned one step aside by its cover less its own spine, so they need its thickness. */
  const row = fi >= 0 ? ({ '--face-spine': `${thick(books[fi]!, fi)}px` } as CSSProperties) : undefined
  return (
    <nav className="ds-shelf" aria-label={label} onPointerLeave={leave}>
      <div className="ds-shelf-row" style={row}>
        {books.map((b, i) => (
          <Book key={b.id} b={b} h={b.height ?? HEIGHTS[i % HEIGHTS.length]!} w={thick(b, i)} tone={shelfTone(b, i)} face={face === b.id} isOpen={open === b.id} onEnter={() => enter(b.id)} onOpen={() => onOpen(b.id)} onBlur={leave} />
        ))}
        {add && (
          /* A blank notebook lying on its side at the end of the shelf: pick it up to start a new one. */
          <button type="button" className="ds-shelf-add" onClick={add.onClick} onPointerEnter={leave}>
            <span className="ds-add-book">
              <Icon name="plus" size={14} />
              {add.label}
            </span>
          </button>
        )}
      </div>
      <div className="ds-shelf-board" aria-hidden="true" />
    </nav>
  )
}

function Book({ b, h, w, tone, face, isOpen, onEnter, onOpen, onBlur }: { b: ShelfBook; h: number; w: number; tone: ShelfTone; face: boolean; isOpen: boolean; onEnter: () => void; onOpen: () => void; onBlur: () => void }) {
  const said = [b.title, b.code, b.peek.count, b.fresh ? `${b.fresh} new` : ''].filter(Boolean).join(', ')
  return (
    <button
      type="button"
      className="ds-book"
      data-id={b.id}
      data-kind={b.kind}
      data-tone={tone}
      data-face={face ? '' : undefined}
      data-open={isOpen ? '' : undefined}
      aria-current={isOpen ? 'true' : undefined}
      aria-label={isOpen ? `${said}. Open now` : said}
      style={{ '--h': `${h}px`, '--spine': `${w}px` } as CSSProperties}
      onPointerEnter={onEnter}
      onFocus={onEnter}
      onBlur={onBlur}
      onClick={onOpen}
    >
      <span className="ds-book-3d" aria-hidden="true">
        <span className="ds-book-spine">
          {!!b.coming && <i className="ds-spine-due" title={`${b.coming} coming back`} />}
          <span className="ds-spine-title">{b.title}</span>
          <span className="ds-spine-label"><span className="ds-spine-code">{b.code}</span></span>
        </span>
        <span className="ds-book-page">
          <Writing b={b} />
        </span>
        <span className="ds-book-cover">
          <span className="ds-cover-front">
            <Cover b={b} />
          </span>
          <span className="ds-cover-inside">
            <span className="ds-inside-title">{b.title}</span>
            {[...new Set(b.peek.lines.map((l) => l.skill))].map((k) => <span key={k} className="ds-inside-skill">{k}</span>)}
            <i /><i /><i />
          </span>
        </span>
      </span>
      {!!b.fresh && <GlassBadge className="ds-book-new">{`${b.fresh} new`}</GlassBadge>}
    </button>
  )
}

/** The first page, seen when the book is open: its own lines in small type, here and there, with a rule or two between. */
function Writing({ b }: { b: ShelfBook }): ReactNode {
  if (!b.peek.lines.length) return [0, 1, 2, 3, 4, 5].map((i) => <i key={i} />)
  return b.peek.lines.slice(0, 3).map((l, i) => (
    <span key={i} className="ds-page-line">
      <b>{l.skill}</b>
      <span>{l.text}</span>
      {i === 0 && <i />}
    </span>
  ))
}

function Cover({ b }: { b: ShelfBook }): ReactNode {
  return (
    <>
      <span className="ds-cover-label">
        <span className="ds-cover-code">{b.code}</span>
        <span className="ds-cover-title">{b.title}</span>
      </span>
      <span className="ds-cover-peek">
        {b.peek.lines.length ? (
          b.peek.lines.slice(0, b.coming ? 1 : 2).map((l, i) => (
            <span key={i} className="ds-cover-line">
              <b>{l.skill}</b> {l.text}
            </span>
          ))
        ) : (
          <span className="ds-cover-line is-empty">Nothing kept yet</span>
        )}
      </span>
      <span className="ds-cover-foot">
        <span className="ds-cover-row">
          {b.peek.dots.length > 0 && (
            <span className="ds-cover-dots">
              {b.peek.dots.slice(0, 6).map((m, i) => <MasteryDot key={i} m={m} word={false} />)}
            </span>
          )}
          {b.peek.count && <span className="ds-cover-count">{b.peek.count}</span>}
        </span>
        {!!b.coming && <span className="ui-status ds-cover-due" data-state="needs">{b.coming} coming back</span>}
      </span>
    </>
  )
}

/**
 * One book standing alone, cover out: the book being read. A reading screen stands it at the head of the book's
 * contents, off the shelf, so the book you took down stays in view while you read. Square to you, its cover's left edge on
 * the part's left edge so it lines up with whatever sits under it. Not a control.
 */
export function ShelfBookStand({ b, i }: { b: ShelfBook; i: number }) {
  const noop = () => {}
  return (
    <div className="ds-shelf ds-shelf-one" aria-hidden="true">
      <div className="ds-shelf-row">
        <Book b={b} h={b.height ?? HEIGHTS[i % HEIGHTS.length]!} w={b.thick ?? THICK[i % THICK.length]!} tone={shelfTone(b, i)} face isOpen={false} onEnter={noop} onOpen={noop} onBlur={noop} />
      </div>
    </div>
  )
}
