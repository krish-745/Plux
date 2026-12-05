import { describe, expect, it } from 'vitest'
import { componentOf } from '@/scenes/components'
import { LiveLesson, applyCommand, asFraction, emptyBoard, partsFor, responseFor, tagLine, toFront } from './adapter'
import { exercise, grade } from './exercise'
import { MOCK_LESSONS, MockServer, compile, compileText } from './mock'
import { MOCK_SCRIPTS } from './mockLessons'
import type { Command, ServerEvent } from './types'

const ALL: Command['command'][] = ['board_layout', 'board_clear', 'board_write', 'board_draw', 'board_step', 'board_mark', 'board_point', 'board_zoom', 'board_say', 'board_ask', 'board_variant', 'board_cite', 'board_checkpoint']

function lessonOf(skill: string) {
  const c = MOCK_LESSONS.get(skill)!
  const l = new LiveLesson({ type: 'scene_start', session_id: 's', skill_id: skill, title: c.title, source: 'stock', beats: c.beats.length })
  c.beats.forEach((b, i) => l.add(i, b))
  return { c, l }
}

describe('live adapter', () => {
  it('a beat that restates the count (the model lesson swapped in after beat 0) moves the end', () => {
    const c = MOCK_LESSONS.get('bst_search_insert')!
    const l = new LiveLesson({ type: 'scene_start', session_id: 's', skill_id: c.skill_id, title: c.title, source: 'stock', beats: 2 })
    l.add(0, c.beats[0]!)
    l.add(1, c.beats[1]!, 4)
    expect(l.total).toBe(4)
    expect(l.complete).toBe(false)
    l.add(2, c.beats[2]!, 4)
    l.add(3, c.beats[3]!, 4)
    expect(l.complete).toBe(true)
  })

  it('the demo lesson uses every command and every write kind', () => {
    const c = MOCK_LESSONS.get('bst_search_insert')!
    const used = new Set(c.beats.flatMap((b) => b.commands.map((x) => x.command)))
    expect([...used].sort()).toEqual([...ALL].sort())
    const kinds = new Set(c.beats.flatMap((b) => b.commands.flatMap((x) => (x.command === 'board_write' ? [x.kind ?? 'text'] : []))))
    expect([...kinds].sort()).toEqual(['callout', 'code', 'list', 'math', 'quote', 'text'])
  })

  it('every stock lesson becomes a Board scene whose answer agrees with the backend', () => {
    for (const s of MOCK_SCRIPTS) {
      const { c, l } = lessonOf(s.skill_id)
      const scene = l.scene!
      expect(scene, s.skill_id).toBeTruthy()
      const comp = componentOf<unknown>(scene.kind)
      expect(comp.check(scene.data), s.skill_id).toEqual([])
      const ask = scene.beats.at(-1)!.ask!
      const right = comp.answer(scene.data as never, ask)
      const askCmd = l.askOf(0)!
      const r = responseFor(l.front!, scene.data, ask, right, askCmd.options)
      expect(r, s.skill_id).not.toBeNull()
      expect(grade(c.checks[0]!, r!), `${s.skill_id}: ${right} → ${r}`).toBe(true)
      for (const o of comp.options(scene.data as never, ask).filter((o) => o.id !== right)) {
        const w = responseFor(l.front!, scene.data, ask, o.id, askCmd.options)
        if (w) expect(grade(c.checks[0]!, w), `${s.skill_id} wrong ${o.id}`).toBe(false)
      }
      expect(scene.variant.data).not.toEqual(scene.data)
      expect(scene.rule).toMatch(/\*[^*]+\*/)
    }
  })

  it('a backend target names the right part', () => {
    const f = toFront({ component: 'tree', keys: [8, 3, 10], insert: 7 })
    expect(partsFor(f.kind, f.data, 'node:8')).toEqual(['n8'])
    const t = toFront({ component: 'table', columns: ['a', 'b'], rows: [{ label: 'x', values: [1, 2] }], op: 'at_least', threshold: 1 })
    expect(partsFor(t.kind, t.data, 'row:0')).toEqual(['c0_0', 'c0_1', 'c0_2'])
  })

  it('focus offsets become Board tags on the right word', () => {
    const { text, focus } = compileText('Each key starts at <f ref="example.node:8">the top</f> and compares.')
    const line = tagLine(text, focus, () => 'n8')
    expect(line).toBe('Each key starts at <f ref="n8">the</f> top and compares.')
  })

  it('rounded numbers go to the server as the fraction they stand for', () => {
    expect(asFraction(2.33)).toBe('7/3')
    expect(asFraction(0.8)).toBe('4/5')
    expect(asFraction(24)).toBe('24')
    const ex = exercise({ component: 'schedule', processes: [{ label: 'A', arrive: 0, burst: 5 }, { label: 'B', arrive: 1, burst: 2 }, { label: 'C', arrive: 2, burst: 6 }] })
    expect(grade(ex, asFraction(Number(Number(ex.value).toFixed(2))))).toBe(true)
  })

  it('the board reducer lays out, writes, zooms, cites, checkpoints and clears', () => {
    let st = emptyBoard()
    const c = MOCK_LESSONS.get('bst_search_insert')!
    for (const b of c.beats.slice(0, 4)) for (const cmd of b.commands) st = applyCommand(st, cmd)
    expect(st.template).toBe('split')
    expect(st.drawSlot).toBe('left')
    expect(st.writes.find((w) => w.id === 'rule')?.slot).toBe('left')
    expect(st.zoom?.scale).toBe(1.5)
    expect(st.cites).toEqual(['notes:unit3-bst'])
    expect(st.checkpoints).toEqual(['opened'])
    st = applyCommand(st, { command: 'board_clear', region: 'all', keep: ['example'] })
    expect(st.writes).toEqual([])
    expect(st.drawn).toBe(true)
  })

  it('beat 0 alone is enough to open the lesson; later beats fill the same scene', () => {
    const c = compile(MOCK_SCRIPTS[0]!)
    const l = new LiveLesson({ type: 'scene_start', session_id: 's', skill_id: c.skill_id, title: c.title, source: 'stock', beats: c.beats.length })
    l.add(0, c.beats[0]!)
    const scene = l.scene!
    expect(scene.beats.at(-1)!.ask).toBeTruthy()
    c.beats.slice(1).forEach((b, i) => l.add(i + 1, b))
    expect(l.scene).toBe(scene)
    expect(l.complete).toBe(true)
    expect((scene.variant.data as { insert: number }).insert).toBe(27)
  })
})

describe('mock server', () => {
  it('plays a turn in contract order and grades on the server side', async () => {
    const got: ServerEvent[] = []
    const m = new MockServer((e) => got.push(e), 50)
    m.send({ type: 'turn', text: 'binary search trees please', conversation_id: null, voice: false, mode: 'type' })
    await new Promise((r) => setTimeout(r, 120))
    const types = got.map((e) => e.type)
    expect(types[0]).toBe('turn_start')
    expect(types.indexOf('text_delta')).toBeLessThan(types.indexOf('scene_start'))
    expect(types.indexOf('scene_start')).toBeLessThan(types.indexOf('beat'))
    expect(types.at(-1)).toBe('turn_end')
    const start = got.find((e) => e.type === 'scene_start') as Extract<ServerEvent, { type: 'scene_start' }>
    const beat0 = got.find((e) => e.type === 'beat') as Extract<ServerEvent, { type: 'beat' }>
    const options = (beat0.beat.commands.find((c) => c.command === 'board_ask') as Extract<Command, { command: 'board_ask' }>).options!
    const right = options.find((o) => o.label === 'right of 6')!
    m.send({ type: 'answer', session_id: start.session_id, beat: 0, response: right.id })
    await new Promise((r) => setTimeout(r, 40))
    expect(got.at(-1)).toMatchObject({ type: 'graded', correct: true })
  })
})
