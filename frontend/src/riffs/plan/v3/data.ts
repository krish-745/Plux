/**
 * Plan riff v1: sample data for the same student as Today v2 (src/riffs/today/v2/data.ts): Backend engineer, Sem 5,
 * on Friday 4 Dec in the evening, the CS 201 quiz on Monday. Shapes follow the backend's contracts where they exist
 * (wbs/6.4-unified-backend@5539aa8f, /tmp/plan-v1/reports/SHAPES.md): the proof state is the model's `state`
 * (`not_started | you_said_so | practising | proven | review_due`) with its strength band; the rest is shaped like
 * the wires round-3 fixtures until its route lands. Every number is a fixture; nothing here is a claim.
 * Cards are the journey's own skills (src/base/journey.ts), so the plain card faces draw them.
 */

/* ── proof, as the model sends it (GET /model topics[].state, .bar.band) ── */
export type ProofState = 'not_started' | 'you_said_so' | 'practising' | 'proven' | 'review_due'
/** The four words the student sees (MOD-01..08). "Shaky" is a proven card due a review; a claim is "Not started" with its own why. */
export const PROOF_WORD: Record<ProofState, string> = { not_started: 'Not started', you_said_so: 'Not started', practising: 'In progress', proven: 'Proven', review_due: 'Shaky' }
/** journey.ts's proof, for the plain card faces */
export const FACE: Record<ProofState, 'new' | 'claimed' | 'practising' | 'proven' | 'fading'> = { not_started: 'new', you_said_so: 'claimed', practising: 'practising', proven: 'proven', review_due: 'fading' }

export interface Stop {
  /** journey.ts skill id */
  id: string
  t: string
  state: ProofState
  /** the evidence line, written by code from the checks */
  ev: string
  /** why the state is what it is, in one line */
  why: string
  course: string | null
  /** what the card stands on and holds up (the trail's interconnections) */
  needs: string[]
  /** no bank check exists yet: it can't be proven here, and says so */
  noCheck?: boolean
  /** proven on the first day, in onboarding */
  headStart?: boolean
}
export const STOPS: Stop[] = [
  { id: 'arrays', t: 'Arrays', state: 'proven', ev: '5 of 5 without hints', why: 'Shown on day one, in onboarding.', course: 'CS 201', needs: [], headStart: true },
  { id: 'git', t: 'Code review', state: 'you_said_so', ev: 'You said you’ve done it', why: 'No check exists for it yet, so it counts as told, not proven.', course: null, needs: [], noCheck: true },
  { id: 'recursion', t: 'Recursion', state: 'review_due', ev: 'Proven in August, 2 of 4 since', why: 'It fades in 2 days without a check.', course: 'CS 201', needs: ['arrays'] },
  { id: 'bst', t: 'Search trees', state: 'practising', ev: 'One right after a walk-through', why: 'One walk-through left, then a 2-minute check.', course: 'CS 201', needs: ['recursion'] },
  { id: 'graphs', t: 'Graphs', state: 'not_started', ev: 'Not tested yet', why: 'Starts once Search trees is proven.', course: 'CS 210', needs: ['recursion', 'bst'] },
  { id: 'sched', t: 'Scheduling', state: 'practising', ev: '3 of 5 on the last set', why: 'Two more right on the next set proves it.', course: 'CS 205', needs: [] },
  { id: 'sql', t: 'Databases', state: 'not_started', ev: 'No course taken yet', why: 'CS 215 starts it next term.', course: 'CS 215', needs: ['arrays'] },
  { id: 'net', t: 'Networks', state: 'not_started', ev: 'Not tested yet', why: 'Sem 6, after Scheduling.', course: null, needs: ['sched'] },
  { id: 'project', t: 'A deployed project', state: 'not_started', ev: 'Nothing shipped yet', why: 'A person checks this one: code can’t.', course: null, needs: ['sql', 'git'], noCheck: true },
  { id: 'timed', t: 'Timed sets', state: 'not_started', ev: '70% on a timed medium set is the bar', why: 'Opens once Search trees and Graphs are proven.', course: null, needs: ['bst', 'graphs'] },
  { id: 'mock', t: 'Mock rounds', state: 'not_started', ev: 'Two cleared on the rubric', why: 'The last stretch before placements.', course: null, needs: ['timed', 'project'] },
]
export const stop = (id: string) => STOPS.find((s) => s.id === id) ?? null
export const holdsUp = (id: string) => STOPS.filter((s) => s.needs.includes(id))
/** the order the plan takes them in (next.ts's ranking, frozen) */
export const ROUTE = ['arrays', 'git', 'recursion', 'bst', 'graphs', 'sched', 'sql', 'net', 'project', 'timed', 'mock']
export const HERE = 'recursion'

/* ── today, by the time you have (the same rule Today uses, HOME-08) ── */
export const TIMES = [5, 10, 30] as const
export const STEP: Record<(typeof TIMES)[number], { t: string; why: string; card: string; source: string }> = {
  5: { t: 'Keep your Recursion card', why: 'Five calls, traced by hand. It fades in 2 days.', card: 'recursion', source: 'Your checks, Mon and Wed' },
  10: { t: 'Recursion, then a 2-minute check', why: 'One sitting keeps it, and Search trees stands on it.', card: 'recursion', source: 'Open Data Structures, 3.1' },
  30: { t: 'Recursion, then the Search trees walk-through', why: 'Keeps the shaky card and moves the next one on.', card: 'bst', source: 'Open Data Structures, 6.2' },
}
export const NOW = { day: 'Friday', date: 'Fri 4 Dec', part: 'evening', freeAt: '8:30 pm', freeMin: 25 }

/* ── courses (D4, T206/T207): this term's, each with topics and their micro-topics ── */
export interface Topic { t: string; card?: string; state: ProofState; micro: string[]; week?: number }
export interface Course { code: string; t: string; cr: number; kind: 'Compulsory' | 'Elective' | 'Slot'; topics: Topic[]; syllabus: boolean; tint: 'pis' | 'lav' | 'blue' | 'paper' }
export const COURSES: Course[] = [
  { code: 'CS 201', t: 'Data structures', cr: 4, kind: 'Compulsory', syllabus: true, tint: 'pis', topics: [
    { t: 'Recursion', card: 'recursion', state: 'review_due', micro: ['Base cases', 'The call stack', 'Recurrences'], week: 30 },
    { t: 'Search trees', card: 'bst', state: 'practising', micro: ['Insert and find', 'In-order walks', 'Deleting a node'], week: 30 },
    { t: 'Heaps', state: 'not_started', micro: ['The heap rule', 'Sift up and down', 'Heapsort'], week: 20 },
    { t: 'Hashing', state: 'proven', micro: ['Hash functions', 'Collisions', 'Load factor'] },
  ] },
  { code: 'CS 210', t: 'Algorithms', cr: 4, kind: 'Compulsory', syllabus: true, tint: 'lav', topics: [
    { t: 'Graphs', card: 'graphs', state: 'not_started', micro: ['BFS', 'DFS', 'Shortest paths'], week: 30 },
    { t: 'Greedy', state: 'not_started', micro: ['Exchange arguments', 'Scheduling by deadline'] },
    { t: 'Divide and conquer', state: 'proven', micro: ['Merge sort', 'The master theorem'] },
  ] },
  { code: 'CS 205', t: 'Operating systems', cr: 4, kind: 'Compulsory', syllabus: true, tint: 'blue', topics: [
    { t: 'CPU scheduling', card: 'sched', state: 'practising', micro: ['FCFS and SJF', 'Round robin', 'Priority'], week: 40 },
    { t: 'Deadlocks', state: 'not_started', micro: ['The four conditions', 'Banker’s rule'] },
    { t: 'Paging', state: 'not_started', micro: ['Page tables', 'Page faults', 'The TLB'] },
  ] },
  { code: 'CS 215', t: 'Databases', cr: 3, kind: 'Compulsory', syllabus: false, tint: 'paper', topics: [] },
]
/** a topic that counts in two places: one proof, two credits (shared credit) */
export const SHARED = { topic: 'Recursion', places: ['CS 201', 'Backend engineer'] }

/* ── this week (T206/T207): seven days from today, sessions, the calendar's weather ── */
// GAP: the live /plan/week route returns planner blocks and items, but no seven-day weather/session presentation model. Keep DAYS as the fixture until that route lands.
export type SessKind = 'review' | 'practice' | 'new' | 'revision'
export interface Sess { id: string; t: string; course: string; m: number; kind: SessKind; at?: string; card?: string; added?: boolean; skill?: string; more?: number }
export interface Day { d: string; date: string; label?: { word: string; kind: 'event' | 'exam' | 'holiday' }; busy?: string; kept?: { label: string; free: number }; sessions: Sess[]; clash?: { with: string; at: string; move: string }; ahead?: boolean /* next week's day, not planned yet */ }
export const DAYS: Day[] = [
  { d: 'Today', date: 'Fri 4', busy: 'Classes till 5 pm', sessions: [{ id: 'f1', t: 'Recursion', course: 'CS 201', m: 10, kind: 'review', at: '8:30 pm', card: 'recursion' }] },
  { d: 'Sat', date: '5', label: { word: 'Fest', kind: 'event' }, sessions: [{ id: 's1', t: 'Search trees', course: 'CS 201', m: 30, kind: 'practice', at: '6 pm', card: 'bst' }], clash: { with: 'Coding club mock round', at: '6 pm', move: 'Sun, 11 am' } },
  { d: 'Sun', date: '6', label: { word: 'Fest', kind: 'event' }, sessions: [{ id: 'u1', t: 'Heaps', course: 'CS 201', m: 20, kind: 'new', at: '11 am' }] },
  { d: 'Mon', date: '7', label: { word: 'CS 201 quiz', kind: 'exam' }, busy: 'Classes 9 to 5', sessions: [{ id: 'm1', t: 'Search trees', course: 'CS 201', m: 5, kind: 'review', at: '8 am', card: 'bst' }] },
  { d: 'Tue', date: '8', busy: 'Classes 9 to 5', sessions: [{ id: 't1', t: 'Graphs', course: 'CS 210', m: 30, kind: 'new', at: '7 pm', card: 'graphs' }] },
  { d: 'Wed', date: '9', busy: 'Classes 9 to 1', sessions: [{ id: 'w1', t: 'CPU scheduling', course: 'CS 205', m: 20, kind: 'practice', at: '3 pm', card: 'sched' }, { id: 'w2', t: 'Graphs', course: 'CS 210', m: 20, kind: 'practice', at: '8 pm', card: 'graphs' }] },
  { d: 'Thu', date: '10', busy: 'Classes 9 to 5', sessions: [{ id: 'h1', t: 'Recursion', course: 'CS 201', m: 5, kind: 'review', at: '8 pm', card: 'recursion' }] },
]
/** revision-only, the week before CS 210's mid-sem (the exam scenario) */
export const EXAM_DAYS: Day[] = DAYS.map((d) => ({ ...d, sessions: d.sessions.filter((s) => s.course !== 'CS 205').map((s) => ({ ...s, kind: 'revision' as const, t: s.kind === 'new' ? `${s.t}, revision` : s.t })) }))
export const BUDGET = { min: 300, word: '5 hours a week' }
export const COURSE_TINT: Record<string, string> = { 'CS 201': 'var(--c-pis)', 'CS 210': 'var(--c-lav)', 'CS 205': 'var(--c-blue)', 'CS 215': 'var(--note)', Course: 'var(--c-pis)', Goal: 'var(--brand-amber)' }

/* ── exams (EXM-02, T207/T249): a countdown only to a real date ── */
export interface Exam { id: string; course: string; what: string; when: string | null; inDays: number | null; paper?: string }
export const EXAMS: Exam[] = [
  { id: 'cs201q', course: 'CS 201', what: 'Quiz: trees and heaps', when: 'Mon 7 Dec', inDays: 3, paper: 'ds' },
  { id: 'cs210m', course: 'CS 210', what: 'Mid-sem', when: 'Mon 14 Dec', inDays: 10, paper: 'alg' },
  { id: 'cs205m', course: 'CS 205', what: 'Mid-sem', when: null, inDays: null, paper: 'os' },
]
export const NOT_PUBLISHED = ['Mon 14 Dec', 'Wed 16 Dec', 'Fri 18 Dec']

/* ── the semester (T042 part 1): weeks Aug to Dec, where each card sat ── */
// /plan/semester now sends `timeline` (term start, week now, weeks, spans); `liveSem` overlays it on this sample. Exam presentation stays sample.
export const SEM = { n: 'Sem 5', when: 'Aug to Dec 2026', weekNow: 15, weeks: 18, months: ['Aug', 'Sep', 'Oct', 'Nov', 'Dec'] }
/** The live term's week numbers over the sample SEM (kept as the fallback when the route sends no timeline). */
export function liveSem(t?: { term_start?: string | null; week_now?: number; weeks?: number }) {
  return t?.term_start && t.week_now && t.weeks ? { ...SEM, weekNow: t.week_now, weeks: t.weeks } : SEM
}
/** the week each trail stop falls in (1 to 18) */
export const SEM_AT: Record<string, number> = { arrays: 2, git: 5, recursion: 9, bst: 14, graphs: 16, sched: 12 }
export const EXAM_WEEK: Record<string, number> = { cs201q: 15.5, cs210m: 16.5 }

/* ── the degree (T042, D016): every term, done and ahead ── */
export interface Term { n: string; state: 'done' | 'now' | 'ahead'; spi?: number; credits: number; courses: { code: string; t: string; kind: 'Compulsory' | 'Elective' | 'Slot' }[]; cards: string[] }
export const TERMS: Term[] = [
  { n: 'Sem 1', state: 'done', spi: 7.4, credits: 21, courses: [{ code: 'MA 101', t: 'Calculus', kind: 'Compulsory' }, { code: 'CS 101', t: 'Programming', kind: 'Compulsory' }], cards: [] },
  { n: 'Sem 2', state: 'done', spi: 7.8, credits: 21, courses: [{ code: 'MA 102', t: 'Linear algebra', kind: 'Compulsory' }, { code: 'CS 102', t: 'Data and objects', kind: 'Compulsory' }], cards: ['arrays'] },
  { n: 'Sem 3', state: 'done', spi: 7.6, credits: 21, courses: [{ code: 'CS 199', t: 'Discrete maths', kind: 'Compulsory' }, { code: 'HS 201', t: 'Economics', kind: 'Compulsory' }], cards: [] },
  { n: 'Sem 4', state: 'done', spi: 8.1, credits: 21, courses: [{ code: 'CS 299', t: 'Software lab', kind: 'Compulsory' }, { code: 'OE 1', t: 'Psychology', kind: 'Elective' }], cards: ['git'] },
  { n: 'Sem 5', state: 'now', credits: 22, courses: COURSES.map((c) => ({ code: c.code, t: c.t, kind: c.kind })).concat({ code: 'DE 1', t: 'Department elective', kind: 'Slot' }), cards: ['recursion', 'bst', 'graphs', 'sched'] },
  { n: 'Sem 6', state: 'ahead', credits: 22, courses: [{ code: 'CS 320', t: 'Networks', kind: 'Compulsory' }, { code: 'CS 330', t: 'Software engineering', kind: 'Compulsory' }, { code: 'DE 2', t: 'Department elective', kind: 'Slot' }], cards: ['sql', 'net', 'project'] },
  { n: 'Sem 7', state: 'ahead', credits: 20, courses: [{ code: 'CS 410', t: 'Distributed systems', kind: 'Elective' }, { code: 'BTP 1', t: 'Project, part 1', kind: 'Compulsory' }], cards: ['timed'] },
  { n: 'Sem 8', state: 'ahead', credits: 16, courses: [{ code: 'BTP 2', t: 'Project, part 2', kind: 'Compulsory' }, { code: 'OE 2', t: 'Open elective', kind: 'Slot' }], cards: ['mock'] },
]
export const ELECTIVES = [
  { code: 'CS 341', t: 'Compilers', line: 'Nothing on your trail needs it.' },
  { code: 'CS 352', t: 'Machine learning', line: 'Opens the AI engineer goal’s first stretch.' },
  { code: 'CS 360', t: 'Distributed systems', line: 'Moves System design a term earlier.', fits: true },
]
/** OUT-14, D016: the record (T198) and the rule (T199). CGPA can be unknown: then the plan asks. */
export const RECORD = { cpi: 7.73 as number | null, done: 84, total: 164, target: 8.0, source: 'Your record, edited on You' }
export const RULE = { t: 'Placement shortlist cut-off', value: 'CPI 7.5', source: 'Placement cell notice, July 2026', verified: false }
export const REGISTRATION = { opens: 'Mon 4 Jan', line: 'Sem 6 registration', eligible: 'You meet every prerequisite for Sem 6.', outside: 'Pay the term fee on the portal first.' }

/* ── goals (IVE, R-340..343, T165): interest beside evidence, never merged ── */
export type Interest = 'Curious' | 'Keen' | 'Committed'
export interface Goal { id: string; t: string; role: 'lead' | 'exploring' | 'paused'; interest: Interest; interestWhy: string; proven: number; of: number; coverage: number | null; outside: number; pushes: string; ready: number; pausedOn?: string }
export const GOALS: Goal[] = [
  { id: 'sde', t: 'Backend engineer', role: 'lead', interest: 'Committed', interestWhy: 'You picked it first and practise it most weeks', proven: 3, of: 13, coverage: 0.72, outside: 2, pushes: 'nothing', ready: 34 },
  { id: 'pm', t: 'Product or founder', role: 'exploring', interest: 'Keen', interestWhy: 'You came back to it three times this month', proven: 1, of: 15, coverage: 0.34, outside: 5, pushes: 'the Networks elective', ready: 12 },
  { id: 'ai', t: 'AI engineer', role: 'paused', interest: 'Curious', interestWhy: 'You asked about it once', proven: 2, of: 11, coverage: 0.61, outside: 3, pushes: 'the Systems stretch', ready: 18, pausedOn: '12 Nov' },
]
export const INTEREST_STEP: Record<Interest, number> = { Curious: 1, Keen: 2, Committed: 3 }
export const FORECAST = { ready: 34, likely: [61, 74] as [number, number], by: 'August 2027', hours: 6 }
/** the cost of a switch, said before it happens (R-343), and only made on an explicit yes */
export const SWITCH_COST: Record<string, { adds: string[]; drops: string[]; courses: string[]; hours: number }> = {
  pm: { adds: ['Customer interviews, 30 min a week', 'Market sizing'], drops: ['Timed sets'], courses: ['Sem 6: the Product elective in place of DE 2'], hours: 3 },
  ai: { adds: ['Linear algebra refresh', 'ML basics'], drops: ['Mock rounds move to Sem 8'], courses: ['Sem 6: CS 352 Machine learning'], hours: 2 },
}

/* ── deep goal maps (03g §4): six stages; a thin goal shows how far the map goes ── */
export interface Deep { id: string; t: string; aim: string; level: 'Beginner' | 'Intermediate' | 'Strong'; stages: { t: string; how: string; ready: boolean }[]; mock: string; partial?: string }
export const DEEP: Deep[] = [
  { id: 'switch', t: 'Software, from mechanical', aim: 'Backend roles from a mechanical degree', level: 'Beginner', mock: 'A 45-minute coding round', stages: [
    { t: 'Programming basics', how: 'Board lessons', ready: true }, { t: 'Data structures', how: 'Past papers', ready: true }, { t: 'Electives you can take', how: 'Your catalogue', ready: true },
    { t: 'Outside hours: a project', how: 'Outside step', ready: true }, { t: 'Timed sets', how: 'Arena', ready: true }, { t: 'Mock rounds', how: 'Role play', ready: true },
  ] },
  { id: 'quant', t: 'Quant', aim: 'A trading or research desk', level: 'Intermediate', mock: 'An 8-minute mental maths sprint, then a market-making round', stages: [
    { t: 'Speed with numbers', how: 'Timed set', ready: true }, { t: 'Probability', how: 'Past papers', ready: true }, { t: 'Expected value', how: 'Game', ready: true },
    { t: 'Options and betting', how: 'Game', ready: true }, { t: 'Market making', how: 'Game', ready: true }, { t: 'The desk interview', how: 'Role play', ready: true },
  ] },
  { id: 'founder', t: 'Founder', aim: 'Your first product, with real users', level: 'Strong', mock: 'Founder day: a pitch, a numbers grilling and a customer call', partial: 'The map has 4 of its 6 stages. The last two need a person to check them, so they show as outside steps.', stages: [
    { t: 'Talk to 5 customers', how: 'Outside step', ready: true }, { t: 'Market sizing', how: 'Sheet', ready: true }, { t: 'Unit economics', how: 'Sheet', ready: true },
    { t: 'A first version', how: 'Outside step', ready: true }, { t: 'Fundraising', how: 'Not mapped yet', ready: false }, { t: 'Hiring', how: 'Not mapped yet', ready: false },
  ] },
]
/** the probe (IVE-03, R-342): predict, then check; the band is set before you start */
export const PROBE = {
  goal: 'Product or founder',
  why: 'Your interest is ahead of your evidence: Keen, with 1 of 15 cards proven.',
  band: '2 of 3 checks at 2 of 3 or better is a pass. Set before you start.',
  skills: [
    { id: 'p1', t: 'Talking to customers', q: 'A user says “I’d definitely pay for this.” What is it worth?', opts: ['Strong proof', 'Little, until they pay or give time', 'Enough to build'], a: 1 },
    { id: 'p2', t: 'Market sizing', q: '10,000 hostels, 1 in 5 might buy, ₹2,000 a year each. The ceiling?', opts: ['₹40 lakh', '₹4 crore', '₹4 lakh'], a: 0 },
    { id: 'p3', t: 'Unit economics', q: '₹500 to win a user who pays ₹100 a month for 4 months. Per user you…', opts: ['Lose ₹100', 'Make ₹400', 'Break even'], a: 0 },
  ],
}

/* ── exam papers (EXM-03, T193): what was asked, by count, never what will be ── */
export interface Paper { id: string; t: string; mins: number; papers: number; topics: { t: string; n: number; years: number[]; card?: string }[]; official?: string; eligible: boolean }
export const PAPERS: Paper[] = [
  { id: 'ds', t: 'CS 201 quiz', mins: 45, papers: 4, eligible: true, official: 'Department archive, 2022 to 2025', topics: [
    { t: 'Search trees', n: 4, years: [2022, 2023, 2024, 2025], card: 'bst' }, { t: 'Heaps', n: 3, years: [2022, 2024, 2025] }, { t: 'Recursion', n: 2, years: [2023, 2025], card: 'recursion' },
  ] },
  { id: 'alg', t: 'CS 210 mid-sem', mins: 90, papers: 3, eligible: true, official: 'Department archive, 2023 to 2025', topics: [
    { t: 'Graphs', n: 3, years: [2023, 2024, 2025], card: 'graphs' }, { t: 'Greedy', n: 2, years: [2024, 2025] }, { t: 'Divide and conquer', n: 2, years: [2023, 2025] },
  ] },
  { id: 'os', t: 'CS 205 mid-sem', mins: 90, papers: 1, eligible: false, topics: [] },
]

/* ── plan versions and changes (R-014, R-254, 04c; GET /plan-log, /changes/{v}/explanation) ── */
export type By = 'You' | 'Plux' | 'Institute'
export interface Move { t: string; kind: 'added' | 'removed' | 'moved' | 'resized'; from?: string; to?: string }
export interface Version { v: number; when: string; why: string; by: By; source: string; said?: string; moved: Move[]; slipped: string[]; tier: 'applied' | 'proposed'; stale?: string }
export const VERSIONS: Version[] = [
  { v: 1, when: '12 Aug', why: 'You set your goal: Backend engineer by August 2027', by: 'You', source: 'Onboarding', tier: 'applied', moved: [], slipped: [] },
  { v: 2, when: '20 Nov', why: 'Graphs moved after Search trees', by: 'Plux', source: 'Your checks, Mon and Wed', tier: 'applied', moved: [{ t: 'Graphs', kind: 'moved', from: 'Wed 25 Nov', to: 'Tue 8 Dec' }, { t: 'Search trees', kind: 'resized', from: '15 min', to: '30 min' }], slipped: ['Timed sets start a week later'] },
  { v: 3, when: '28 Nov', why: 'Your hours went from 8 to 5 a week', by: 'You', source: 'You said so', said: '“Exams are close, I only have 5 hours a week now.”', tier: 'applied', moved: [{ t: 'Databases', kind: 'resized', from: '60 min', to: '30 min' }, { t: 'Timed sets', kind: 'removed' }], slipped: ['Databases starts in Sem 6, not December'] },
  { v: 4, when: '30 Nov', why: 'The institute moved Distributed systems to Sem 7', by: 'Institute', source: 'Course map, Nov 2026', tier: 'applied', moved: [{ t: 'CS 410 Distributed systems', kind: 'moved', from: 'Sem 6', to: 'Sem 7' }], slipped: [] },
  { v: 5, when: 'Today', why: 'A timed-sets block on Thursdays', by: 'Plux', source: 'Last 3 quizzes', tier: 'proposed', moved: [{ t: 'Timed sets', kind: 'added', to: 'Thu, 20 min' }], slipped: ['Thursday’s Recursion review moves to Friday'] },
]
/** a proposal that went stale: the plan moved under it before you answered */
export const STALE = { why: 'Move Heaps to Saturday', said: 'Saturday filled up with the fest, so this no longer fits.' }
/** a change the rules refuse, and the nearest plan they allow */
export const BLOCKED = { ask: 'Drop Recursion this week', rule: 'A course topic is never cut before its exam (Monday’s quiz asks it).', nearest: 'Keep it at 5 minutes a day until Monday, then drop it.' }
/** the institute added a course; it isn't mapped to skills yet (Reset-1, course-changes) */
export const COURSE_ADDED = { code: 'CS 216', t: 'Database lab', term: 'Sem 5', when: 'Today, 4:10 pm', by: 'The institute', mapped: false, moved: ['Nothing moved yet: the plan was checked again and still fits.'] }

/* ── the trail's end (TRL-03..08): sourced facts, the letter, left out on purpose, the peek ── */
export const FACTS = [
  { t: 'Most backend interviews open with one data-structures problem before any design.', src: 'Placement reports, 2024' },
  { t: '9 of our 10 past placement papers opened with arrays or trees.', src: 'Placement papers, 2022 to 2025' },
  { t: 'The first on-call shift usually comes in the first three months.', src: null },
]
export const SKIPS = [
  { id: 'rbt', t: 'Red-black trees', n: 1, of: 10, mins: 20, why: 'In 1 of 10 papers, and your goal doesn’t need it' },
  { id: 'fft', t: 'Fast Fourier transform', n: 0, of: 10, mins: 30, why: 'In none of 10 papers, and your goal doesn’t need it' },
]
export const PEEK = ['Your first on-call shift', 'Owning a service', 'Senior engineer']
export const NEXT_GOAL = 'System design for senior roles'
export const LETTER = 'Future me: you were scared of trees. Look at you now.'

/* ── the four distances ── */
export type Dist = 'today' | 'week' | 'semester' | 'degree'
export const DISTS: { id: Dist; word: string; when: string; peek: string }[] = [
  { id: 'today', word: 'Today', when: 'Fri 4 Dec', peek: 'Where you stand, and the next 10 minutes' },
  { id: 'week', word: 'This week', when: 'Fri 4 to Thu 10', peek: 'Seven days, course by course, before Monday’s quiz' },
  { id: 'semester', word: 'Semester', when: 'Sem 5, Aug to Dec', peek: 'Sem 5 from August, and the exams still ahead' },
  { id: 'degree', word: 'Degree', when: 'Sem 1 to 8, to the cup', peek: 'Every term to the cup, your goals and your numbers' },
]

export type Scenario = 'normal' | 'exam' | 'course' | 'nocgpa'
export const SCENARIOS: { id: Scenario; word: string }[] = [
  { id: 'normal', word: 'Normal' },
  { id: 'exam', word: 'Exam week' },
  { id: 'course', word: 'Course added' },
  { id: 'nocgpa', word: 'No CGPA yet' },
]
