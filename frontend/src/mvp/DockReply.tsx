/**
 * One turn in the dock on /mvp (PROF-03, R-042). It plays the way a live turn will: the tool step first (named while it
 * runs, ticked when it lands), then the words, then the card the tool made. Every reply is still worked out from the
 * plan, and says so. The turn's failures each get a code-led reply, never an error (R-011, R-012, R-271, R-374).
 */
import { useEffect, useMemo, useState, type CSSProperties } from 'react'
import Icon, { MascotIcon } from '@/base/Icon'
import { PROOF_WORD } from '@/base/journey'
import { stillness } from '@/base/spring'
import { cx } from '@/base/cx'
import { Offline } from '@/base/ds/States'
import { approve, decline, NOT_THIS } from './log'
import type { Reply } from './professor'
import { BEAT, CAP_LINE, blockingRule, dockMode, tokens, toolStep } from './dock'
import './dock.css'

type Phase = 'tool' | 'waiting' | 'stream' | 'done'

export default function DockReply({ q, r, onClose }: { q: string; r: Reply; onClose: () => void }) {
  const mode = useMemo(() => dockMode(), [])
  const still = useMemo(stillness, [])
  const words = useMemo(() => tokens(r.text), [r.text])
  const tool = toolStep(r)
  const rule = blockingRule(r)
  /* Down or offline: code answers at once. Slow: code takes over past the patience line. */
  const [plain, setPlain] = useState(mode === 'down' || mode === 'offline')
  const [phase, setPhase] = useState<Phase>(still ? 'done' : 'tool')
  const [shown, setShown] = useState(still ? words.length : 0)
  const [state, setState] = useState<'open' | 'approved' | 'declined'>('open')

  useEffect(() => {
    if (still || mode === 'cap') return
    const t: number[] = []
    const at = (ms: number, f: () => void) => t.push(window.setTimeout(f, ms))
    let start = mode === 'down' || mode === 'offline' ? 280 : BEAT.tool
    if (mode === 'slow') {
      at(BEAT.patience, () => setPhase('waiting'))
      at(BEAT.giveUp, () => setPlain(true))
      start = BEAT.giveUp
    }
    at(start + BEAT.land, () => setPhase('stream'))
    return () => t.forEach(clearTimeout)
  }, [mode, still])

  useEffect(() => {
    if (phase !== 'stream') return
    const id = window.setInterval(() => {
      setShown((n) => {
        if (n + 1 >= words.length) {
          clearInterval(id)
          setPhase('done')
        }
        return n + 1
      })
    }, BEAT.word)
    return () => clearInterval(id)
  }, [phase, words.length])

  const landed = phase === 'stream' || phase === 'done'
  const done = phase === 'done'

  if (mode === 'cap')
    return (
      <section className="mv-reply dkr dkr-cap" aria-label="Plux’s reply" role="status">
        <header>
          <small>You asked: “{q}”</small>
          <Close onClose={onClose} />
        </header>
        <div className="dkr-cap-body">
          <span className="dkr-cap-face" aria-hidden="true">
            <MascotIcon size={40} />
            <i className="dkr-cap-z">z</i>
          </span>
          <div>
            <b>{CAP_LINE.title}</b>
            <p>{CAP_LINE.body}</p>
          </div>
        </div>
        <a className="mv-reply-step" href="#map">
          <b>Open my plan</b>
          <span>
            Plan <Icon name="chevron" size={14} className="sb-right" />
          </span>
        </a>
        <small className="mv-sample">Checks, grading and your plan don’t use words. They all still work.</small>
      </section>
    )

  return (
    <section className={cx('mv-reply dkr', { 'is-plain': plain })} aria-label="Plux’s reply" role="status" aria-busy={!done}>
      <header>
        <small>You asked: “{q}”</small>
        <Close onClose={onClose} />
      </header>
      {mode === 'offline' && <Offline />}

      <ToolStep doing={plain ? 'Answering from your plan' : tool.doing} done={plain ? 'Answered from your plan' : tool.done} landed={landed} waiting={phase === 'waiting' && !plain} />

      {plain && (
        <p className="dkr-plain">
          <span className="an-chip">Plain mode</span>
          {mode === 'offline' ? 'No connection, so code wrote this.' : 'The model isn’t answering, so code wrote this.'}
        </p>
      )}

      {landed && (
        <p className="mv-reply-text dkr-text">
          {/* The streamed words are for the eye; a screen reader gets the whole reply once it has landed. */}
          <span aria-hidden={!done}>
            {words.map((w, i) => (
              <span key={i} className={cx('dkr-w', { on: i < shown })}>
                {w}
              </span>
            ))}
          </span>
          {done && <span className="dkr-sr">{r.text}</span>}
        </p>
      )}

      {done && rule && (
        <p className="dkr-rule">
          <span className="an-chip is-warn">Rule {rule.id}</span>
          <small>{rule.source}</small>
        </p>
      )}

      {done && r.kind === 'cards' && r.cards.length > 0 && (
        <ul className="mv-reply-cards dkr-made" aria-label="Cards from your plan">
          {r.cards.map((c, i) => (
            <li key={c.id} style={{ '--i': i } as CSSProperties}>
              <b>{c.t}</b>
              <span className={`mv-proof ${c.proof}`}>{PROOF_WORD[c.proof]}</span>
              <small>{c.ev}</small>
            </li>
          ))}
        </ul>
      )}
      {done && r.kind === 'change' && (
        <div className="mv-change dkr-made" data-tier={r.change.tier}>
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
      {done && r.kind === 'step' && (
        <a className="mv-reply-step dkr-made" href={r.href}>
          <b>{r.title}</b>
          <span>
            Start <Icon name="chevron" size={14} className="sb-right" />
          </span>
        </a>
      )}
      {done && r.kind === 'lesson' && (
        <a className="mv-reply-step dkr-made" href={`#board/${r.card}`}>
          <b>{r.title}</b>
          <span>
            Open the lesson <Icon name="chevron" size={14} className="sb-right" />
          </span>
        </a>
      )}

      {done && r.cites.length > 0 && !rule && (
        <details className="mv-cites dkr-made">
          <summary>Where this comes from ({r.cites.length})</summary>
          <ul>
            {r.cites.map((c) => (
              <li key={c}>{c}</li>
            ))}
          </ul>
        </details>
      )}
      {done && !plain && <small className="mv-sample dkr-made">Sample reply from your plan. Plux’s model isn’t connected yet.</small>}
    </section>
  )
}

function Close({ onClose }: { onClose: () => void }) {
  return (
    <button className="mv-x" aria-label="Close the reply" onClick={onClose}>
      <Icon name="close" size={16} />
    </button>
  )
}

/** The tool step as a state sequence: a working mark that resolves into a tick, the label swapping in place. */
function ToolStep({ doing, done, landed, waiting }: { doing: string; done: string; landed: boolean; waiting: boolean }) {
  return (
    <div className="dkr-tool" data-state={landed ? 'done' : 'doing'}>
      <span className="dkr-tool-mark" aria-hidden="true">
        <i className="dkr-tool-bar" />
        <svg className="dkr-tool-tick" viewBox="0 0 16 16">
          <path d="M4 8.4l2.6 2.6L12 5.6" />
        </svg>
      </span>
      <span className="dkr-tool-label">
        <span className="dkr-tool-now" aria-hidden={landed}>
          {doing}
        </span>
        <span className="dkr-tool-then" aria-hidden={!landed}>
          {done}
        </span>
      </span>
      {waiting && <small className="dkr-tool-wait">Slower than usual. Still on it.</small>}
    </div>
  )
}
