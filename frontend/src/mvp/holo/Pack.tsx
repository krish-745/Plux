/**
 * The moment a card turns Proven: a pack to tear open, with the card inside. `openPack(skill)` from anywhere on /mvp;
 * `<PackLayer />` is mounted once by App, next to the open-card layer. The tear, the ribbons and the confetti are the
 * team's own card-pack demo (pouch.ts, NOTICE.md); once it is torn the card is fired up out of the pack and becomes an
 * ordinary open card (OpenCard.tsx), which turns over to its back.
 *
 * Sound is off until someone turns it on with the button in the corner. Reduced motion: no flight in, no tear to watch,
 * no ribbons or confetti; a press opens it and the card cross-fades in.
 */
import { useEffect, useRef, useState } from 'react'
import { proxy, ref } from 'valtio'
import { useTrack } from '@/base/store'
import { PROOF_WORD, type Skill } from '@/base/journey'
import { openCard, opened } from './OpenCard'
import { mountPack } from './pouch'
import { holoOf, sidesOf } from './skill'
import { sound, startSound } from './sfx'

type Packed = { skill: Skill; home: Element | null; n: number }
export const packed = proxy({ card: null as Packed | null })
let count = 0

/**
 * Opens a pack with this skill's card in it. `home` is where the card goes when it is put back (its slot on the
 * screen behind); without one it fades out. Does nothing while a pack or a card is already open.
 */
export function openPack(skill: Skill, opts: { home?: Element | null } = {}) {
  if (packed.card || opened.card) return
  packed.card = ref({ skill, home: opts.home ?? null, n: ++count })
}

const still = () => typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches

export default function PackLayer() {
  useTrack(packed)
  const p = packed.card
  return p ? <Show key={p.n} p={p} /> : null
}

function Show({ p }: { p: Packed }) {
  const stage = useRef<HTMLDivElement>(null)
  const fx = useRef<HTMLCanvasElement>(null)
  const [reduce] = useState(still)
  const [state, setState] = useState<'on' | 'out'>('on')
  const [torn, setTorn] = useState(false)
  const [loud, setLoud] = useState(sound.on)
  const [said, say] = useState('')

  function close() {
    setState('out')
    setTimeout(() => (packed.card = null), 220)
  }

  useEffect(() => {
    if (!stage.current || !fx.current) return
    const s = p.skill
    const m = mountPack({
      root: stage.current,
      fx: fx.current,
      mark: s.t,
      series: PROOF_WORD.proven,
      reduce,
      say,
      onOpen: (slot, out) => {
        setTorn(true)
        openCard(slot, { ...sidesOf(s), ...holoOf(s), bare: true, home: p.home, kick: out.kick, mouth: out.mouth, onClose: close })
      }
    })
    m.hit.focus({ preventScroll: true })
    /* before it is torn, Escape or a new screen puts the pack away; after, the open card has them */
    const key = (e: KeyboardEvent) => e.key === 'Escape' && !opened.card && close()
    const gone = () => (packed.card = null)
    addEventListener('keydown', key)
    addEventListener('hashchange', gone)
    return () => {
      removeEventListener('keydown', key)
      removeEventListener('hashchange', gone)
      m.destroy()
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  function toggleSound() {
    const on = !sound.on
    /* this click is the gesture that lets audio start */
    if (on) startSound()
    sound.on = on
    setLoud(on)
    if (on) sound.sfx?.tick()
  }

  return (
    <>
      <div className="pk-layer" data-state={state} data-torn={torn ? '' : undefined} data-still={reduce ? '' : undefined} role="dialog" aria-modal="true" aria-label={`A new card: ${p.skill.t}`}>
        <div className="pk-backdrop" aria-hidden="true" />
        <div ref={stage} className="pk-stage" />
        <button className="pk-sound" type="button" aria-pressed={loud} aria-label="Sound" onClick={toggleSound}>
          <svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">
            <path d="M4 9.5v5h3.5l4.5 4v-13l-4.5 4z" fill="currentColor" />
            <g fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round">
              {loud ? (
                <>
                  <path d="M15.5 9.2a4 4 0 0 1 0 5.6" />
                  <path d="M18.2 6.8a7.5 7.5 0 0 1 0 10.4" />
                </>
              ) : (
                <path d="M15.5 9.5l5 5m0-5l-5 5" />
              )}
            </g>
          </svg>
        </button>
        {!torn && <p className="pk-hint">{reduce ? 'Press the pack to open it' : 'Drag across the top to tear it open'}</p>}
        <p className="pk-say" aria-live="polite">
          {said}
        </p>
      </div>
      <canvas ref={fx} className="pk-fx" aria-hidden="true" />
    </>
  )
}
