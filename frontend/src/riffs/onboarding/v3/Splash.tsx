/**
 * The splash: streams of light in the Prism riff's manner (visualriffs.dev/prism) rise from the bottom of the screen,
 * from both corners, and curve in to the point where Plux will be. They drain into it, and only then does Plux pop
 * out of the light. Plux emotes; then the liquid glass toast's ripple runs out of Plux and takes the ground with it,
 * revealing the hero behind its crest (flow.css). Plux itself lives in Flow (it flies on into the chat), so this draws only the light.
 * A click or a key skips it.
 *
 * The light is plain WebGL (Beam.tsx), not WebGPU: it has to draw on a judge's machine with no GPU (PS section 6).
 * Colours are tokens: the palette's mint by the point, and the hero sky's blue at the roots and in the ground, so
 * the splash sits between the two and the hero doesn't arrive as a different colour.
 */
import { useEffect, useState, type CSSProperties } from 'react'
import { skyDials } from '@/base/skyDials'
import Beam, { type Rgb } from './Beam'

export type SplashPhase = 'pre' | 'in' | 'gather' | 'hold' | 'out'

/** Where Plux's centre sits during the splash, as a share of the viewport. Flow puts Plux on the same point. */
export const CORE = { x: 0.5, y: 0.44 }

/** The hero sky's own colours (the sky dials, when they're on), else the palette's. */
const blues = () => (skyDials.custom ? skyDials.colors : ['var(--sky-0)', 'var(--sky-1)', 'var(--sky-2)', 'var(--sky-3)'])

type Tones = { near: Rgb; far: Rgb; ember: Rgb }
/** Resolve colours to the numbers the shader needs (it can't read CSS variables). */
function readTones(): Tones {
  const probe = document.createElement('i')
  document.body.append(probe)
  const at = (v: string): Rgb => {
    probe.style.color = v
    const [r = 0, g = 0, b = 0] = (getComputedStyle(probe).color.match(/[\d.]+/g) ?? []).map(Number)
    return [r, g, b]
  }
  const t = { near: at('var(--sky-3)'), far: at(blues()[3]!), ember: at('var(--warm)') }
  probe.remove()
  return t
}

/** `onReady` fires once the light has drawn (or can't draw), so the streams never start while the shader is still
 *  compiling: that compile is what made the first frames stutter. */
export default function Splash({ phase, onSkip, onReady }: { phase: SplashPhase; onSkip: () => void; onReady: () => void }) {
  const [tones, setTones] = useState<Tones | null>(null)
  const [ground, setGround] = useState<CSSProperties>({})

  useEffect(() => {
    const f = requestAnimationFrame(() => {
      setTones(readTones())
      const [deep, mid, bright] = blues()
      setGround({ '--v2-blue-deep': deep, '--v2-blue-mid': mid, '--v2-blue-bright': bright } as CSSProperties)
    })
    return () => cancelAnimationFrame(f)
  }, [])

  useEffect(() => {
    const skip = (e: KeyboardEvent) => e.key !== 'Tab' && onSkip()
    addEventListener('keydown', skip)
    return () => removeEventListener('keydown', skip)
  }, [onSkip])

  return (
    <div className="v2-splash" data-phase={phase} style={ground} onPointerDown={onSkip} aria-hidden="true">
      <div className="v2-prism">
        {tones && <Beam near={tones.near} far={tones.far} ember={tones.ember} point={CORE} phase={phase} onReady={onReady} />}
      </div>
      <div className="v2-splash-core" />
      <div className="v2-ripple" />
    </div>
  )
}
