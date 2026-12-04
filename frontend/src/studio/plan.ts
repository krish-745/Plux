/**
 * The frontend checklist, read from `status.json`: every page (place), every feature, whether it's drawn in the
 * frontend (`design`) and whether it talks to a real backend (`wiring`). Design leads: a feature is ready for the
 * product lead once it's drawn on sample data; wiring follows. Codex owns status.json and keeps it current; Claude doesn't edit it
 * (`frontend/docs/status-refresh.md`). The Studio (#studio/plan), the briefs (#todo/<id>), the switcher and DialKit read it.
 */
import data from './status.json'

export type Design = 'done' | 'partial' | 'todo'
export type Wiring = 'wired' | 'sample' | 'none' | 'unchecked'

export interface PlannedView {
  id: string
  name: string
  /** "Exists", "Partial" or "Missing": the design status in words. */
  status: string
  /** The PRD rows and tickets it serves. */
  rows: string
  /** What the design still needs. */
  lacking: string
  pri: string
  design: Design
  wiring: Wiring
  /** What the backend has for it, in words. */
  backend: string
  /** Where to see it: a /mvp hash or a riff URL. */
  open: string | null
}
export interface Place {
  id: string
  label: string
  isNew: boolean
  /** The screen that exists today for this place, if any. */
  screen: string | null
  /** When this place was last checked against the PRD, tickets, branches and wires. */
  checked: string
  views: PlannedView[]
}

type Raw = { id: string; name: string; src: string; design: string; wiring: string; backend: string; needs: string; open: string | null; pri?: string }
const WORD: Record<Design, string> = { done: 'Exists', partial: 'Partial', todo: 'Missing' }

export const STATUS_UPDATED: string = data.updated

export const PLACES: Place[] = data.places.map((p) => ({
  id: p.id,
  label: p.label,
  isNew: p.isNew,
  screen: p.screen,
  checked: p.checked,
  views: (p.features as Raw[]).map((f) => ({
    id: f.id,
    name: f.name,
    status: WORD[f.design as Design] ?? 'Partial',
    rows: f.src,
    lacking: f.needs,
    pri: f.pri ?? '—',
    design: f.design as Design,
    wiring: f.wiring as Wiring,
    backend: f.backend,
    open: f.open
  }))
}))

export const viewById = (id: string) => {
  for (const p of PLACES) {
    const v = p.views.find((x) => x.id === id)
    if (v) return { place: p, view: v }
  }
  return null
}
