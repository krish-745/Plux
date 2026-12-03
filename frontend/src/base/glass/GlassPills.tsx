'use client'
/*
 * Puts Liquid Glass on the app's existing buttons without touching their call sites: every `.pill` (and every
 * element marked `data-glass`) gets a GlassLayer, portalled into a slot that is its first child. The key (`.accent`, `.light`,
 * `.paper`) is tinted glass in its own primary colour; the resting `.pill` is clear glass over the glow. Quiet pills
 * (`.ghost`, `.ghosted`, `.outline`) keep no surface, and anything inside `[data-glass-off]` stays matte card stock.
 * Without WebGL2 the host keeps its CSS look (the kit's own fallback).
 */
import { useEffect, useState } from 'react'
import { createPortal } from 'react-dom'
import { GlassLayer, type GlassOptics } from './glass-layer'

export const GLASS_HOSTS = '.pill, [data-glass]'
const SKIP = '.ghost, .ghosted, .outline, [data-glass-off], [data-glass-off] *'

export const GLASS_OPTICS: GlassOptics = {
  tintColor: 'rgb(30 30 30)',
  dark: { tint: 0.42 },
  borderAlpha: 0.14,
  shadow: 0.8,
}

type Host = { el: HTMLElement; slot: HTMLSpanElement; id: number; tinted: boolean }

const isKey = (el: Element) => el.matches('.accent, .light, .paper, [data-glass="tinted"]')

/** A host takes the glass when it is a control the student can press, not a quiet or matte one. */
export function wantsGlass(el: Element) {
  return el.matches(GLASS_HOSTS) && !el.matches(SKIP)
}

export function GlassPills({ root }: { root?: () => HTMLElement | null }) {
  const [hosts, setHosts] = useState<Host[]>([])
  useEffect(() => {
    const scope = root?.() ?? document.body
    const known = new Map<HTMLElement, Host>()
    let raf = 0
    let seq = 0
    const scan = () => {
      raf = 0
      let changed = false
      for (const [el, h] of known)
        if (!el.isConnected || !wantsGlass(el) || isKey(el) !== h.tinted) {
          known.delete(el)
          h.slot.remove()
          el.removeAttribute('data-glass-host')
          changed = true
        } else if (h.slot.parentNode !== el) el.prepend(h.slot) // React rewrote the label's text and took the slot with it.
      scope.querySelectorAll<HTMLElement>(GLASS_HOSTS).forEach((el) => {
        // A kit component (GlassButton…) already draws its own glass.
        if (known.has(el) || !wantsGlass(el) || el.hasAttribute('data-glass-host')) return
        // React 19 won't portal into a button whose children are text, so the glass lives in a span of ours,
        // first in the host, positioned over its padding box like the kit's own canvas would be.
        const slot = document.createElement('span')
        slot.className = 'glass-slot'
        slot.setAttribute('aria-hidden', 'true')
        el.prepend(slot)
        el.setAttribute('data-glass-host', '')
        known.set(el, { el, slot, id: ++seq, tinted: isKey(el) })
        changed = true
      })
      if (changed) setHosts([...known.values()])
    }
    const mo = new MutationObserver(() => {
      if (!raf) raf = requestAnimationFrame(scan)
    })
    mo.observe(scope, { childList: true, subtree: true, attributes: true, attributeFilter: ['class', 'data-glass', 'data-glass-off'] })
    scan()
    // The ASCII glow on hover rises under the hand (look-ascii.css reads --px). Written straight onto the one pill.
    const onMove = (e: PointerEvent) => {
      const pill = (e.target as Element | null)?.closest?.<HTMLElement>('.pill')
      if (!pill) return
      const r = pill.getBoundingClientRect()
      pill.style.setProperty('--px', `${Math.round(((e.clientX - r.left) / r.width) * 100)}%`)
    }
    if (matchMedia('(hover: hover) and (pointer: fine)').matches) scope.addEventListener('pointermove', onMove, { passive: true })
    return () => {
      scope.removeEventListener('pointermove', onMove)
      mo.disconnect()
      cancelAnimationFrame(raf)
      for (const h of known.values()) {
        h.slot.remove()
        h.el.removeAttribute('data-glass-host')
      }
    }
  }, [root])
  return (
    <>
      {hosts.map((h) => createPortal(<GlassLayer host={h.el} material={h.tinted ? 'tinted' : 'clear'} tint={0.42} optics={GLASS_OPTICS} />, h.slot, String(h.id)))}
    </>
  )
}

