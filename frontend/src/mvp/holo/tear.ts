/**
 * The shape of a tear across the top of a pack, as pure functions so it can be tested. Ported from the team's own
 * card-pack demo (NOTICE.md). Every tear is its own: how far it climbs or dives across the pack, whether it bows or
 * wanders, where it snags. All numbers are % of the pouch.
 */
import { clamp } from './spring'

/** tear lines sit around this far down the pouch, somewhere between Y_MIN and Y_MAX, in N ragged segments */
export const TEAR = 10.5
export const N = 96
export const Y_MIN = 8
export const Y_MAX = 19.5

/** one point on the line: [x, y, the line's own height, its fine tooth, how much bright metal shows there, how far the hand has bent it] */
export type Jag = [number, number, number, number, number, number]
export type Pt = [number, number]

export function place(q: Jag, bend: number) {
  q[5] = bend
  q[1] = clamp(q[2] + bend, Y_MIN, Y_MAX) + q[3]
}

/** a fresh tear line, and how tightly its strip curls. `rand(a, b)` is uniform in [a, b). */
export function makeTear(rand: (a: number, b: number) => number, chance: () => number = Math.random) {
  const roll = rand(0.65, 1.4)
  const slope = rand(-7.5, 7.5)
  const bow = rand(-3, 3)
  const freq = rand(1.5, 3.5)
  const ph = rand(0, 6.28)
  const wob = rand(0.3, 1.1)
  const y0 = rand(10.5, 14)
  let walk = 0
  const jag = Array.from({ length: N + 1 }, (_, i): Jag => {
    const x = (i / N) * 100
    const s = x / 50 - 1
    /* it wanders, and now and then it snags and jumps */
    walk = clamp(walk + rand(-0.25, 0.25) + (chance() < 0.05 ? rand(-1.5, 1.5) : 0), -2.2, 2.2)
    const q: Jag = [
      i && i < N ? x + rand(-0.3, 0.3) : x,
      0,
      y0 + slope * s + bow * (1 - s * s) + wob * Math.sin(s * freq * Math.PI + ph) + walk,
      rand(-0.42, 0.42) + (chance() < 0.14 ? rand(-1.2, 1.2) : 0),
      chance() < 0.12 ? rand(1.2, 2.1) : rand(0.35, 1.1),
      0
    ]
    place(q, 0)
    return q
  })
  return { jag, roll }
}

/** the part not torn yet follows the hand: pull down and it dives, pull up and it climbs. What is torn stays as it was. */
export function steer(jag: Jag[], p: number, dir: 1 | -1, k: number) {
  const i0 = clamp(Math.round((dir > 0 ? p : 1 - p) * N), 0, N)
  for (let i = i0 + dir; i >= 0 && i <= N; i += dir) place(jag[i]!, jag[i0]![5] + (k * Math.abs(i - i0) * 100) / N)
}

/** the line's height at x */
export function yAt(jag: Jag[], x: number) {
  const f = (clamp(x, 0, 100) / 100) * N
  const i = Math.min(N - 1, f | 0)
  return jag[i]![1] + (jag[i + 1]![1] - jag[i]![1]) * (f - i)
}
/** the lowest the line goes: the pack's mouth */
export const deepest = (jag: Jag[]) => Math.max(...jag.map((q) => q[1]))

export const poly = (a: ReadonlyArray<readonly number[]>) => `polygon(${a.map(([x, y]) => `${(+x!).toFixed(2)}% ${(+y!).toFixed(2)}%`).join(',')})`
/** back faces are turned 180deg, so their x runs the other way */
export const mirror = (a: ReadonlyArray<readonly number[]>): Pt[] => a.map(([x, y]) => [100 - x!, y!])
/** a thin strip along a torn edge, as wide as the metal showing at each point */
export const band = (a: ReadonlyArray<readonly number[]>, sign: number): Pt[] => [...a.map(([x, y]) => [x!, y!] as Pt), ...a.slice().reverse().map((q) => [q[0]!, q[1]! + sign * q[4]!] as Pt)]
