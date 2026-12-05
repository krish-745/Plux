/**
 * One turn from the dock on /mvp, drawn as the component it is (PROF-03). A reply streams in sentence by sentence and the
 * card its tool made lands last (R-042). A blocked request names its rule and offers the nearest option (R-011). A
 * capture says where it was filed, with Undo. When the model is slow or down, or the day's words are spent, code
 * answers and says so (R-012, R-271, PRN-12).
 */
import { toast } from '@/base/glass'
import Icon from '@/base/Icon'
import { ModelDown, NotPossible, OverCap } from '@/base/ds/States'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { approve, decline, find, log, NOT_THIS } from './log'
import { PROOF4, SUBJECT_WORD, dock, takeNearest, type Subject, type Turn } from './dock'
import { isStored, isUnsent, notebook, saveTurn, uncapture } from './notebook'
import { useEffect, useState, type CSSProperties } from 'react'
import { Guard, KeepChip, SideAnswer } from './DockMore'
import LiveReply from '@/agent/LiveReply'
import { STREAM_CADENCE } from '@/base/chat/wait'
import './screens-a.css'

const reduced = () => typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches

/** How long the tool line shows before words arrive. A slow model holds the tool line longer and says so; the reply
 *  still lands inside the turn (R-012). Words then arrive one at a time on the chat's even cadence (base/chat/wait.ts). */
const TOOL_MS = 520
const SLOW_MS = 2200

/** Streams a turn by word: how many words are in, and whether the tool's card has landed. `halt` (the reader pressed
 *  Stop) freezes it where it is: what arrived stays. */
function useStream(t: Turn, still = false, halt = false) {
  const text = t.kind === 'reply' ? t.r.text : ''
  const parts = text ? text.split(/\s+/).filter(Boolean) : []
  const slow = t.kind === 'reply' && !t.plain && dock.model === 'slow'
  const waits = t.kind === 'reply' && !t.plain && (!!t.tool || slow)
  const whole = still || reduced() || t.kind !== 'reply'
  const [n, setN] = useState(() => (whole ? parts.length + 1 : 0))
  const [phase, setPhase] = useState<'tool' | 'slow' | 'words'>(() => (waits && !whole ? 'tool' : 'words'))
  useEffect(() => {
    if (halt || n > parts.length) return
    const timers: number[] = []
    if (phase === 'tool') {
      if (slow) timers.push(window.setTimeout(() => setPhase('slow'), 900))
      timers.push(window.setTimeout(() => setPhase('words'), slow ? SLOW_MS : TOOL_MS))
    } else if (phase === 'words') timers.push(window.setTimeout(() => setN((x) => x + 1), n === 0 ? 0 : STREAM_CADENCE))
    return () => timers.forEach(clearTimeout)
  }, [n, phase, parts.length, slow, halt])
  return { parts, n, phase, done: n > parts.length || halt }
}

export default function DockReply({ q, t, about, onClose, onAsk }: { q: string; t: Turn; about: Subject | null; onClose: () => void; onAsk?: (draft: string) => void }) {
  useTrack(dock)
  const s = useStream(t)
  return (
    <section className={cx('mv-reply fa-reply', `is-${t.kind}`)} aria-label="Plux’s reply" aria-busy={!s.done}>
      <header>
        <small>
          You asked: “{q}”
          {about && (
            <span className="fa-about">
              {SUBJECT_WORD[about.kind]}: {about.label}
            </span>
          )}
        </small>
        <button className="mv-x" aria-label="Close the reply" onClick={onClose}>
          <Icon name="close" size={16} />
        </button>
      </header>
      {t.kind === 'reply' && <Answer t={t} s={s} onAsk={onAsk} />}
      {t.kind === 'blocked' && <Blocked t={t} />}
      {t.kind === 'captured' && <Captured t={t} />}
      {t.kind === 'capped' && <Capped />}
      {t.kind === 'guard' && <Guard t={t} />}
      {t.kind === 'btw' && <SideAnswer t={t} />}
      {t.kind === 'reply' && t.keep && s.done && <KeepChip k={t.keep} />}
    </section>
  )
}

/** One turn's body without the dock's frame, for the agent sidebar's conversation. A turn already seen renders whole
 *  (`still`), so reopening the sidebar doesn't stream old answers again. */
export function TurnBody({ t, still, halt, onAsk, onSurface, turnId }: { t: Turn; still?: boolean; halt?: boolean; onAsk?: (draft: string) => void; onSurface?: boolean; turnId?: string }) {
  useTrack(dock)
  const s = useStream(t, still, halt)
  return (
    <div className={cx('fa-reply ag-body', `is-${t.kind}`)} aria-busy={!s.done}>
      {t.kind === 'reply' && <Answer t={t} s={s} onAsk={onAsk} onSurface={onSurface} turnId={turnId} />}
      {t.kind === 'blocked' && <Blocked t={t} />}
      {t.kind === 'captured' && <Captured t={t} />}
      {t.kind === 'capped' && <Capped />}
      {t.kind === 'guard' && <Guard t={t} />}
      {t.kind === 'btw' && <SideAnswer t={t} turnId={turnId} />}
      {t.kind === 'live' && <LiveReply t={t} onAsk={onAsk} turnId={turnId} />}
      {t.kind === 'reply' && t.keep && s.done && <KeepChip k={t.keep} />}
    </div>
  )
}

/** `onSurface`: the agent put the thing it made on the product surface, so the answer names it instead of drawing a
 *  second copy (one object, one place). */
function Answer({ t, s, onAsk, onSurface, turnId }: { t: Extract<Turn, { kind: 'reply' }>; s: ReturnType<typeof useStream>; onAsk?: (draft: string) => void; onSurface?: boolean; turnId?: string }) {
  const r = t.r
  useTrack(log, notebook)
  /* The change's state is the log's, so the sidebar, the tray and Today can never disagree. */
  const c = r.kind === 'change' ? find(r.change.id) : undefined
  const state = !c || c.state === 'proposed' ? 'open' : c.state === 'approved' ? 'approved' : c.state === 'undone' ? 'undone' : 'declined'
  return (
    <>
      {s.phase !== 'words' && !onSurface && (
        <p className="fa-tool" role="status">
          <span className="ui-status" data-state="working" aria-hidden="true" />
          {s.phase === 'slow' ? 'Slower than usual. Still on it.' : (t.tool?.doing ?? 'Thinking it through')}
        </p>
      )}
      {t.plain ? (
        /* R-012, PRN-12: the model isn't answering, so code does, and says so (Lustre's state). */
        <ModelDown reply={r.text} />
      ) : (
      <p className="mv-reply-text fa-stream" aria-live="polite">
        {s.parts.slice(0, s.n).map((p, i) => (
          <span key={i} className="fa-sent">
            {p}{' '}
          </span>
        ))}
      </p>
      )}

      {s.done && (
        <div className="fa-made">
          {r.kind === 'cards' && r.cards.length > 0 && (
            <ul className="mv-reply-cards">
              {r.cards.map((c, i) => (
                <li key={c.id} style={{ '--i': i } as CSSProperties} data-dock-subject={JSON.stringify({ kind: 'card', label: c.t, id: c.id })}>
                  <b>{c.t}</b>
                  <span className={`mv-proof ${c.proof}`}>{PROOF4[c.proof]}</span>
                  <small>{c.ev}</small>
                </li>
              ))}
            </ul>
          )}
          {r.kind === 'change' && !onSurface && (
            <div className="mv-change" data-tier={r.change.tier}>
              <span className="mv-tier">Plan change · {state === 'open' ? 'waiting for you' : state === 'approved' ? 'you approved' : state === 'undone' ? 'taken back' : 'you said not this'}</span>
              <b>{r.change.title}</b>
              <p>{r.change.why}</p>
              {state === 'open' && (
                <div className="mv-acts">
                  <button className="pill small" onClick={() => approve(r.change.id)}>
                    Approve
                  </button>
                  <button className="pill small mv-quiet" onClick={() => decline(r.change.id, NOT_THIS[2]!)}>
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
            <a className="mv-reply-step" href={`#board/${r.card}`}>
              <b>{r.title}</b>
              <span>
                Open the lesson <Icon name="chevron" size={14} className="sb-right" />
              </span>
            </a>
          )}
          {t.tool && !onSurface && r.kind !== 'words' && r.kind !== 'decline' && <small className="fa-madeby">{t.tool.made}</small>}
          {r.kind === 'words' && r.cites.length === 0 && onAsk && (
            <div className="fa-tries">
              {['What should I improve?', 'Why this order?'].map((x) => (
                <button key={x} type="button" className="pill small ghosted" onClick={() => onAsk(x)}>
                  {x}
                </button>
              ))}
            </div>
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
          {turnId && !t.plain && (r.kind === 'words' || r.kind === 'cards' || r.kind === 'lesson') && (
            <SaveTurn id={turnId} r={r} />
          )}
          <small className="mv-sample">Sample reply, worked out from your plan.</small>
        </div>
      )}
    </>
  )
}

/** NB-10: keep this answer in the Notebook, word for word, with the notes it cited. Said "Saved" only once the server holds it. */
function SaveTurn({ id, r }: { id: string; r: Extract<Turn, { kind: 'reply' }>['r'] }) {
  const kept = isStored(id)
  const unsent = isUnsent(id)
  const skills = r.kind === 'cards' ? r.cards.map((c) => c.id) : r.kind === 'lesson' ? [r.card] : []
  return (
    <div className="mv-acts">
      <button type="button" className="pill small ghosted" disabled={kept || unsent} onClick={() => saveTurn({ id, text: r.text, cites: r.cites, skills })}>
        <Icon name={kept ? 'check' : 'plus'} size={13} /> {kept ? 'Saved' : unsent ? 'Not saved yet' : 'Save to notebook'}
      </button>
    </div>
  )
}

/** R-011: what was asked, the rule that blocks it, and the nearest option with what it gives up. */
function Blocked({ t }: { t: Extract<Turn, { kind: 'blocked' }> }) {
  const [taken, setTaken] = useState(false)
  if (taken)
    return (
      <span className="ui-status" data-state="done">
        Proposed
      </span>
    )
  return <NotPossible rule={`${t.rule.t} (Rule ${t.rule.id}).`} option={t.nearest.charAt(0).toUpperCase() + t.nearest.slice(1)} cost={t.gives || 'nothing else'} onTake={() => (takeNearest(t), setTaken(true), toast.success('Proposed', { description: 'It waits on Today for your yes.', action: { label: 'See it', onAction: () => (location.hash = 'today') } }))} />
}

/** Quick capture: filed by code, with Undo. Costs no words, so it works on a capped day too. */
function Captured({ t }: { t: Extract<Turn, { kind: 'captured' }> }) {
  useTrack(notebook)
  const undone = !notebook.blocks.some((b) => b.id === t.block)
  return (
    <div className="fa-filed" role="status">
      <span className="fa-filed-mark" aria-hidden="true">
        <Icon name={undone ? 'undo' : 'notes'} size={20} />
      </span>
      <p>
        <b>{undone ? 'Taken back.' : t.text}</b> {undone ? 'Nothing was kept.' : <>Under {t.where} in your notebook.</>}
      </p>
      {!undone && (
        <span className="fa-filed-acts">
          <button type="button" className="pill small ghosted" onClick={() => uncapture(t.block)}>
            Undo
          </button>
          <a className="pill small" href="#notebook">
            Open notebook
          </a>
        </span>
      )}
    </div>
  )
}

/** R-271: the day's words are spent. The plan, cards and notes still work, because none of them wait on a model. */
function Capped() {
  return <OverCap look="reply" onOpen={() => (location.hash = 'map')} />
}
