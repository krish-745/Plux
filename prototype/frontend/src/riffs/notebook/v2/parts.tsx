/*
 * Parts the Notebook page and its side pane share: a store block drawn by the design system's block, the class note a
 * citation points at, the engine's due label, and the one edit proposal a dock request makes.
 */
import { useId, useState } from 'react'
import { MascotIcon } from '@/base/Icon'
import type { Block, Source } from '@/base/ds/Notebook'
import { SCENES, noteById, type Blk } from './data'
import { SceneArt } from './scenes'
import { acceptProposal, declineProposal, dueOf, type NbState } from './store'
import type { EditProposal } from './proposal'

export const src = (id?: string): Source | null => {
  const n = noteById(id)
  return n ? { id: n.id, label: n.label, title: n.label, line: n.line } : null
}

/** The store's block, drawn by the design system's block: no HTML from a model (NB-02). */
export function toBlock(b: Blk, due?: string): Block {
  if (b.kind === 'question') return { kind: 'question', q: b.text, yours: b.yours ?? '', right: b.right ?? '', from: b.from, options: b.options, answer: b.answer, due }
  if (b.kind === 'scene') {
    const sc = b.scene ? SCENES[b.scene] : undefined
    return { kind: 'scene', title: b.text, from: b.from, art: sc ? (play) => <SceneArt id={sc.id} play={play} /> : undefined, check: sc?.check }
  }
  if (b.kind === 'citation') return { kind: 'citation', line: b.text, from: b.from }
  if (b.kind === 'own') return { kind: 'own', text: b.text, from: b.from }
  return { kind: 'text', by: b.by, text: b.text, from: b.from }
}

/** NB-07: the engine's due label; the sample's fixture label says it is a sample. */
/** A saved question's worked solution: closed until the student opens it (think before reveal). */
export function Solution({ text }: { text: string }) {
  const [on, setOn] = useState(false)
  const id = useId()
  return (
    <div className="nbr-solution">
      <button type="button" className="pill small ghosted" aria-expanded={on} aria-controls={id} onClick={() => setOn(!on)}>{on ? 'Hide the solution' : 'Worked solution'}</button>
      {on && <p id={id}>{text}</p>}
    </div>
  )
}
export const dueLabel = (s: NbState, b: Blk) => {
  const d = dueOf(s, b)
  return d && s.status === 'sample' ? `${d} (sample)` : d
}

/**
 * ONE proposal for this notebook, from a request in the dock (NB-05, NB-10): a diff per line it touches, at most 8, with
 * Accept, Decline and Edit. Nothing is written until Accept. The sample maker runs in the browser (proposal.ts GAP).
 */
export function ProposalCard({ p }: { p: EditProposal }) {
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

