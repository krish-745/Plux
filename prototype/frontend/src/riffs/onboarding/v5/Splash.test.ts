import { readdirSync, readFileSync, statSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { describe, expect, it } from 'vitest'

function sources(dir: string): string[] {
  return readdirSync(dir).flatMap((f) => {
    const p = join(dir, f)
    if (statSync(p).isDirectory()) return sources(p)
    return /\.tsx?$/.test(f) && !f.endsWith('.test.ts') ? [p] : []
  })
}

describe('the splash runs without a GPU (PS section 6)', () => {
  it('no source uses the WebGPU-only shaders package or asks for WebGPU', () => {
    for (const f of sources(resolve(__dirname, '../../../'))) {
      const src = readFileSync(f, 'utf8')
      expect(src, f).not.toMatch(/from 'shaders[/']/)
      expect(src, f).not.toMatch(/navigator\.gpu|getContext\(['"]webgpu/)
    }
  })
})
