import { beforeEach, describe, expect, it, vi } from 'vitest'

const get = vi.fn()
vi.mock('@/api/client', () => ({ get: (p: string) => get(p), sid: () => 's-1' }))

/* The top bar's counts are the student's own, never a sample (lead, 6 Dec). */
describe('top bar counts', () => {
  beforeEach(() => { vi.resetModules(); get.mockReset() })

  it('reads the weekly streak, the wallet and the next exam for the signed-in student', async () => {
    get.mockImplementation(async (p: string) =>
      p.includes('/rewards')
        ? { wallet: 85, streak: { streak: 3, this_week: { proof_days: 1, target: 3 } } }
        : { today: '2026-12-06', exams: [{ exam_date: '2026-12-01', course_id: 'CS201' }, { exam_date: '2026-12-16', course_id: 'CS202' }] })
    const { top, loadTopCounts } = await import('./topCounts')
    await loadTopCounts('s-1')
    expect(get).toHaveBeenCalledWith('/api/students/s-1/rewards')
    expect(get).toHaveBeenCalledWith('/api/calendar/student/s-1')
    expect(top).toMatchObject({ status: 'live', weeks: 3, wallet: 85, thisWeek: { done: 1, target: 3 }, exam: { course: 'CS202', inDays: 10 }, has: { rewards: true, calendar: true } })
  })

  it('shows nothing (no sample numbers) when the server is down', async () => {
    get.mockRejectedValue(new Error('down'))
    const { top, loadTopCounts } = await import('./topCounts')
    await loadTopCounts('s-2')
    expect(top.status).toBe('down')
    expect(top.has).toEqual({ rewards: false, calendar: false })
  })

  it('keeps the topic of Today\'s step for the dock\'s chip', async () => {
    get.mockImplementation(async (p: string) => (p.includes('/today') ? { step: { topic: 'limits', topic_name: 'Epsilon-delta definition of a limit' } } : {}))
    const { top, loadTopCounts } = await import('./topCounts')
    await loadTopCounts('s-t')
    expect(get).toHaveBeenCalledWith('/api/students/s-t/today?minutes=30')
    expect(top.topic).toBe('Epsilon-delta definition of a limit')
  })

  it('makes a short "Explain" chip from a topic name, or none', async () => {
    const { topicChip } = await import('./topCounts')
    expect(topicChip('Matrix addition, multiplication and transpose')).toBe('Explain matrix addition')
    expect(topicChip('SQL joins')).toBe('Explain SQL joins')
    expect(topicChip('Agent types: reflex, model-based')).toBe('Explain agent types')
    expect(topicChip('Rate of change of angular momentum of a system of particles')).toBe('Explain rate of change of angular momentum')
    expect(topicChip('Epsilon-delta definition of a limit')).toBe('Explain epsilon-delta definition')
    expect(topicChip(null)).toBe(null)
    expect(topicChip('')).toBe(null)
  })

  it('a different student gets their own counts', async () => {
    get.mockImplementation(async (p: string) => (p.includes('/rewards') ? { wallet: p.includes('s-a') ? 10 : 99 } : {}))
    const { top, loadTopCounts } = await import('./topCounts')
    await loadTopCounts('s-a')
    expect(top.wallet).toBe(10)
    await loadTopCounts('s-b')
    expect(top.wallet).toBe(99)
  })
})
