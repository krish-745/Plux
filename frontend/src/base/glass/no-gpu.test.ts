// @vitest-environment happy-dom
/*
 * PS section 6: the judges' machines have no GPU. Every glass part must draw with WebGL (software WebGL in Chrome
 * with --disable-gpu), never WebGPU. The switch, checkbox and slider import three/webgpu only for its node
 * materials; `forceWebGL: true` keeps the renderer on the WebGL2 backend, and nothing may touch navigator.gpu.
 */
import { readFileSync, readdirSync, statSync } from 'node:fs'
import { join } from 'node:path'
import { afterEach, describe, expect, it, vi } from 'vitest'

const made: Record<string, unknown>[] = []
class Stop extends Error {}

vi.mock('three/webgpu', () => ({
  WebGPURenderer: class {
    constructor(params: Record<string, unknown>) {
      made.push(params)
      throw new Stop()
    }
  }
}))

const SRC = join(__dirname, '..', '..')
const files = (dir: string): string[] =>
  readdirSync(dir).flatMap((f) => {
    const p = join(dir, f)
    if (statSync(p).isDirectory()) return files(p)
    return /\.(ts|tsx)$/.test(f) && !/\.test\.tsx?$/.test(f) ? [p] : []
  })

describe('no GPU needed', () => {
  afterEach(() => {
    delete (navigator as { gpu?: unknown }).gpu
  })

  it('the controls renderer is built with forceWebGL and never reads navigator.gpu', async () => {
    const reads = vi.fn()
    Object.defineProperty(navigator, 'gpu', { configurable: true, get: () => (reads(), undefined) })
    const { getGlassRuntime } = await import('./controls/glass/runtime')
    await expect(getGlassRuntime()).rejects.toBeInstanceOf(Stop)
    expect(made).toHaveLength(1)
    expect(made[0]!.forceWebGL).toBe(true)
    expect(reads).not.toHaveBeenCalled()
  })

  it('no source file asks for WebGPU', () => {
    const hits = files(SRC).filter((p) => /navigator\s*\.\s*gpu|requestAdapter|getContext\(\s*['"]webgpu['"]/.test(readFileSync(p, 'utf8')))
    expect(hits).toEqual([])
  })

  it('every WebGPURenderer in the source forces the WebGL backend', () => {
    for (const p of files(SRC)) {
      const text = readFileSync(p, 'utf8')
      for (const m of text.matchAll(/new\s+(?:THREE\.)?WebGPURenderer\(([^)]*)\)/g)) expect(m[1], p).toMatch(/forceWebGL:\s*true/)
    }
  })
})
