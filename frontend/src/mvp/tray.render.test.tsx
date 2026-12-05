// @vitest-environment happy-dom
/** The tray is made of the system's parts and keeps its scroll to itself. */
import { describe, expect, it } from 'vitest'
import { renderToStaticMarkup } from 'react-dom/server'
import { readFileSync } from 'node:fs'
import ChangesTray from './ChangesTray'

describe('ChangesTray', () => {
  const html = renderToStaticMarkup(<ChangesTray onClose={() => {}} />)
  it('is a raised dialog with grouped rows and pills, not hand-rolled slabs', () => {
    expect(html).toContain('ui-raised')
    expect(html).toContain('role="dialog"')
    expect(html).toContain('ui-group')
    expect(html).toContain('pill small')
    expect(html).not.toContain('fa-tray-item')
  })
  it('scrolls itself and holds the wheel at both ends', () => {
    const css = readFileSync('src/mvp/screens-a.css', 'utf8')
    expect(css).toMatch(/\.fa-tray-list \{[^}]*overflow-y: auto[^}]*overscroll-behavior: contain/)
    expect(css).toMatch(/\.fa-tray \{[^}]*overscroll-behavior: contain/)
  })
})
