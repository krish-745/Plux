import { beforeEach, describe, expect, it } from 'vitest'
import { PROOF4, aboutSubject, blockedOf, captureText, cardNamed, dock, outOfWords, readDevFlags, sentences, subjectOfText, takeNearest, turn } from './dock'
import { notebook, resetNotebook } from './notebook'
import { log } from './log'
import { reply } from './professor'

beforeEach(() => {
  dock.asked = 0
  dock.model = 'live'
  dock.subject = null
  resetNotebook()
})

describe('the four proof words', () => {
  it('uses only the PRD’s four', () => {
    expect(new Set(Object.values(PROOF4))).toEqual(new Set(['Not started', 'In progress', 'Shaky', 'Proven']))
  })
})

describe('what’s selected (R-188)', () => {
  it('answers “why is this here?” about the selected card', () => {
    const card = cardNamed('recursion')!
    const r = aboutSubject('why is this here?', { kind: 'card', label: card.t, id: card.id })!
    expect(r.kind).toBe('cards')
    expect(r.text).toContain(card.t)
    if (r.kind === 'cards') expect(r.cards[0]!.id).toBe(card.id)
  })
  it('falls through when the question names a different card', () => {
    const card = cardNamed('recursion')!
    expect(aboutSubject('explain hashing', { kind: 'card', label: card.t, id: card.id })).toBeNull()
  })
  it('turns highlighted text into a card when it is just the card’s name', () => {
    expect(subjectOfText('  Recursion ')?.kind).toBe('card')
    expect(subjectOfText('a long sentence about something else entirely')?.kind).toBe('text')
    expect(subjectOfText('ab')).toBeNull()
  })
})

describe('quick capture (NAV-02)', () => {
  it('reads the capture forms', () => {
    expect(captureText('add to my DS notebook: heaps build bottom-up')).toBe('heaps build bottom-up')
    expect(captureText('note: ask about tries')).toBe('ask about tries')
    expect(captureText('what is a heap?')).toBeNull()
  })
  it('files the note under the skill it names, and costs no words', () => {
    const before = notebook.blocks.length
    const t = turn('note: Heaps build bottom-up in O(n)')
    expect(t.kind).toBe('captured')
    expect(notebook.blocks.length).toBe(before + 1)
    expect(notebook.blocks.at(-1)!.skill).toBe('Heaps')
    expect(dock.asked).toBe(0)
  })
})

describe('blocked requests (R-011)', () => {
  it('names the rule and the nearest option', () => {
    const b = blockedOf(reply('plan 30 credits this semester'))!
    expect(b.rule.id).toBe('R-03')
    expect(b.nearest).toMatch(/24/)
    expect(b.gives).not.toBe('')
  })
  it('taking the nearest option proposes a change, never applies it', () => {
    const b = turn('plan 30 credits this semester')
    expect(b.kind).toBe('blocked')
    if (b.kind !== 'blocked') return
    const c = takeNearest(b)
    expect(c.state).toBe('proposed')
    expect(log.changes.some((x) => x.id === c.id)).toBe(true)
  })
})

describe('fallbacks (R-012, R-271)', () => {
  it('runs out of words after the cap, with the plan still open', () => {
    dock.asked = dock.cap
    const t = turn('what should I do next?')
    expect(t.kind).toBe('capped')
    expect(outOfWords()).toBe(true)
    expect(turn('note: still files').kind).toBe('captured')
  })
  it('marks a reply plain when the model is down', () => {
    dock.model = 'down'
    const t = turn('what should I improve?')
    expect(t.kind === 'reply' && t.plain).toBe(true)
  })
  it('reads dev flags only on a dev URL', () => {
    readDevFlags('?model=down')
    expect(dock.model).toBe('live')
    readDevFlags('?dev&model=slow&words=0')
    expect(dock.model).toBe('slow')
    expect(outOfWords()).toBe(true)
  })
})

describe('streaming (R-042)', () => {
  it('splits a reply into sentences without losing words', () => {
    const text = 'These 2 are thin. Each one says why. Try “recursion”?'
    const s = sentences(text)
    expect(s).toHaveLength(3)
    expect(s.join(' ')).toBe(text)
  })
  it('“what should I improve?” comes with a tool-made card', () => {
    const t = turn('what should I improve?')
    expect(t.kind === 'reply' && t.tool?.made).toBeTruthy()
  })
})
