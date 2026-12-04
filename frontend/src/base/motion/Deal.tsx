'use client'
/*
 * Deal: a row of cards dealt from one deck, the way a hand deals them. Every card starts on the deck (one point,
 * stacked, a touch smaller and turned a few degrees), then slides to its own place and squares up as it lands. The
 * first leaves at once; each next one follows a little sooner than the last, so the hand speeds up (non-uniform
 * stagger, the whole deal inside about half a second). It is a rare moment: a row arriving, a new round. It plays on
 * mount and again whenever `deal` changes; nothing else re-deals.
 *
 * Motion: WAAPI on transform and opacity only, on --m-spring-soft, so a card overshoots its place by a hair and
 * settles. Reduced motion: the cards fade in together, in place.
 */
import { useLayoutEffect, useRef, type CSSProperties, type ElementType, type ReactNode } from 'react'

export type DeckAt = 'left' | 'right' | 'center' | 'below'

/** How long one card takes from the deck to its place. */
export const DUR = 380
/** Turns the deck gives each card in order, in degrees: alternating, never the same twice in a row. */
const TILT = [-7, 5, -4, 6, -5, 3, -6, 4]
/** Delay before each card leaves the deck, in ms: the gaps shrink (60, 48, 38, 31, 26…) as the hand speeds up. */
export function dealDelays(n: number) {
  const out: number[] = []
  let t = 0
  let gap = 60
  for (let i = 0; i < n; i++) {
    out.push(Math.round(t))
    t += gap
    gap = Math.max(26, gap * 0.8)
  }
  return out
}

function deckPoint(box: DOMRect, at: DeckAt) {
  if (at === 'left') return { x: box.left - 24, y: box.top + box.height / 2 }
  if (at === 'right') return { x: box.right + 24, y: box.top + box.height / 2 }
  if (at === 'center') return { x: box.left + box.width / 2, y: box.top + box.height / 2 }
  return { x: box.left + box.width / 2, y: box.bottom + 40 }
}

export function Deal({
  children,
  deal = 0,
  from = 'left',
  as: Tag = 'div',
  className,
  style
}: {
  children: ReactNode
  /** Change it to deal the row again. */
  deal?: unknown
  from?: DeckAt
  as?: ElementType
  className?: string
  style?: CSSProperties
}) {
  const ref = useRef<HTMLElement>(null)

  useLayoutEffect(() => {
    const host = ref.current
    if (!host) return
    const cards = Array.from(host.children) as HTMLElement[]
    // No Web Animations (a test DOM, an old browser): the cards are simply in place.
    if (!cards.length || typeof cards[0]!.animate !== 'function') return
    const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches
    const css = getComputedStyle(host)
    const ease = css.getPropertyValue('--m-spring-soft').trim() || 'cubic-bezier(0.22, 1, 0.36, 1)'
    const speed = Number(css.getPropertyValue('--m-speed')) || 1
    if (reduce) {
      const runs = cards.map((c) => c.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 200 * speed, easing: 'ease-out', fill: 'backwards' }))
      return () => runs.forEach((a) => a.cancel())
    }
    const deck = deckPoint(host.getBoundingClientRect(), from)
    const delays = dealDelays(cards.length)
    const runs = cards.map((card, i) => {
      const b = card.getBoundingClientRect()
      const dx = deck.x - (b.left + b.width / 2)
      const dy = deck.y - (b.top + b.height / 2)
      const tilt = TILT[i % TILT.length]!
      // Cards further down the deck sit a hair lower in the stack, so the deck reads as a deck, not one card.
      const depth = Math.min(i, 4) * 1.5
      return card.animate(
        [
          { transform: `translate(${dx}px, ${dy + depth}px) rotate(${tilt}deg) scale(0.94)`, opacity: 0 },
          { opacity: 1, offset: 0.18 },
          { transform: 'none', opacity: 1 }
        ],
        { duration: DUR * speed, delay: delays[i]! * speed, easing: ease, fill: 'backwards' }
      )
    })
    return () => runs.forEach((a) => a.cancel())
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [deal, from])

  return (
    <Tag ref={ref} className={className} style={style} data-deal="">
      {children}
    </Tag>
  )
}

export default Deal
