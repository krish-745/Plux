/**
 * A box that never scrolls: what is inside is laid out at its natural size and scaled down, uniformly, to fit the box
 * it is given (the fit.ts idea, applied to the whole canvas region). The content is re-wrapped at the scaled-up width,
 * so a long line gets the room the scale freed instead of staying narrow. It is centred in the box, and it re-fits
 * whenever the box or the content changes size (a morph that resizes the box re-fits every frame).
 */
import { createContext, useContext, useLayoutEffect, useRef, useState, type ReactNode } from 'react'

/** The room a StageFit has, for a figure that sizes itself to the stage (Composed): null outside one. */
export const StageRoom = createContext<{ w: number; h: number } | null>(null)
export const useStageRoom = () => useContext(StageRoom)

/** The smallest a figure is squeezed before it is cropped rather than read at a size nobody can read. */
const MIN_SCALE = 0.5

export default function StageFit({ children, className, natural, align = 'center', hAlign = 'center', grow = 1 }: { children: ReactNode; className?: string; natural?: number; align?: 'center' | 'top'; hAlign?: 'center' | 'start'; grow?: number }) {
  const box = useRef<HTMLDivElement>(null)
  const inner = useRef<HTMLDivElement>(null)
  const [room, setRoom] = useState({ w: 0, h: 0 })
  useLayoutEffect(() => {
    const b = box.current
    const i = inner.current
    if (!b || !i) return
    let raf = 0
    const fit = () => {
      raf = 0
      const bw = b.clientWidth
      const bh = b.clientHeight
      if (!(bw > 0) || !(bh > 0)) return
      setRoom((r) => (r.w === bw && r.h === bh ? r : { w: bw, h: bh }))
      const w0 = natural ?? bw
      i.style.width = `${w0}px`
      let h = i.offsetHeight
      let s = Math.min(natural ? 1 : grow, bh / (h || 1), bw / w0)
      if (s !== 1 && !natural) {
        /* Give the freed width back to the content: the same line wraps less, so it needs less height. */
        i.style.width = `${bw / s}px`
        h = i.offsetHeight
        s = Math.min(s, bh / (h || 1))
      }
      s = Math.max(MIN_SCALE * (natural ? 0 : 1), s)
      const w = natural ? w0 : bw / s
      i.style.width = `${w}px`
      const free = Math.max(0, bh - h * s)
      i.style.transform = `translate(${hAlign === 'start' ? 0 : (bw - w * s) / 2}px, ${align === 'center' ? free / 2 : Math.min(free, 12)}px) scale(${s})`
    }
    const queue = () => {
      if (!raf) raf = requestAnimationFrame(fit)
    }
    fit()
    const ro = new ResizeObserver(queue)
    ro.observe(b)
    ro.observe(i)
    return () => {
      ro.disconnect()
      if (raf) cancelAnimationFrame(raf)
    }
  }, [natural, align, hAlign, grow])
  return (
    <div ref={box} className={className} style={{ position: 'relative', minWidth: 0, minHeight: 0, overflow: 'hidden' }}>
      <div ref={inner} style={{ position: 'absolute', left: 0, top: 0, transformOrigin: '0 0' }}>
        <StageRoom.Provider value={room.h ? room : null}>{children}</StageRoom.Provider>
      </div>
    </div>
  )
}
