import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'

/* 04b:84-87: marks never run on their own timers while a line is spoken. The Board used to start a line, keep its
   promise, and draw on 260/320 ms waits beside it; every drawing now goes through say()'s cues. This keeps it so. */
const board = readFileSync(fileURLToPath(new URL('../base/LearnBoard.tsx', import.meta.url)), 'utf8')

describe('the Board draws on the line clock', () => {
  it('never keeps a spoken line running beside its own drawing loop', () => {
    expect(board).not.toMatch(/const \w+ = say\(/)
  })
  it('passes drawing strokes to say() as cues', () => {
    expect(board.match(/await say\([^\n]*strokes, strokeFloor\(/g)?.length).toBeGreaterThanOrEqual(2)
  })
})
