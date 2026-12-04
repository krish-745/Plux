/**
 * A place being pulled toward: the top nav's tile for it opens to show its name, and a ring round its icon fills with
 * the pull (agentiquette.dev's end-of-chapter pill, moved onto our own tile). Which tile is pulled is state (TabBar
 * re-renders once when it changes); how far is a CSS variable on <html>, written every frame without a render.
 */
import { proxy } from 'valtio/vanilla'

export const navPull = proxy({ id: null as string | null })

/** p in 0..1; null lets go of the tile. */
export function pullTo(id: string | null, p = 0) {
  if (navPull.id !== id) navPull.id = id
  document.documentElement.style.setProperty('--nav-pull', String(Math.max(0, Math.min(1, p))))
}
