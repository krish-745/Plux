// @vitest-environment happy-dom
/** An open overlay keeps its own wheel: page-level wheel handlers (snaps, steps, pulls) must leave it alone. */
import { afterEach, describe, expect, it } from 'vitest'
import { renderToStaticMarkup } from 'react-dom/server'
import { inOverlay } from './overlay'
import { ActRow, RowGroup } from './Sheet'

afterEach(() => void (document.body.innerHTML = ''))

const wheelOn = (el: Element) => {
  let seen!: Event
  addEventListener('wheel', (e) => (seen = e), { once: true })
  el.dispatchEvent(new WheelEvent('wheel', { deltaY: 120, bubbles: true, cancelable: true }))
  return seen
}

describe('inOverlay', () => {
  it('is true for a wheel over the changes tray, a dialog or a side sheet', () => {
    document.body.innerHTML = '<section class="fa-tray"><div id="a"></div></section><div role="dialog"><i id="b"></i></div><div class="ui-sheet"><i id="c"></i></div>'
    for (const id of ['a', 'b', 'c']) expect(inOverlay(wheelOn(document.getElementById(id)!))).toBe(true)
  })
  it('is false for the page behind', () => {
    document.body.innerHTML = '<main id="page"></main>'
    expect(inOverlay(wheelOn(document.getElementById('page')!))).toBe(false)
  })
})

describe('ActRow', () => {
  it('draws its words, a quiet why and its own actions, in a labelled group', () => {
    const h = renderToStaticMarkup(
      <RowGroup label="Waiting for you" note={1}>
        <ActRow icon="map" title="Start an OS sprint" meta="Twenty minutes a day covers it.">
          <button className="pill small accent">Accept</button>
        </ActRow>
      </RowGroup>
    )
    expect(h).toContain('aria-label="Waiting for you"')
    expect(h).toContain('ui-act-title')
    expect(h).toContain('Twenty minutes a day covers it.')
    expect(h).toContain('pill small accent')
  })
})
