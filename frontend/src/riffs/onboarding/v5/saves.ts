/**
 * How Flow's writes behave when the backend fails (T262, review fixes). Kept out of Flow.tsx so it can be tested.
 *
 * - Every error is shown (`toast`) and never thrown into the conversation.
 * - Only a call that got no answer (ApiError status 0: timed out or no connection) is queued and sent again by
 *   `flush()` before finish. A refusal (4xx/5xx) can never succeed when sent again, so it isn't queued.
 * - Finish needs every step, claims and a done check (onboarding.py finish), so the queue holds steps, claims/auto
 *   and check/skip, in the order they first failed.
 */
import { ApiError } from './api'

export interface SaveCalls {
  step: (id: string, step: string, value: unknown) => Promise<unknown>
  claimsAuto: (id: string) => Promise<unknown>
  checkSkip: (id: string) => Promise<unknown>
}

/** What went wrong, in words: the backend's own refusal, or that it didn't answer in time. */
export const errText = (e: unknown) => (e instanceof ApiError ? e.message : 'the server didn’t answer')
/** No answer at all: worth sending again later. A refusal is not. */
export const noAnswer = (e: unknown) => !(e instanceof ApiError) || e.status === 0

export function makeSaves(calls: SaveCalls, toast: (msg: string) => void) {
  const queue = new Map<string, () => Promise<unknown>>()

  async function attempt(key: string, send: () => Promise<unknown>, what: string): Promise<unknown> {
    try {
      const out = await send()
      queue.delete(key)
      return out
    } catch (e) {
      toast(`Couldn’t ${what}: ${errText(e)}`)
      if (noAnswer(e)) queue.set(key, send)
      return { error: errText(e) }
    }
  }

  return {
    queue,
    /** One onboarding step (PATCH). */
    save: (id: string, step: string, value: unknown) => attempt(step, () => calls.step(id, step, value), `save ${step}`),
    claims: (id: string) => attempt('claims/auto', () => calls.claimsAuto(id), 'save what you know'),
    skipCheck: (id: string) => attempt('check/skip', () => calls.checkSkip(id), 'skip the check'),

    /** A call the conversation can go on without: its error is shown and the fallback stands in. */
    async soft<T>(what: string, call: () => Promise<T>, fallback: T): Promise<T> {
      try {
        return await call()
      } catch (e) {
        toast(`Couldn’t ${what}: ${errText(e)}`)
        return fallback
      }
    },

    /**
     * The check's next question. If it fails, the check ends here. For the rapid-fire check the backend is told to skip
     * it, so finish isn't refused with "finish the quick check first". The test-out isn't needed to finish.
     */
    async next<N>(id: string, which: 'testout' | 'check', call: () => Promise<N>): Promise<N | { done: true }> {
      try {
        return await call()
      } catch (e) {
        toast(`The check stopped: ${errText(e)}`)
        if (which === 'check') await attempt('check/skip', () => calls.checkSkip(id), 'close the check')
        return { done: true }
      }
    },

    /**
     * Before finish: send the queue again, in order. A refusal now is shown and dropped, and finish goes on (finish says
     * what is still missing). Still no answer: throws, so finish isn't tried against a server that isn't there.
     */
    async flush(): Promise<void> {
      for (const [key, send] of [...queue]) {
        try {
          await send()
          queue.delete(key)
        } catch (e) {
          if (noAnswer(e)) throw e
          queue.delete(key)
          toast(`Couldn’t save ${key}: ${errText(e)}`)
        }
      }
    }
  }
}
