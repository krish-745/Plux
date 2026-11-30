/**
 * The agent's three effects, wrapped in one place so they can be tuned or swapped together:
 *
 * - `Beam`  (border-beam): a glow riding the border of whatever Plux is acting on, and of the sidebar while it works.
 * - `Voice` (voice-glow): a sound-reactive glow on the bottom edge of an input or the voice orb, gathering while it
 *   thinks. Driven by the microphone's level (if the student allows it) or by a level we make up from the speech.
 * - `Sweep` (distortion-waves): a wave of our glow across the surface for the big moments only: the product handing
 *   over to the agent, and Plux swapping the view.
 *
 * Every one of them: respects reduced motion (a still glow, or a plain crossfade), falls back cleanly without
 * WebGL 2, pauses while the tab is hidden, and stays off for frequent actions (the caller decides; nothing here loops
 * unless asked). None makes a network call: distortion-waves' DOM snapshot fetches the page's own CSS and images, so
 * it always runs with `capture={false}` and draws the colour alone (PS §5).
 */
import { BorderBeam, type BorderBeamProps } from 'border-beam'
import { VoiceBeam, type VoiceBeamLevel } from 'voice-glow'
import { DistortionWave, type DistortionWaveHandle } from 'distortion-waves'
import { forwardRef, useEffect, useImperativeHandle, useRef, useState, type ReactNode } from 'react'
import { useTrack } from '@/base/store'
import { mvpDials } from '@/mvp/mvpDialState'

/** Our glow: the warm light from below, the sky's blue, a touch of the brand amber. Not the stock rainbow. */
export const GLOW = ['#f0b36a', '#e9876b', '#d8a25e', '#96c5f9', '#7fa8f0']
/** The wave's palette: one warm colour; the library lightens it ahead of the front and deepens it behind. */
export const WAVE = '#e9a066'

const mq = (q: string) => (typeof matchMedia === 'function' ? matchMedia(q) : null)

export function useReducedMotion() {
  const [r, setR] = useState(() => !!mq('(prefers-reduced-motion: reduce)')?.matches)
  useEffect(() => {
    const m = mq('(prefers-reduced-motion: reduce)')
    if (!m) return
    const on = () => setR(m.matches)
    m.addEventListener?.('change', on)
    return () => m.removeEventListener?.('change', on)
  }, [])
  return r
}

export function useHidden() {
  const [h, setH] = useState(() => typeof document !== 'undefined' && document.hidden)
  useEffect(() => {
    const on = () => setH(document.hidden)
    document.addEventListener('visibilitychange', on)
    return () => document.removeEventListener('visibilitychange', on)
  }, [])
  return h
}

let gl2: boolean | null = null
export function hasWebGL2() {
  if (gl2 !== null) return gl2
  try {
    gl2 = typeof document !== 'undefined' && !!document.createElement('canvas').getContext('webgl2')
  } catch {
    gl2 = false
  }
  return gl2
}

/* ---------- Beam ---------- */

export function Beam({ active, children, size = 'md', strength = 0.85, bright = 1.3, className }: { active: boolean; children: ReactNode; size?: BorderBeamProps['size']; strength?: number; bright?: number; className?: string }) {
  useTrack(mvpDials)
  const reduced = useReducedMotion()
  const hidden = useHidden()
  const power = Math.min(2, strength * mvpDials.beamStrength)
  /* Reduced motion: a still ring of the same light, carried by CSS (agent.css). */
  if (reduced)
    return (
      <div className={className ? `ag-beam-still ${className}` : 'ag-beam-still'} data-on={active ? '' : undefined}>
        {children}
      </div>
    )
  return (
    <BorderBeam className={className} size={size} colorVariant="sunset" theme="dark" hueRange={40} saturation={1.15} brightness={bright} glowSize={bright > 1.3 ? 1.3 : 1} strength={power} active={active && !hidden && power > 0}>
      {children}
    </BorderBeam>
  )
}

/* ---------- Voice ---------- */

export function Voice({ children, level, stream, thinking = false, active = true, type = 'default', className }: { children: ReactNode; level?: VoiceBeamLevel; stream?: MediaStream | null; thinking?: boolean; active?: boolean; type?: 'default' | 'pill' | 'mobile'; className?: string }) {
  const reduced = useReducedMotion()
  const hidden = useHidden()
  if (reduced)
    return (
      <div className={className ? `ag-voice-still ${className}` : 'ag-voice-still'} data-on={active ? '' : undefined}>
        {children}
      </div>
    )
  return (
    <VoiceBeam
      className={className}
      type={type}
      stream={stream ?? null}
      level={stream ? undefined : level}
      colors={GLOW}
      theme="dark"
      active={active}
      paused={hidden}
      motion={thinking ? { gather: 1, heldLevel: 0.5 } : null}
    >
      {children}
    </VoiceBeam>
  )
}

/* ---------- Sweep ---------- */

export interface SweepHandle {
  play: () => void
}

/** A wave of our glow across whatever box it sits in, colour only. It's a transparent layer that never takes a
 *  click. Without WebGL 2, or with reduced motion, it does nothing: the view change itself is the crossfade. */
export const Sweep = forwardRef<SweepHandle, { type?: 'horizontal' | 'vertical' | 'center'; className?: string }>(function Sweep({ type = 'horizontal', className }, ref) {
  const wave = useRef<DistortionWaveHandle>(null)
  const reduced = useReducedMotion()
  const hidden = useHidden()
  const ok = !reduced && hasWebGL2()
  const [run, setRun] = useState(0)
  useImperativeHandle(ref, () => ({ play: () => ok && !hidden && setRun((n) => n + 1) }), [ok, hidden])
  useEffect(() => {
    if (run) wave.current?.play()
  }, [run])
  if (!ok) return null
  return (
    <DistortionWave
      ref={wave}
      className={className ? `ag-sweep ${className}` : 'ag-sweep'}
      aria-hidden="true"
      type={type}
      capture={false}
      prewarm={false}
      live={false}
      palette={WAVE}
      reducedMotion="system"
      style={{ visibility: run ? 'visible' : 'hidden' }}
    >
      <div className="ag-sweep-blank" />
    </DistortionWave>
  )
})
