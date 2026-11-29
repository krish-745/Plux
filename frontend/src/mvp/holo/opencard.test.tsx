// @vitest-environment happy-dom
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'
import OpenCardLayer, { closeCard, openCard, opened } from './OpenCard'

afterEach(() => {
  opened.card = null
  opened.closing = false
  cleanup()
})

function open() {
  const utils = render(
    <>
      <button>Open</button>
      <OpenCardLayer />
    </>
  )
  const from = screen.getByRole('button', { name: 'Open' })
  act(() => openCard(from, { front: <b>Front</b>, back: <h3>Back</h3>, label: 'Framing a problem' }))
  return { ...utils, from }
}

describe('the open card, on ui-sdk Dialog', () => {
  it('is a named modal dialog with its own Put it back', () => {
    open()
    const dialog = screen.getByRole('dialog', { name: 'Framing a problem' })
    expect(dialog.getAttribute('aria-modal')).toBe('true')
    expect(screen.getByRole('button', { name: 'Put it back' })).toBeTruthy()
  })

  it('Escape asks once to put it back, and the card stays until its flight home ends', () => {
    open()
    fireEvent.keyDown(document.activeElement ?? document.body, { key: 'Escape' })
    expect(opened.closing).toBe(true)
    expect(screen.getByRole('dialog', { name: 'Framing a problem' })).toBeTruthy()
  })

  it('Put it back starts the flight home', () => {
    open()
    fireEvent.click(screen.getByRole('button', { name: 'Put it back' }))
    expect(opened.closing).toBe(true)
  })

  it('does not open a second card over the first', () => {
    const { from } = open()
    const first = opened.card
    act(() => openCard(from, { front: <b>Other</b>, label: 'Other' }))
    expect(opened.card).toBe(first)
    act(() => closeCard())
  })
})
