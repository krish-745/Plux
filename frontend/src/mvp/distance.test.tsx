// @vitest-environment happy-dom
import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'
import { journey } from '@/base/journey'
import CalendarStep from './CalendarStep'
import { TodayView, WeekView, todaySlots } from './Distance'
import { candidates, exploring, rank } from './next'
import { log } from './log'

afterEach(() => {
  cleanup()
  log.today = 0
  journey.personaId = 'sde'
})

describe('Plan at a distance (PLAN-04)', () => {
  it('today shows a different step in each slot, and the bus ride matches Home (review P2)', () => {
    render(<TodayView />)
    const slots = todaySlots()
    expect(slots.find((s) => s.m === 10)?.best?.id).toBe(rank(candidates(), 10, exploring())[0]?.id)
    const ids = slots.flatMap((s) => (s.best ? [s.best.id] : []))
    expect(new Set(ids).size).toBe(ids.length)
    expect(screen.getAllByText('Keep your Recursion card')).toHaveLength(1)
  })
  it('the week opens with the sprint ten days before the exam (MVP-09)', () => {
    log.today = 10
    render(<WeekView />)
    expect(screen.getByText(/Operating Systems mid-sem, 9 days/)).toBeTruthy()
    expect(screen.getAllByText('Scheduling').length).toBeGreaterThanOrEqual(7)
  })
  it('no sprint for the founder journey', () => {
    log.today = 10
    journey.personaId = 'pm'
    render(<WeekView />)
    expect(screen.queryByText(/mid-sem/)).toBeNull()
  })
})

describe('the calendar slot (HOME-08)', () => {
  it('marks out of range get an error beside the field', async () => {
    render(<CalendarStep phase="marks" />)
    const input = screen.getByLabelText('Mid-sem marks, out of 30') as HTMLInputElement
    const { fireEvent } = await import('@testing-library/react')
    fireEvent.change(input, { target: { value: '45' } })
    fireEvent.click(screen.getByRole('button', { name: 'Save marks' }))
    expect(screen.getByText('Enter a number from 0 to 30.')).toBeTruthy()
    expect(input.getAttribute('aria-invalid')).toBe('true')
  })
})

import VoicePick from './VoicePick'
import { prefs } from './prefs'
describe('voice (YOU-05)', () => {
  it('is one choice of three, and the sample follows it', async () => {
    const { fireEvent } = await import('@testing-library/react')
    render(<VoicePick />)
    fireEvent.click(screen.getByRole('radio', { name: /Crisp/ }))
    expect(screen.getByRole('radio', { name: /Crisp/ }).getAttribute('aria-checked')).toBe('true')
    expect(screen.getByRole('radio', { name: /Warm/ }).getAttribute('aria-checked')).toBe('false')
    expect(screen.getByText(/Wrong turn at 3/)).toBeTruthy()
    prefs.voice = 'Warm'
  })
})
