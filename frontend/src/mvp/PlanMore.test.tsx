// @vitest-environment happy-dom
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'
import { ExamPaper, GoalsView, Runway, TrailPast } from './PlanMore'
import { runwayInput, trailNotes } from './planRules'

afterEach(() => {
  cleanup()
  trailNotes.added = []
  Object.assign(runwayInput, { cpi: 7.9, done: 84, target: 8.5 })
})

describe('Plan, PRD v2 views', () => {
  it('the exam view ranks topics and mocks the paper in its format', () => {
    render(<ExamPaper />)
    expect(screen.getByText('CPU scheduling')).toBeTruthy()
    expect(screen.getByText('You: In progress')).toBeTruthy()
    expect(screen.getByRole('link', { name: /Mock this paper/ }).getAttribute('href')).toBe('#arena/mock/os-midsem')
    fireEvent.click(screen.getByRole('button', { name: 'DS mid-sem' }))
    expect(screen.getByText(/too few dated DS papers/)).toBeTruthy()
  })
  it('the goals view keeps interest and evidence apart and draws a deep-goal map', () => {
    render(<GoalsView />)
    expect(screen.getAllByText('Interest').length).toBe(4)
    expect(screen.getAllByText('Evidence').length).toBe(4)
    fireEvent.click(screen.getByRole('button', { name: 'Quant' }))
    expect(screen.getByText('Market making')).toBeTruthy()
    expect(screen.getByText(/market-making round/)).toBeTruthy()
  })
  it('the runway says not reachable, and names a target that is', () => {
    runwayInput.target = 9.8
    render(<Runway />)
    expect(screen.getByText(/Not reachable\. Even 10 in every term ends at 8\.92/)).toBeTruthy()
  })
  it('adding a skipped topic back moves it off the skip list', () => {
    render(<TrailPast />)
    fireEvent.click(screen.getAllByRole('button', { name: /Add it back/ })[0]!)
    expect(screen.getByText('Back on your trail, in the first stretch.')).toBeTruthy()
    expect(screen.getByText(/A peek, not a plan/)).toBeTruthy()
  })
})
