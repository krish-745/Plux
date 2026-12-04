// @vitest-environment happy-dom
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'
import { arena } from './arena'
import { notebook } from './notebook'
import { ghost } from './studio'
import { StudioRoom, StudioShelf } from './StudioRooms'

const Bar = ({ leave }: { leave?: string }) => <header>{leave ?? 'Leave'}</header>

afterEach(() => {
  cleanup()
  ghost.best = null
})

describe('Studio in Arena (R-355, STU-05)', () => {
  it('the shelf shows the five workspaces, each one link', () => {
    render(<StudioShelf />)
    const links = [...document.querySelectorAll('.ws-tile')].map((a) => a.getAttribute('href'))
    expect(links).toEqual(['#arena/studio/game', '#arena/studio/sheet', '#arena/studio/canvas', '#arena/studio/pad', '#arena/room/pitch'])
  })
  it('an unknown workspace says so and links back', () => {
    render(<StudioRoom ws="nope" Bar={Bar} />)
    expect(screen.getByText(/No workspace called/)).toBeTruthy()
  })
  it('the canvas report card measures the planted flaws, and Save files a block and a result', () => {
    const blocks = notebook.blocks.length
    const results = arena.results.length
    render(<StudioRoom ws="canvas" Bar={Bar} />)
    fireEvent.click(screen.getByText('A link'))
    fireEvent.click(screen.getByText('Hand it in'))
    expect(screen.getByText('1 of 4 checks pass, measured by code.')).toBeTruthy()
    fireEvent.click(screen.getByText('Save to notebook'))
    expect(notebook.blocks.length).toBe(blocks + 1)
    expect(notebook.blocks.at(-1)!.by).toBe('saved')
    expect(arena.results.length).toBe(results + 1)
    expect(screen.getByText('Saved to your notebook')).toBeTruthy()
  })
  it('the sheet flags a wrong lifetime value with what it works out to', () => {
    render(<StudioRoom ws="sheet" Bar={Bar} />)
    fireEvent.change(screen.getByLabelText('Margin a month'), { target: { value: '140' } })
    fireEvent.change(screen.getByLabelText('Lifetime value'), { target: { value: '2487.5' } })
    fireEvent.click(screen.getByText('Hand it in'))
    expect(screen.getByText('Works out to 1750')).toBeTruthy()
    expect(screen.getByText(/margin × months stayed/)).toBeTruthy()
  })
  it('the pad counts words live and holds Hand it in until there are some', () => {
    render(<StudioRoom ws="pad" Bar={Bar} />)
    expect((screen.getByText('Hand it in') as HTMLButtonElement).disabled).toBe(true)
    fireEvent.change(screen.getByLabelText('Your answer'), { target: { value: 'one two three' } })
    expect(screen.getByText(/3 of 120 to 150 words/)).toBeTruthy()
  })
  it('the game runs with keys 1 to 4 and never shows the ghost mid-run', () => {
    ghost.best = { score: 5, reached: 6, day: 0 }
    render(<StudioRoom ws="game" Bar={Bar} />)
    fireEvent.click(screen.getByText('Start the clock'))
    expect(screen.getByText('1 of 80')).toBeTruthy()
    fireEvent.keyDown(window, { key: '2' })
    expect(screen.getByText('2 of 80')).toBeTruthy()
    expect(document.body.textContent).not.toMatch(/ghost/i)
    fireEvent.click(screen.getByText('Stop here'))
    expect(screen.getByText(/behind your best of 5|past your ghost|Level with/)).toBeTruthy()
    expect(document.querySelector('.ws-copy code')!.textContent).toMatch(/^Plux sprint, day 1: /)
  })
})
