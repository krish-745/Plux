import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { renderToString } from 'react-dom/server'
import { createElement } from 'react'

vi.mock('@/base/glass', () => ({ toast: () => {} }))
vi.mock('@/base/theme', () => ({ feel: () => {} }))

let lock: typeof import('@/mvp/notebook-lock')
let pane: typeof import('./paneState')
let store: typeof import('./store')
let ui: typeof import('./Pane')

beforeEach(async () => {
  vi.resetModules()
  lock = await import('@/mvp/notebook-lock')
  pane = await import('./paneState')
  store = await import('./store')
  ui = await import('./Pane')
  vi.stubGlobal('fetch', vi.fn(async () => { throw new TypeError('fetch failed') }))
  vi.spyOn(console, 'warn').mockImplementation(() => {})
  await store.hydrate() // backend down: the sample notebook
})
afterEach(() => {
  lock.resetNotebookLock()
  pane.closePane()
  vi.unstubAllGlobals()
})

const html = () => renderToString(createElement(ui.NotebookPane))

describe('Notebook side pane (NAV-05)', () => {
  it('is shut until opened, then shows the relevant course book', () => {
    expect(html()).toBe('')
    expect(pane.openPane('Scheduling')).toBe(true)
    const out = html()
    expect(out).toContain('Operating Systems')
    expect(out).toContain('Round robin')
  })

  it('groups the book by unit', () => {
    pane.openPane('Heaps')
    const out = html()
    expect(out).toContain('Data Structures')
    expect(out).toContain('Unit 3')
    expect(out).toContain('Unit 4')
  })

  it('will not open during a check, rapid fire or a timed mock', () => {
    for (const reason of ['check', 'rapid-fire', 'mock'] as const) {
      lock.lockNotebook(reason)
      expect(pane.openPane()).toBe(false)
      expect(pane.paneState().open).toBe(false)
      lock.unlockNotebook()
    }
    expect(pane.openPane()).toBe(true)
  })

  it('shows the closed state if a check starts while it is open, and the button is off', () => {
    pane.openPane()
    lock.lockNotebook('mock')
    const out = html()
    expect(out).toContain('Closed during the check')
    expect(out).not.toContain('Round robin')
    expect(renderToString(createElement(ui.NotebookPaneButton, {}))).toContain('disabled')
    lock.unlockNotebook()
    expect(html()).not.toContain('Closed during the check')
  })

  it('"open my notes" in the dock asks for the pane', () => {
    expect(pane.asksForPane('open my notes')).toBe(true)
    expect(pane.asksForPane('show the notebook please')).toBe(true)
    expect(pane.asksForPane('what is a heap')).toBe(false)
  })
})
