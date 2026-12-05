import { describe, expect, it } from 'vitest'
import { LEAD_MS, WORD_MS, atChar, charOfWord, cueTimes, runLine, timerClock, timerDuration, wordStarts, wordTimes, type LineClock } from './lineClock'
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
