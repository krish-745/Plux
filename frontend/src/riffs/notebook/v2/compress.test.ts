import { describe, expect, it } from 'vitest'
import { ATTEMPTS, fitBlob, TARGET_BYTES } from './compress'

const blob = (n: number) => new Blob([new Uint8Array(n)])

describe('fitBlob', () => {
  it('takes the first attempt that fits, trying smaller each time', async () => {
    const seen: number[] = []
    const out = await fitBlob(async (side, q) => { seen.push(side * q); return blob(side * q * 200) })
    expect(out && out.size).toBeLessThanOrEqual(TARGET_BYTES)
    expect(seen.length).toBeGreaterThan(1)
    expect(seen.length).toBeLessThanOrEqual(ATTEMPTS.length)
  })
  it('gives null when nothing fits or nothing encodes', async () => {
    expect(await fitBlob(async () => blob(TARGET_BYTES + 1))).toBeNull()
    expect(await fitBlob(async () => null)).toBeNull()
  })
})
