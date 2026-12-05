// @vitest-environment happy-dom
import { cleanup, render } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'
import { MOCK_LESSONS } from '@/live/mock'
import { DNS_RECORDS, DNS_SPEED } from '@/live/mockComposed'
import { Compose, ComposeLayout } from '@/live/schema/blocks'
import Composed from './Composed'
import { MAX_SCALE, contentView, fitScale, stageHeight } from './fit'

afterEach(cleanup)

const layout = ComposeLayout.parse(DNS_RECORDS.layout)

describe('fit to stage', () => {
  it('crops the empty margin of the 640 x 380 box to what was laid out', () => {
    const v = contentView(layout)
    expect(v.w).toBe(layout.w + 16)
    expect(v.h).toBeLessThan(layout.h / 2)
    expect(v.x).toBeLessThan(0)
  })

  it('keeps a bar and its value inside the view', () => {
    const l = ComposeLayout.parse(DNS_SPEED.layout)
    const v = contentView(l)
    const tall = l.boxes.map((b) => b.bar).filter(Boolean).sort((a, b) => b!.h - a!.h)[0]!
    expect(v.y).toBeLessThanOrEqual(tall.base - tall.h - 20)
  })

  it('scales uniformly to the tighter side, never past the maximum, and leaves an unmeasured stage at 1', () => {
    const view = { x: 0, y: 0, w: 640, h: 150 }
    expect(fitScale(view, { w: 960, h: 540 })).toBeCloseTo(1.5)
    expect(fitScale(view, { w: 960, h: 120 })).toBeCloseTo(0.8)
    expect(fitScale(view, { w: 4000, h: 4000 })).toBe(MAX_SCALE)
    expect(fitScale(view, { w: 0, h: 0 })).toBe(1)
  })

  it('takes the canvas under the title and above the dock', () => {
    expect(stageHeight(900)).toBe(540)
    expect(stageHeight(400)).toBe(300)
    expect(stageHeight(2000)).toBe(620)
  })
})

describe('the figure on the Board', () => {
  it('sizes its frame to the content times the scale and sets one unit for every block', () => {
    const rect = { width: 960, height: 0, x: 0, y: 0, top: 0, left: 0, right: 960, bottom: 0, toJSON: () => ({}) } as DOMRect
    const real = HTMLElement.prototype.getBoundingClientRect
    HTMLElement.prototype.getBoundingClientRect = () => rect
    try {
      const data = Compose.parse(DNS_RECORDS.data)
      const { container } = render(<Composed id="fig" data={data} layout={layout} marked={new Set()} />)
      const v = contentView(layout)
      const scale = Math.min(960 / v.w, stageHeight(window.innerHeight) / v.h, MAX_SCALE)
      const frame = container.querySelector<HTMLElement>('.bk-frame')!
      expect(frame.style.getPropertyValue('--u')).toBe(`${scale}px`)
      expect(parseFloat(frame.style.width)).toBeCloseTo(v.w * scale, 3)
      expect(parseFloat(frame.style.height)).toBeCloseTo(v.h * scale, 3)
      expect(Number(container.querySelector('[data-compose]')!.getAttribute('data-scale'))).toBeCloseTo(scale, 3)
    } finally {
      HTMLElement.prototype.getBoundingClientRect = real
    }
  })

  it('every pattern has a mock lesson', () => {
    const templates = ['dns_lookup', 'dns_tree', 'dns_records', 'dns_speed', 'dns_steps'].flatMap((k) =>
      MOCK_LESSONS.get(k)!.beats.flatMap((b) => b.commands.flatMap((c) => (c.command === 'board_draw' && c.data.component === 'compose' ? [c.data.template] : [])))
    )
    expect(new Set(templates)).toEqual(new Set(['chain', 'compare', 'tree', 'grid', 'axis', 'stack']))
  })
})
