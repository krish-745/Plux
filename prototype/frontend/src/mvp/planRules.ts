/**
 * Plan on /mvp, the rest of PRD v2 (03 §3.6, §3.16, 02 §IVE, 03g §4). Pure rules and sample data, no model:
 *
 *   Honest radar (AIR-00, R-126)   every card carries one static tag: AI-amplified, Human edge or Foundation.
 *   Past-paper gate (EXM-01)       "In {n} of our {m} past papers" only with 3+ dated papers, asked twice, spot check passed.
 *   What this paper asks (EXM-03)  topics by count with the student's own proof word, and "Mock this paper".
 *   CPI runway (OUT-14, R-142)     the SPI needed each remaining term for a target CPI, or "not reachable".
 *   Fit band (R-022, IVE-01)       how much of a goal the student's courses cover. Interest and evidence side by side,
 *                                  never merged into one score (R-340); the override states hours and what's pushed out (R-343).
 *   Deep-goal maps (03g §4)        Quant, Designer, Founder, UPSC and higher studies, stops and the goal mock.
 *   Trail ending (TRL-04 to 08)    the peek past the cup, the 404, the letter to future you, the skip list.
 */
import { proxy } from 'valtio/vanilla'
import { findSkill as card, journey, PROOF_WORD, type PersonaId, type Proof, type Skill } from '@/base/journey'

/* ---------- AIR-00: the honest radar ---------- */

export type Radar = 'AI-amplified' | 'Human edge' | 'Foundation'
/** What each tag means, in one line (03 §3.6 AIR-00). */
export const RADAR_WHY: Record<Radar, string> = {
  'AI-amplified': 'AI makes you faster here. Learn to use it well.',
  'Human edge': 'Judgement, people and deep reasoning. AI helps least here.',
  Foundation: 'You need this to check what AI gives you.'
}
const RADAR: Record<string, Radar> = {
  sql: 'AI-amplified', project: 'AI-amplified', git: 'Human edge', design: 'Human edge', dist: 'Human edge', mock: 'Human edge', retake: 'Human edge',
  customers: 'Human edge', problem: 'Human edge', interviews: 'Human edge', segments: 'Human edge', jtbd: 'Human edge', priority: 'Human edge',
  pitch: 'Human edge', mockpitch: 'Human edge', retakep: 'Human edge', terms: 'Human edge',
  proto: 'AI-amplified', metrics: 'AI-amplified', pricing: 'AI-amplified', gtm: 'AI-amplified', mvp: 'AI-amplified', launch: 'AI-amplified',
  unit: 'Foundation', product: 'Foundation', business: 'Foundation'
}
/** One static tag per card. A card the table doesn't name is a Foundation card: it's what the rest is checked against. */
export const radarOf = (s: Pick<Skill, 'id'>): Radar => RADAR[s.id] ?? 'Foundation'

/* ---------- EXM-01: the past-paper count, and its gate ---------- */

/** A course's past papers that are dated, and whether its tags passed the spot check (18 of 20, stream 4). */
export interface PaperSet { course: string; dated: number; spotCheck: boolean }
export const PAPER_SETS: Record<string, PaperSet> = {
  placement: { course: 'Placement papers', dated: 10, spotCheck: true },
  CS310: { course: 'CS310 Operating Systems', dated: 4, spotCheck: true },
  CS301: { course: 'CS301 Data Structures', dated: 2, spotCheck: true }
}
/** EXM-01: shown only with at least 3 dated papers, asked at least twice, and the spot check passed. Never "will come up". */
export function papersLine(n: number, set: PaperSet | undefined): string | null {
  if (!set || set.dated < 3 || n < 2 || !set.spotCheck) return null
  return `In ${n} of our ${set.dated} past papers`
}

/* ---------- EXM-03: what this paper asks ---------- */

export interface PaperTopic { t: string; n: number; years: number[]; skill?: string }
export interface Paper { id: string; course: string; short: string; kind: string; set: string; topics: PaperTopic[]; mins: number }
export const PAPERS: Paper[] = [
  {
    id: 'os-midsem', course: 'CS310', short: 'OS', kind: 'mid-sem', set: 'CS310', mins: 25,
    topics: [
      { t: 'CPU scheduling', n: 4, years: [2022, 2023, 2024, 2025], skill: 'sched' },
      { t: 'Deadlocks', n: 3, years: [2022, 2024, 2025] },
      { t: 'Paging and page faults', n: 3, years: [2023, 2024, 2025] },
      { t: 'Semaphores', n: 2, years: [2023, 2025] },
      { t: 'File systems', n: 1, years: [2022] }
    ]
  },
  {
    id: 'ds-midsem', course: 'CS301', short: 'DS', kind: 'mid-sem', set: 'CS301', mins: 30,
    topics: [{ t: 'Search trees', n: 2, years: [2024, 2025], skill: 'bst' }, { t: 'Recursion', n: 2, years: [2024, 2025], skill: 'recursion' }]
  }
]
export const paperById = (id: string) => PAPERS.find((p) => p.id === id) ?? null

export interface AskedRow { t: string; line: string; n: number; proof: Proof | null; word: string; years: number[] }
/** Topics ranked by how often they were asked, each with the student's own proof word. Gated like EXM-01. */
export function paperAsks(p: Paper): { rows: AskedRow[]; once: number; gated: boolean } {
  const set = PAPER_SETS[p.set]
  const ranked = [...p.topics].sort((a, b) => b.n - a.n)
  const rows: AskedRow[] = []
  let once = 0
  for (const x of ranked) {
    const line = papersLine(x.n, set)
    if (!line) {
      once++
      continue
    }
    const s = x.skill ? card(x.skill) : undefined
    const proof = s?.proof ?? null
    rows.push({ t: x.t, n: x.n, line: `in ${x.n} of ${set!.dated} papers`, proof, word: proof ? PROOF_WORD[proof] : 'Not started', years: x.years })
  }
  return { rows, once, gated: rows.length === 0 }
}

/* ---------- OUT-14, R-142: the CPI runway ---------- */

export interface Runway { need: number | null; terms: { n: string; credits: number; need: number | null }[]; already: boolean }
/**
 * The SPI each remaining term needs for `target`, on a 10-point scale, the same in every term (the gentlest path).
 * `null` means not reachable: even 10s won't get there. Rounded up to two places, so the line never under-asks.
 */
export function runway(cpi: number, creditsDone: number, target: number, terms: { n: string; credits: number }[]): Runway {
  const left = terms.reduce((a, t) => a + t.credits, 0)
  const total = creditsDone + left
  const raw = left === 0 ? (cpi >= target ? 0 : Infinity) : (target * total - cpi * creditsDone) / left
  const need = raw > 10 + 1e-9 ? null : Math.max(0, Math.ceil(raw * 100 - 1e-6) / 100)
  return { need, already: cpi >= target, terms: terms.map((t) => ({ ...t, need })) }
}
export const runwayInput = proxy({ cpi: 7.9, done: 84, target: 8.5 })
/** Sample: Sem 5 is under way, three left after it (credits per term). */
export const TERMS_LEFT = [
  { n: 'Sem 5', credits: 22 },
  { n: 'Sem 6', credits: 22 },
  { n: 'Sem 7', credits: 20 },
  { n: 'Sem 8', credits: 16 }
]

/* ---------- R-022, IVE-01, R-340 to R-343: interest and evidence, the fit band ---------- */

export type Band = 'Aligned' | 'Bridgeable' | 'Stretch' | 'Off-catalogue'
/** 02 §IVE bands, thresholds [untested]: coverage is the share of the goal's needs the student's courses teach. */
export function fitBand(coverage: number | null, outsideHours: number): Band {
  if (coverage == null) return 'Off-catalogue'
  if (coverage >= 0.6) return 'Aligned'
  if (coverage >= 0.3 && outsideHours <= 6) return 'Bridgeable'
  return 'Stretch'
}
export const BAND_WORD: Record<Band, string> = {
  Aligned: 'Your courses cover most of it',
  Bridgeable: 'Your courses cover part, the rest is a few outside steps',
  Stretch: 'Most of it is outside your courses',
  'Off-catalogue': 'Nothing in the catalogue teaches it yet'
}
/** Interest phase (Hidi and Renninger, inferred by code) and evidence (proven cards toward the goal). Sample data for Riya. */
export interface GoalRead { id: string; t: string; interest: 'Curious' | 'Keen' | 'Committed'; interestWhy: string; proven: number; of: number; coverage: number | null; outside: number; pushes: string }
export const GOALS: GoalRead[] = [
  { id: 'sde', t: 'Software engineer', interest: 'Committed', interestWhy: 'You picked it first and practise it most weeks', proven: 3, of: 13, coverage: 0.72, outside: 2, pushes: 'nothing' },
  { id: 'pm', t: 'Product or founder', interest: 'Keen', interestWhy: 'You came back to it three times this month', proven: 1, of: 15, coverage: 0.34, outside: 5, pushes: 'the Networks elective' },
  { id: 'ai', t: 'AI engineer', interest: 'Curious', interestWhy: 'You asked about it once', proven: 2, of: 11, coverage: 0.61, outside: 3, pushes: 'the Systems stretch' },
  { id: 'design', t: 'Designer', interest: 'Curious', interestWhy: 'You opened its map once', proven: 0, of: 9, coverage: 0.12, outside: 8, pushes: 'Databases and Networks, both by a term' }
]
/** R-343: keeping a goal the evidence doesn't point to. It's the student's call; we only state the cost. */
export function overrideLine(g: GoalRead) {
  const band = fitBand(g.coverage, g.outside)
  if (band === 'Aligned') return null
  return `Keeping ${g.t}: about ${g.outside} more hours a week, and it pushes out ${g.pushes}.`
}
/** IVE-06: when the checks point somewhere else, ask which to test first. Never "you overrate". */
export function evidencePoints(goals = GOALS) {
  const lead = goals[0]!
  const best = [...goals].sort((a, b) => (b.coverage ?? 0) - (a.coverage ?? 0) || b.proven - a.proven)[0]!
  return best.id === lead.id ? null : best
}

/* ---------- 03g §4: the deep-goal maps ---------- */

export interface DeepStop { id: string; t: string; how: string }
export interface DeepGoal { id: string; t: string; aim: string; stretches: { t: string; stops: DeepStop[] }[]; mock: string; note?: string }
export const DEEP: DeepGoal[] = [
  {
    id: 'quant', t: 'Quant', aim: 'A trading or research desk',
    stretches: [
      { t: 'Speed with numbers', stops: [{ id: 'q_mental_arithmetic', t: 'Mental arithmetic', how: 'Timed set' }, { id: 'q_estimation', t: 'Estimation', how: 'Timed set' }] },
      { t: 'Probability', stops: [{ id: 'q_combinatorics_ev', t: 'Combinatorics and expected value', how: 'Past papers' }, { id: 'q_options_and_betting', t: 'Options, betting and Kelly', how: 'Game' }] },
      { t: 'The desk', stops: [{ id: 'q_market_making', t: 'Market making', how: 'Game' }] }
    ],
    mock: 'An 8-minute mental maths sprint, then a market-making round'
  },
  {
    id: 'designer', t: 'Designer', aim: 'Product design at a software company',
    stretches: [
      { t: 'Research', stops: [{ id: 'd_ux_research', t: 'UX research', how: 'Canvas' }, { id: 'd_accessibility', t: 'Accessibility', how: 'Canvas' }] },
      { t: 'Designing for AI', stops: [{ id: 'd_agent_experience', t: 'Agent experience: undo, hand-off, uncertainty', how: 'Canvas' }] }
    ],
    mock: 'A 45-minute design exercise'
  },
  {
    id: 'founder', t: 'Founder', aim: 'Your first product, with real users',
    stretches: [
      { t: 'Customers', stops: [{ id: 'f_customers', t: 'Talk to 5 customers', how: 'Outside step' }] },
      { t: 'The numbers', stops: [{ id: 'f_market_sizing', t: 'Market sizing', how: 'Sheet' }, { id: 'f_unit', t: 'Unit economics and runway', how: 'Sheet' }] }
    ],
    mock: 'Founder day: a pitch, a numbers grilling and a customer call',
    note: '8 of its 12 checks are marked by code; the rest need a person.'
  },
  {
    id: 'upsc', t: 'UPSC', aim: 'Civil services',
    stretches: [
      { t: 'Prelims', stops: [{ id: 'u_gs_prelims', t: 'General studies', how: 'Past papers' }, { id: 'u_csat', t: 'CSAT', how: 'Timed set' }] },
      { t: 'Mains and interview', stops: [{ id: 'u_mains_writing', t: 'Answer writing', how: 'Pad' }, { id: 'u_interview', t: 'The interview', how: 'Role play' }] }
    ],
    mock: 'A prelims paper in its real format'
  },
  {
    id: 'higher', t: 'Higher studies', aim: 'GATE, or an MS abroad',
    stretches: [
      { t: 'GATE', stops: [{ id: 'h_gate_cs', t: 'GATE CS', how: 'Past papers' }] },
      { t: 'MS', stops: [{ id: 'h_gre_quant', t: 'GRE quant', how: 'Timed set' }, { id: 'h_research_and_sop', t: 'Research skills and the SOP', how: 'Pad, then a professor role play' }] }
    ],
    mock: 'A GATE paper, or a GRE quant section'
  }
]
export const deepById = (id: string) => DEEP.find((g) => g.id === id) ?? null

/* ---------- TRL-04 to TRL-08: past the cup ---------- */

/** TRL-04: season 2 of the career, faded, "a peek, not a plan". */
export const PEEK: Record<PersonaId, string[]> = {
  sde: ['Your first on-call shift', 'Owning a service', 'Senior engineer'],
  pm: ['Ten paying users', 'A seed round', 'Series A']
}
/** TRL-05: the line under the 404 offers the next goal, so it never reads as being dropped. */
export const NEXT_GOAL: Record<PersonaId, string> = { sde: 'System design for senior roles', pm: 'Hiring your first engineer' }

export const trailNotes = proxy({ letter: 'Future me: you were scared of trees. Look at you now.', added: [] as string[] })

/** TRL-08 (R-225): goal-only topics left out, each with the reason and its count. Syllabus topics are never on it. */
export interface SkipItem { id: string; t: string; n: number; of: number; syllabus: boolean }
const SKIPS: Record<PersonaId, SkipItem[]> = {
  sde: [
    { id: 'rbt', t: 'Red-black trees', n: 1, of: 10, syllabus: false },
    { id: 'fft', t: 'Fast Fourier transform', n: 0, of: 10, syllabus: false },
    { id: 'heaps', t: 'Heaps', n: 4, of: 10, syllabus: true }
  ],
  pm: [{ id: 'cap', t: 'Cap tables in depth', n: 0, of: 10, syllabus: false }]
}
export function skipList(id: PersonaId = journey.personaId) {
  return SKIPS[id].filter((x) => !x.syllabus && !trailNotes.added.includes(x.id))
}
export const skipWhy = (x: SkipItem) => `In ${x.n} of ${x.of} papers, and your goal doesn’t need it`
export function addBack(id: string) {
  if (!trailNotes.added.includes(id)) trailNotes.added.push(id)
}
export const addedBack = (id: PersonaId = journey.personaId) => SKIPS[id].filter((x) => trailNotes.added.includes(x.id))
