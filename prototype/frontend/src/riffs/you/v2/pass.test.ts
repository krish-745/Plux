// @vitest-environment happy-dom
import { describe, expect, it } from 'vitest'
import { ApiError } from '@/api/client'
import { passOrNone } from './api-prefs'

/* A seeded student has no pass written (GET /pass 404s): You shows the pass from the profile, not "Could not load". */
describe('passOrNone', () => {
  it('reads a 404 as no pass', async () => {
    await expect(passOrNone(() => Promise.reject(new ApiError(404, '/pass', '{"detail":"no pass was written for this student"}')))).resolves.toBe(null)
  })
  it('passes a pass through and still throws on other failures', async () => {
    await expect(passOrNone(() => Promise.resolve({ intro: 'x' }))).resolves.toEqual({ intro: 'x' })
    await expect(passOrNone(() => Promise.reject(new ApiError(500, '/pass', 'boom')))).rejects.toBeInstanceOf(ApiError)
  })
})
