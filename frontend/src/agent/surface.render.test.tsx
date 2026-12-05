// @vitest-environment happy-dom
/* The lead's three complaints about the prompt bar and the sidebar (6 Dec), each held by a check:
   a change of place shut and reopened the frame and dropped a half-typed message (every kept place drew its own sidebar and
   its own Surface), the sidebar's scroll did not pin a sent message to the top, and the bar's bloom animated layout. */
import { readFileSync } from 'node:fs'
import { act, cleanup, render } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import '@/funda/register'
import { KeptPlace } from '@/base/sharedTop'
import { Mvp } from '@/mvp/edition'
import AgentLayer from './AgentLayer'
import Surface from './Surface'
import { agent, clearAgent, closeAgent } from './agent'

beforeEach(() => {
  vi.useFakeTimers()
  clearAgent()
  closeAgent()
  delete document.documentElement.dataset.agent
})
afterEach(() => {
  cleanup()
  vi.useRealTimers()
})

const read = (f: string) => readFileSync(new URL(f, import.meta.url), 'utf8')

describe('one sidebar for every kept place', () => {
  const layer = (kept: boolean, shared?: boolean) => (
    <Mvp.Provider value>
      <KeptPlace.Provider value={kept}>
        <AgentLayer look="frame" setLook={() => {}} shared={shared} />
      </KeptPlace.Provider>
    </Mvp.Provider>
  )

  it('a kept place draws none (PlaceKeep draws the one), a place on its own route draws its own', () => {
    const kept = render(layer(true))
    expect(document.querySelectorAll('aside.ag-side').length).toBe(0)
    kept.unmount()
    const own = render(layer(false))
    expect(document.querySelectorAll('aside.ag-side').length).toBe(1)
    own.unmount()
    render(layer(true, true))
    expect(document.querySelectorAll('aside.ag-side').length).toBe(1)
  })
})

describe('a change of place with the sidebar open', () => {
  const surface = (key: string) => (
    <Mvp.Provider value>
      <Surface key={key} top={null} look="frame">
        <p>{key}</p>
      </Surface>
    </Mvp.Provider>
  )

  it('keeps the frame open: it is never shut to full size and armed again', async () => {
    const root = document.documentElement
    const seen: (string | undefined)[] = []
    const watch = new MutationObserver(() => seen.push(root.dataset.agent))
    watch.observe(root, { attributes: true, attributeFilter: ['data-agent'] })
    const view = render(surface('today'))
    act(() => void (agent.open = true))
    expect(root.dataset.agent).toBe('open')
    await act(async () => void (await Promise.resolve()))
    seen.length = 0
    /* Today hides and Plan shows in one commit (React's Activity): the old surface's effects end, the new one's begin */
    view.rerender(surface('plan'))
    await act(async () => void (await Promise.resolve()))
    await act(async () => void vi.advanceTimersByTime(600))
    expect(root.dataset.agent).toBe('open')
    expect(seen.filter((v) => v !== 'open')).toEqual([])
  })

  it('goes with the last surface when the page really unmounts', async () => {
    const view = render(surface('today'))
    act(() => void (agent.open = true))
    view.unmount()
    await Promise.resolve()
    expect(document.documentElement.dataset.agent).toBeUndefined()
  })
})

describe('the sent message is pinned to the top of the sidebar', () => {
  it('the thread viewport anchors the turn at the top (the reply grows under it, the view never follows the end on its own)', () => {
    expect(read('./AgentSidebar.tsx')).toMatch(/<ThreadPrimitive\.Viewport[^>]*turnAnchor="top"/)
  })
})

describe('the prompt bar opens without animating layout', () => {
  it('the bloom behind it fades; it does not grow a 500vw by 400vh box (width and height) under a backdrop blur', () => {
    const css = read('../base/base.css')
    const rule = (sel: string) => css.match(new RegExp(sel.replace(/[.[\]()']/g, '\\$&') + '\\s*\\{([^}]*)\\}'))?.[1] ?? ''
    for (const sel of ["html[data-edition='mvp'] .veil-pool", "html[data-edition='mvp'] .veil.open .veil-pool"]) {
      const body = rule(sel)
      expect(body, sel).toMatch(/opacity/)
      expect(body.match(/transition:[^;]*/)?.[0] ?? '', sel).not.toMatch(/width|height/)
    }
    expect(rule("html[data-edition='mvp'] .veil.open .veil-pool")).not.toMatch(/\b(width|height):/)
  })
})
