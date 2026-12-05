/**
 * The moment a card turns Proven: a pack to tear open, with the card inside. `openPack(skill)` from anywhere on /mvp;
 * `<PackLayer />` is mounted once by App, next to the open-card layer. The tear, the ribbons and the confetti are the
 * team's own card-pack demo (pouch.ts, NOTICE.md); once it is torn the card is fired up out of the pack and becomes an
 * ordinary open card (OpenCard.tsx), which turns over to its back.
 *
 * The pack flies in and waits, swaying a little, until the student tears it: a drag across the top (past 60% it rips the
 * rest of the way), or Enter or Space on the focused pack. It never tears itself. Then: the torn strip slides off; the card rises out in its foil with a short burst of confetti in
 * its own colours (36 pieces, gone in 0.9 s); the card settles into the open view. Escape skips to the end, the card's
 * last flight cut to about 150ms. Sound is off until someone turns it on with the button in the corner (the sfx hooks are in pouch.ts).
 *
 * Reduced motion: no flight in, no tear to watch, no confetti; a press or Enter opens it and the card fades in under a
 * "Proven" stamp. Nothing happens without input.
 */
import { useEffect, useRef, useState, type ReactNode } from 'react'
import { Dialog, DialogContent } from '@ui-sdk/react/dialog'
import { proxy, ref } from 'valtio'
import { useTrack } from '@/base/store'
import Drift from '@/base/Drift'
import { PROOF_WORD, type Skill } from '@/base/journey'
import { openCard, opened, rushCard } from './OpenCard'
import { ART, artFor } from '../ChalkArt'
import { mountPack } from './pouch'
import { holoOf, sidesOf } from './skill'
import { sound, startSound } from './sfx'

/** A pack from the design system (src/base/cards/Pack.tsx): its own card, skin and print instead of a journey skill's. */
export type PackCard = { front: ReactNode; back?: ReactNode; label: string; mark: string; series: string; count?: string; skin: string; look: string; emboss?: string; colors?: string[]; onTorn?: (close: () => void) => void }
type Packed = { skill: Skill | null; card?: PackCard; home: Element | null; n: number; done: () => void }
export const packed = proxy({ card: null as Packed | null })
let count = 0

/**
 * Opens a pack with this skill's card in it. `home` is where the card goes when it is put back (its slot on the
 * screen behind); without one it fades out. Resolves once the pack has gone: the card put back, or the screen left.
 * While a pack or a card is already open it does nothing and resolves at once.
 */
export function openPack(skill: Skill | null, opts: { home?: Element | null; card?: PackCard } = {}): Promise<void> {
  if (packed.card || opened.card) return Promise.resolve()
  return new Promise((done) => {
    packed.card = ref({ skill, card: opts.card, home: opts.home ?? null, n: ++count, done })
  })
}
/** the pack's layer goes, and whoever is waiting on it hears so */
function clear() {
  const p = packed.card
  packed.card = null
  p?.done()
}

/** the card's own colours, for its confetti: its fill, a lighter and a deeper shade of it, and paper */
function colorsOf(s: Skill) {
  const css = getComputedStyle(document.querySelector('[data-edition]') ?? document.documentElement)
  const v = (n: string) => css.getPropertyValue(n).trim()
  const fill = v(s.proof === 'practising' ? '--c-blue' : s.proof === 'fading' ? '--c-lav' : '--c-pis')
  const paper = v('--paper') || '#f6efe2'
  if (!fill) return undefined
  return [fill, `color-mix(in srgb, ${fill} 60%, white)`, `color-mix(in srgb, ${fill} 70%, black)`, paper]
}

const still = () => typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches

export default function PackLayer() {
  useTrack(packed)
  const p = packed.card
  return p ? <Show key={p.n} p={p} /> : null
}

function Show({ p }: { p: Packed }) {
  const stage = useRef<HTMLDivElement>(null)
  const fx = useRef<HTMLDivElement>(null)
  const [reduce] = useState(still)
  const [state, setState] = useState<'on' | 'out'>('on')
  const [torn, setTorn] = useState(false)
  const [loud, setLoud] = useState(sound.on)
  const [said, say] = useState('')
  const skip = useRef(() => {})

  function close() {
    setState('out')
    setTimeout(clear, 220)
  }

  useEffect(() => {
    if (!stage.current || !fx.current) return
    const s = p.skill
    const c = p.card
    const m = mountPack({
      root: stage.current,
      fx: fx.current,
      mark: c ? c.mark : s!.t,
      series: c ? c.series : PROOF_WORD.proven,
      count: c?.count,
      skin: c?.skin,
      look: c?.look,
      reduce,
      say,
      colors: c ? c.colors : colorsOf(s!),
      emboss: c ? c.emboss : `<svg viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">${ART[artFor(s!.id, s!.art)]!.map((k) => `<path d="${k.d}"/>`).join('')}</svg>`,
      onOpen: (slot, out) => {
        setTorn(true)
        if (c?.onTorn) return c.onTorn(close)
        const sides = c ? { front: c.front, back: c.back, label: c.label, foil: 'none' as const, edge: 'transparent' } : { ...sidesOf(s!), ...holoOf(s!) }
        openCard(slot, { ...sides, bare: true, home: p.home, kick: out.kick, mouth: out.mouth, onClose: close })
      }
    })
    m.hit.focus({ preventScroll: true })
    /* before it is torn, Escape skips to the end; after, the open card has it. A new screen takes the pack away. */
    skip.current = () => {
      if (opened.card) return
      m.skip()
      rushCard()
    }
    const gone = () => clear()
    addEventListener('hashchange', gone)
    return () => {
      removeEventListener('hashchange', gone)
      skip.current = () => {}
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
      <Dialog open modal={!torn} dismissible={false} onDismissAttempt={(details) => details.reason === 'escape-key' && skip.current()}>
        <DialogContent inline className="pk-layer" data-state={state} data-torn={torn ? '' : undefined} data-still={reduce ? '' : undefined} aria-label={`A new card: ${p.card ? p.card.label : p.skill!.t}`} initialFocus={() => stage.current?.querySelector<HTMLElement>('.pk-hit') ?? null}>
          <div className="pk-backdrop" aria-hidden="true" />
          <Drift id="pack-drift" on={!torn} className={torn ? 'pk-drift torn' : 'pk-drift'} />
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
          {reduce && torn && (
            <p className="pk-stamp" aria-hidden="true">
              Proven
            </p>
          )}
          <p className="pk-say" aria-live="polite">
            {said}
          </p>
        </DialogContent>
      </Dialog>
      <div ref={fx} className="pk-fx" aria-hidden="true" />
    </>
  )
}
