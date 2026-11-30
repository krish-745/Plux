'use client'
/** The shared fallback states (G5; R-011, R-012, R-260, R-271, R-273, R-374): every wait names its step, every failure keeps the work. */
import { useEffect, useState } from 'react'
import { MascotIcon } from '@/base/Icon'
import { cx } from '@/base/cx'
import { Alert, CloudOff, Tick } from './glyphs'
import './arena-notebook.css'

/** A text spinner in the look's own glyphs; it holds still under reduced motion. */
function Spin({ still }: { still?: boolean }) {
  const F = ['·', '∘', '○', '◌']
  const [i, setI] = useState(0)
  useEffect(() => {
    if (still || matchMedia('(prefers-reduced-motion: reduce)').matches) return
    const t = setInterval(() => document.visibilityState === 'visible' && setI((n) => (n + 1) % F.length), 180)
    return () => clearInterval(t)
  }, [still, F.length])
  return (
    <span className="an-spin" aria-hidden="true">
      {F[i]}
    </span>
  )
}

export type Step = { label: string; secs?: number }

export function StepLoader({ steps, at, state = 'working', open = true, still }: { steps: Step[]; at: number; state?: 'working' | 'slow' | 'done'; open?: boolean; still?: boolean }) {
  const total = steps.reduce((n, s) => n + (s.secs ?? 0), 0)
  const now = steps[Math.min(at, steps.length - 1)]
  return (
    <div className={cx('an an-steps', state === 'done' ? 'an-quiet' : 'an-raised')} role="status" aria-live="polite">
      <div className="an-steps-top">
        {state === 'done' ? (
          <span className="an-spin" style={{ color: 'var(--c-pis)' }} aria-hidden="true">
            <Tick />
          </span>
        ) : (
          <Spin still={still} />
        )}
        <b>{state === 'done' ? `Done in ${total} s` : now?.label}</b>
        <span className="an-meta">{state === 'done' ? `${steps.length} steps` : `${steps.slice(0, at).reduce((n, x) => n + (x.secs ?? 0), 0)} s`}</span>
      </div>
      {state === 'slow' && <p className="an-steps-slow">Slower than usual. Still on it.</p>}
      {open && state !== 'done' && (
        <ol>
          {steps.map((s, i) => (
            <li key={s.label} className={cx({ 'is-done': i < at, 'is-now': i === at })}>
              {i < at ? <Tick /> : <span />}
              {s.label}
              <span className="an-meta">{i < at && s.secs != null ? `${s.secs} s` : ''}</span>
            </li>
          ))}
        </ol>
      )}
    </div>
  )
}

export function Offline() {
  return (
    <div className="an an-banner an-quiet" role="status">
      <CloudOff />
      <p>
        <b>Offline.</b> Your work is kept on this computer.
      </p>
    </div>
  )
}

export function FailedSave({ onRetry }: { onRetry?: () => void }) {
  return (
    <div className="an an-banner is-fail an-raised" role="alert">
      <Alert />
      <p>
        <b>Didn’t save.</b> Your text is still here.
      </p>
      <button type="button" className="an-btn is-sm" onClick={onRetry}>
        Try again
      </button>
    </div>
  )
}

/** The model is down or slow: code answers instead, and says so (PRN-12). */
export function ModelDown({ reply }: { reply: string }) {
  return (
    <div className="an an-reply an-raised" role="status">
      <div className="an-reply-head">
        <MascotIcon size={22} className="an-plux" />
        <span className="an-chip">Plain mode</span>
      </div>
      <p>{reply}</p>
      <span className="an-meta">The model isn’t answering. These come from your plan, not a guess.</span>
    </div>
  )
}
