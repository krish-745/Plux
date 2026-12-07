import { describe, expect, it } from 'vitest'
import { playedOf, roomSkills, type ApiRun } from './api'
import { ROOM_SKILLS } from './data'

describe('roomSkills: the server says which cards a room works (7.21)', () => {
  it('takes the server’s skills for the room', () => expect(roomSkills({ rooms: [{ id: 'oa', name: 'OA', minutes: 20, kind: 'mock', skills: ['arrays', 'graphs'] }] }, 'oa')).toEqual(['arrays', 'graphs']))
  it('falls back to this build’s map for an older server', () => expect(roomSkills({ rooms: [{ id: 'oa', name: 'OA', minutes: 20, kind: 'mock' }] }, 'oa')).toEqual(ROOM_SKILLS.oa ?? []))
})

it('uses the student’s calendar day for Arena history', () => {
  const run: ApiRun = { id: '1', room: 'oa', title: 'OA', state: 'practice', headline: '', at: '2026-10-20T20:31:00+05:30' }
  expect(playedOf([run], '2026-10-21')[0]?.when).toBe('Yesterday')
  expect(playedOf([{ ...run, at: '2026-10-17T20:31:00+05:30' }], '2026-10-21')[0]?.when).toBe('4 days ago')
})
