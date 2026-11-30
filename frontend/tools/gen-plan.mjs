/**
 * Regenerates src/studio/plan.ts from ops/design-gaps-prd-v2.md section 2 (the view-by-view map).
 * Run from frontend/: `node tools/gen-plan.mjs`. Edit the note, never the generated rows.
 */
import { readFileSync, writeFileSync } from 'node:fs'

const NOTE = '../ops/design-gaps-prd-v2.md'
const OUT = 'src/studio/plan.ts'
/* heading in the note → the place's id, and the /mvp screen that draws it today */
const PLACE = {
  Onboarding: { id: 'onboarding', screen: 'welcome' },
  Today: { id: 'today', screen: 'today' },
  Plan: { id: 'plan', screen: 'map' },
  Board: { id: 'board', screen: 'board' },
  Arena: { id: 'arena', screen: 'arena' },
  Notebook: { id: 'notebook', screen: 'notebook' },
  You: { id: 'you', screen: 'you' },
  'Dock and Just talk': { id: 'dock', screen: 'today', label: 'Dock' },
  'Admin and eval lab': { id: 'admin', screen: 'admin', label: 'Admin' }
}
const slug = (s) => s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')
const clean = (s) => s.replace(/\*\*/g, '').replace(/`/g, '').trim()

const md = readFileSync(NOTE, 'utf8')
const sec = md.split(/^## 2\./m)[1].split(/^## 3\./m)[0]
const places = []
let cur = null
for (const line of sec.split('\n')) {
  const h = line.match(/^### (.+?)( \(new place\))?$/)
  if (h) {
    const p = PLACE[h[1]]
    if (!p) throw new Error(`unknown place heading: ${h[1]}`)
    cur = { id: p.id, label: p.label ?? h[1], isNew: !!h[2], screen: p.screen, views: [] }
    places.push(cur)
    continue
  }
  if (!cur || !line.startsWith('| ') || line.startsWith('| View') || line.startsWith('| ---')) continue
  const [name, status, rows, lacking, pri] = line.split('|').slice(1, -1).map(clean)
  cur.views.push({ id: `${cur.id}-${slug(name.replace(/"/g, ''))}`, name, status, rows, lacking, pri })
}

const head = `/**
 * What PRD v2 still needs from design, view by view. Generated from \`ops/design-gaps-prd-v2.md\` (section 2) by
 * \`node tools/gen-plan.mjs\`; regenerate when that note changes, don't edit rows here. The review strip and the Studio read it.
 */
export interface PlannedView {
  id: string
  name: string
  status: string
  rows: string
  lacking: string
  pri: string
}
export interface Place {
  id: string
  label: string
  isNew: boolean
  /** The screen that exists today for this place, if any. */
  screen: string | null
  views: PlannedView[]
}
`
const tail = `
export const viewById = (id: string) => {
  for (const p of PLACES) {
    const v = p.views.find((x) => x.id === id)
    if (v) return { place: p, view: v }
  }
  return null
}
`
writeFileSync(OUT, `${head}\nexport const PLACES: Place[] = ${JSON.stringify(places, null, 2)}\n${tail}`)
const tally = {}
for (const p of places) for (const v of p.views) tally[v.status] = (tally[v.status] ?? 0) + 1
console.log('wrote', OUT, tally)
