/**
 * "The plan just changed": an approved proposal (the sidebar's card) tells the place on screen to read its plan again,
 * so the student sees the move at once. Plan and Today listen; nothing else is sent.
 */
const EV = 'funda:plan-changed'

export function planChanged() {
  if (typeof window !== 'undefined') window.dispatchEvent(new Event(EV))
}

/** Calls `fn` on each change; returns the unsubscribe. */
export function onPlanChanged(fn: () => void): () => void {
  if (typeof window === 'undefined') return () => {}
  window.addEventListener(EV, fn)
  return () => window.removeEventListener(EV, fn)
}
