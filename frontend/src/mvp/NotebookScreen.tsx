'use client'
/**
 * Notebook (#notebook): keep what I learnt (PRD v2 §3.14, §3.15). A shelf of notebooks on the left (course, goal, mix,
 * NB-03), the open notebook as a document in the middle, filed by code under each skill in syllabus order with the
 * engine's mastery dot (NB-06). Plux's edit waits as a diff beside the block it changes (NB-05); nothing moves without
 * Accept. Views: the page, its history, and the one-page cheat sheet (NB-08).
 *   #notebook/<id>            a notebook (ds, algo, goal, mix)
 *   #notebook/<id>/history    its versions
 *   #notebook/<id>/sheet      the one page for end-sems
 */
import { useEffect, useState, type ReactNode } from 'react'
import { BlockView, CheatSheet, Claim, DiffProposal, MasteryDot, NotebookEmpty, VersionHistory, type Block } from '@/base/ds/Notebook'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { MascotIcon } from '@/base/Icon'
import { MASTERY, NOTEBOOKS, SOURCES, SYLLABUS, accept, after, decline, file, makeNotes, notebook, notes, restore, undo, type NbBlock } from './notebook'
import { LiveScene, NotesDraft } from './NotebookMore'
import './places.css'

/** The goal's route puts hashing first: an OA asks it most (sample order). */
const ROUTE = ['Hashing', 'Heaps', 'AVL rotations', 'BST delete', 'Traversals']

function useParts() {
  const read = () => location.hash.slice(1).split('/').slice(1)
  const [p, setP] = useState(read)
  useEffect(() => {
    const on = () => setP(read())
    window.addEventListener('hashchange', on)
    return () => window.removeEventListener('hashchange', on)
  }, [])
  return p
}

/** The store's block, drawn by the design system's block (no HTML from a model, NB-02). */
function toBlock(b: NbBlock): Block {
  const src = b.cite ? SOURCES[b.cite] ?? null : null
  if (b.kind === 'question') return { kind: 'question', q: b.text, yours: b.yours ?? '', right: b.right ?? '', from: b.from }
  if (b.kind === 'scene') return { kind: 'scene', title: b.text, from: b.from, replayable: !!b.card }
  if (b.kind === 'citation') return { kind: 'citation', line: b.text, from: b.from }
  if (b.kind === 'own') return { kind: 'own', text: b.text, from: b.from }
  const text: ReactNode = src ? <Claim src={src}>{b.text}</Claim> : b.text
  return { kind: 'text', by: b.by, text, from: b.from }
}

export default function NotebookScreen() {
  useTrack(notebook, notes)
  const [id = 'ds', view = 'page'] = useParts()
  const nb = NOTEBOOKS.find((n) => n.id === id) ?? NOTEBOOKS[0]!
  const empty = nb.id === 'algo'
  const order = nb.kind === 'goal' ? ROUTE : SYLLABUS
  const { sections, loose } = file(notebook.blocks, order)
  const p = notebook.proposal
  const fresh = notebook.blocks.filter((b) => b.fresh).length
  const count = (n: (typeof NOTEBOOKS)[number]) => (n.id === 'algo' ? 0 : n.id === 'goal' ? notebook.blocks.filter((b) => b.skill && ROUTE.includes(b.skill)).length : notebook.blocks.length)
  const base = `#notebook/${nb.id}`
  const [editing, setEditing] = useState(false)

  const proposal = (
    <DiffProposal
      title={p.title}
      pieces={p.pieces}
      view="margin"
      state={editing ? 'editing' : p.state === 'editing' ? 'proposed' : p.state}
      when={p.why}
      version={notebook.versions[0]?.n ?? 7}
      onAccept={() => {
        if (editing) {
          const t = document.querySelector<HTMLTextAreaElement>('.mv-nb .an-diff textarea')?.value
          accept(t && t.trim() && t.trim() !== after(p.pieces).trim() ? t.trim() : undefined)
          setEditing(false)
        } else accept()
      }}
      onDecline={decline}
      onEdit={() => setEditing(true)}
      onCancel={() => setEditing(false)}
      onUndo={undo}
    />
  )

  return (
    <main className="scene mv-place mv-nb">
      <nav className="mv-shelf" aria-label="Notebooks">
        {NOTEBOOKS.map((n) => (
          <a key={n.id} href={`#notebook/${n.id}`} className={cx('mv-spine', `is-${n.kind}`, { on: n.id === nb.id })} aria-current={n.id === nb.id ? 'page' : undefined}>
            <i aria-hidden="true" />
            <span>
              <b>{n.title}</b>
              <small>{n.kind === 'course' ? 'Course' : n.kind === 'goal' ? 'Goal' : 'Mix'} · {count(n) ? `${count(n)} blocks` : 'empty'}</small>
            </span>
          </a>
        ))}
        <p className="mv-shelf-tip">
          Ask in the dock: <q>make the trees part shorter</q>
        </p>
      </nav>

      <div className="mv-nb-main">
        <header className="mv-place-head mv-nb-head">
          <div>
            <h1>{empty ? nb.title : nb.kind === 'goal' ? 'In your route’s order' : nb.sub}</h1>
            {!empty && <p className="mv-nb-of">{nb.title}, {nb.kind === 'goal' ? 'your goal notebook' : nb.kind === 'mix' ? 'a mix' : 'course notebook'}</p>}
          </div>
          {!empty && view === 'page' && (
            <button type="button" className="pill small ghosted nb-make" disabled={!!notes.draft} onClick={() => makeNotes(`Notes for ${nb.kind === 'course' ? nb.sub : nb.title}`, order)}>
              Make me notes
            </button>
          )}
          {!empty && (
            <div className="mv-views" role="tablist" aria-label="View">
              {(
                [
                  ['page', 'Page'],
                  ['history', 'History'],
                  ['sheet', 'One page']
                ] as const
              ).map(([v, label]) => (
                <a key={v} role="tab" aria-selected={view === v} href={v === 'page' ? base : `${base}/${v}`} className={cx('mv-view', { on: view === v })}>
                  {label}
                </a>
              ))}
            </div>
          )}
        </header>

        {empty ? (
          <div className="mv-nb-empty">
            <NotebookEmpty onOpen={() => (location.hash = 'board')} />
          </div>
        ) : view === 'history' ? (
          <section className="mv-nb-history" aria-label="Version history">
            <VersionHistory versions={notebook.versions} />
            <p className="an-meta">Every change is kept. Restoring makes a new version; nothing is lost.</p>
            <HistoryRestore />
          </section>
        ) : view === 'sheet' ? (
          <section className="mv-nb-sheet" aria-label="One page">
            <CheatSheet course={nb.kind === 'course' ? nb.title : 'DS and Algorithms'} exam="End-sem" onDownload={() => download(nb.title)} />
          </section>
        ) : (
          <div className="mv-nb-cols">
            <NotesDraft />
            <article className="mv-doc an-raised" aria-label={`${nb.title} notebook`}>
              {(p.state === 'proposed' || editing) && (
                <button type="button" className="mv-fresh mv-waiting an-quiet" onClick={() => document.getElementById('mv-pending')?.scrollIntoView({ behavior: 'smooth', block: 'center' })}>
                  <MascotIcon size={18} className="an-plux" /> One edit from Plux waits under {notebook.blocks.find((b) => b.id === p.target)?.skill}. <span>See it</span>
                </button>
              )}
              {fresh > 0 && (
                <p className="mv-fresh an-quiet" role="status">
                  <MascotIcon size={18} className="an-plux" /> Filed {fresh} from your mock under {notebook.blocks.filter((b) => b.fresh).map((b) => b.skill).filter((s, i, a) => a.indexOf(s) === i).join(' and ')}.
                </p>
              )}
              {sections.map((s) => (
                <section key={s.skill} className="mv-doc-sec" aria-label={s.skill}>
                  <h2 className="an-skill">
                    {s.skill} <MasteryDot m={MASTERY[s.skill] ?? 'new'} />
                  </h2>
                  <ul className="an-blocks">
                    {s.blocks.map((b) => (
                      <FiledBlock key={b.id} b={b} pending={b.id === p.target ? proposal : null} />
                    ))}
                  </ul>
                </section>
              ))}
              {loose.length > 0 && (
                <section className="an-loose" aria-label="Loose">
                  <div className="an-loose-head">
                    <b>Loose · {loose.length}</b>
                    <span className="an-meta">No skill yet. Plux will suggest a home</span>
                  </div>
                  <ul className="an-blocks">
                    {loose.map((b) => (
                      <FiledBlock key={b.id} b={b} />
                    ))}
                  </ul>
                </section>
              )}
            </article>
          </div>
        )}
      </div>
    </main>
  )
}

/** A block, with Plux's pending proposal folded in just above it when one targets it. */
function FiledBlock({ b, pending }: { b: NbBlock; pending?: ReactNode }) {
  return (
    <>
      {pending && (
        <li className="mv-pending" id="mv-pending">
          {pending}
        </li>
      )}
      {/* While the proposal is open, the diff is this block: showing both would say it twice. */}
      {!(pending && (notebook.proposal.state === 'proposed' || notebook.proposal.state === 'editing')) && <BlockView b={toBlock(b)} className={cx({ 'is-fresh': b.fresh, 'is-target': !!pending && notebook.proposal.state === 'proposed' })} tag={b.fresh ? <span className="mv-new">New</span> : undefined} />}
      {b.kind === 'scene' && b.card && <SceneAgain card={b.card} />}
    </>
  )
}

/** R-179: a saved scene opens again as the scene itself, its check working. Closed until asked, so the page stays a page. */
function SceneAgain({ card }: { card: string }) {
  const [open, setOpen] = useState(false)
  return (
    <li className="nb-again">
      <button type="button" className="pill small ghosted" aria-expanded={open} onClick={() => setOpen((o) => !o)}>
        {open ? 'Fold it away' : 'Draw it again'}
      </button>
      {open && <LiveScene card={card} />}
    </li>
  )
}

function HistoryRestore() {
  useTrack(notebook)
  const v = notebook.versions
  if (!notebook.undo || !v[1]) return null
  return (
    <button type="button" className="pill small" onClick={() => restore(v[1]!.n)}>
      Go back to v{v[1]!.n}
    </button>
  )
}

/** NB-08: the page is made here and saved to this computer. Nothing is sent anywhere. */
function download(title: string) {
  const blocks = notebook.blocks.filter((b) => b.kind !== 'scene')
  const { sections } = file(blocks)
  const text = [`${title} · End-sem, one page`, '', ...sections.flatMap((s) => [`## ${s.skill}`, ...s.blocks.map((b) => `- ${b.kind === 'question' ? `${b.text} → ${b.right}` : b.text}`), ''])].join('\n')
  const url = URL.createObjectURL(new Blob([text], { type: 'text/markdown' }))
  const a = document.createElement('a')
  a.href = url
  a.download = `${title.toLowerCase().replace(/\s+/g, '-')}-one-page.md`
  a.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
