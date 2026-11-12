/**
 * The institute calendar (CAL-01..06), as sample data. Home's top slot follows it (HOME-08), and the admin's time
 * machine moves `log.today` through it. Day 0 is Thursday 12 November 2026, as in log.ts.
 */
export type Phase = 'teaching' | 'sprint' | 'exam' | 'marks' | 'registration' | 'results'

export const MIDSEM = { day: 19, course: 'CS310', t: 'Operating Systems', card: 'sched' }

const PHASES: { from: number; to: number; phase: Phase }[] = [
  { from: MIDSEM.day - 10, to: MIDSEM.day - 1, phase: 'sprint' },
  { from: MIDSEM.day, to: MIDSEM.day + 1, phase: 'exam' },
  { from: MIDSEM.day + 2, to: MIDSEM.day + 6, phase: 'marks' },
  { from: 42, to: 48, phase: 'registration' },
  { from: 56, to: 62, phase: 'results' }
]

export function phaseOn(day: number): Phase {
  return PHASES.find((p) => day >= p.from && day <= p.to)?.phase ?? 'teaching'
}
export const daysToExam = (day: number) => MIDSEM.day - day
/** What the phase means for the student, in the calendar's words (CAL table). */
export const PHASE_WORD: Record<Phase, string> = {
  teaching: 'Teaching weeks',
  sprint: 'Ten days before an exam',
  exam: 'Exam days',
  marks: 'After an exam',
  registration: 'Registration week',
  results: 'Results are out'
}
