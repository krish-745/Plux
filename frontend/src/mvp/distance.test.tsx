// @vitest-environment happy-dom
import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'
import { journey } from '@/base/journey'
import CalendarStep from './CalendarStep'
import { TodayView, WeekView } from './Distance'
import { log } from './log'

afterEach(() => {
  cleanup()
  log.today = 0
  journey.personaId = 'sde'
})

describe('Plan at a distance (PLAN-04)', () => {
  it('today shows one step per slot, from the same rule as Home', () => {
    render(<TodayView />)
    expect(screen.getByText('One question on Recursion')).toBeTruthy()
    expect(screen.getAllByText('Keep your Recursion card')).toHaveLength(1)
  })
  it('each slot offers something different for its length (review P2)', () => {
    render(<TodayView />)
    const titles = [...document.querySelectorAll('.mv-step b')].map((b) => b.textContent)
    expect(new Set(titles).size).toBe(titles.length)
    expect(titles.some((t) => /, then start /.test(t ?? ''))).toBe(true)
  })
  it('the week opens with the sprint ten days before the exam (MVP-09)', () => {
    log.today = 10
    render(<WeekView />)
    expect(screen.getByText(/Operating Systems mid-sem, 9 days/)).toBeTruthy()
    expect(screen.getAllByText('Scheduling').length).toBeGreaterThanOrEqual(7)
  })
  it('the week is seven days of card objects, not text rows (override)', () => {
    render(<WeekView />)
    expect(document.querySelectorAll('.mv-strip > li')).toHaveLength(7)
    expect(document.querySelectorAll('.mv-strip a.sc-slot .sc').length).toBeGreaterThan(0)
    expect(document.querySelector('.mv-sess')).toBeNull()
  })
  it('a day with two sessions is one pile that opens in place (review W2)', async () => {
    const { fireEvent } = await import('@testing-library/react')
    render(<WeekView />)
    const pile = document.querySelector<HTMLButtonElement>('.mv-day-pile')!
    expect(pile.querySelector('.mv-pile-n')!.textContent).toBe('+1')
    const day = pile.closest('.mv-day')!
    fireEvent.click(pile)
    expect(day.querySelectorAll('a.sc-slot')).toHaveLength(2)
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
    // Y5: a sample for both cases.
    expect(screen.getByText('When you get it right')).toBeTruthy()
    expect(screen.getByText(/Right\. Next one\./)).toBeTruthy()
    prefs.voice = 'Warm'
  })
})
