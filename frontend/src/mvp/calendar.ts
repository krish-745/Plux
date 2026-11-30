/**
 * The institute calendar (CAL-01..06), as sample data. Home's top slot follows it (HOME-08), and the admin's time
 * machine moves `log.today` through it. Day 0 is Thursday 12 November 2026, as in log.ts.
 */
export type Phase = 'teaching' | 'sprint' | 'exam' | 'marks' | 'end' | 'registration' | 'results'

export const MIDSEM = { day: 19, course: 'CS310', t: 'Operating Systems', card: 'sched' }
/** The last day of Sem 5: the checkpoint and the Fork (CAL-06). */
export const SEM_END = 27

const PHASES: { from: number; to: number; phase: Phase }[] = [
  { from: MIDSEM.day - 10, to: MIDSEM.day - 1, phase: 'sprint' },
  { from: MIDSEM.day, to: MIDSEM.day + 1, phase: 'exam' },
  { from: MIDSEM.day + 2, to: MIDSEM.day + 6, phase: 'marks' },
  { from: SEM_END, to: SEM_END + 6, phase: 'end' },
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
  end: 'Semester end',
  registration: 'Registration week',
  results: 'Results are out'
}

/** The timetable (CLS-01, from `seed/timeslot.csv` once it lands): which class runs on which weekday (0 is Sunday). */
export const CLASSES = [{ course: 'CS310', t: 'Operating Systems', card: 'sched', days: [1, 3, 4], at: '10:00' }]
/** The class that ran on `day`, if any. Day 0 is a Thursday. */
export const classOn = (day: number) => CLASSES.find((c) => c.days.includes((((4 + day) % 7) + 7) % 7)) ?? null
