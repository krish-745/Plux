// @vitest-environment happy-dom
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'
import { journey } from '@/base/journey'
import SceneBoard, { strengthOf, verdict } from './SceneBoard'
import { STOCK } from './stock'

afterEach(cleanup)
const click = (name: RegExp | string) => act(() => fireEvent.click(screen.getByRole('button', { name })))
const skill = (id: string) => Object.values(journey.personas).flatMap((p) => p.branches).flatMap((b) => b.skills).find((s) => s.id === id)!

describe('a lesson on the Board', () => {
  it('plays to the student’s turn, marks in code, and holds proof to the bar', () => {
    const scene = STOCK.find((s) => s.card === 'bst')!
    const before = skill('bst').proof
    render(<SceneBoard loaded={{ scene, origin: 'stock', tries: 0, errors: [] }} onExit={() => {}} />)
    // First lesson ever: how lessons work, and where this one came from (stock, since live lessons aren't connected).
    expect(screen.getByText('How a lesson works')).toBeTruthy()
    expect(screen.getByText(/written and checked ahead of time/)).toBeTruthy()
    click('Start the lesson')
    for (let i = 0; i < 4; i++) if (screen.queryByRole('button', { name: /^Next/ })) click(/^Next/)
    expect(screen.getByText('Tap where 7 goes.')).toBeTruthy()
    click('Right of 1')
    expect(screen.getByRole('status').textContent).toBe('At 3 you turned left, but 7 is bigger than 3.')
    click('Right of 6')
    click(/One more, on your own/)
    click('Show me the new one')
    click('Right of 25')
    click(/Last bit/)
    act(() => fireEvent.change(screen.getByLabelText(/how do you find/i), { target: { value: 'compare at each node, smaller left, until an empty spot' } }))
    click('Check my answer')
    click('Finish the lesson')
    // A wrong first try makes the right answer medium, so one strong pass (the unseen one) isn't the bar yet (CARD-09).
    expect(screen.getByText('Practising. One more clean pass proves it.')).toBeTruthy()
    expect(before).not.toBe('proven')
    expect(skill('bst').proof).toBe('practising')
  })
})

describe('evidence', () => {
  it('help lowers it, showing makes it weak, and only a clean unseen one proves', () => {
    expect(strengthOf(true, 0, false)).toBe('strong')
    expect(strengthOf(false, 0, false)).toBe('medium')
    expect(strengthOf(true, 1, false)).toBe('medium')
    expect(strengthOf(true, 0, true)).toBe('weak')
    expect(verdict([{ what: 'Your turn', strength: 'strong', right: true }])).toBe('practising')
    expect(verdict([{ what: 'On your own', strength: 'strong', right: true }])).toBe('practising')
    expect(verdict([{ what: 'Your turn', strength: 'strong', right: true }, { what: 'On your own', strength: 'strong', right: true }])).toBe('proven')
    expect(verdict([{ what: 'Your turn', strength: 'medium', right: true }, { what: 'On your own', strength: 'strong', right: true }])).toBe('practising')
    expect(verdict([{ what: 'Your turn', strength: 'weak', right: false }])).toBe('unchanged')
  })
})
