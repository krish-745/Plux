// @vitest-environment happy-dom
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { useState } from 'react'
import { afterEach, describe, expect, it } from 'vitest'
import Tabs from './Tabs'
import TimeChips from '@/mvp/TimeChips'
import VoicePick from '@/mvp/VoicePick'
import { prefs } from '@/mvp/prefs'

afterEach(cleanup)

const OPTIONS = [
  { id: 'a', label: 'Today' },
  { id: 'b', label: 'This week' },
  { id: 'c', label: 'Journey' }
]

function Host({ start = 'a' }: { start?: string }) {
  const [v, setV] = useState(start)
  return (
    <>
      <Tabs label="Plan view" options={OPTIONS} value={v} onChange={setV} />
      <output>{v}</output>
    </>
  )
}

describe('Tabs, on ui-sdk SegmentedControl', () => {
  it('is one named radio group with the value checked', () => {
    render(<Host start="b" />)
    const group = screen.getByRole('radiogroup', { name: 'Plan view' })
    expect(group.querySelectorAll('[role=radio]')).toHaveLength(3)
    expect(screen.getByRole('radio', { name: 'This week' }).getAttribute('aria-checked')).toBe('true')
  })

  it('moves the choice with the arrow keys and keeps one tab stop', () => {
    render(<Host />)
    const today = screen.getByRole('radio', { name: 'Today' })
    expect(today.tabIndex).toBe(0)
    expect(screen.getByRole('radio', { name: 'Journey' }).tabIndex).toBe(-1)
    act(() => today.focus())
    fireEvent.keyDown(today, { key: 'ArrowRight' })
    expect(document.querySelector('output')!.textContent).toBe('b')
    expect(document.activeElement?.textContent).toBe('This week')
  })

  it('reports a click', () => {
    render(<Host />)
    fireEvent.click(screen.getByRole('radio', { name: 'Journey' }))
    expect(document.querySelector('output')!.textContent).toBe('c')
  })
})

describe('TimeChips', () => {
  function Chips() {
    const [m, setM] = useState(10)
    return (
      <>
        <TimeChips minutes={m} onChange={setM} />
        <output>{m}</output>
      </>
    )
  }

  it('checks the preset and lets Other take any number', () => {
    render(<Chips />)
    expect(screen.getByRole('radio', { name: '10 min' }).getAttribute('aria-checked')).toBe('true')
    fireEvent.click(screen.getByRole('button', { name: 'Other' }))
    expect(document.querySelectorAll('[role=radio][aria-checked=true]')).toHaveLength(0)
    fireEvent.change(screen.getByRole('spinbutton', { name: 'Minutes you have' }), { target: { value: '45' } })
    expect(document.querySelector('output')!.textContent).toBe('45')
    fireEvent.click(screen.getByRole('radio', { name: '5 min' }))
    expect(document.querySelector('output')!.textContent).toBe('5')
    expect(screen.queryByRole('spinbutton')).toBeNull()
  })
})

describe('VoicePick', () => {
  it('writes the picked voice to prefs', () => {
    prefs.voice = 'Warm'
    render(<VoicePick />)
    expect(screen.getByRole('radiogroup', { name: 'How I sound' })).toBeTruthy()
    fireEvent.click(screen.getByRole('radio', { name: /Strict/ }))
    expect(prefs.voice).toBe('Strict')
    prefs.voice = 'Warm'
  })
})
