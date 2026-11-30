// @vitest-environment happy-dom
import { describe, expect, it } from 'vitest'
import { act } from 'react'
import { createRoot } from 'react-dom/client'
import { PLACES, viewById } from './plan'
import { STUDIO_SUBS } from './subs'
import Switcher from './Switcher'

describe('the design plan', () => {
  it('gives every view a unique id its brief can find', () => {
    const ids = PLACES.flatMap((p) => p.views.map((v) => v.id))
    expect(new Set(ids).size).toBe(ids.length)
    for (const id of ids) expect(viewById(id)?.view.id).toBe(id)
  })

  it('names each Studio page once', () => {
    const ids = STUDIO_SUBS.map((s) => s.id)
    expect(new Set(ids).size).toBe(ids.length)
    expect(ids).toEqual(expect.arrayContaining(['', 'system', 'lab', 'cards', 'plan']))
  })
})

describe('the switcher', () => {
  it('names where you are on its trigger', async () => {
    location.hash = `#todo/${PLACES[1]!.views[0]!.id}`
    const el = document.createElement('div')
    document.body.append(el)
    const root = createRoot(el)
    await act(async () => root.render(<Switcher screen="todo" screens={[{ id: 'today', label: 'Home' }]} />))
    const trigger = el.querySelector('[data-slot="menu-trigger"]')!
    expect(trigger.getAttribute('aria-label')).toContain(PLACES[1]!.label)
    expect(trigger.getAttribute('aria-label')).toContain(PLACES[1]!.views[0]!.name)
    await act(async () => root.unmount())
  })
})
