// @vitest-environment happy-dom
/* Strict live mode with the API down: Today shows a wait and the load error, never the sample persona's day. */
import { cleanup, render } from '@testing-library/react'
import { afterAll, afterEach, beforeAll, describe, expect, it, vi } from 'vitest'
import { setStrictLive } from '@/api/client'
import { STEP_TITLES } from './strict.fixture'
import Today from './Today'

beforeAll(() => {
  setStrictLive(true)
  vi.stubGlobal('fetch', vi.fn(() => Promise.reject(new TypeError('fetch failed'))))
  vi.stubGlobal('matchMedia', (q: string) => ({ matches: false, media: q, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} }))
})
afterAll(() => { setStrictLive(false); vi.unstubAllGlobals() })
afterEach(cleanup)

describe('Today v3, strict live, rejected load', () => {
  it('draws no sample line while loading or after the load fails', async () => {
    const { container, findByText } = render(<Today />)
    expect(container.textContent).toContain('Loading your day')
    await findByText(/Could not load your day/, undefined, { timeout: 8000 })
    for (const t of STEP_TITLES) expect(container.ownerDocument.body.textContent).not.toContain(t)
  }, 30000)
})
