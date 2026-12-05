// @vitest-environment happy-dom
/* Review fix 1: the History sheet's picked version switching between sample and live (the plan loading while it is
 * open, or a reload losing /plan-log) must remount, never change one component's hook count. */
import { act as rAct, cleanup, render, screen } from '@testing-library/react'
import { afterEach, expect, it } from 'vitest'
import Sheets from './Sheets'
import { adaptLog } from './api'
import { plan } from './state'

afterEach(() => { cleanup(); plan.live = null; plan.sheet = null })

it('History survives the plan-log going live and back to sample with the same version picked', async () => {
  const errors: unknown[] = []
  const onErr = (e: ErrorEvent) => errors.push(e.error)
  window.addEventListener('error', onErr)
  plan.sheet = { k: 'history', v: 1 }
  render(<Sheets />)
  expect(await screen.findAllByText(/You set your goal/)).not.toHaveLength(0)
  const entries = [{ version: 1, origin: 'system', who: 'First plan', what: 'Your first plan', status: 'applied', can_put_back: false, why_not: 'Your first plan.' }]
  await rAct(async () => { plan.live = { log: { live: true, entries, more: false, versions: adaptLog(entries) }, past: [] } as never })
  expect(await screen.findAllByText('Your first plan.')).not.toHaveLength(0)
  await rAct(async () => { plan.live = null })
  expect(await screen.findAllByText(/You set your goal/)).not.toHaveLength(0)
  window.removeEventListener('error', onErr)
  expect(errors).toEqual([])
})
