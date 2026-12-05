/**
 * The product surface. At rest it's no box at all (`display: contents`), so every screen lays out exactly as before.
 * When the agent opens, the surface makes room for the sidebar on the left and stays live on the right, the way the
 * Board's stage slides over to uncover its boards: the sky clips to a rounded frame and the place sits inside it.
 *
 * Three ways to make room sit behind the dev picker (`?dev&proto=agent`), on one data attribute:
 *   frame  the place reflows into the frame at full size (picked: text stays readable and everything still works);
 *   card   the whole place scales down into the frame, its desktop layout intact;
 *   push   the place slides right without resizing, its right edge running off screen.
 *
 * The frame is a fixed box with a transform, so the header and the dock (fixed) anchor to it, and an inner scroller
 * takes the page's scroll so the header stays put. The scroll position carries across in both directions.
 */
import { useEffect, useLayoutEffect, useRef, type ReactNode } from 'react'
import { useTrack } from '@/base/store'
import { agent } from './agent'
import { TopSlot, useKeptPlace } from '@/base/sharedTop'

export type SurfaceLook = 'frame' | 'card' | 'push'
export const LOOKS: SurfaceLook[] = ['frame', 'card', 'push']
const CLOSE_MS = 460
/** how many surfaces are on screen (a kept place hidden is not) */
let shown = 0

export function surfaceLook(): SurfaceLook {
  if (typeof location === 'undefined') return 'frame'
  const v = Number(new URLSearchParams(location.search).get('av'))
  return LOOKS[v - 1] ?? 'frame'
}

export default function Surface({ children, top, look }: { children: ReactNode; top: ReactNode; look: SurfaceLook }) {
  useTrack(agent)
  /* a kept place takes the one shared bar (src/base/sharedTop.tsx) instead of drawing its own */
  const kept = useKeptPlace()
  const scroller = useRef<HTMLDivElement>(null)
  const root = typeof document !== 'undefined' ? document.documentElement : null

  /* Open: carry the window's scroll into the frame's scroller, then let CSS make room. */
  useLayoutEffect(() => {
    if (!root) return
    if (agent.open) {
      const y = window.scrollY
      root.dataset.agentLook = look
      measure()
      /* A place that comes on screen while the frame is already open (a kept place shown again) joins it: re-arming
         would shut the frame to full size and open it again, a flash on every change of place. */
      if (root.dataset.agent === 'open' || root.dataset.agent === 'arming') {
        if (scroller.current) scroller.current.scrollTop = 0
        return
      }
      /* The frame gets its box at full size first, so the move to the right has somewhere to start from. */
      root.dataset.agent = 'arming'
      if (scroller.current) scroller.current.scrollTop = y
      void root.offsetWidth
      root.dataset.agent = 'open'
      return
    }
    if (root.dataset.agent !== 'open' && root.dataset.agent !== 'closing') return
    /* Close: the frame grows back, then the scroll goes back to the window. */
    root.dataset.agent = 'closing'
    const t = window.setTimeout(() => {
      const y = scroller.current?.scrollTop ?? 0
      delete root.dataset.agent
      window.scrollTo(0, y)
    }, CLOSE_MS)
    return () => window.clearTimeout(t)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [agent.open])

  useEffect(() => {
    if (root && agent.open) root.dataset.agentLook = look
  }, [look, root])

  /* The card look scales the whole place into the frame: work its numbers out from the window. */
  function measure() {
    if (!root) return
    /* --ag-side and --ag-gap can be tuned live from DialKit, so measure them directly. */
    const side = document.querySelector<HTMLElement>('.ag-side')?.offsetWidth || 280
    const gap = parseFloat(getComputedStyle(root).getPropertyValue('--ag-gap')) || 16
    const pad = 10
    const s = (innerWidth - side - gap * 2 - pad) / innerWidth
    root.style.setProperty('--ag-scale', s.toFixed(4))
    root.style.setProperty('--ag-w', `${Math.round(innerWidth - side - gap * 2 - pad)}px`)
    root.style.setProperty('--ag-y', `${((innerHeight - innerHeight * s) / 2).toFixed(1)}px`)
  }
  useEffect(() => {
    addEventListener('resize', measure)
    return () => removeEventListener('resize', measure)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  /* App scrolls the window to the top on every new place; inside the frame, the scroller does it. */
  useEffect(() => {
    const top = () => {
      if (agent.open && scroller.current) scroller.current.scrollTop = 0
    }
    addEventListener('hashchange', top)
    return () => removeEventListener('hashchange', top)
  }, [])

  /* Gone for good: the frame goes with the last place that held it. A kept place hidden for another one runs this too, and
     that other place is shown in the same commit, so the check waits a tick to see whether any place still holds it. */
  useEffect(() => {
    shown++
    return () => {
      shown--
      queueMicrotask(() => {
        if (!shown && root) delete root.dataset.agent
      })
    }
  }, [root])

  return (
    <div className="ag-surface" data-agent-surface="">
      {kept ? <TopSlot on={!!top} /> : top}
      <div className="ag-scroll" ref={scroller}>
        {children}
      </div>
    </div>
  )
}
