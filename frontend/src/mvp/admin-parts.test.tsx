// @vitest-environment happy-dom
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'
import { journey } from '@/base/journey'
import { AdminClock, EvalLab, JudgePresets, QuestionBank } from './AdminParts'
import { lab, resetLab } from './evalLab'
import { log, resetAll } from './log'

afterEach(() => {
  cleanup()
  resetAll()
  resetLab()
})

describe('admin parts', () => {
  it('a judge preset shows before and after, and sends one change card naming the edit', () => {
    render(<JudgePresets />)
    expect(screen.getByText(/Pick a preset/)).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: /Score up/ }))
    expect(screen.getByText('Before')).toBeTruthy()
    expect(screen.getByText('After')).toBeTruthy()
    const n = log.changes.length
    fireEvent.click(screen.getByRole('button', { name: 'Send the change card' }))
    expect(log.changes.length).toBe(n + 1)
    expect(log.changes.at(-1)!.source).toMatch(/^Admin preset: Quiz score on/)
    expect((screen.getByRole('button', { name: /Sent to/ }) as HTMLButtonElement).disabled).toBe(true)
  })
  it('the lever suite runs live and passes', () => {
    render(<JudgePresets />)
    fireEvent.click(screen.getByRole('button', { name: /Run the suite/ }))
    expect(screen.getByText('12 of 12 pass')).toBeTruthy()
  })
  it('the clock moves 30 days with a simulated student and logs what happened', () => {
    render(<AdminClock />)
    fireEvent.click(screen.getByRole('button', { name: '+30 days' }))
    expect(log.today).toBe(30)
    expect(screen.getByText(/proof-days/)).toBeTruthy()
    expect(journey.streak).toBeGreaterThanOrEqual(0)
  })
  it('the bank filters to figure items, with an empty state', () => {
    render(<QuestionBank />)
    fireEvent.click(screen.getByRole('checkbox'))
    expect(screen.getAllByText(/Fig\./).length).toBeGreaterThan(0)
    fireEvent.click(screen.getByRole('button', { name: /^calibrated/ }))
    expect(screen.getByText(/No item matches|Fig\./)).toBeTruthy()
  })
  it('the review queue turns a failure into a case', () => {
    render(<EvalLab />)
    fireEvent.click(screen.getAllByRole('button', { name: 'Add as a case' })[0]!)
    expect(lab.cases).toBe(215)
    expect(screen.getByText(/1 added, 0 dismissed/)).toBeTruthy()
  })
})
