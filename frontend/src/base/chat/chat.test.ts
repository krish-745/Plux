/* The chat layer's rules without a DOM: the script's turns, the helpers that read a conversation, the conversion for assistant-ui. */
import { describe, expect, it } from 'vitest'
import { inputBefore, streamChunks, toThreadMessage, typingFor } from './runtime'
import { SAMPLE_ASKS, TERM_CALLS, answerOf, demoScript, labelsOf, pendingAsk } from './script'
import type { Beat, ChatMsg } from './types'

const plux = (id: string, parts: ChatMsg['parts']): ChatMsg => ({ id, role: 'assistant', parts })
const you = (id: string, text: string): ChatMsg => ({ id, role: 'user', parts: [{ type: 'text', text }] })
const askPart = (id: string, result?: unknown) => ({ type: 'tool' as const, id: `t-${id}`, name: 'ask' as const, args: { ...SAMPLE_ASKS.pick, id }, result })
const said = (beats: Beat[]) => beats.flatMap((b) => ('say' in b ? [b.say] : []))
const tools = (beats: Beat[]) => beats.flatMap((b) => ('tool' in b ? [b.tool] : []))

describe('typingFor', () => {
  it('a short line is quick, a long one waits longer, never past 880 ms', () => {
    expect(typingFor({ say: 'Hi' })).toBe(374)
    expect(typingFor({ say: 'x'.repeat(400) })).toBe(880)
  })
  it('a card is 280 ms, a wait is itself, and pace scales all of it', () => {
    expect(typingFor({ tool: 'did', args: {} })).toBe(280)
    expect(typingFor({ wait: 500 }, 2)).toBe(1000)
    expect(typingFor({ say: 'Hi' }, 0)).toBe(0)
  })
})

describe('reading a conversation', () => {
  const msgs = [plux('a', [{ type: 'text', text: 'Which first?' }, askPart('first', { pick: 'sig' })]), you('b', 'ok'), plux('c', [askPart('notes')])]
  it('pendingAsk is the last turn’s unanswered form, and only that', () => {
    expect(pendingAsk(msgs)?.spec.id).toBe('notes')
    expect(pendingAsk(msgs.slice(0, 1))).toBeNull()
    expect(pendingAsk([...msgs, you('d', 'hi')])).toBeNull()
  })
  it('answerOf finds an answer by the card’s id; labelsOf names it', () => {
    expect(answerOf(msgs, 'first')).toEqual({ pick: 'sig' })
    expect(labelsOf(answerOf(msgs, 'first'), SAMPLE_ASKS.pick.kind === 'pick' ? SAMPLE_ASKS.pick.options : [])).toEqual(['Signals and Systems'])
    expect(labelsOf({ skipped: true }, [])).toEqual([])
    expect(labelsOf({ text: 'Mid-sem push' }, [])).toEqual(['Mid-sem push'])
  })
  it('inputBefore is what the student typed or answered just before a turn', () => {
    expect(inputBefore(msgs, 1)).toEqual({ kind: 'answer', tool: 'ask', id: 'first', value: { pick: 'sig' } })
    expect(inputBefore(msgs, 2)).toEqual({ kind: 'text', text: 'ok', files: undefined })
    expect(inputBefore(msgs, 0)).toBeNull()
  })
  it('toThreadMessage gives assistant-ui a tool call with its args and result', () => {
    const t = toThreadMessage(msgs[0]!)
    expect(t.role).toBe('assistant')
    const call = (t.content as { type: string; toolName?: string; result?: unknown }[])[1]
    expect(call).toMatchObject({ type: 'tool-call', toolName: 'ask', result: { pick: 'sig' } })
  })
})

describe('the demo script', () => {
  const answer = (tool: 'ask' | 'calls' | 'summary', id: string, value: unknown) => ({ kind: 'answer' as const, tool, id, value })
  it('a course name reads the syllabus (a plain tool call), then starts the work group', () => {
    const beats = demoScript.reply({ kind: 'text', text: 'Data Structures' }, [])
    expect(tools(beats)).toEqual(['read_syllabus', 'calls'])
  })
  it('the work group has a line that fails once and one that waits for the student', () => {
    expect(TERM_CALLS.some((c) => c.fails)).toBe(true)
    expect(TERM_CALLS.some((c) => c.asks)).toBe(true)
  })
  it('after the group, Plux says what it found, then asks for a name; Don’t leaves Today alone', () => {
    const yes = demoScript.reply(answer('calls', 'term', { allowed: true, ms: 2700 }), [])
    expect(said(yes)[0]).toMatch(/A draft is on Today/)
    expect(tools(yes)).toEqual(['ask'])
    expect(said(demoScript.reply(answer('calls', 'term', { allowed: false, ms: 2700 }), []))[0]).toMatch(/as you left it/)
  })
  it('a group run from the Studio ends there', () => {
    expect(tools(demoScript.reply(answer('calls', 'calls-lab-1', { allowed: true, ms: 1 }), []))).toEqual([])
  })
  it('walks every form kind in order, then the summary', () => {
    const next = (id: string, value: unknown) => {
      const b = demoScript.reply(answer('ask', id, value), [])
      const t = b.find((x) => 'tool' in x)
      return t && 'tool' in t ? (t.tool === 'ask' ? (t.args as { kind: string }).kind : t.tool) : null
    }
    expect(next('week', { text: 'Mid-sem push' })).toBe('pick')
    expect(next('first', { pick: 'sig' })).toBe('multi')
    expect(next('notes', { picks: ['paper'] })).toBe('steps')
    expect(next('shape', { steps: {} })).toBe('summary')
  })
  it('the summary’s answer builds: a count, what was done, and the next step', () => {
    const beats = demoScript.reply(answer('summary', 'week-plan', { picks: ['lessons'] }), [])
    expect(tools(beats)).toEqual(['progress', 'did'])
    expect(said(beats).at(-1)).toMatch(/Start there\?/)
  })
  it('is pure: the same input gives the same beats', () => {
    const i = { kind: 'text' as const, text: 'Probability' }
    expect(demoScript.reply(i, [])).toEqual(demoScript.reply(i, []))
  })
})

describe('streamChunks', () => {
  it('streams a line a word at a time and loses nothing', () => {
    const line = 'Two exams in the next three weeks.'
    const c = streamChunks(line)
    expect(c[0]).toBe('Two ')
    expect(c).toHaveLength(7)
    expect(c.join('')).toBe(line)
  })
})
