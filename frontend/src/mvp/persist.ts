/**
 * Gap 4 (ONB-11, PROF-07): on /mvp what the student entered survives a reload, so they never repeat themselves.
 * Sample-data stand-in for the backend's memory: the change log, preferences, evidence and the journey are kept in
 * this browser's storage. Every read and write is guarded; with storage blocked the app runs as before, in memory.
 */
import { subscribe } from 'valtio/vanilla'
import { journey } from '@/base/journey'
import { evidence } from './evidence'
import { log } from './log'
import { notebook, retryUnsent } from './notebook'
import { economy } from './economy'
import { prefs } from './prefs'

/* v2: G3 added tallies, levels and read-only flags to the seed; a v1 save would overwrite them with stale cards. */
const KEY = 'funda-mvp-v2'

function read(): Record<string, unknown> | null {
  try {
    const raw = window.localStorage.getItem(KEY)
    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
}
function write() {
  try {
    window.localStorage.setItem(KEY, JSON.stringify({ log, prefs, evidence, notebook: { blocks: notebook.blocks, versions: notebook.versions }, economy, journey: { personaId: journey.personaId, personas: journey.personas, points: journey.points, streak: journey.streak, shelves: journey.shelves, added: journey.added } }))
  } catch {
    /* storage blocked or full: keep going in memory */
  }
}
export function forget() {
  try {
    window.localStorage.removeItem(KEY)
  } catch {
    /* nothing to forget */
  }
}

let started = false
/** Loads what was saved, then saves on every change. Returns a stop function. */
export function startPersist() {
  if (started) return () => {}
  started = true
  const saved = read()
  if (saved) {
    Object.assign(log, saved.log ?? {})
    Object.assign(prefs, saved.prefs ?? {})
    Object.assign(evidence, saved.evidence ?? {})
    /* R-178: what the student saved survives a reload. */
    const nb = saved.notebook as Partial<typeof notebook> | undefined
    if (Array.isArray(nb?.blocks)) notebook.blocks = nb.blocks.map((b) => ({ ...b, fresh: false }))
    if (Array.isArray(nb?.versions)) notebook.versions = nb.versions
    /* R-194: what was spent keeps the lifetime total (and the tier) honest after a reload */
    if (saved.economy) Object.assign(economy, saved.economy)
    const j = (saved.journey ?? {}) as Partial<typeof journey>
    if (j.personas) Object.assign(journey.personas, j.personas)
    for (const k of ['personaId', 'points', 'streak'] as const) if (j[k] !== undefined) (journey as Record<string, unknown>)[k] = j[k]
    if (j.shelves) Object.assign(journey.shelves, j.shelves)
    if (j.added) Object.assign(journey.added, j.added)
  }
  /* NB-10: anything saved but not yet sent goes again at start. */
  if (notebook.blocks.some((b) => b.sync === 'unsent')) void retryUnsent()
  let t = 0
  const later = () => {
    clearTimeout(t)
    t = window.setTimeout(write, 250)
  }
  const stops = [subscribe(log, later), subscribe(prefs, later), subscribe(evidence, later), subscribe(journey, later), subscribe(notebook, later), subscribe(economy, later)]
  return () => {
    stops.forEach((s) => s())
    started = false
  }
}
