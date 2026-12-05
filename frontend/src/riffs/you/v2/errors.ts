/**
 * You v1: the line that says a save didn't go through. One at a time, shown only where the student made the change,
 * and cleared by the next save that lands there. The screen stays as it was, so the line only has to say that.
 */
import { proxy } from 'valtio'
import { ApiError } from '@/api/client'

/** where the line shows: a section, or the top of Keeps (memory rows) apart from How I remember (its switches) */
export type Where = 'beliefs' | 'settings' | 'memory' | 'keeps' | 'record'
export const prefs = proxy({ error: null as { at: Where; text: string } | null })
export const errorAt = (at: Where) => (prefs.error?.at === at ? prefs.error.text : null)
/** a save that landed clears its own section's line, not another section's */
export const cleared = (at: Where) => { if (prefs.error?.at === at) prefs.error = null }
/** `what` is a whole sentence in the student's words, e.g. "Couldn't change the tone." */
export const refused = (what: string, e: unknown, at: Where) => {
  console.warn(`[funda] you: ${what}`, e)
  const why = e instanceof ApiError && e.status >= 400 && e.status < 500 ? 'That wasn’t accepted, so nothing changed.' : 'Nothing changed. Try again in a moment.'
  prefs.error = { at, text: `${what} ${why}` }
}
