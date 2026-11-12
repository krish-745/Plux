/** One reply from the dock on /mvp, drawn as the component it is (PROF-03): words with sources, cards, a change, a step or a lesson. */
import Icon from '@/base/Icon'
import { PROOF_WORD } from '@/base/journey'
import { approve, decline, NOT_THIS } from './log'
import type { Reply } from './professor'
import { useState } from 'react'

export default function DockReply({ q, r, onClose }: { q: string; r: Reply; onClose: () => void }) {
  const [state, setState] = useState<'open' | 'approved' | 'declined'>('open')
  return (
    <section className="mv-reply" aria-label="Your professor’s reply" role="status">
      <header>
        <small>You asked: “{q}”</small>
        <button className="mv-x" aria-label="Close the reply" onClick={onClose}>
          <Icon name="close" size={16} />
        </button>
      </header>
      <p className="mv-reply-text">{r.text}</p>

      {r.kind === 'cards' && r.cards.length > 0 && (
        <ul className="mv-reply-cards">
          {r.cards.map((c) => (
            <li key={c.id}>
              <b>{c.t}</b>
              <span className={`mv-proof ${c.proof}`}>{PROOF_WORD[c.proof]}</span>
              <small>{c.ev}</small>
            </li>
          ))}
        </ul>
      )}
      {r.kind === 'change' && (
        <div className="mv-change" data-tier={r.change.tier}>
          <span className="mv-tier">Plan change · {state === 'open' ? 'waiting for you' : state === 'approved' ? 'you approved' : 'you said not this'}</span>
          <b>{r.change.title}</b>
          <p>{r.change.why}</p>
          {state === 'open' && (
            <div className="mv-acts">
              <button className="pill small" onClick={() => (approve(r.change.id), setState('approved'))}>
                Approve
              </button>
              <button className="pill small mv-quiet" onClick={() => (decline(r.change.id, NOT_THIS[2]!), setState('declined'))}>
                Not this
              </button>
            </div>
          )}
        </div>
      )}
      {r.kind === 'step' && (
        <a className="mv-reply-step" href={r.href}>
          <b>{r.title}</b>
          <span>
            Start <Icon name="chevron" size={14} className="sb-right" />
          </span>
        </a>
      )}
      {r.kind === 'lesson' && (
        <a className="mv-reply-step" href={`#lessons/${r.card}`}>
          <b>{r.title}</b>
          <span>
            Open the lesson <Icon name="chevron" size={14} className="sb-right" />
          </span>
        </a>
      )}

      {r.cites.length > 0 && (
        <details className="mv-cites">
          <summary>Where this comes from ({r.cites.length})</summary>
          <ul>
            {r.cites.map((c) => (
              <li key={c}>{c}</li>
            ))}
          </ul>
        </details>
      )}
      <small className="mv-sample">Sample reply, worked out from your plan. The live Professor isn’t connected yet.</small>
    </section>
  )
}
