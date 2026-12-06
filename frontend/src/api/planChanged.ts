/**
 * One module for "the plan just changed": it lives in base/planChanged.ts (the event name 'funda:plan-changed' is the
 * same for every sender). This file keeps the older import path and the older name `planChanged` working, so the
 * sidebar's approve card (agent/Proposal) and v2-final's senders (agent.ts, Today) reach the same listeners.
 */
export { emitPlanChanged as planChanged, onPlanChanged, PLAN_CHANGED, type PlanChange } from '@/base/planChanged'
