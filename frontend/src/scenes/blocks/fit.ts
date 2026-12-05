/**
 * Fit-to-stage for a composed figure. The server's layout stays the source of every position and every wrap: the
 * Board may only scale it, uniformly, and crop the empty margin around what was laid out so a short figure is centred
 * on the stage instead of sitting in the top of a 640 x 380 box. One layout pixel then becomes `scale` screen pixels.
 */
import type { ComposeLayoutT } from '@/live/schema/blocks'

export interface View { x: number; y: number; w: number; h: number }

/** The largest a figure is blown up, so two blocks never read as a poster. */
export const MAX_SCALE = 2.2
/** Air kept around the laid-out content, in layout pixels. */
const PAD = 8
/** What sticks out of a box: a bar's value above its top, a bracket's arms above its row. */
const BAR_TEXT = 26
const BRACE = 12

/** The box that just holds everything the layout drew (boxes, bars with their values, brackets, axis). */
export function contentView(layout: Pick<ComposeLayoutT, 'w' | 'h' | 'boxes'>): View {
  let [x0, y0, x1, y1] = [Infinity, Infinity, -Infinity, -Infinity]
  const grow = (a: number, b: number, c: number, d: number) => {
    x0 = Math.min(x0, a); y0 = Math.min(y0, b); x1 = Math.max(x1, c); y1 = Math.max(y1, d)
  }
  for (const b of layout.boxes) {
    grow(b.x, b.type === 'bracket' ? b.y - BRACE : b.y, b.x + b.w, b.y + b.h)
    if (b.bar) grow(b.bar.x, b.bar.base - b.bar.h - BAR_TEXT, b.bar.x + b.bar.w, b.bar.base)
  }
  if (!Number.isFinite(x0)) return { x: 0, y: 0, w: layout.w, h: layout.h }
  return { x: x0 - PAD, y: y0 - PAD, w: x1 - x0 + 2 * PAD, h: y1 - y0 + 2 * PAD }
}

/** The uniform scale that fits `view` in the stage, never above `max`. An unmeasured stage leaves the layout at 1:1. */
export function fitScale(view: View, stage: { w: number; h: number }, max = MAX_SCALE): number {
  if (!(stage.w > 0) || !(stage.h > 0) || !(view.w > 0) || !(view.h > 0)) return 1
  return Math.min(stage.w / view.w, stage.h / view.h, max)
}

/** The height a figure may take: the canvas under the title and above the dock. */
export const stageHeight = (viewport: number) => Math.min(620, Math.max(300, viewport - 360))
