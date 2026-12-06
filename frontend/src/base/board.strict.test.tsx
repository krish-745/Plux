// @vitest-environment happy-dom
/* Strict live mode with the API down: a chosen student's new Board shows a wait, then that their lessons didn't
   load; never the demo persona's lesson rows or starters. */
import { cleanup, render } from '@testing-library/react'
import { afterAll, afterEach, beforeAll, describe, expect, it, vi } from 'vitest'
import '@/funda/register'
import { setStrictLive } from '@/api/client'
import { Mvp } from '@/mvp/edition'
import LearnBoard from './LearnBoard'

beforeAll(() => {
  setStrictLive(true)
  history.replaceState(null, '', '/mvp?sid=S037#board')
  sessionStorage.setItem('funda-board-intro', '1')
  vi.stubGlobal('fetch', vi.fn(() => Promise.reject(new TypeError('fetch failed'))))
})
afterAll(() => { setStrictLive(false); vi.unstubAllGlobals() })
afterEach(cleanup)

describe('Board, strict live, rejected load', () => {
  it('draws no persona lesson row while loading or after the load fails', async () => {
    const { container, findByText } = render(<Mvp.Provider value><LearnBoard /></Mvp.Provider>)
    expect(container.textContent).toContain('Loading your lessons')
    await findByText(/Your lessons didn’t load/, undefined, { timeout: 8000 })
    const text = container.textContent ?? ''
    for (const t of ['Your plan’s pick', 'One more to prove it', 'Continue:']) expect(text).not.toContain(t)
    expect(container.querySelectorAll('a.row-card')).toHaveLength(0)
  }, 30000)
})
