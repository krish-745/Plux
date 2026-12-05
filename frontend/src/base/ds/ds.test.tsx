// @vitest-environment happy-dom
import { describe, expect, it } from 'vitest'
import { renderToStaticMarkup } from 'react-dom/server'
import { agreement, clock, zoneOf, SaveMistake, Timer, TalkControl, ScenarioCard, RubricReport, PastResults, Character, type TalkState, type TimerStyle } from './Arena'
import { DiffProposal, NotebookEmpty, NotebookPage, CheatSheet, VersionHistory, type DiffView, type DiffState } from './Notebook'
import { StepLoader, Offline, FailedSave, ModelDown } from './States'
import ArenaNotebookLab from '@/studio/ArenaNotebookLab'

const html = (el: React.ReactElement) => renderToStaticMarkup(el)
const ROLE = { glyph: 'T', title: 'Technical round', who: 'Interviewer' }

describe('rules the parts encode', () => {
  it('timer zones change only at the thresholds', () => {
    expect([zoneOf(61), zoneOf(60), zoneOf(11), zoneOf(10), zoneOf(0), zoneOf(30, true)]).toEqual(['calm', 'minute', 'minute', 'ten', 'over', 'paused'])
    expect(clock(65)).toBe('1:05')
    expect(clock(-3)).toBe('0:00')
  })
  it('three gradings count only when they agree within one level', () => {
    expect(agreement([3, 3, 4])).toBe('agree')
    expect(agreement([1, 3, 4])).toBe('split')
    expect(agreement([3, null, null])).toBe('pending')
  })
})

describe('every part renders every state', () => {
  it('timer: 3 looks × 5 zones, each says its zone in words', () => {
    for (const look of ['digits', 'ring', 'bar'] as TimerStyle[])
      for (const [left, paused, word] of [[600, false, 'Time left'], [45, false, 'Last minute'], [7, false, 'Wrap up'], [300, true, 'Paused'], [0, false, 'Time’s up']] as const)
        expect(html(<Timer left={left} total={900} look={look} paused={paused} />)).toContain(word)
  })
  it('talk control: every state has a word, and only failed shows a text field', () => {
    for (const s of ['idle', 'listening', 'thinking', 'speaking', 'interrupted', 'failed'] as TalkState[]) {
      const out = html(<TalkControl state={s} />)
      expect(out).toContain(`data-state="${s}"`)
      expect(out.includes('<input')).toBe(s === 'failed')
    }
  })
  it('scenario card: one paper key when offered, none when not', () => {
    expect(html(<ScenarioCard role={ROLE} brief="b" chips={[]} />).match(/pill small accent/g)).toHaveLength(1)
    expect(html(<ScenarioCard role={ROLE} brief="b" chips={[]} state="not-offered" />)).not.toContain('accent')
  })
  it('report: split gradings say they do not count; the action waits for grading', () => {
    const c = (grades: (number | null)[]) => ({ name: 'x', grades, quote: 'q', why: 'w' })
    expect(html(<RubricReport title="t" criteria={[c([1, 3, 4])]} />)).toContain('No score')
    expect(html(<RubricReport title="t" criteria={[c([3, null, null])]} />)).toMatch(/disabled=""[^>]*>Practise/)
    expect(html(<RubricReport title="t" criteria={[c([3, 3, 3])]} />)).toContain('never proof alone')
  })
  it('character, results, notebook, diff, states', () => {
    for (const s of ['step-out', 'in', 'back'] as const) expect(html(<Character state={s} role={ROLE} />)).toBeTruthy()
    expect(html(<PastResults results={[]} />)).toContain('No results yet')
    for (const view of ['inline', 'split', 'margin'] as DiffView[])
      for (const state of ['proposed', 'accepted', 'declined', 'editing'] as DiffState[])
        expect(html(<DiffProposal title="t" pieces={[{ t: 'a' }, { t: 'b', op: 'add' }, { t: 'c', op: 'cut' }]} view={view} state={state} />)).toBeTruthy()
    expect(html(<DiffProposal title="t" pieces={[{ t: 'a' }]} ownBlock />)).toContain('without your yes')
    expect(html(<NotebookEmpty state="closed" />)).toContain('Closed during the check')
    expect(html(<NotebookPage course="c" unit="u" sections={[]} loose={[{ kind: 'own', text: 't', from: 'f' }]} />)).toContain('Loose')
    expect(html(<CheatSheet course="c" exam="e" />)).toContain('Download page')
    expect(html(<VersionHistory versions={[{ n: 2, what: 'a', who: 'you', when: 'now' }, { n: 1, what: 'b', who: 'plux', when: 'then' }]} />)).toContain('Restore')
    expect(html(<StepLoader steps={[{ label: 'Grading 1 of 3' }]} at={0} />)).toContain('Grading 1 of 3')
    expect(html(<StepLoader steps={[{ label: 'a', secs: 2 }]} at={1} state="done" />)).toContain('Done in 2 s')
    expect(html(<Offline />) + html(<FailedSave />) + html(<ModelDown reply="r" />)).toMatch(/Offline[\s\S]*Try again[\s\S]*Plain mode/)
  })
  it('the timer speaks only through its zone word; Save appears only after a mock', () => {
    expect(html(<Timer left={30} total={900} />)).toMatch(/aria-live="polite"[^>]*>Last minute/)
    expect(html(<SaveMistake q="q" saved={false} />)).toContain('Save')
    expect(html(<SaveMistake q="q" saved />)).toContain('Saved to notebook')
  })
  it('the lab renders whole', () => {
    expect(html(<ArenaNotebookLab />)).toContain('Arena &amp; Notebook')
  })
  it('notebook blocks carry no links or raw HTML from data (R-179)', () => {
    const out = html(<NotebookPage course="c" unit="u" sections={[{ skill: 's', mastery: 'new', blocks: [{ kind: 'own', text: '<a href="x">x</a>', from: 'f' }] }]} />)
    expect(out).not.toContain('<a ')
  })
})
