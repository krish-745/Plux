// @vitest-environment happy-dom
import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { useState } from 'react'
import { afterEach, describe, expect, it } from 'vitest'
import CheckSheet from './CheckSheet'
import TimeChips from './TimeChips'

afterEach(cleanup)

describe('TimeChips', () => {
  function Host() {
    const [minutes, setMinutes] = useState(10)
    return <TimeChips minutes={minutes} onChange={setMinutes} />
  }

  it('uses one tab stop for presets and keeps Other available for a custom time', () => {
    render(<Host />)
    const preset = screen.getByRole('radio', { name: '10 min' })
    expect(preset.getAttribute('aria-checked')).toBe('true')
    expect(screen.getAllByRole('radio').filter((radio) => radio.tabIndex === 0)).toEqual([preset])
    act(() => preset.focus())
    fireEvent.keyDown(preset, { key: 'ArrowRight' })
    expect(preset.getAttribute('aria-checked')).toBe('false')
    expect(document.activeElement?.getAttribute('aria-checked')).toBe('true')
    fireEvent.click(screen.getByRole('button', { name: 'Other' }))
    expect(screen.getByRole('spinbutton', { name: 'Minutes you have' })).toBeTruthy()
    expect(screen.getAllByRole('radio').some((radio) => radio.getAttribute('aria-checked') === 'true')).toBe(false)
  })
})

describe('CheckSheet', () => {
  it('has a title and dismisses the open sheet with Escape', async () => {
    function Host() {
      const [open, setOpen] = useState(false)
      return (
        <>
          <button type="button" onClick={() => setOpen(true)}>Start check</button>
          {open && <CheckSheet title="Check your knowledge" lead="One question" questions={[{ level: 'Hard', q: 'What’s the value?', options: ['1', '2'], right: 0 }]} onDone={() => {}} onClose={() => setOpen(false)} />}
        </>
      )
    }
    render(<Host />)
    fireEvent.click(screen.getByRole('button', { name: 'Start check' }))
    const dialog = screen.getByRole('dialog', { name: 'Check your knowledge' })
    // happy-dom does not implement the Web Animations API used by the dialog.
    for (const element of document.querySelectorAll('.mv-scrim, .mv-sheet')) {
      if (!element.getAnimations) Object.assign(element, { getAnimations: () => [] })
    }
    fireEvent.keyDown(dialog, { key: 'Escape' })
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
  })
})
