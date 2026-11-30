// @vitest-environment happy-dom
/** The shared states say what PRD v2 says, survive worst-case data, and draw their icons from the Plux set. */
import { describe, expect, it } from 'vitest'
import { renderToStaticMarkup } from 'react-dom/server'
import { readFileSync } from 'node:fs'
import { FailedSave, ModelDown, NoNotes, NotPossible, Offline, OverCap, StepLoader } from './States'
import { look } from '@/base/look'

const html = (el: React.ReactElement) => renderToStaticMarkup(el)
const text = (el: React.ReactElement) => html(el).replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim()

describe('PRD wording', () => {
  it('over the daily cap says R-271’s line in every look, and offers the plan', () => {
    for (const l of ['reply', 'strip', 'rest'] as const) {
      const t = text(<OverCap look={l} />)
      expect(t).toContain('Out of words for today.')
      expect(t).toContain('Your plan still works. Open it?')
      expect(t).toContain('Open plan')
    }
  })
  it('a question the notes miss says R-260’s line (04d §2)', () => {
    expect(text(<NoNotes />)).toContain('Nothing in our notes on that yet. Ask it another way?')
  })
  it('not possible names the rule, the nearest option and what it gives up (R-011)', () => {
    const t = text(<NotPossible rule="OS needs DS first." option="DS this term" cost="OS moves to next term." />)
    expect(t).toMatch(/Not possible\. OS needs DS first\.[\s\S]*DS this term[\s\S]*Gives up: OS moves to next term\./)
  })
  it('model down is plain mode, never an error (R-012), and says the model is unreachable (R-374)', () => {
    const h = html(<ModelDown reply="Next up is AVL rotations." />)
    expect(h).toContain('Plain mode')
    expect(h).toContain('isn’t reachable')
    expect(h).not.toContain('role="alert"')
  })
  it('no state shouts or says Oops (CPY-07)', () => {
    const all = [<Offline key="o" />, <FailedSave key="f" />, <ModelDown key="m" reply="r" />, <OverCap key="c" />, <NoNotes key="n" />, <NotPossible key="p" rule="r" option="o" cost="c" />, <StepLoader key="s" steps={[{ label: 'a' }]} at={0} />]
    for (const el of all) expect(text(el)).not.toMatch(/!|oops/i)
  })
})

describe('worst-case data', () => {
  it('counts one step as a step, and has no zero seconds when steps carry no timing', () => {
    const t = text(<StepLoader steps={[{ label: 'Saving' }]} at={1} state="done" />)
    expect(t).toContain('Done')
    expect(t).toContain('1 step')
    expect(t).not.toMatch(/\b1 steps\b|0 s/)
    expect(text(<StepLoader steps={[{ label: 'Reading' }, { label: 'Saving' }]} at={1} />)).not.toMatch(/\b0 s\b/)
  })
  it('keeps a step index past the end on the last step, and a negative one on the first', () => {
    const steps = [{ label: 'Reading' }, { label: 'आपके उत्तर की जाँच' }]
    expect(text(<StepLoader steps={steps} at={9} />)).toContain('आपके उत्तर की जाँच')
    expect(text(<StepLoader steps={steps} at={-2} />)).toContain('Reading')
  })
})

describe('icons', () => {
  it('come from the Plux set through <Icon>, including the two drawn for these states', () => {
    look.icons = 'plux'
    expect(html(<Offline />)).toContain('data-ic="offline"')
    expect(html(<FailedSave />)).toContain('data-ic="alert"')
    expect(html(<StepLoader steps={[{ label: 'a' }, { label: 'b' }]} at={1} />)).toContain('data-ic="check"')
  })
})

describe('the hover glyphs are decoration', () => {
  it('every ASCII glyph drawn in CSS content has empty alt text, so it never joins a button’s name', () => {
    for (const f of ['src/base/ui.css', 'src/base/look-ascii.css']) {
      const css = readFileSync(f, 'utf8')
      const bare = css.match(/content:\s*'[^']*[·|:+*–/\\][^']*'\s*;/g) ?? []
      expect(bare, f).toEqual([])
    }
  })
})
