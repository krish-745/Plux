/**
 * Is a wheel (or key) event inside an open overlay: a dialog, a side sheet, the changes tray? Every page-level wheel
 * handler that steals the wheel (a snap, a step, a pull) asks this first and lets the event be, so the overlay scrolls
 * itself and the page behind never moves under it.
 */
export const OVERLAY = '[role="dialog"], .ui-sheet, .fa-tray'

export function inOverlay(e: Event): boolean {
  const t = e.target
  return t instanceof Element && !!t.closest(OVERLAY)
}
