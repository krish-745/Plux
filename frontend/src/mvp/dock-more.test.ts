import { afterEach, describe, expect, it } from 'vitest'
import { agent, ask, clearAgent, dropOffRecord } from '@/agent/agent'
import { continuityQuiet, dock, guard, sensitiveOf, turn } from './dock'
import { memory, resetMemory } from './you'

afterEach(() => {
  Object.assign(dock, { offRecord: false, abuse: 0, abuseLogged: 0, quietUntil: 0, asked: 0, subject: null })
  clearAgent()
  resetMemory()
})

describe('The guard (PLX-02, PLX-06)', () => {
  it('distress goes to people, keeps nothing, and quiets the continuity line for a day', () => {
    const rows = memory.rows.length
    const t = turn('honestly I want to die before this exam')
    expect(t).toMatchObject({ kind: 'guard', why: 'distress' })
    expect(memory.rows.length).toBe(rows)
    expect(continuityQuiet()).toBe(true)
    expect(continuityQuiet(Date.now() + 25 * 3600 * 1000)).toBe(false)
    expect(dock.asked).toBe(0)
  })
  it('harassment gets the one plain line, and a second time ends the turn and is logged', () => {
    expect(guard('you are sexy')).toMatchObject({ why: 'harassment', text: 'That’s not okay. I’m here for your plan.' })
    expect(guard('date me')).toMatchObject({ why: 'ended' })
    expect(dock.abuseLogged).toBe(1)
  })
  it('ordinary words pass straight through', () => {
    expect(guard('why is OS before databases?')).toBeNull()
    expect(guard('my code is killing me')).toBeNull()
  })
})

describe('Side questions, Keep this and off the record (NAV-02, KNW-32, KNW-35)', () => {
  it('/btw answers aside and keeps the question without the command', () => {
    const t = turn('/btw why is OS before databases?')
    expect(t.kind).toBe('btw')
    if (t.kind === 'btw') expect(t.q).toBe('why is OS before databases?')
  })
  it('a sensitive thing is offered for keeping, never kept on its own', () => {
    const rows = memory.rows.length
    const t = turn('my sister’s wedding is next week, can we go lighter?')
    expect(t.kind === 'reply' && t.keep?.category).toBe('family')
    expect(memory.rows.length).toBe(rows)
  })
  it('off the record, nothing is drafted, and going back drops those turns', () => {
    ask('why is OS before databases?')
    dock.offRecord = true
    expect(sensitiveOf('I was in hospital')).toBeNull()
    ask('what should I do today?')
    expect(agent.turns.filter((t) => t.off)).toHaveLength(1)
    dock.offRecord = false
    dropOffRecord()
    expect(agent.turns).toHaveLength(1)
    expect(agent.turns[0]!.off).toBe(false)
  })
})
