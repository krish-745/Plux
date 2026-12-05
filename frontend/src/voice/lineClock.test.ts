import { describe, expect, it } from 'vitest'
import { LEAD_MS, STROKE_MS, WORD_MS, atChar, charOfWord, cueTimes, drawPlan, runLine, strokeFloor, timerClock, timerDuration, wordStarts, wordTimes, type LineClock } from './lineClock'
import { Clip } from './player'
import { encodeS16 } from './pcm'
import { fakeCtx } from './fakeCtx'

const LINE = 'The left side holds every smaller key.'

describe('line clock maths', () => {
  it('puts a focus cue at char offset ÷ line length × the real duration, 150 ms early', () => {
    const char = LINE.indexOf('smaller')
    const [at] = cueTimes(LINE, [char], 2600)
    expect(at).toBeCloseTo((char / LINE.length) * 2600 - 150, 6)
    expect(LEAD_MS).toBe(150)
  })
  it('moves the cue with the clip: a slower voice puts it later', () => {
    const char = LINE.indexOf('smaller')
    const [fast] = cueTimes(LINE, [char], 2000)
    const [slow] = cueTimes(LINE, [char], 4000)
    expect(slow! - fast!).toBeCloseTo((char / LINE.length) * 2000, 6)
  })
  it('shows each word at its first letter’s share of the duration', () => {
    const t = wordTimes(LINE, 3000)
    expect(t[0]).toBe(0)
    expect(t[2]).toBeCloseTo((wordStarts(LINE)[2]! / LINE.length) * 3000, 6)
    expect(t).toEqual([...t].sort((a, b) => a - b))
  })
  it('voice off runs the same maths on the 52 ms word timer', () => {
    expect(WORD_MS).toBe(52)
    expect(timerDuration(LINE)).toBe(LINE.split(' ').length * 52)
    const char = charOfWord(LINE, 4)
    expect(cueTimes(LINE, [char], timerDuration(LINE))[0]).toBeCloseTo(atChar(LINE, char, LINE.split(' ').length * 52) - 150, 6)
  })
})

/** A line run on a fake clock that moves 10 ms a tick; returns when each word and cue landed. */
async function play(clock: LineClock, cueChars: number[], move: (ms: number) => void) {
  const shown: number[] = []
  const cues: number[] = []
  let started = -1
  let t = 0
  const origStart = clock.start.bind(clock)
  clock.start = () => {
    started = t
    origStart()
  }
  await runLine({
    text: LINE,
    clock,
    cues: cueChars.map((char) => ({ char, fn: () => cues.push(t - Math.max(0, started)) })),
    tick: async () => {
      t += 10
      move(10)
      return 10
    },
    show: (n) => {
      while (shown.length < n) shown.push(t - started)
    }
  })
  return { shown, cues, started }
}

describe('runLine', () => {
  it('voice off: words and cues follow the timer clock', async () => {
    const clock = timerClock(LINE)
    const char = LINE.indexOf('smaller')
    const { shown, cues } = await play(clock, [char], () => {})
    const d = timerDuration(LINE)
    expect(shown.length).toBe(LINE.split(' ').length)
    wordTimes(LINE, d).forEach((w, i) => expect(shown[i]! - w).toBeLessThan(10 + 1e-6))
    expect(Math.abs(cues[0]! - (atChar(LINE, char, d) - LEAD_MS))).toBeLessThanOrEqual(10)
  })

  it('a cue on the first word fires first and the line waits out the lead', async () => {
    const clock = timerClock(LINE)
    const { cues, started } = await play(clock, [0], () => {})
    expect(cues).toHaveLength(1)
    expect(started).toBeGreaterThanOrEqual(LEAD_MS)
  })

  it('with voice: caption and pointer run on the clip’s real duration, not the estimate', async () => {
    const { c } = fakeCtx()
    const clip = new Clip(7, LINE, () => c)
    const realMs = 3200
    clip.push(encodeS16(new Float32Array(24 * 200))) // 200 ms arrived: the clip starts on its first frame
    clip.end(realMs) // audio_end with the real duration
    const char = LINE.indexOf('smaller')
    const { shown, cues } = await play(clip, [char], (ms) => {
      c.currentTime += ms / 1000
      if (clip.samples < (realMs * 24) && c.currentTime > 0.1) clip.push(encodeS16(new Float32Array(24 * 10)))
    })
    expect(clip.duration()).toBe(realMs)
    // each word lands within one tick of its char share of the real duration, counted from the first sample (the
    // 20 ms scheduling slack after start); the first word is up as the line starts
    wordTimes(LINE, realMs).forEach((w, i) => i && expect(Math.abs(shown[i]! - 20 - w)).toBeLessThanOrEqual(10 + 1e-6))
    expect(shown[0]).toBeLessThanOrEqual(20)
    expect(Math.abs(cues[0]! - 20 - (atChar(LINE, char, realMs) - LEAD_MS))).toBeLessThanOrEqual(10)
  })
})

describe('drawing on the line clock (04b:84-87)', () => {
  const DRAW_LINE = 'The root splits keys, smaller ones go left and bigger ones go right.'

  it('spreads the parts over the line in order, and a part the line names goes in on its word', () => {
    const plan = drawPlan(DRAW_LINE, ['root', 'left', 'right', 'e1'], [{ ref: 'right', word: 12 }])
    expect(plan.map((p) => p.ref)).toEqual(['root', 'left', 'right', 'e1'])
    expect(plan[0]!.word).toBe(0)
    expect(plan[1]!.word).toBe(Math.floor((1 * 13) / 4))
    expect(plan[2]!.word).toBe(12)
  })

  /** Runs a drawing line on `clock` (10 ms ticks) and returns, per part, when the pencil left and the stroke landed. */
  async function drawLine(clock: LineClock, move: (ms: number) => void) {
    const plan = drawPlan(DRAW_LINE, ['a', 'b', 'c', 'd'])
    const log: { ref: string; what: 'pencil' | 'stroke'; t: number }[] = []
    let t = 0
    let started = 0
    const start = clock.start.bind(clock)
    clock.start = () => {
      started = t
      start()
    }
    await runLine({
      text: DRAW_LINE,
      clock,
      cues: plan.flatMap((s) => [
        { char: charOfWord(DRAW_LINE, s.word), fn: () => log.push({ ref: s.ref, what: 'pencil', t: t - started }) },
        { char: charOfWord(DRAW_LINE, s.word), lead: 0, fn: () => log.push({ ref: s.ref, what: 'stroke', t: t - started }) }
      ]),
      tick: async () => {
        t += 10
        move(10)
        return 10
      },
      show: () => {}
    })
    return { plan, log }
  }

  it('voice off: every stroke lands on its word’s share of the line, the pencil 150 ms before it, none on its own timer', async () => {
    const clock = timerClock(DRAW_LINE, WORD_MS, strokeFloor(4))
    const d = Math.max(timerDuration(DRAW_LINE), strokeFloor(4))
    const { plan, log } = await drawLine(clock, () => {})
    expect(d).toBe(4 * STROKE_MS) // a drawing line gets time for each stroke to land
    for (const s of plan.slice(1)) {
      const due = atChar(DRAW_LINE, charOfWord(DRAW_LINE, s.word), d)
      const pencil = log.find((e) => e.ref === s.ref && e.what === 'pencil')!.t
      const stroke = log.find((e) => e.ref === s.ref && e.what === 'stroke')!.t
      expect(Math.abs(stroke - due)).toBeLessThanOrEqual(10)
      expect(Math.abs(pencil - (due - LEAD_MS))).toBeLessThanOrEqual(10)
    }
    expect(log.map((e) => `${e.ref}:${e.what}`)).toEqual(['a:pencil', 'a:stroke', 'b:pencil', 'b:stroke', 'c:pencil', 'c:stroke', 'd:pencil', 'd:stroke'])
  })

  it('with voice: the strokes follow the clip’s real duration', async () => {
    const { c } = fakeCtx()
    const clip = new Clip(9, DRAW_LINE, () => c)
    const realMs = 4200
    clip.push(encodeS16(new Float32Array(24 * realMs)))
    clip.end(realMs)
    const { plan, log } = await drawLine(clip, (ms) => void (c.currentTime += ms / 1000))
    for (const s of plan.slice(1)) {
      const due = atChar(DRAW_LINE, charOfWord(DRAW_LINE, s.word), realMs) + 20 // the scheduling slack before the first sample
      expect(Math.abs(log.find((e) => e.ref === s.ref && e.what === 'stroke')!.t - due)).toBeLessThanOrEqual(10)
    }
  })
})
