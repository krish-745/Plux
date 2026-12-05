/**
 * The Notebook side pane (NAV-05, PRD v2 3.15): the relevant course book beside the Board, a dock turn or an Arena result,
 * read-only here (open the Notebook to edit). It is the side sheet's look on the glass kit's tokens, not modal, so the dock
 * stays usable beside it: with the pane open, a dock request ("make the trees part shorter") makes the one proposal here too.
 * While a check, rapid fire or a timed mock runs it shows the design system's closed state, and the buttons are off.
 */
import '@/base/sheet.css'
import './pane.css'
import { useEffect, useState } from 'react'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { BlockView, Cite, MasteryDot, NotebookEmpty } from '@/base/ds/Notebook'
import { EmptyState } from '@/base/motion/EmptyState'
import { useNotebookLocked } from '@/mvp/notebook-lock'
import { masteryOf, type Book } from './data'
import { ProposalCard, Solution, dueLabel, src, toBlock } from './parts'
import { closePane, togglePane, usePane } from './paneState'
import { filed, hydrate, inBook, setOpenBook, shelfBooks, useNb, type NbState } from './store'
import { unitsOf } from './units'
import { watchDock } from './dock-watch'

/** The book that holds this skill, else the course whose syllabus has it, else none (the first book then stands in). */
export function bookFor(s: NbState, shelf: Book[], skill: string | null): Book | undefined {
  if (!skill) return undefined
  return shelf.find((b) => inBook(s, b).some((x) => x.skill === skill)) ?? shelf.find((b) => b.kind === 'course' && b.order.includes(skill))
}

export function NotebookPane() {
  const p = usePane()
  const s = useNb()
  const locked = useNotebookLocked()
  const [pick, setPick] = useState<string | null>(null)
  /* the dock reaches the Notebook from any page this is mounted on */
  useEffect(() => watchDock(), [])
  useEffect(() => {
    if (p.open && s.status === 'loading') void hydrate()
  }, [p.open, s.status])
  useEffect(() => {
    if (!p.open) setPick(null)
  }, [p.open])
  useEffect(() => {
    if (!p.open) return
    const k = (e: KeyboardEvent) => e.key === 'Escape' && closePane()
    addEventListener('keydown', k)
    return () => removeEventListener('keydown', k)
  }, [p.open])
  const shelf = shelfBooks(s)
  const book = shelf.find((b) => b.id === pick) ?? bookFor(s, shelf, p.skill) ?? shelf[0] ?? null
  const bookId = book?.id
  /* a dock request edits the notebook that is open, and the pane counts */
  useEffect(() => {
    if (!p.open || locked || !bookId) return
    setOpenBook(bookId)
    return () => setOpenBook(null)
  }, [p.open, locked, bookId])
  if (!p.open) return null
  return (
    <aside className="ui-sheet nbp-pane" aria-label="Notebook">
      <header className="ui-sheet-head">
        <span className="ui-sheet-ic" aria-hidden="true"><Icon name="notes" size={18} /></span>
        <h2 className="ui-sheet-title">{locked || !book ? 'Notebook' : book.title}</h2>
        <button type="button" className="ui-sheet-x" aria-label="Close the notebook" onClick={closePane}><Icon name="close" size={18} /></button>
      </header>
      <div className="ui-sheet-body">
        {locked ? (
          <NotebookEmpty state="closed" />
        ) : s.status === 'loading' ? (
          <p className="nbp-none" role="status">Opening your notebook</p>
        ) : s.status === 'failed' ? (
          <NotebookEmpty state="failed" reason={s.error} onRetry={() => void hydrate()} />
        ) : !book ? (
          <EmptyState scene="tray" title="Nothing saved yet">
            Save a line, a scene or a mistake and it files itself here. Each has a Save button where it shows up.
          </EmptyState>
        ) : (
          <>
            {shelf.length > 1 && (
              <div className="nbp-books" role="group" aria-label="Books">
                {shelf.map((b) => (
                  <button key={b.id} type="button" aria-pressed={b.id === book.id} className={cx('pill small ghosted', { picked: b.id === book.id })} onClick={() => setPick(b.id)}>{b.title}</button>
                ))}
              </div>
            )}
            {s.proposal && s.proposal.book === book.id && <ProposalCard p={s.proposal} />}
            <PaneBook book={book} />
          </>
        )}
      </div>
      <footer className="ui-sheet-foot">
        <a className="pill small ghosted" href="/riffs/notebook/v2">Open the Notebook</a>
      </footer>
    </aside>
  )
}

/** One book's blocks, unit by unit then skill by skill, as the page draws them. */
function PaneBook({ book }: { book: Book }) {
  const s = useNb()
  const f = filed(s, book)
  if (f.count === 0) {
    return (
      <EmptyState scene="tray" title={`Nothing in ${book.title} yet`}>
        Save a line or a scene from the Board, a mistake from a check, or an answer from the dock. Each has a Save button where it shows up.
      </EmptyState>
    )
  }
  const kept = f.sections.filter((x) => x.blocks.length)
  const one = (b: (typeof f.loose)[number]) => (
    <BlockView
      key={b.id}
      id={`pane-${b.id}`}
      b={toBlock(b, dueLabel(s, b))}
      after={b.kind === 'question' && b.solution ? <Solution text={b.solution} /> : undefined}
      meta={(b.cites?.length ? b.cites : b.cite ? [b.cite] : []).map((id) => <Cite key={id} src={src(id) ?? { id, label: 'Class notes', title: 'Class notes', line: b.text }} />)}
    />
  )
  return (
    <article className="an an-read" aria-label={`${book.title} pages`}>
      {unitsOf(book, kept).map((g) => (
        <div key={g.unit ?? 'all'}>
          {g.unit && <h3 className="nbp-unit">{g.unit}</h3>}
          {g.sections.map((x) => (
            <section key={x.skill} aria-label={x.skill}>
              <h4 className="nbp-skill">{x.skill} <MasteryDot m={masteryOf(x.skill)} /></h4>
              <ul className="an-blocks">{x.blocks.map(one)}</ul>
            </section>
          ))}
        </div>
      ))}
      {f.loose.length > 0 && (
        <section aria-label="Loose">
          <h4 className="nbp-skill">Loose</h4>
          <ul className="an-blocks">{f.loose.map(one)}</ul>
        </section>
      )}
    </article>
  )
}

/** The open button: on the Board, beside the dock and on Arena results. Off while the Notebook is closed for a check. */
export function NotebookPaneButton({ skill, className, label = 'Notebook', bare }: { skill?: string | null; className?: string; label?: string; bare?: boolean }) {
  const p = usePane()
  const locked = useNotebookLocked()
  const why = locked ? 'Closed during the check' : p.open ? 'Close your notebook' : 'Open your notebook'
  return (
    <button type="button" className={className ?? 'pill small ghosted'} aria-pressed={p.open} aria-label={bare ? label : undefined} title={why} disabled={locked} onClick={() => togglePane(skill)}>
      <Icon name="notes" size={bare ? 20 : 16} />
      {!bare && ` ${label}`}
    </button>
  )
}
