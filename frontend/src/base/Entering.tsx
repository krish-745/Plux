/**
 * Entering: the way into a place that is being made for you (a Board lesson, an Arena studio). One part, so both feel
 * the same (lead, 5 Dec: "both of them at the same good design taste", "it should feel as if you're getting inside").
 *
 *   in    everything under it goes behind the scrim (dim + --scrim-blur); a frame rises out of the motion blur
 *   work  the design system's border beam runs round the frame; inside it, what is being made, its name, and the step
 *         it is on (the `ui-status` working glyph), each step rising in out of the blur as the last one blurs away
 *   open  the frame's own surface opens out to the edges of the screen (a door you walk through); what was inside it
 *         rushes past, scaling up into a motion blur
 *   out   the whole thing fades and the place is there
 *
 * The caller keeps the clock: it moves `at` through `steps`, then sets `phase` to 'open' and later 'out'.
 * `inline` fills its positioned parent (the Board's stage) instead of the screen. Reduced motion: crossfades only.
 */
import { useEffect, useRef, type CSSProperties, type ReactNode } from 'react'
import { Beam } from '@/agent/fx'
import './entering.css'

export type EnteringPhase = 'work' | 'open' | 'out'

/** The pace of an entrance, in ms: long enough to feel made, short enough not to be waited on. */
export const ENTER = { step: 820, open: 640, out: 420 } as const

export function Entering({ art, title, steps, at, phase = 'work', inline = false, tint }: {
  /** The object being made: an icon tile's icon or an illustration. */
  art: ReactNode
  title: string
  steps: readonly string[]
  /** The step running now; `steps.length` means all done. */
  at: number
  phase?: EnteringPhase
  inline?: boolean
  /** The art's ink, a colour token. */
  tint?: string
}) {
  const done = at >= steps.length
  const el = useRef<HTMLDivElement>(null)
  /* Full screen, the page under it is not seen: say so on <html>, and the sky, the glass and Plux hold still
     (Sky.tsx, glass/engine.ts, FundaAvatar.tsx) until it lets go. Inline (the Board) the page around it stays live. */
  useEffect(() => {
    if (inline) return
    const html = document.documentElement
    html.setAttribute('data-entering', '')
    return () => html.removeAttribute('data-entering')
  }, [inline])
  /* The door opens by scale, not by clip-path (a composited transform, not a repaint of the screen each frame):
     how far it has to grow to reach the edges of what it fills. */
  useEffect(() => {
    const box = el.current
    if (!box) return
    const r = box.getBoundingClientRect()
    box.style.setProperty('--en-sx', String(Math.max(1, r.width / 380) * 1.02))
    box.style.setProperty('--en-sy', String(Math.max(1, r.height / 232) * 1.02))
  }, [])
  const line = done ? 'Ready' : steps[at]!
  return (
    <div ref={el} className="en" data-inline={inline ? '' : undefined} data-phase={phase} role="status" aria-live="polite" aria-label={`${title}: ${line}`} style={{ '--en-tint': tint } as CSSProperties}>
      <i className="en-scrim" aria-hidden="true" />
      <i className="en-door" aria-hidden="true" />
      <div className="en-frame">
        <Beam active={phase === 'work' && !done} size="md" strength={1} className="en-beam">
          <div className="en-card" aria-hidden="true">
            <span className="en-art">{art}</span>
            <b className="en-title">{title}</b>
            <span className="en-line">
              <span key={line} className="ui-status en-step" data-state={done ? 'done' : 'working'}>
                {line}
              </span>
            </span>
            <span className="en-pips">
              {steps.map((s, i) => (
                <i key={s} data-on={i < at || done ? '' : i === at ? 'now' : undefined} />
              ))}
            </span>
          </div>
        </Beam>
      </div>
    </div>
  )
}
