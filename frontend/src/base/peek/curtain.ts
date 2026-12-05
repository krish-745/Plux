/**
 * The card's last frame, kept. When the end-of-page pull commits, the card has flown over the whole screen; the place
 * then changes under it. A copy of the landed card, fixed where it landed and outside the page's tree, holds the screen
 * through the change (the view transition knows it as place-curtain, transitions.css), so the old page never shows
 * again and the new one is never seen half drawn. Once the place has drawn, the curtain lifts: one fade, the title
 * rising a little faster than the sheet, and it is gone. Pure DOM, no React: it outlives the route it was made on.
 */

const LIFT_MS = 420
/** a curtain that was never lifted (the place never came) leaves anyway */
const MAX_MS = 6000

export interface Curtain {
  lift: () => void
}

export function raiseCurtain(card: HTMLElement, inner: HTMLElement | null, side: 'end' | 'start'): Curtain {
  const r = card.getBoundingClientRect()
  const innerT = inner ? getComputedStyle(inner).transform : 'none'
  const wrap = document.createElement('div')
  wrap.className = 'peek-curtain'
  wrap.dataset.side = side
  wrap.setAttribute('aria-hidden', 'true')
  wrap.style.cssText = `left:${r.left}px;top:${r.top}px;width:${r.width}px;height:${r.height}px;view-transition-name:place-curtain`
  const copy = card.cloneNode(true) as HTMLElement
  copy.querySelectorAll('a, [role="status"]').forEach((n) => n.remove())
  copy.removeAttribute('style')
  const page = copy.querySelector<HTMLElement>('.peek-page')
  if (page && innerT && innerT !== 'none') page.style.transform = innerT
  wrap.append(copy)
  document.body.append(wrap)

  let gone = false
  const remove = () => {
    if (gone) return
    gone = true
    wrap.remove()
  }
  const failSafe = window.setTimeout(remove, MAX_MS)
  return {
    lift: () => {
      if (gone) return
      window.clearTimeout(failSafe)
      wrap.style.viewTransitionName = ''
      if (matchMedia('(prefers-reduced-motion: reduce)').matches) return remove()
      /* two frames: the place's first paint is on screen under it before anything moves */
      requestAnimationFrame(() =>
        requestAnimationFrame(() => {
          wrap.dataset.lift = ''
          window.setTimeout(remove, LIFT_MS + 60)
        })
      )
    },
  }
}
