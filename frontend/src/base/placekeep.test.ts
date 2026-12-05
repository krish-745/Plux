import { describe, expect, it, vi } from 'vitest'

vi.mock('next/dynamic', () => ({ default: () => () => null }))
vi.mock('next/navigation', () => ({ usePathname: () => '/' }))
vi.mock('@/base/TopBar', () => ({ default: () => null }))
vi.mock('@/base/sharedTop', () => ({ KeptPlace: () => null, topHost: () => null, useTopHomed: () => false }))
vi.mock('@/mvp/edition', () => ({ Mvp: () => null }))

/* The nav sends each place to its latest riff (placeHref). PlaceKeep must keep exactly that page alive, or every
   change of place remounts it (lead, 6 Dec: "whenever we are shifting to other pages, it's really loading again"). */
describe('PlaceKeep keeps the page the nav opens', () => {
  it('has a loader for every place’s latest riff', async () => {
    const { LOAD, PLACES } = await import('../../app/PlaceKeep')
    const { placeHref } = await import('@/base/places')
    for (const id of PLACES) expect(Object.keys(LOAD), `${id} → ${placeHref(id)}`).toContain(placeHref(id))
  })
})
