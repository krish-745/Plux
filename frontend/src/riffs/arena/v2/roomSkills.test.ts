import { describe, expect, it } from 'vitest'
import { roomSkills } from './api'
import { ROOM_SKILLS } from './data'

describe('roomSkills: the server says which cards a room works (7.21)', () => {
  it('takes the server’s skills for the room', () => expect(roomSkills({ rooms: [{ id: 'oa', name: 'OA', minutes: 20, kind: 'mock', skills: ['arrays', 'graphs'] }] }, 'oa')).toEqual(['arrays', 'graphs']))
  it('falls back to this build’s map for an older server', () => expect(roomSkills({ rooms: [{ id: 'oa', name: 'OA', minutes: 20, kind: 'mock' }] }, 'oa')).toEqual(ROOM_SKILLS.oa ?? []))
})
