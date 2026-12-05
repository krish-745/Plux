/**
 * Checkpoints: places and states the product lead jumps straight into from DialKit (Product → Jump), instead of
 * clicking through. Each one sets the hash and, where a place keeps its part in a store (Plan's distance, You's side
 * and tab), that store too. Dev only (/mvp?dev).
 */
import { agent, ask, clearAgent, closeAgent } from '@/agent/agent'
import { plan } from '@/riffs/plan/v1/state'
import { you } from '@/riffs/you/v1/state'
import type { Dist } from '@/riffs/plan/v1/data'
import type { SectionId } from '@/riffs/you/v1/state'
import { PLACES } from '@/studio/plan'

export interface Checkpoint {
  label: string
  go: () => void
}

const to = (hash: string) => {
  closeAgent()
  agent.talk = false
  location.hash = hash
}
const planAt = (d: Dist) => () => {
  plan.dist = d
  to('map')
}
const youAt = (s: SectionId | null) => () => {
  you.side = s ? 'back' : 'front'
  if (s) you.section = s
  to('you')
}

export const CHECKPOINTS: Checkpoint[] = [
  { label: 'Onboarding: start', go: () => to('welcome') },
  { label: 'Today', go: () => to('today') },
  { label: 'Today: changes', go: () => to('today/changes') },
  { label: 'Today: cards', go: () => to('today/cards') },
  { label: 'Today: coming up', go: () => to('today/coming') },
  { label: 'Plan: today', go: planAt('today') },
  { label: 'Plan: this week', go: planAt('week') },
  { label: 'Plan: semester', go: planAt('semester') },
  { label: 'Plan: degree', go: planAt('degree') },
  { label: 'Plan: exam', go: () => to('map/exam') },
  { label: 'Board: lessons', go: () => to('board') },
  { label: 'Board: Recursion lesson', go: () => to('board/recursion') },
  { label: 'Board: SQL lesson', go: () => to('board/sql') },
  { label: 'Arena', go: () => to('arena') },
  { label: 'Arena: OA mock', go: () => to('arena/mock') },
  { label: 'Arena: OS midsem mock', go: () => to('arena/mock/os-midsem') },
  { label: 'Arena: practice (trees)', go: () => to('arena/practice/trees') },
  { label: 'Arena: sprint game', go: () => to('arena/studio/game') },
  { label: 'Arena: tech interview', go: () => to('arena/room/tech') },
  { label: 'Arena: viva', go: () => to('arena/room/viva') },
  { label: 'Arena: professor', go: () => to('arena/room/prof') },
  { label: 'Arena: pitch', go: () => to('arena/room/pitch') },
  { label: 'Notebook', go: () => to('notebook') },
  { label: 'You: the pass', go: youAt(null) },
  { label: 'You: what I think', go: youAt('beliefs') },
  { label: 'You: proof', go: youAt('proof') },
  { label: 'You: what I keep', go: youAt('keeps') },
  { label: 'You: record', go: youAt('record') },
  { label: 'You: rewards', go: youAt('rewards') },
  { label: 'You: shop', go: youAt('shop') },
  { label: 'You: settings', go: youAt('settings') },
  {
    label: 'Sidebar: a conversation',
    go: () => {
      to('today')
      clearAgent()
      window.setTimeout(() => ask('What should I do next?'), 300)
    }
  },
  { label: 'Just talk', go: () => (to('today'), (agent.talk = true)) },
  { label: 'Studio: checklist', go: () => to('studio/plan') }
]

export const checkpoint = (label: string) => CHECKPOINTS.find((c) => c.label === label)

/** How much of a place is drawn: done counts 1, partial half (the checklist's design field, status.json). */
export function drawn(views: { design: string }[]) {
  if (!views.length) return 0
  const n = views.reduce((s, v) => s + (v.design === 'done' ? 1 : v.design === 'partial' ? 0.5 : 0), 0)
  return Math.round((n / views.length) * 100)
}
export const OVERALL = drawn(PLACES.flatMap((p) => p.views))
