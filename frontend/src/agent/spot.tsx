/**
 * Pointing at what Plux changed. The surface belongs to other screens, so Plux finds the thing by its words: the
 * smallest card-like element on the surface that holds them. A beam rides its border for a moment, then lets go.
 */
import { useEffect, useRef, useState } from 'react'
import { useTrack } from '@/base/store'
import { agent, point } from './agent'
import { Beam, useReducedMotion } from './fx'
import { live } from '@/base/placeKeep'

const BOX = 'article, li, a, button, section, [class*="card"], [class*="block"], [class*="note"]'
const HOLD_MS = 2600

export function findOnSurface(needle: string, root: ParentNode | null = typeof document !== 'undefined' ? live('.ag-scroll') : null): Element | null {
  if (!root || !needle) return null
  const want = needle.toLowerCase().replace(/\s+/g, ' ').slice(0, 40)
  let best: Element | null = null
  let area = Infinity
  for (const el of root.querySelectorAll(BOX)) {
    if (!(el.textContent ?? '').toLowerCase().replace(/\s+/g, ' ').includes(want)) continue
    const r = el.getBoundingClientRect()
    const a = r.width * r.height
    if (a > 1600 && a < area) {
      best = el
      area = a
    }
  }
  /* Prefer the whole card the words sit on (a note's row, a change's card) when it isn't much bigger. */
  const card = best?.parentElement?.closest('li, article')
  if (best && card && root.contains(card)) {
    const r = card.getBoundingClientRect()
    if (r.width * r.height < area * 4) return card
  }
  return best
}

/** The beam over the element Plux points at. It follows the element while the surface settles or scrolls. */
export default function Spotlight() {
  useTrack(agent)
  const el = agent.target
  const reduced = useReducedMotion()
  const box = useRef<HTMLDivElement>(null)
  const [on, setOn] = useState(false)

  useEffect(() => {
    if (!el) return
    el.scrollIntoView?.({ block: 'center', behavior: reduced ? 'auto' : 'smooth' })
    setOn(true)
    let raf = 0
    const follow = () => {
      const r = el.getBoundingClientRect()
      const b = box.current
      if (b) {
        b.style.transform = `translate(${r.left - 4}px, ${r.top - 4}px)`
        b.style.width = `${r.width + 8}px`
        b.style.height = `${r.height + 8}px`
        b.style.borderRadius = `${(parseFloat(getComputedStyle(el).borderTopLeftRadius) || 12) + 4}px`
      }
      raf = requestAnimationFrame(follow)
    }
    follow()
    const off = window.setTimeout(() => setOn(false), HOLD_MS)
    const gone = window.setTimeout(() => agent.target === el && point(null), HOLD_MS + 700)
    return () => {
      cancelAnimationFrame(raf)
      clearTimeout(off)
      clearTimeout(gone)
    }
  }, [el, reduced])

  if (!el) return null
  return (
    <div ref={box} className="ag-spot" aria-hidden="true">
      <Beam active={on} size="md" strength={1} bright={1.8} className="ag-spot-beam">
        <div className="ag-spot-box" />
      </Beam>
    </div>
  )
}
