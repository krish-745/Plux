/*
 * Plan round 3: one sample student's plan, as local fixtures, plus a tiny store that persists the student's own
 * moves (letter, added-back topics, probe answers, runway numbers, plan versions) in localStorage.
 * Everything here is sample data from the /mvp seed (planRules.ts, MapScreen, Distance) and T042's S028 case.
 * Nothing is validated; results produced here are fixtures and are labelled so on screen.
 */
import { useSyncExternalStore } from 'react'

export type Proof = 'new' | 'progress' | 'shaky' | 'proven'
export type Radar = 'AI-amplified' | 'Human edge' | 'Foundation'
export type BranchId = 'dsa' | 'sys' | 'build' | 'int'
export type GoalId = 'sde' | 'pm' | 'ai' | 'design'

export const PROOF_WORD: Record<Proof, string> = { new: 'Not started', progress: 'In progress', shaky: 'Shaky', proven: 'Proven' }
export const RADAR_WHY: Record<Radar, string> = {
  'AI-amplified': 'AI makes you faster here. Learn to use it well.',
  'Human edge': 'Judgement, people and deep reasoning. AI helps least here.',
  Foundation: 'You need this to check what AI gives you.',
}

export const BRANCHES: { id: BranchId; t: string; why: string }[] = [
  { id: 'dsa', t: 'Data structures', why: 'Round one of almost every interview' },
  { id: 'sys', t: 'Systems', why: 'Asked as theory in most tests' },
  { id: 'build', t: 'Building', why: 'What you talk about in the room' },
  { id: 'int', t: 'Interviews', why: 'Where the rest gets tested for real' },
]

export interface PCard {
  id: string; t: string; b: BranchId; p: Proof; n: number; ev: string; sem: 5 | 6 | 7
  course?: string; radar: Radar; needs: string[]; goals: GoalId[]; stretch?: boolean
}
export const CARDS: PCard[] = [
  { id: 'arrays', t: 'Arrays', b: 'dsa', p: 'proven', n: 4, ev: '5 of 5 without hints', sem: 5, course: 'CS201', radar: 'Foundation', needs: [], goals: ['sde', 'ai'] },
  { id: 'git', t: 'Code review', b: 'build', p: 'proven', n: 3, ev: 'Two reviewed pull requests', sem: 5, radar: 'Human edge', needs: [], goals: ['sde', 'pm'] },
  { id: 'recursion', t: 'Recursion', b: 'dsa', p: 'shaky', n: 2, ev: 'Proven in August, 2 of 4 since', sem: 5, course: 'CS301', radar: 'Foundation', needs: ['arrays'], goals: ['sde', 'ai'] },
  { id: 'bst', t: 'Search trees', b: 'dsa', p: 'progress', n: 1, ev: 'One right after a walk-through', sem: 5, course: 'CS301', radar: 'Foundation', needs: ['recursion'], goals: ['sde'] },
  { id: 'sched', t: 'Scheduling', b: 'sys', p: 'progress', n: 2, ev: '3 of 5 on the last set', sem: 5, course: 'CS310', radar: 'Foundation', needs: [], goals: ['sde'] },
  { id: 'sql', t: 'Databases', b: 'sys', p: 'new', n: 0, ev: 'No course taken yet', sem: 5, course: 'CS315', radar: 'AI-amplified', needs: ['arrays'], goals: ['sde', 'pm', 'ai'] },
  { id: 'graphs', t: 'Graphs', b: 'dsa', p: 'new', n: 0, ev: 'Not tested yet', sem: 6, course: 'CS301', radar: 'Foundation', needs: ['recursion', 'bst'], goals: ['sde', 'ai'] },
  { id: 'net', t: 'Networks', b: 'sys', p: 'new', n: 0, ev: 'Not tested yet', sem: 6, course: 'CS320', radar: 'Foundation', needs: ['sched'], goals: ['sde'] },
  { id: 'project', t: 'A deployed project', b: 'build', p: 'new', n: 0, ev: 'Nothing shipped yet', sem: 6, radar: 'AI-amplified', needs: ['sql', 'git'], goals: ['sde', 'pm'] },
  { id: 'timed', t: 'Timed sets', b: 'int', p: 'new', n: 0, ev: '70% on a timed medium set is the bar', sem: 6, radar: 'Human edge', needs: ['bst', 'graphs'], goals: ['sde'] },
  { id: 'mock', t: 'Mock rounds', b: 'int', p: 'new', n: 0, ev: 'Two cleared on the rubric', sem: 7, radar: 'Human edge', needs: ['timed', 'project'], goals: ['sde'] },
  { id: 'design', t: 'System design', b: 'build', p: 'new', n: 0, ev: 'A deeper chapter on scaling', sem: 7, radar: 'Human edge', needs: ['net', 'sql'], goals: ['sde'], stretch: true },
]
export const card = (id: string) => CARDS.find((c) => c.id === id) ?? null
/** The order the plan takes them in (next.ts's ranking, frozen for the wireframe) */
export const ROUTE = ['arrays', 'git', 'recursion', 'bst', 'sched', 'sql', 'graphs', 'net', 'project', 'timed', 'mock', 'design']
export const HERE = 'recursion'
/** What leans on a card, and what it leans on: the interconnections the map and the deck light up */
export const holdsUp = (id: string) => CARDS.filter((c) => c.needs.includes(id))
export const standsOn = (id: string) => (card(id)?.needs ?? []).map((x) => card(x)!).filter(Boolean)

/* ── Goal and forecast (PLAN-05) ── */
export const GOAL = { t: 'Backend engineer', aim: 'Backend at a product company', by: 'August 2027', ready: 34, likely: [61, 74] as [number, number], hours: 6 }
export const JOURNEYS: { id: GoalId; t: string; ready: number }[] = [
  { id: 'sde', t: 'Backend engineer', ready: 34 },
  { id: 'pm', t: 'Product or founder', ready: 12 },
]

/* ── Today, by the time you have (PLAN-04) ── */
export const SLOTS = [
  { m: 5, when: 'Between classes', t: 'Five recursion calls, traced by hand', why: 'Recursion is shaky, and Search trees and Graphs both stand on it.', card: 'recursion' },
  { m: 10, when: 'A bus ride', t: 'Keep your Recursion card', why: 'It slipped since August: 2 of 4 since.', card: 'recursion' },
  { m: 30, when: 'A free period', t: 'Recursion, then the Search trees walk-through', why: 'One sitting clears the shaky card and moves the next one on.', card: 'bst' },
] as const

/* ── This week (PLAN-04, MVP-09): sessions per day, the budget, the mid-sem sprint ── */
export type SessKind = 'new' | 'practice' | 'review' | 'sprint'
export interface Sess { card: string; t: string; m: number; kind: SessKind; added?: boolean }
export const WEEK: { d: string; date: string; s: Sess[] }[] = [
  { d: 'Today', date: 'Tue 1', s: [{ card: 'recursion', t: 'Recursion', m: 10, kind: 'review' }, { card: 'sched', t: 'Scheduling', m: 20, kind: 'sprint' }] },
  { d: 'Wed', date: '2', s: [{ card: 'bst', t: 'Search trees', m: 30, kind: 'practice' }] },
  { d: 'Thu', date: '3', s: [{ card: 'sched', t: 'Scheduling', m: 20, kind: 'sprint' }, { card: 'arrays', t: 'Arrays', m: 5, kind: 'review' }] },
  { d: 'Fri', date: '4', s: [{ card: 'bst', t: 'CS201 quiz prep', m: 15, kind: 'practice' }] },
  { d: 'Sat', date: '5', s: [{ card: 'sql', t: 'Databases', m: 30, kind: 'new' }, { card: 'sched', t: 'Scheduling', m: 20, kind: 'sprint' }] },
  { d: 'Sun', date: '6', s: [] },
  { d: 'Mon', date: '7', s: [{ card: 'recursion', t: 'Recursion', m: 10, kind: 'review' }, { card: 'sched', t: 'Scheduling', m: 20, kind: 'sprint' }] },
]
export const SPRINT = { exam: 'OS mid-sem', days: 19, line: '20 minutes of Scheduling a day until the exam. I moved that time from your journeys to the degree, and your streak pauses on exam days.' }
export const BUDGET_MIN = 300

/* ── Semesters and courses (T042 part 1): every term, done and ahead ── */
export type CourseKind = 'Compulsory' | 'Elective' | 'Slot'
export interface Course { code: string; t: string; cr: number; kind: CourseKind; topics: string[]; cards?: string[] }
export interface Term { n: string; when: string; state: 'done' | 'now' | 'ahead'; spi?: number; courses: Course[] }
export const TERMS: Term[] = [
  { n: 'Sem 3', when: 'Aug–Dec 2025', state: 'done', spi: 7.6, courses: [
    { code: 'CS201', t: 'Programming and data', cr: 4, kind: 'Compulsory', topics: ['Arrays and strings', 'Pointers', 'Complexity', 'Sorting'], cards: ['arrays'] },
    { code: 'MA203', t: 'Discrete maths', cr: 4, kind: 'Compulsory', topics: ['Logic', 'Proofs', 'Counting', 'Graphs, first look'] },
    { code: 'HS201', t: 'Economics', cr: 3, kind: 'Compulsory', topics: ['Demand and supply', 'Markets', 'Policy'] },
  ] },
  { n: 'Sem 4', when: 'Jan–May 2026', state: 'done', spi: 8.1, courses: [
    { code: 'CS250', t: 'Computer organisation', cr: 4, kind: 'Compulsory', topics: ['Datapath', 'Pipelining', 'Caches', 'Memory'] },
    { code: 'CS260', t: 'Software lab', cr: 3, kind: 'Compulsory', topics: ['Git', 'Code review', 'Testing'], cards: ['git'] },
    { code: 'OE1', t: 'Open elective: Psychology', cr: 3, kind: 'Elective', topics: ['Memory', 'Motivation', 'Learning'] },
  ] },
  { n: 'Sem 5', when: 'Aug–Dec 2026', state: 'now', courses: [
    { code: 'CS301', t: 'Data structures', cr: 4, kind: 'Compulsory', topics: ['Recursion', 'Search trees', 'Heaps', 'Hashing', 'Graphs', 'Balancing'], cards: ['recursion', 'bst', 'graphs'] },
    { code: 'CS310', t: 'Operating systems', cr: 4, kind: 'Compulsory', topics: ['CPU scheduling', 'Deadlocks', 'Paging and page faults', 'Semaphores', 'File systems'], cards: ['sched'] },
    { code: 'CS315', t: 'Databases', cr: 4, kind: 'Compulsory', topics: ['Relational model', 'SQL', 'Indexing', 'Transactions'], cards: ['sql'] },
    { code: 'DE1', t: 'Department elective slot', cr: 3, kind: 'Slot', topics: ['Not chosen yet: Compilers, Graphics or ML'] },
  ] },
  { n: 'Sem 6', when: 'Jan–May 2027', state: 'ahead', courses: [
    { code: 'CS320', t: 'Computer networks', cr: 4, kind: 'Compulsory', topics: ['Layers', 'TCP and UDP', 'Routing', 'HTTP'], cards: ['net'] },
    { code: 'CS330', t: 'Software engineering', cr: 4, kind: 'Compulsory', topics: ['Requirements', 'Design', 'Shipping a project'], cards: ['project'] },
    { code: 'DE2', t: 'Department elective slot', cr: 3, kind: 'Slot', topics: ['Distributed systems suggested for your goal'] },
  ] },
  { n: 'Sem 7', when: 'Aug–Dec 2027', state: 'ahead', courses: [
    { code: 'CS410', t: 'Distributed systems', cr: 4, kind: 'Elective', topics: ['Replication', 'Consensus', 'Scaling'], cards: ['design'] },
    { code: 'BTP1', t: 'Project, part 1', cr: 6, kind: 'Compulsory', topics: ['Topic with a faculty guide'] },
  ] },
  { n: 'Sem 8', when: 'Jan–May 2028', state: 'ahead', courses: [
    { code: 'BTP2', t: 'Project, part 2', cr: 8, kind: 'Compulsory', topics: ['Thesis and viva'] },
    { code: 'OE2', t: 'Open elective slot', cr: 3, kind: 'Slot', topics: ['Any open elective'] },
  ] },
]
export const courseBy = (code: string) => TERMS.flatMap((t) => t.courses.map((c) => ({ ...c, term: t.n }))).find((c) => c.code === code) ?? null

/* ── CPI runway (OUT-14): same rule as planRules.runway: the same SPI every remaining term ── */
export const TERMS_LEFT = [{ n: 'Sem 5', credits: 22 }, { n: 'Sem 6', credits: 22 }, { n: 'Sem 7', credits: 20 }, { n: 'Sem 8', credits: 16 }]
export function runway(cpi: number, done: number, target: number) {
  const left = TERMS_LEFT.reduce((a, t) => a + t.credits, 0)
  const need = (target * (done + left) - cpi * done) / left
  const best = Math.floor(((cpi * done + 10 * left) / (done + left)) * 100) / 100
  if (need > 10) return { reachable: false as const, best }
  return { reachable: true as const, need: Math.max(0, need), already: need <= cpi, best }
}

/* ── Exam view (EXM-03): what a paper asks, by count, never what will be ── */
export interface Paper { id: string; t: string; mins: number; papers: number; topics: { t: string; n: number; years: number[]; card?: string }[]; once: number }
export const PAPERS: Paper[] = [
  { id: 'os', t: 'OS mid-sem', mins: 90, papers: 4, once: 1, topics: [
    { t: 'CPU scheduling', n: 4, years: [2022, 2023, 2024, 2025], card: 'sched' },
    { t: 'Deadlocks', n: 3, years: [2022, 2024, 2025] },
    { t: 'Paging and page faults', n: 3, years: [2023, 2024, 2025] },
    { t: 'Semaphores', n: 2, years: [2023, 2025] },
  ] },
  { id: 'ds', t: 'DS mid-sem', mins: 90, papers: 2, once: 0, topics: [{ t: 'Search trees', n: 2, years: [2024, 2025], card: 'bst' }] },
]
export const EXAMS = [{ t: 'CS201 quiz', when: 'Fri 4 Dec', paper: null }, { t: 'OS mid-sem', when: '20 Dec, in 19 days', paper: 'os' }, { t: 'DS mid-sem', when: '22 Dec', paper: 'ds' }]

/* ── Goals: interest beside evidence, never merged (R-340 to R-343, IVE) ── */
export type Band = 'Aligned' | 'Bridgeable' | 'Stretch' | 'Off-catalogue'
export const BAND_WORD: Record<Band, string> = {
  Aligned: 'Your courses cover most of it',
  Bridgeable: 'Your courses cover part, the rest is a few outside steps',
  Stretch: 'Most of it is outside your courses',
  'Off-catalogue': 'Nothing in the catalogue teaches it yet',
}
export interface GoalRead { id: GoalId; t: string; interest: 'Curious' | 'Keen' | 'Committed'; why: string; proven: number; of: number; coverage: number | null; outside: number; pushes: string }
export const GOALS: GoalRead[] = [
  { id: 'sde', t: 'Software engineer', interest: 'Committed', why: 'You picked it first and practise it most weeks', proven: 3, of: 13, coverage: 0.72, outside: 2, pushes: 'nothing' },
  { id: 'pm', t: 'Product or founder', interest: 'Keen', why: 'You came back to it three times this month', proven: 1, of: 15, coverage: 0.34, outside: 5, pushes: 'the Networks elective' },
  { id: 'ai', t: 'AI engineer', interest: 'Curious', why: 'You asked about it once', proven: 2, of: 11, coverage: 0.61, outside: 3, pushes: 'the Systems stretch' },
  { id: 'design', t: 'Designer', interest: 'Curious', why: 'You opened its map once', proven: 0, of: 9, coverage: 0.12, outside: 8, pushes: 'Databases and Networks, both by a term' },
]
export const INTEREST_STEP = { Curious: 1, Keen: 2, Committed: 3 } as const
/** Thresholds are [untested], copied from planRules.fitBand */
export function fitBand(g: GoalRead): Band {
  if (g.coverage == null) return 'Off-catalogue'
  if (g.coverage >= 0.6) return 'Aligned'
  if (g.coverage >= 0.3 && g.outside <= 6) return 'Bridgeable'
  return 'Stretch'
}
export const overrideLine = (g: GoalRead) => (fitBand(g) === 'Aligned' ? null : `Keeping ${g.t}: about ${g.outside} more hours a week, and it pushes out ${g.pushes}.`)

/* ── The probe sprint (IVE-03, R-341, R-342): interest ahead of evidence opens a test, not a verdict ── */
export interface ProbeQ { q: string; opts: string[]; a: number }
export interface ProbeSkill { id: string; t: string; qs: ProbeQ[] }
export const PROBE = {
  goal: 'pm' as GoalId,
  goalT: 'Product or founder',
  why: 'Your interest in Product is ahead of your evidence: Keen, with 1 of 15 cards proven.',
  band: 'Set before you start [untested]: 2 of 3 checks at 2 of 3 or better is a pass, 1 is a staged goal, 0 is an honest alternative.',
  skills: [
    { id: 'p1', t: 'Talking to customers', qs: [
      { q: 'A user says "I would definitely pay for this." What is it worth?', opts: ['Strong proof', 'Little, until they pay or commit time', 'Enough to build'], a: 1 },
      { q: 'The best first interview question is about…', opts: ['Their last time doing the task', 'Whether they like your idea', 'The price they would pay'], a: 0 },
      { q: 'You heard the same pain from 2 of 5 people. Next?', opts: ['Build it', 'Talk to 5 more of that kind', 'Drop it'], a: 1 },
    ] },
    { id: 'p2', t: 'Market sizing', qs: [
      { q: '10,000 hostels, 1 in 5 might buy, ₹2,000 a year each. Revenue ceiling?', opts: ['₹40 lakh', '₹4 crore', '₹4 lakh'], a: 0 },
      { q: 'Bottom-up sizing starts from…', opts: ['A report’s headline number', 'Who buys and how often', 'Competitor revenue'], a: 1 },
      { q: 'Which is a sign the market is too small?', opts: ['Few buyers who each pay little', 'Many competitors', 'Slow growth this year'], a: 0 },
    ] },
    { id: 'p3', t: 'Unit economics', qs: [
      { q: 'It costs ₹500 to win a user who pays ₹100 a month and stays 4 months. Per user you…', opts: ['Lose ₹100', 'Make ₹400', 'Break even'], a: 0 },
      { q: 'Runway is…', opts: ['Cash divided by monthly burn', 'Revenue minus costs', 'Months since launch'], a: 0 },
      { q: 'Churn going from 10% to 5% a month roughly…', opts: ['Doubles how long a user stays', 'Changes nothing', 'Halves revenue'], a: 0 },
    ] },
  ] as ProbeSkill[],
}
export function probeOutcome(scores: number[]) {
  const passed = scores.filter((s) => s >= 2).length
  if (passed >= 2) return { word: 'Pass', line: 'The plan can commit to Product. Nothing moves until you say so.' }
  if (passed === 1) return { word: 'Staged goal', line: 'A bridge goal first: Software engineer now, with Product cards woven into Sem 6.' }
  return { word: 'An honest alternative', line: 'Keep Software engineer as the lead, and Product as a side journey you can reopen any time.' }
}

/* ── Deep-goal maps (03g §4) ── */
export interface DeepGoal { id: string; t: string; aim: string; stretches: { t: string; stops: { t: string; how: string }[] }[]; mock: string; note?: string; shares: string[] }
export const DEEP: DeepGoal[] = [
  { id: 'quant', t: 'Quant', aim: 'A trading or research desk', shares: ['arrays'], stretches: [
    { t: 'Speed with numbers', stops: [{ t: 'Mental arithmetic', how: 'Timed set' }, { t: 'Estimation', how: 'Timed set' }] },
    { t: 'Probability', stops: [{ t: 'Combinatorics and expected value', how: 'Past papers' }, { t: 'Options, betting and Kelly', how: 'Game' }] },
    { t: 'The desk', stops: [{ t: 'Market making', how: 'Game' }] },
  ], mock: 'An 8-minute mental maths sprint, then a market-making round' },
  { id: 'designer', t: 'Designer', aim: 'Product design at a software company', shares: ['git'], stretches: [
    { t: 'Research', stops: [{ t: 'UX research', how: 'Canvas' }, { t: 'Accessibility', how: 'Canvas' }] },
    { t: 'Designing for AI', stops: [{ t: 'Agent experience: undo, hand-off, uncertainty', how: 'Canvas' }] },
  ], mock: 'A 45-minute design exercise' },
  { id: 'founder', t: 'Founder', aim: 'Your first product, with real users', shares: ['project', 'sql'], stretches: [
    { t: 'Customers', stops: [{ t: 'Talk to 5 customers', how: 'Outside step' }] },
    { t: 'The numbers', stops: [{ t: 'Market sizing', how: 'Sheet' }, { t: 'Unit economics and runway', how: 'Sheet' }] },
  ], mock: 'Founder day: a pitch, a numbers grilling and a customer call', note: '8 of its 12 checks are marked by code; the rest need a person.' },
  { id: 'upsc', t: 'UPSC', aim: 'Civil services', shares: [], stretches: [
    { t: 'Prelims', stops: [{ t: 'General studies', how: 'Past papers' }, { t: 'CSAT', how: 'Timed set' }] },
    { t: 'Mains and interview', stops: [{ t: 'Answer writing', how: 'Pad' }, { t: 'The interview', how: 'Role play' }] },
  ], mock: 'A prelims paper in its real format' },
  { id: 'higher', t: 'Higher studies', aim: 'GATE, or an MS abroad', shares: ['graphs', 'sched', 'net'], stretches: [
    { t: 'GATE', stops: [{ t: 'GATE CS', how: 'Past papers' }] },
    { t: 'MS', stops: [{ t: 'GRE quant', how: 'Timed set' }, { t: 'Research skills and the SOP', how: 'Pad, then a professor role play' }] },
  ], mock: 'A GATE paper, or a GRE quant section' },
]

/* ── Past the cup (TRL-03 to TRL-08, R-207) ── */
export const FACTS = [
  { t: 'Most backend interviews start with one data-structures problem before any system design.', src: 'Placement reports, 2024' },
  { t: 'In our 10 past placement papers, 9 opened with arrays or trees.', src: 'Placement papers, 2022 to 2025' },
  { t: 'The first on-call shift is usually in the first three months.' },
]
export const PEEK = ['Your first on-call shift', 'Owning a service', 'Senior engineer']
export const NEXT_GOAL = 'System design for senior roles'
export const SKIPS = [
  { id: 'rbt', t: 'Red-black trees', n: 1, of: 10, mins: 20 },
  { id: 'fft', t: 'Fast Fourier transform', n: 0, of: 10, mins: 30 },
]
export const skipWhy = (x: { n: number; of: number }) => `In ${x.n} of ${x.of} papers, and your goal doesn’t need it`

/* ── Plan versions (PLAN-06, T042 part 2, R-346): what moved between n-1 and n ── */
export interface Diff {
  week: { t: string; kind: 'added' | 'removed' | 'resized'; from?: number; to?: number }[]
  minutes: [number, number]; budget: [number, number]
  courses: { term: string; code: string; t: string; kind: 'added' | 'removed' }[]
  goal?: [string, string]
}
export interface Version { v: number; when: string; why: string; by: 'You' | 'Plux' | 'Institute'; said?: string; diff: Diff | null }
export const BASE_VERSIONS: Version[] = [
  { v: 1, when: '12 Aug', why: 'You set your goal: Backend engineer by August 2027, 8 hours a week', by: 'You', diff: null },
  { v: 2, when: '20 Nov', why: 'You missed two tree checks, so Graphs moved after Search trees', by: 'Plux', diff: {
    week: [{ t: 'Graphs', kind: 'removed', from: 30 }, { t: 'Search trees', kind: 'resized', from: 15, to: 30 }],
    minutes: [480, 480], budget: [480, 480], courses: [],
  } },
  { v: 3, when: '28 Nov', why: 'You changed your hours from 8 to 5 a week', by: 'You', said: '“Exams are close, I only have 5 hours a week now.”', diff: {
    week: [{ t: 'Databases', kind: 'resized', from: 60, to: 30 }, { t: 'Arrays', kind: 'resized', from: 15, to: 5 }, { t: 'Timed sets', kind: 'removed', from: 30 }, { t: 'Scheduling sprint', kind: 'added', to: 20 }],
    minutes: [480, 300], budget: [480, 300], courses: [],
  } },
  { v: 4, when: '30 Nov', why: 'The institute moved Distributed systems from Sem 6 to Sem 7', by: 'Institute', diff: {
    week: [], minutes: [300, 300], budget: [300, 300],
    courses: [{ term: 'Sem 6', code: 'CS410', t: 'Distributed systems', kind: 'removed' }, { term: 'Sem 7', code: 'CS410', t: 'Distributed systems', kind: 'added' }],
  } },
]

/* ── The store: only what the student changes, persisted so a reload keeps it ── */
export interface PlanState {
  letter: string
  added: string[]
  lead: GoalId
  mins: 5 | 10 | 30
  cpi: number; done: number; target: number
  probe: Record<string, { pred?: number; answers: (number | null)[] }>
  probeOn: boolean
  extra: Version[]
}
const KEY = 'wires.plan.r3'
const INIT: PlanState = {
  letter: 'Future me: you were scared of trees. Look at you now.',
  added: [], lead: 'sde', mins: 10, cpi: 7.9, done: 84, target: 8.5, probe: {}, probeOn: false, extra: [],
}
function load(): PlanState {
  try {
    const raw = localStorage.getItem(KEY)
    return raw ? { ...INIT, ...(JSON.parse(raw) as Partial<PlanState>) } : INIT
  } catch { return INIT }
}
let state: PlanState = typeof window === 'undefined' ? INIT : load()
const subs = new Set<() => void>()
export function setPlan(fn: (s: PlanState) => Partial<PlanState>) {
  state = { ...state, ...fn(state) }
  try { localStorage.setItem(KEY, JSON.stringify(state)) } catch { /* private mode: still works for this visit */ }
  subs.forEach((f) => f())
}
export function resetPlan() { setPlan(() => INIT) }
export function usePlan() {
  return useSyncExternalStore((f) => { subs.add(f); return () => { subs.delete(f) } }, () => state, () => INIT)
}

/** All versions, the student's own moves appended after the fixture history */
export const versionsOf = (s: PlanState) => [...BASE_VERSIONS, ...s.extra]

/** "Add it back": the topic becomes a real step on Thursday and a new plan version names what moved */
export function addBack(id: string) {
  const x = SKIPS.find((k) => k.id === id)
  if (!x) return null
  let v = 0
  setPlan((s) => {
    if (s.added.includes(id)) return {}
    const all = versionsOf(s)
    const last = all[all.length - 1]!
    const min = last.diff ? last.diff.minutes[1] : 480
    v = last.v + 1
    return {
      added: [...s.added, id],
      extra: [...s.extra, { v, when: 'Just now', why: `You added ${x.t} back`, by: 'You', diff: { week: [{ t: x.t, kind: 'added', to: x.mins }], minutes: [min, min + x.mins], budget: [300, 300], courses: [] } }],
    }
  })
  return v
}
export function undoAddBack(id: string) {
  const x = SKIPS.find((k) => k.id === id)
  setPlan((s) => ({ added: s.added.filter((a) => a !== id), extra: s.extra.filter((e) => e.why !== `You added ${x?.t} back`) }))
}
/** Sessions this week, with added-back topics placed on Thursday */
export function weekOf(s: PlanState) {
  return WEEK.map((d) => d.d !== 'Thu' ? d : { ...d, s: [...d.s, ...s.added.map((id) => { const x = SKIPS.find((k) => k.id === id)!; return { card: id, t: x.t, m: x.mins, kind: 'new' as SessKind, added: true } })] })
}
export const weekMinutes = (s: PlanState) => weekOf(s).reduce((a, d) => a + d.s.reduce((b, x) => b + x.m, 0), 0)

/** The goal switch, as a plan version with its cost (R-343). Only on the student's say-so. */
export function setLead(id: GoalId) {
  setPlan((s) => {
    if (s.lead === id) return {}
    const all = versionsOf(s)
    const last = all[all.length - 1]!
    const min = last.diff ? last.diff.minutes[1] : 300
    const from = GOALS.find((g) => g.id === s.lead)!.t
    const to = GOALS.find((g) => g.id === id)!.t
    return { lead: id, extra: [...s.extra, { v: last.v + 1, when: 'Just now', why: `You made ${to} your lead goal`, by: 'You', diff: { week: [{ t: 'Customer interviews', kind: 'added', to: 30 }, { t: 'Timed sets', kind: 'removed', from: 30 }], minutes: [min, min], budget: [300, 300], courses: [{ term: 'Sem 6', code: 'MG340', t: 'Product management elective', kind: 'added' }, { term: 'Sem 6', code: 'DE2', t: 'Department elective slot', kind: 'removed' }], goal: [from, to] } }] }
  })
}
