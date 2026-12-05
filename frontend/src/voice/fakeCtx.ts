/** A stand-in AudioContext for the tests: time moves only when the test says so, and it records what was scheduled. */
import type { Ctx } from './player'

export function fakeCtx() {
  const started: { at: number; length: number; stopped: boolean }[] = []
  const c = {
    currentTime: 0,
    state: 'running',
    destination: {},
    createBuffer: (_ch: number, length: number) => ({ length, copyToChannel() {} }),
    createBufferSource() {
      const rec = { at: -1, length: 0, stopped: false }
      return {
        buffer: null as unknown,
        connect: () => undefined,
        start(when: number) {
          rec.at = when
          rec.length = (this.buffer as { length: number }).length
          started.push(rec)
        },
        stop() {
          rec.stopped = true
        },
        disconnect() {}
      }
    },
    suspend: async () => void (c.state = 'suspended'),
    resume: async () => void (c.state = 'running')
  }
  return { c: c as Ctx & { currentTime: number; state: string }, started }
}
