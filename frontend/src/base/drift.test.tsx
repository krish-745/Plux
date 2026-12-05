// @vitest-environment happy-dom
import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, render } from '@testing-library/react'
import Drift from './Drift'

const motion = (reduce: boolean) =>
  vi.stubGlobal('matchMedia', (q: string) => ({ matches: reduce && q.includes('reduce'), media: q, addEventListener() {}, removeEventListener() {} }))

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

describe('Drift', () => {
  it('mounts no video under reduced motion: the poster stands in', () => {
    motion(true)
    const { container } = render(<Drift id="mark-word-drift" />)
    expect(container.querySelector('video')).toBeNull()
    expect(container.querySelector('img')?.getAttribute('src')).toBe('/assets/ascii/mark-word-drift-poster.webp')
  })

  it('a loop is a muted inline video with its poster, and the black is dropped by the alpha filter', () => {
    motion(false)
    const { container } = render(<Drift id="mark-word-drift" />)
    const v = container.querySelector('video')!
    expect(v.muted).toBe(true)
    expect(v.getAttribute('poster')).toBe('/assets/ascii/mark-word-drift-poster.webp')
    expect(v.classList.contains('drift-black')).toBe(true)
    expect(document.getElementById('drift-alpha')).not.toBeNull()
  })

  it('a loop that is off never plays', () => {
    motion(false)
    const play = vi.spyOn(HTMLMediaElement.prototype, 'play').mockResolvedValue()
    render(<Drift id="mark-drift" on={false} />)
    expect(play).not.toHaveBeenCalled()
  })

  it('a still is a 1x/2x transparent WebP with no filter', () => {
    motion(false)
    const { container } = render(<Drift id="empty-drift-route" loop={false} />)
    const img = container.querySelector('img')!
    expect(img.getAttribute('srcset')).toContain('empty-drift-route@2x.webp 2x')
    expect(img.classList.contains('drift-black')).toBe(false)
  })
})
