import { createHash } from 'node:crypto'
import { existsSync, readFileSync, writeFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import { BotEngine } from './engine'
import { EXPRESSIONS } from './expressions'
import { RAYON } from './repere'
import { SHAPES } from './skins'
import { STATES } from './states'

/**
 * Funda's restyle may change how the avatar looks, never how it moves.
 * The lock holds a hash of every frame the untouched upstream engine produced:
 * every state on every shape, every expression at rest, and every state-to-state fade.
 * Regenerate only from pristine upstream code: UPDATE_MOTION_LOCK=1 pnpm test.
 */
const LOCK = fileURLToPath(new URL('./motion-lock.json', import.meta.url))
const STEP = 1 / 30

function hash(value: unknown): string {
  return createHash('sha256').update(JSON.stringify(value)).digest('hex')
}

function run(engine: BotEngine, from: number, to: number): unknown[] {
  const frames: unknown[] = []
  for (let t = from; t <= to; t += STEP) frames.push(engine.sample(t))
  return frames
}

function compute(): Record<string, string> {
  const out: Record<string, string> = {}

  for (const shape of SHAPES) {
    for (const state of STATES) {
      const engine = new BotEngine(RAYON, state.id, shape.radii, null)
      out[`state/${shape.id}/${state.id}`] = hash(run(engine, 0, state.duration))
    }
  }

  for (const expression of EXPRESSIONS) {
    const engine = new BotEngine(RAYON, 'idle', null, expression)
    out[`expression/${expression.id}`] = hash(run(engine, 0, 8))
  }

  for (const a of STATES) {
    for (const b of STATES) {
      if (a.id === b.id) continue
      const engine = new BotEngine(RAYON, a.id, null, null)
      engine.setState(b.id, 1)
      out[`fade/${a.id}/${b.id}`] = hash(run(engine, 1, 1 + b.morph + 0.2))
    }
  }

  return out
}

describe('motion lock', () => {
  it('produces the exact frames of the upstream engine', () => {
    const current = compute()
    if (process.env.UPDATE_MOTION_LOCK) writeFileSync(LOCK, JSON.stringify(current, null, 1))
    expect(existsSync(LOCK)).toBe(true)
    expect(current).toEqual(JSON.parse(readFileSync(LOCK, 'utf8')))
  })
})
