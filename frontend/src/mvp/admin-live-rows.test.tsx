// @vitest-environment happy-dom
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { LiveRowStats } from './AdminLive'

afterEach(() => { cleanup(); vi.unstubAllGlobals() })
const table = (el: React.ReactNode) => render(<table><tbody><tr>{el}</tr></tbody></table>)

describe('live student row', () => {
  it('loads readiness and plan changes on a tap', async () => {
    vi.stubGlobal('fetch', vi.fn((url: string) => Promise.resolve(url.includes('/lab/readiness') ? Response.json({ proven_share: 0.5, has_topic_map: true }) : Response.json({ counts: { changes: 2 } }))))
    table(<LiveRowStats id="U1" auto={false} />)
    fireEvent.click(screen.getByRole('button', { name: 'Load' }))
    expect(await screen.findByText('50%')).toBeTruthy()
    expect(screen.getByText('2')).toBeTruthy()
  })
  it('shows the error when the backend refuses, not a dash', async () => {
    vi.stubGlobal('fetch', vi.fn(() => Promise.resolve(new Response(JSON.stringify({ detail: 'unknown student U1' }), { status: 404 }))))
    table(<LiveRowStats id="U1" auto />)
    expect((await screen.findByRole('alert')).textContent).toBe('The backend answered 404: unknown student U1')
  })
})
