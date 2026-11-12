/**
 * /mvp#lessons: the deep cards the Board can teach (SCP-13), and the lesson player for one of them (#lessons/<card>).
 * Each lesson is loaded through the same path a live one will take: generate, validate, fall back to stock.
 */
import { useEffect, useState } from 'react'
import Icon from '@/base/Icon'
import { PROOF_WORD, journey, type Proof } from '@/base/journey'
import { useTrack } from '@/base/store'
import { componentOf } from './components'
import SceneBoard from './SceneBoard'
import { loadScene, type Loaded } from './source'
import { NOT_YET, STOCK, stockFor } from './stock'
import { candidates, exploring, rank, RULE_WORD } from '@/mvp/next'
import { log } from '@/mvp/log'

/** The four journeys of SCP-02, and which of their deep cards have a lesson. */
const GROUPS = [
  { t: 'Software engineer', cards: ['recursion', 'bst', 'sched', 'sql'] },
  { t: 'AI engineer', cards: ['linalg', 'evalmodel'] },
  { t: 'Product or founder', cards: ['problem', 'metrics', 'priority', 'unit'] },
  { t: 'Designer', cards: ['hierarchy', 'contrast'] }
]
const proofOf = (card: string): Proof | null =>
  Object.values(journey.personas).flatMap((p) => p.branches).flatMap((b) => [...b.skills, b.more]).find((s) => s.id === card)?.proof ?? null
const cardOf = () => decodeURIComponent(location.hash.split('/')[1] ?? '')

export default function LessonsScreen() {
  useTrack(journey, log)
  /* Start here: the same rule Home uses, limited to cards that have a lesson. */
  const first = rank(candidates(), 30, exploring()).find((p) => stockFor(p.id))
  const [card, setCard] = useState(cardOf)
  const [loaded, setLoaded] = useState<Loaded | null>(null)
  const [status, setStatus] = useState<'idle' | 'loading' | 'missing'>('idle')

  useEffect(() => {
    const sync = () => setCard(cardOf())
    window.addEventListener('hashchange', sync)
    return () => window.removeEventListener('hashchange', sync)
  }, [])
  useEffect(() => {
    if (!card) return setLoaded(null)
    let live = true
    setStatus('loading')
    const s = Object.values(journey.personas).flatMap((p) => p.branches).flatMap((b) => b.skills).find((x) => x.id === card)
    loadScene(card, { goal: journey.personas[journey.personaId].goal, level: s?.proof === 'fading' ? 'review' : s?.proof === 'new' ? 'new' : 'practising', mistakes: [] }).then((l) => {
      if (!live) return
      setLoaded(l)
      setStatus(l ? 'idle' : 'missing')
    })
    return () => {
      live = false
    }
  }, [card])

  if (card && loaded) return <SceneBoard key={card} loaded={loaded} onExit={() => (location.hash = 'lessons')} />

  return (
    <main className="scene sb-list">
      <header className="sb-list-head">
        <small>The Board</small>
        <h1>Lessons</h1>
        <p className="muted">Each one teaches a card in seven short chapters and ends with one you do alone. Every answer is checked in code, never on the model’s word.</p>
        <p className="sb-seam-chip" role="note">
          <i aria-hidden="true" /> Live lessons written for you aren’t connected yet. Every lesson here was written and checked ahead of time.
        </p>
      </header>
      {first && (
        <a className="sb-start" href={`#lessons/${first.id}`}>
          <small>Start here</small>
          <b>{stockFor(first.id)!.title}</b>
          <span>{first.t} · {RULE_WORD[first.why]}</span>
        </a>
      )}
      {status === 'loading' && card && <p className="sb-loading" role="status">Setting up the board for this card…</p>}
      {status === 'missing' && (
        <p className="sb-loading" role="status">
          There’s no lesson for that card yet. <a href="#lessons">See the ones there are</a>
        </p>
      )}
      {GROUPS.map((g) => (
        <section key={g.t} className="sb-group" aria-label={g.t}>
          <h2>{g.t}</h2>
          <ul>
            {g.cards.map((id) => {
              const sc = STOCK.find((s) => s.card === id)
              const later = NOT_YET.find((n) => n.card === id)
              const proof = proofOf(id)
              if (!sc)
                return (
                  <li key={id} className="sb-item off">
                    <span className="sb-item-copy">
                      <b>{later?.title ?? id}</b>
                      <small>Not built yet: needs {later?.needs ?? 'a component'}</small>
                    </span>
                  </li>
                )
              return (
                <li key={id}>
                  <a className="sb-item" href={`#lessons/${id}`}>
                    <span className="sb-kind">{componentOf(sc.kind).name}</span>
                    <span className="sb-item-copy">
                      <b>{sc.title}</b>
                      <small>{proof ? PROOF_WORD[proof] : 'Not in your plan'}</small>
                    </span>
                    <span className="sb-go">
                      Teach me <Icon name="chevron" size={16} className="sb-right" />
                    </span>
                  </a>
                </li>
              )
            })}
          </ul>
        </section>
      ))}
    </main>
  )
}
