// @vitest-environment happy-dom
/* Review fix 1: the History sheet's picked version switching between sample and live (the plan loading while it is
 * open, or a reload losing /plan-log) must remount, never change one component's hook count. */
import { act as rAct, cleanup, render, screen } from '@testing-library/react'
import { afterEach, expect, it } from 'vitest'
import Sheets from './Sheets'
import { plan } from './state'

afterEach(() => { cleanup(); plan.live = null; plan.sheet = null })

const base = { log: { live: false, entries: [] }, goals: { live: false }, exams: { live: false, list: [] }, degree: { live: false }, semester: {}, past: {} }

it('History survives the plan-log going live and back to sample with the same version picked', async () => {
  const errors: unknown[] = []
  const onErr = (e: ErrorEvent) => errors.push(e.error)
  window.addEventListener('error', onErr)
  plan.sheet = { k: 'history', v: 1 }
  render(<Sheets />)
  expect(await screen.findAllByText(/You set your goal/)).not.toHaveLength(0)
  const entries = [{ version: 1, origin: 'system', who: 'First plan', what: 'Your first plan', status: 'applied', can_put_back: false, why_not: 'Your first plan.' }]
  await rAct(async () => { plan.live = { ...base, log: { live: true, entries } } as never })
  expect(await screen.findAllByText('Your first plan.')).not.toHaveLength(0)
  await rAct(async () => { plan.live = null })
  expect(await screen.findAllByText(/You set your goal/)).not.toHaveLength(0)
  window.removeEventListener('error', onErr)
  expect(errors).toEqual([])
})

it('Goals show the live goals, and the sample ones when the planner did not answer', async () => {
  plan.sheet = { k: 'goals' }
  plan.live = { ...base, goals: { live: true, goals: [{ id: 'ds', name: 'Data scientist', lead: true, own: true, ready: 40, proven: 2, of: 5, mapped: true, plan_mode: 'x' }] } } as never
  render(<Sheets />)
  expect(await screen.findAllByText('Data scientist')).not.toHaveLength(0)
  expect(screen.getByText('2/5 goal topics proven')).toBeTruthy()
  await rAct(async () => { plan.live = null })
  expect(screen.queryByText('Data scientist')).toBeNull()
})

it('A founder goal planned outside the courses shows its count once outside skills are in of, and the break-out when sent', async () => {
  plan.sheet = { k: 'goals' }
  plan.live = { ...base, goals: { live: true, goals: [
    { id: 'f', name: 'Product or founder', lead: true, own: true, ready: 3, proven: 2, of: 67, mapped: true, plan_mode: 'outside', outside_proven: 2, outside_of: 54 },
    { id: 'c', name: 'Civil services', lead: false, own: false, ready: 0, proven: 0, of: 0, mapped: true, plan_mode: 'outside' },
  ] } } as never
  render(<Sheets />)
  expect(await screen.findByText('2/67 goal topics proven')).toBeTruthy()
  expect(screen.getByText('54 of these sit outside your courses, 2 proven.')).toBeTruthy()
  expect(screen.getByText(/Planned as outside steps/)).toBeTruthy()
})

it('Exams list the calendar’s dates when live, and say so when there are none', async () => {
  plan.sheet = { k: 'exams' }
  plan.live = { ...base, exams: { live: true, today: '2026-12-05', list: [{ id: 'e1', exam_date: '2026-12-10', course_id: 'CSX06' }] } } as never
  render(<Sheets />)
  expect(await screen.findByText('CSX06')).toBeTruthy()
  expect(screen.getByText(/in 5 days/)).toBeTruthy()
  await rAct(async () => { plan.live = { ...base, exams: { live: true, list: [] } } as never })
  expect(await screen.findByText(/No exam has a date yet/)).toBeTruthy()
})

it('Terms show the degree’s live terms', async () => {
  plan.sheet = { k: 'terms' }
  plan.live = { ...base, degree: { live: true, cpi: 8, terms: [{ n: 'Sem 9', term: 9, state: 'now', spi: null, credits: 22, courses: [{ code: 'ZZ101', t: 'Zed course', kind: 'Compulsory' }] }] } } as never
  render(<Sheets />)
  expect(await screen.findByText('Sem 9')).toBeTruthy()
  expect(screen.getByText('Zed course')).toBeTruthy()
})
