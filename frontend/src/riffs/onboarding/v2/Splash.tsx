/**
 * The splash: a beam in the Prism riff's manner (visualriffs.dev/prism) rises straight up from the bottom edge into
 * the point where Plux comes in. Plux emotes with the light pouring into it, the beam converges into Plux, and
 * everything whips up and out. Plux itself lives in Flow (it flies on into the chat), so this draws only the light.
 * A click or a key skips it.
 *
 * The beam is plain WebGL (Beam.tsx), not WebGPU: it has to draw on a judge's machine with no GPU (PS section 6).
 * Its colours are the palette's tokens, read once the theme has painted.
 */
import { useEffect, useState } from 'react'
import Beam, { type Rgb } from './Beam'

export type SplashPhase = 'pre' | 'in' | 'gather' | 'hold' | 'out'

/** Where Plux's centre sits during the splash, as a share of the viewport. Flow puts Plux on the same point. */
export const CORE = { x: 0.5, y: 0.44 }

type Tones = { beam: Rgb; ember: Rgb }
/** Resolve palette tokens to the numbers the shader needs (it can't read CSS variables). */
function readTones(): Tones {
  const probe = document.createElement('i')
  document.body.append(probe)
  const at = (v: string): Rgb => {
    probe.style.color = v
    const [r = 0, g = 0, b = 0] = (getComputedStyle(probe).color.match(/[\d.]+/g) ?? []).map(Number)
    return [r, g, b]
  }
  const t = { beam: at('var(--sky-3)'), ember: at('var(--warm)') }
  probe.remove()
  return t
}

/** `onReady` fires once the beam has drawn (or can't draw), so the rise never starts while the shader is still
 *  compiling: that compile is what made the first frames of the rise stutter. */
export default function Splash({ phase, onSkip, onReady }: { phase: SplashPhase; onSkip: () => void; onReady: () => void }) {
  const [tones, setTones] = useState<Tones | null>(null)

  useEffect(() => {
    const f = requestAnimationFrame(() => setTones(readTones()))
    return () => cancelAnimationFrame(f)
  }, [])

  useEffect(() => {
    const skip = (e: KeyboardEvent) => e.key !== 'Tab' && onSkip()
    addEventListener('keydown', skip)
    return () => removeEventListener('keydown', skip)
  }, [onSkip])

  return (
    <div className="v2-splash" data-phase={phase} onPointerDown={onSkip} aria-hidden="true">
      <div className="v2-prism">{tones && <Beam beam={tones.beam} ember={tones.ember} onReady={onReady} />}</div>
      <div className="v2-splash-core" />
    </div>
  )
}
