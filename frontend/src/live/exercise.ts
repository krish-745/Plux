/**
 * A line-for-line mirror of the backend's `exercise()` (prototype/api/board/components.py): the question each checked
 * component asks, its choices and its answer. The live server grades; this mirror exists for two jobs only: the mock
 * server (so the Board still grades when the backend is down) and compiling the mock's recorded lessons the way the
 * backend compiles them (prompt, `option-<i>` choices, part targets). If the backend changes, change this with it.
 */
import type { BackendComponent } from './types'

export interface Exercise {
  prompt: string
  /** The right value: a choice label, or a number. */
  value: string | number
  choices: string[]
  parts: string[]
  roundPlaces?: number
}

function winner(scores: number[], labels: string[], lowest = false) {
  const best = lowest ? Math.min(...scores) : Math.max(...scores)
  return labels[scores.indexOf(best)]!
}

function tree(keys: number[], insert: number): Exercise {
  const links = new Map<string, number>()
  const location = (v: number): [number, 'left' | 'right'] => {
    let node = keys[0]!
    for (;;) {
      const side = v < node ? 'left' : 'right'
      const next = links.get(`${node}:${side}`)
      if (next === undefined) return [node, side]
      node = next
    }
  }
  for (const k of keys.slice(1)) {
    const [p, s] = location(k)
    links.set(`${p}:${s}`, k)
  }
  const [parent, side] = location(insert)
  const choices = keys.flatMap((k) => (['left', 'right'] as const).filter((d) => !links.has(`${k}:${d}`)).map((d) => `${d} of ${k}`))
  return { prompt: `Where does ${insert} go?`, value: `${side} of ${parent}`, choices, parts: keys.map((k) => `node:${k}`) }
}

function avgWait(ps: { label: string; arrive: number; burst: number }[]) {
  const left = [...ps]
  let now = 0
  let wait = 0
  while (left.length) {
    now = Math.max(now, Math.min(...left.map((p) => p.arrive)))
    const ready = left.filter((p) => p.arrive <= now).sort((a, b) => a.burst - b.burst || a.arrive - b.arrive || a.label.localeCompare(b.label))
    const job = ready[0]!
    wait += now - job.arrive
    now += job.burst
    left.splice(left.indexOf(job), 1)
  }
  return wait / ps.length
}

const luminance = (c: string) =>
  [1, 3, 5]
    .map((i) => parseInt(c.slice(i, i + 2), 16) / 255)
    .map((x) => (x <= 0.04045 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4))
    .reduce((s, x, i) => s + x * [0.2126, 0.7152, 0.0722][i]!, 0)

export function exercise(d: BackendComponent): Exercise {
  switch (d.component) {
    case 'tree':
      return tree(d.keys, d.insert)
    case 'funnel': {
      const labels = d.stages.map((s) => s.label)
      const rates = d.stages.slice(1).map((s, i) => s.count / d.stages[i]!.count)
      return { prompt: 'Which step loses the largest share?', value: winner(rates, labels.slice(1), true), choices: labels.slice(1), parts: labels.map((_, i) => `stage:${i}`) }
    }
    case 'stack': {
      let r = d.function === 'factorial' ? 1 : 0
      for (let k = 1; k <= d.n; k++) r = d.function === 'factorial' ? r * k : r + k
      return { prompt: `What does ${d.function}(${d.n}) return?`, value: r, choices: [], parts: Array.from({ length: d.n }, (_, i) => `frame:${i}`) }
    }
    case 'table': {
      const labels = d.rows.map((r) => r.label)
      const parts = labels.map((_, i) => `row:${i}`)
      if (d.op === 'reach_impact_effort') return { prompt: 'Which idea scores highest?', value: winner(d.rows.map(({ values: [a, b, c] }) => (a! * b!) / c!), labels), choices: labels, parts }
      const t = d.threshold ?? 0
      const n = d.rows.filter((r) => (d.op === 'at_least' ? r.values[0]! >= t : r.values[0]! > t)).length
      return { prompt: `How many rows have ${d.columns[0]} ${d.op === 'at_least' ? 'at least' : 'greater than'} ${t}?`, value: n, choices: [], parts }
    }
    case 'equation': {
      const v = d.values
      if (d.formula === 'precision') return { prompt: 'What is the precision?', value: v[0]! / (v[0]! + v[1]!), choices: [], parts: ['input:0', 'input:1'] }
      return { prompt: 'What is the ratio of lifetime value to acquisition cost?', value: (v[0]! * v[1]! * v[2]!) / (100 * v[3]!), choices: [], parts: v.map((_, i) => `input:${i}`) }
    }
    case 'schedule':
      return { prompt: 'What is the average wait under shortest job first? Use a fraction or round to three places.', value: avgWait(d.processes), choices: [], parts: d.processes.map((_, i) => `job:${i}`), roundPlaces: 3 }
    case 'matrix': {
      const value = [0, 1].reduce((s, i) => s + d.a[d.row]![i]! * d.b[i]![d.column]!, 0)
      return { prompt: `What goes in row ${d.row + 1}, column ${d.column + 1}?`, value, choices: [], parts: ['left', 'right'] }
    }
    case 'contrast': {
      const [lo, hi] = [luminance(d.foreground), luminance(d.background)].sort((a, b) => a - b)
      const pass = (hi! + 0.05) / (lo! + 0.05) >= (d.size === 'large' ? 3 : 4.5)
      return { prompt: 'Does this text meet WCAG AA contrast?', value: pass ? 'Pass' : 'Fail', choices: ['Pass', 'Fail'], parts: ['swatch'] }
    }
  }
}

/** The backend's `Check.grade`: a choice by `option-<i>`, else a number, a fraction, or a decimal rounded as asked. */
export function grade(ex: Exercise, response: string): boolean {
  if (ex.choices.length) return ex.choices.some((label, i) => response === `option-${i}` && label === ex.value)
  const r = response.trim()
  if (r.length > 32 || !/^[+-]?\d+(?:\.\d+|\/\d+)?$/.test(r)) return false
  const [n, q] = r.includes('/') ? r.split('/').map(Number) : [Number(r), 1]
  if (!q) return false
  const got = n! / q
  const want = Number(ex.value)
  if (Math.abs(got - want) < 1e-9) return true
  return ex.roundPlaces !== undefined && r.includes('.') && Math.abs(got - Math.round(want * 10 ** ex.roundPlaces) / 10 ** ex.roundPlaces) < 1e-9
}
