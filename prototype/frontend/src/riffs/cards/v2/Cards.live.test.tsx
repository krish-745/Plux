// @vitest-environment happy-dom
/* Strict live: the cards draw once /model and /packs land, without waiting for /plan/days (13 s after an API restart). */
import { cleanup, render } from '@testing-library/react'
import { afterAll, afterEach, beforeAll, describe, expect, it, vi } from 'vitest'
import { setStrictLive } from '@/api/client'
import Cards from './Cards'

vi.mock('@/base/Sky', () => ({ default: () => null }))

const json = (body: unknown) => Promise.resolve(new Response(JSON.stringify(body), { status: 200, headers: { 'Content-Type': 'application/json' } }))
let held = false

beforeAll(() => {
  setStrictLive(true)
  vi.stubGlobal('fetch', vi.fn((input: RequestInfo | URL) => {
    const url = String(input instanceof Request ? input.url : input)
    if (held) return new Promise(() => {})
    if (url.includes('/plan/days')) return new Promise(() => {})
    if (url.includes('/model')) return json({ topics: [{ topic: 'graphs', name: 'Graphs', state: 'proven', for_goal: true }] })
    if (url.includes('/packs')) return json({ packs: [] })
    return Promise.reject(new TypeError('unexpected ' + url))
  }))
  vi.stubGlobal('matchMedia', (q: string) => ({ matches: false, media: q, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} }))
})
afterAll(() => { setStrictLive(false); vi.unstubAllGlobals() })
afterEach(() => { cleanup(); held = false })

describe('Cards v2, strict live', () => {
  it('shows a loading line before anything lands', () => {
    held = true
    const { container } = render(<Cards />)
    expect(container.textContent).toContain('Loading your cards')
    expect(container.textContent).not.toContain('Your skill cards')
  })

  it('draws the cards while /plan/days is still pending', async () => {
    const { container, findByText } = render(<Cards />)
    await findByText(/Your skill cards/, undefined, { timeout: 5000 })
    expect(container.textContent).not.toContain('Loading your cards')
  }, 15000)
})
