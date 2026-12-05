/**
 * Kept places (app/PlaceKeep.tsx) stay mounted once visited. A place that must open fresh, such as Today when
 * onboarding's sweep hands over to it and its opening has to play, is renewed here: its next showing is a new mount.
 */
const gens: Record<string, number> = {}
const subs = new Set<() => void>()
let version = 0

/** the next showing of the place at `path` mounts it anew */
export function renewPlace(path: string) {
  path = path.replace(/\/$/, '')
  gens[path] = (gens[path] ?? 0) + 1
  version++
  subs.forEach((f) => f())
}
export const placeGen = (path: string) => gens[path] ?? 0
export const keepVersion = () => version
export function onKeep(f: () => void) {
  subs.add(f)
  return () => void subs.delete(f)
}

/** Is `el` inside a kept place that is hidden right now (PlaceKeep's wrapper, display none)? */
export const keptAway = (el: Element) => !!el.closest('[data-keep]')?.matches('[style*="none"]')

/** The first match on screen. Kept places stay in the document in the order they were first visited (moving one
    would move the <style> elements inside it, and Chrome restyles the whole page for each), so a hidden copy of the
    shell (.ag-scroll, #ag-input) can come before the live one: a lookup that means "the one on screen" goes here. */
export function live<T extends Element = HTMLElement>(sel: string): T | null {
  for (const el of document.querySelectorAll<T>(sel)) if (!keptAway(el)) return el
  return null
}
