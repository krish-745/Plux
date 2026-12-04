'use client'
/**
 * The shared fallback states (G5; R-011, R-012, R-260, R-271, R-273, R-374): every wait names its step, every failure
 * keeps the work, and none of them reads as an error the student caused. Calm and plain (PRN-08, CPY-06): no "Oops",
 * no exclamation marks, nothing red but a mark. Styled in the Lustre look by states.css on top of arena-notebook.css.
 */
import Icon, { MascotIcon } from '@/base/Icon'
import { cx } from '@/base/cx'
import './arena-notebook.css'
import './states.css'

export type Step = { label: string; secs?: number }

const secs = (n: number) => `${n} s`
const steps = (n: number) => `${n} ${n === 1 ? 'step' : 'steps'}`

export function StepLoader({ steps: list, at, state = 'working', open = true }: { steps: Step[]; at: number; state?: 'working' | 'slow' | 'done'; open?: boolean }) {
  const total = list.reduce((n, s) => n + (s.secs ?? 0), 0)
  const now = list[Math.max(0, Math.min(at, list.length - 1))]
  const spent = list.slice(0, at).reduce((n, x) => n + (x.secs ?? 0), 0)
  const done = state === 'done'
  return (
    <div className={cx('an an-steps lu-state', done ? 'an-quiet' : 'an-raised')} data-state={state} role="status" aria-live="polite">
      <div className="an-steps-top">
        <span className="ui-status" data-state={done ? 'done' : 'working'} aria-hidden="true" />
        {/* Keyed on the label, so each new step rolls in instead of the text swapping under the eye. */}
        <b key={done ? 'done' : now?.label} className="lu-roll">
          {done ? (total > 0 ? `Done in ${secs(total)}` : 'Done') : now?.label}
        </b>
        <span className="an-meta">{done ? steps(list.length) : spent > 0 ? secs(spent) : ''}</span>
      </div>
      {state === 'slow' && <p className="an-steps-slow lu-roll">Slower than usual. Still on it.</p>}
      {open && !done && (
        <ol>
          {list.map((s, i) => (
            <li key={`${i}-${s.label}`} className={cx({ 'is-done': i < at, 'is-now': i === at })}>
              {i < at ? <Icon name="check" size={14} className="lu-tick" /> : <span />}
              <span className="lu-step">{s.label}</span>
              <span className="an-meta">{i < at && s.secs != null ? secs(s.secs) : ''}</span>
            </li>
          ))}
        </ol>
      )}
    </div>
  )
}

export function Offline() {
  return (
    <div className="an an-banner an-quiet lu-state" role="status">
      <Icon name="offline" size={18} />
      <p>
        <b>Offline.</b> Your work is kept on this computer.
      </p>
    </div>
  )
}

export function FailedSave({ onRetry }: { onRetry?: () => void }) {
  return (
    <div className="an an-banner is-fail an-raised lu-state" role="alert">
      <Icon name="alert" size={18} />
      <p>
        <b>Didn’t save.</b> Your text is still here.
      </p>
      <button type="button" className="pill small" onClick={onRetry}>
        Try again
      </button>
    </div>
  )
}

/** The model is down, slow or rate-limited: code answers instead, and says so (R-012, R-374, PRN-12). Never an error. */
export function ModelDown({ reply }: { reply: string }) {
  return (
    <div className="an an-reply an-raised lu-state" role="status">
      <div className="an-reply-head">
        <MascotIcon size={22} className="an-plux" />
        <span className="an-chip">Plain mode</span>
      </div>
      <p>{reply}</p>
      <span className="an-meta">The model isn’t reachable right now. This comes from your plan, not a guess.</span>
    </div>
  )
}

/**
 * Over the daily cap (R-271, `04g` §3): every surface takes its code-led path and Plux says the PRD's line.
 * Three versions for the product lead to flip between in Studio (#studio/system › States); `reply` is the pick:
 * it sits where the answer would have been, in the same voice as Plain mode, so nothing new has to be learnt.
 */
export type CapLook = 'reply' | 'strip' | 'rest'
export const CAP_LINE = 'Out of words for today. Your plan still works.'
export function OverCap({ look = 'reply', onOpen }: { look?: CapLook; onOpen?: () => void }) {
  const open = (
    <button type="button" className={cx('pill small', look === 'rest' && 'accent')} onClick={onOpen}>
      Open plan
    </button>
  )
  if (look === 'strip')
    return (
      <div className="an an-banner an-quiet lu-state lu-cap-strip" role="status">
        <span className="lu-cap-gauge" aria-hidden="true">
          <i />
        </span>
        <p>
          <b>Out of words for today.</b> Your plan still works. Open it?
        </p>
        {open}
      </div>
    )
  if (look === 'rest')
    return (
      <div className="an an-raised lu-state lu-cap-rest" role="status">
        <MascotIcon size={44} className="an-plux lu-cap-face" />
        <div>
          <b>Out of words for today.</b>
          <p>Your plan still works. Open it?</p>
        </div>
        {open}
      </div>
    )
  return (
    <div className="an an-reply an-raised lu-state" role="status">
      <div className="an-reply-head">
        <MascotIcon size={22} className="an-plux" />
        <span className="an-chip">Plain mode</span>
      </div>
      <p>{CAP_LINE} Open it?</p>
      <div className="lu-reply-foot">{open}</div>
    </div>
  )
}

/** A question the notes don't cover (R-260 `no_node` / `low_rank`): Plux says so plainly (`04d` §2). */
export function NoNotes({ onRephrase }: { onRephrase?: () => void }) {
  return (
    <div className="an an-reply an-quiet lu-state" role="status">
      <div className="an-reply-head">
        <MascotIcon size={22} className="an-plux" />
      </div>
      <p>Nothing in our notes on that yet. Ask it another way?</p>
      {onRephrase && (
        <div className="lu-reply-foot">
          <button type="button" className="pill small" onClick={onRephrase}>
            Ask again
          </button>
        </div>
      )}
    </div>
  )
}

/**
 * "Not possible" (R-011): names the rule that blocks it and offers the nearest thing that works, with what that gives
 * up. Plain, never a refusal with nothing after it.
 */
export function NotPossible({ rule, option, cost, onTake }: { rule: string; option: string; cost: string; onTake?: () => void }) {
  return (
    <div className="an an-reply an-raised lu-state lu-nope" role="status">
      <p>
        <b>Not possible.</b> {rule}
      </p>
      <div className="lu-nope-option an-sunk">
        <span className="an-eyebrow">Closest that works</span>
        <b>{option}</b>
        <span className="an-meta">Gives up: {cost}</span>
      </div>
      <div className="lu-reply-foot">
        <button type="button" className="pill small" onClick={onTake}>
          Take this
        </button>
      </div>
    </div>
  )
}
