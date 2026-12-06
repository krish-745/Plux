/**
 * One refresh signal for "the plan changed": Plux ran a tool or drew something (agent.ts), or Today approved,
 * declined or put back a change. Pages that show the plan (Today, Plan, You) listen and reload. A window event, so
 * pages kept mounted while hidden (PlaceKeep) hear it too. Other code may listen with the raw name: keep it.
 */
export const PLAN_CHANGED = 'funda:plan-changed'

/** `from` names the sender, so a page that already reloaded itself can skip its own signal. */
export type PlanChange = { from?: string }

export function emitPlanChanged(detail: PlanChange = {}) {
  if (typeof window === 'undefined') return
  window.dispatchEvent(new CustomEvent<PlanChange>(PLAN_CHANGED, { detail }))
}

/** Calls `fn` on every change; returns the unsubscribe. */
export function onPlanChanged(fn: (detail: PlanChange) => void): () => void {
  if (typeof window === 'undefined') return () => {}
  const h = (e: Event) => fn((e as CustomEvent<PlanChange>).detail ?? {})
  window.addEventListener(PLAN_CHANGED, h)
  return () => window.removeEventListener(PLAN_CHANGED, h)
}
