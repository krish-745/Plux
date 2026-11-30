/**
 * You → How I work: Plux's voice (YOU-05), how hard it thinks (R-046) and its language. A model menu appears only when
 * the server found more than one model (MDL-01). Nothing here changes the plan (PLX-09).
 */
import { useLayoutEffect, useRef, useState, type CSSProperties, type ReactNode } from 'react'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import VoicePick from './VoicePick'
import { EFFORTS, LANGUAGES, models, settings, type Effort, type Language } from './settings'
import './you-more.css'

export default function YouSettings() {
  useTrack(settings)
  const ms = models()
  const now = EFFORTS.find((e) => e.id === settings.effort)!
  return (
    <div className="ym-settings">
      <VoicePick />
      <section className="ym-group" aria-labelledby="ym-effort-h">
        <h3 id="ym-effort-h">How hard I think</h3>
        <Track
          label="How hard I think"
          value={settings.effort}
          onChange={(v) => (settings.effort = v as Effort)}
          options={EFFORTS.map((e) => ({
            id: e.id,
            body: (
              <>
                <b>{e.label}</b>
                <small>
                  <Gauge level={EFFORTS.indexOf(e)} />
                  {e.firstWords}
                </small>
              </>
            )
          }))}
        />
        <p className="ym-swap" aria-live="polite">
          {EFFORTS.map((e) => (
            <span key={e.id} className={cx({ on: e.id === now.id })} aria-hidden={e.id !== now.id}>
              {e.what}
              {e.id === 'quick' && <em> Grading and plans stay at Balanced.</em>}
            </span>
          ))}
        </p>
      </section>
      {ms.length > 1 && (
        <section className="ym-group" aria-labelledby="ym-model-h">
          <h3 id="ym-model-h">Model</h3>
          <Track label="Model" value={settings.model} onChange={(v) => (settings.model = v)} options={ms.map((m) => ({ id: m, body: <b>{m}</b> }))} />
        </section>
      )}
      <section className="ym-group" aria-labelledby="ym-lang-h">
        <h3 id="ym-lang-h">Language</h3>
        <Track label="Language" value={settings.language} onChange={(v) => (settings.language = v as Language)} options={LANGUAGES.map((l) => ({ id: l.id, body: <b>{l.label}</b> }))} />
      </section>
      <p className="ym-foot">None of these change your plan.</p>
    </div>
  )
}

/** Three bars, filled up to the level: how long Plux takes, drawn rather than said. */
function Gauge({ level }: { level: number }) {
  return (
    <svg className="ym-gauge" viewBox="0 0 12 10" aria-hidden="true">
      {[0, 1, 2].map((i) => (
        <rect key={i} x={i * 4.5} y={6 - i * 3} width="3" height={4 + i * 3} rx="1" className={cx({ on: i <= level })} />
      ))}
    </svg>
  )
}

/**
 * A sunk track with a raised thumb that slides to the choice, stretching on the way: the leading edge moves first and
 * the trailing edge follows (after eliakuratli's tab bar in the lead's Marked library). Arrow keys move the choice.
 */
function Track({ label, value, options, onChange }: { label: string; value: string; options: { id: string; body: ReactNode }[]; onChange: (id: string) => void }) {
  const box = useRef<HTMLDivElement>(null)
  const [edge, setEdge] = useState<{ l: number; r: number; dir: 1 | -1 } | null>(null)
  useLayoutEffect(() => {
    const el = box.current?.querySelector<HTMLElement>(`[data-id="${CSS.escape(value)}"]`)
    if (!el || !box.current) return
    const w = box.current.clientWidth
    const l = el.offsetLeft
    const r = w - (el.offsetLeft + el.offsetWidth)
    setEdge((e) => ({ l, r, dir: e && l < e.l ? -1 : 1 }))
  }, [value])
  const pick = (i: number) => {
    const o = options[(i + options.length) % options.length]!
    onChange(o.id)
    box.current?.querySelector<HTMLElement>(`[data-id="${CSS.escape(o.id)}"]`)?.focus()
  }
  const at = options.findIndex((o) => o.id === value)
  return (
    <div
      ref={box}
      className="ym-track"
      role="radiogroup"
      aria-label={label}
      data-dir={edge?.dir === -1 ? 'left' : 'right'}
      style={edge ? ({ '--l': `${edge.l}px`, '--r': `${edge.r}px` } as CSSProperties) : undefined}
      onKeyDown={(e) => {
        if (e.key === 'ArrowRight' || e.key === 'ArrowDown') (e.preventDefault(), pick(at + 1))
        if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') (e.preventDefault(), pick(at - 1))
      }}
    >
      {edge && <i className="ym-thumb" aria-hidden="true" />}
      {options.map((o) => (
        <button key={o.id} type="button" role="radio" data-id={o.id} aria-checked={o.id === value} tabIndex={o.id === value ? 0 : -1} className={cx('ym-opt', { on: o.id === value })} onClick={() => onChange(o.id)}>
          {o.body}
        </button>
      ))}
    </div>
  )
}
