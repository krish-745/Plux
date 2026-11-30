/** Small helpers every Board component shares: type guards, how numbers read, and number choices with traps. */
import type { Option } from './types'

export const isObj = (v: unknown): v is Record<string, unknown> => typeof v === 'object' && v !== null && !Array.isArray(v)
export const isInt = (v: unknown): v is number => typeof v === 'number' && Number.isInteger(v)
export const isNum = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v)
export const isStr = (v: unknown, max = 60): v is string => typeof v === 'string' && v.trim().length > 0 && v.length <= max

/** Numbers as the student reads them: at most two decimals, no trailing zeros. */
export function fmt(n: number) {
  const r = Math.round(n * 100) / 100
  return Object.is(r, -0) ? '0' : String(r)
}
export const vid = (n: number) => `v:${fmt(n)}`
/** Number choices: the answer plus the values a known mistake gives, topped up to four with near misses. */
export function numeric(answer: number, traps: number[], step = 1): Option[] {
  const seen = new Set<string>([fmt(answer)])
  const vals = [answer]
  for (const t of traps) if (Number.isFinite(t) && !seen.has(fmt(t))) seen.add(fmt(t)), vals.push(t)
  for (let k = 1; vals.length < 4 && k < 20; k++)
    for (const t of [answer + k * step, answer - k * step])
      if (vals.length < 4 && t >= 0 && !seen.has(fmt(t))) seen.add(fmt(t)), vals.push(t)
  return vals.sort((a, b) => a - b).map((v) => ({ id: vid(v), label: fmt(v) }))
}
