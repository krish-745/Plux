/**
 * "The plan just changed": an approved proposal (the sidebar's card) tells the place on screen to read its plan again,
 * so the student sees the move at once. One module carries the event (base/planChanged.ts, `funda:plan-changed`);
 * this keeps the demo's two names working on top of it.
 */
import { emitPlanChanged, onPlanChanged as onChange } from '@/base/planChanged'

export function planChanged() {
  emitPlanChanged({ from: 'proposal' })
}

/** Calls `fn` on each change; returns the unsubscribe. */
export function onPlanChanged(fn: () => void): () => void {
  return onChange(() => fn())
}
