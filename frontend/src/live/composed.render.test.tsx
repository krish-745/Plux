// @vitest-environment happy-dom
import { cleanup, render } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'
import { parseFocus } from '@/scenes/focus'
import { LiveLesson, applyCommand, emptyBoard } from './adapter'
import LiveStage from './LiveStage'
import { MOCK_LESSONS } from './mock'
import { checked } from './schema/commands'
import type { Command, LiveBeat } from './types'

afterEach(cleanup)

/** A mock lesson as the client hands it to the Board: every beat through the Zod gate. */
function arrive(skill: string) {
  const c = MOCK_LESSONS.get(skill)!
  const beats = c.beats.map((b, index) => (checked({ type: 'beat', session_id: 's', index, beat: b }) as { beat: LiveBeat }).beat)
  const lesson = new LiveLesson({ type: 'scene_start', session_id: 's', skill_id: skill, title: c.title, source: skill === 'dns_lookup' ? 'explain' : 'stock', beats: beats.length })
  beats.forEach((b, i) => lesson.add(i, b))
  return { beats, lesson }
}
const play = (cmds: Command[]) => cmds.reduce((st, cmd) => applyCommand(st, cmd), emptyBoard())

describe('composed figures on the Board', () => {
  it('a compose draw joins the scene state beside the checked drawing and clears with it', () => {
    const { beats } = arrive('bst_search_insert')
    let st = play(beats.slice(0, 3).flatMap((b) => b.commands))
    expect(st.figures.map((f) => [f.id, f.slot])).toEqual([['fig', 'right']])
    expect(st.drawSlot).toBe('left')
    expect(st.marked).toContain('fig.s2')
    st = applyCommand(st, { command: 'board_clear', region: 'all', keep: ['example'] })
    expect(st.figures).toEqual([])
  })

  it('a split with only the drawing in its first slot is drawn as the centred one-column stage', () => {
    const board = { ...emptyBoard(), template: 'split' as const, drawSlot: 'left' as const, drawn: true }
    const { container } = render(<LiveStage board={board} drawing={<i data-testid="checked" />} />)
    const stage = container.querySelector('.lv-stage')!
    expect(stage.classList.contains('lv-single')).toBe(true)
    expect(stage.classList.contains('lv-split')).toBe(false)
    expect(container.querySelectorAll('.lv-slot')).toHaveLength(1)
  })

  it('a split with the drawing and a figure keeps both columns', () => {
    const { beats } = arrive('bst_search_insert')
    const st = play(beats.slice(0, 3).flatMap((b) => b.commands))
    const { container } = render(<LiveStage board={st} drawing={<i />} />)
    expect(container.querySelector('.lv-stage')!.classList.contains('lv-split')).toBe(true)
  })

  it('a compose with no layout is not drawn', () => {
    const { beats } = arrive('dns_lookup')
    const draw = beats[0]!.commands.find((c) => c.command === 'board_draw') as Extract<Command, { command: 'board_draw' }>
    expect(applyCommand(emptyBoard(), { ...draw, layout: undefined }).figures).toEqual([])
  })

  it('a figure is drawn in its slot, and marks and focus land on its blocks', () => {
    const { beats } = arrive('bst_search_insert')
    const board = play(beats.slice(0, 3).flatMap((b) => b.commands))
    const { container } = render(<LiveStage board={board} drawing={<i data-testid="checked" />} marks={['fig.s3']} />)
    const right = container.querySelector('[data-slot="right"]')!
    expect(right.querySelector('[data-compose="fig"]')).toBeTruthy()
    expect(right.querySelectorAll('[data-block^="fig."]').length).toBe(4)
    expect(right.querySelector('[data-block="fig.s2"]')!.classList.contains('mark')).toBe(true)
    expect(right.querySelector('[data-block="fig.s3"]')!.classList.contains('mark')).toBe(true)
    expect(right.querySelector('[data-block="fig.s1"]')!.classList.contains('mark')).toBe(false)
  })
})

describe('an explain opener', () => {
  it('has no checked drawing, so nothing is asked, and its lines point at blocks', () => {
    const { lesson } = arrive('dns_lookup')
    expect(lesson.explain).toBe(true)
    const scene = lesson.scene!
    expect(scene.beats.every((b) => !b.ask)).toBe(true)
    const refs = scene.beats.flatMap((b) => parseFocus(b.say).tags.map((t) => t.ref))
    expect(refs).toEqual(['fig.res', 'fig.root', 'again.b1'])
    expect(scene.beats[1]!.mark).toEqual(['fig.root'])
    expect(lesson.beatOf).toEqual([0, 1, 2])
  })

  it('draws its blocks with no checked drawing in the slot', () => {
    const { lesson, beats } = arrive('dns_lookup')
    const board = play(beats[0]!.commands)
    const { container } = render(<LiveStage board={board} drawing={null} />)
    expect(container.querySelectorAll('.bk-node').length).toBe(4)
    expect(container.querySelector('.lv-draw')).toBeNull()
    expect(lesson.hasBlock('fig.res')).toBe(true)
    expect(lesson.hasBlock('fig.nope')).toBe(false)
  })

  it('a checked lesson stays checked', () => {
    expect(arrive('bst_search_insert').lesson.explain).toBe(false)
  })
})
