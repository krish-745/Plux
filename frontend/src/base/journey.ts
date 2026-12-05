import { proxy, subscribe } from 'valtio/vanilla'
import type { MoodId } from './moods'

/**
 * One journey, shared by every screen. A journey is branches, a branch is skill cards, and a card is earned through courses.
 * Skills are the unit because a skill can be tested. A course can only be finished.
 * All of the arithmetic lives here and none of it is left to a model.
 */
export type PersonaId = 'sde' | 'pm'
export type Weight = 'core' | 'support' | 'stretch'
export type Proof = 'new' | 'claimed' | 'practising' | 'proven' | 'fading'

export interface Course { code: string; t: string; open?: boolean }
/** What code counted for a card's evidence line (MOD-08): right of total, how many took a hint, when it was proven. */
export interface Tally { right: number; total: number; hinted?: number; month?: string; strength?: 'Strong' | 'Medium' }
export interface Skill {
  id: string; t: string; art: string; weight: Weight; proof: Proof; ev: string; courses: Course[]; price?: number
  tally?: Tally
  /** Proven at Advanced: a hard item and a timed or interleaved pass (MOD-01). */
  advanced?: boolean
  /** No gradable question in its practice unit yet (MOD-06, DAT-02). */
  checkable?: false
  /** A read-only card (Founder, Designer, weight 0.2): it counts as read, never as proven (DAT-02). */
  readOnly?: true
  /** "In {n} of our {m} past papers" (MOD-08 tags, DAT). */
  papers?: [number, number]
}
export interface Branch { id: string; t: string; why: string; credits: number; needs?: string[]; skills: Skill[]; more: Skill }
export interface Later { id: string; mood: MoodId; t: string; s: string; href: string; say: string }
export interface Step { id: string; label: string; cta: string; title: string; why: string; mood: MoodId }
export interface Persona {
  id: PersonaId
  goal: string
  aim: string
  by: string
  branches: Branch[]
  later: Later[]
  steps: Step[]
  chips: string[]
}

export const WEIGHT: Record<Weight, number> = { core: 3, support: 2, stretch: 1 }
export const WEIGHT_WORD: Record<Weight, string> = { core: 'Core', support: 'Supporting', stretch: 'Stretch' }
/**
 * MOD-08: four words everywhere (Not started, In progress, Shaky, Proven). The five keys stay because code and styles
 * read them, but a claim is not evidence, so `claimed` reads Not started and the claim lives in the evidence line.
 */
export const PROOF_WORD: Record<Proof, string> = { new: 'Not started', claimed: 'Not started', practising: 'In progress', proven: 'Proven', fading: 'Shaky' }
/** A claim counts for nothing (PRN-01). */
export const PROOF_VALUE: Record<Proof, number> = { new: 0, claimed: 0, practising: 0.4, fading: 0.7, proven: 1 }

/* ── levels (MOD-01, MOD-03) ───────────────────────────── */
export type Level = 'Beginner' | 'Intermediate' | 'Advanced'
const LEVEL_N: Record<Level, number> = { Beginner: 1, Intermediate: 2, Advanced: 3 }
/** Can code test this card at all? A read-only or uncheckable card never shows a level it can't back (MOD-06). */
export const testable = (s: Pick<Skill, 'checkable' | 'readOnly'>) => !s.readOnly && s.checkable !== false
/** The level the evidence reaches: In progress is Beginner, Proven is Intermediate, or Advanced with the badge. */
export function levelOf(s: Pick<Skill, 'advanced' | 'checkable' | 'readOnly'>, proof: Proof): Level | null {
  if (!testable(s)) return null
  if (proof === 'practising') return 'Beginner'
  if (proof === 'proven' || proof === 'fading') return s.advanced ? 'Advanced' : 'Intermediate'
  return null
}
/** MOD-03: the level the goal asks for, from the card's weight (core 1.0, support 0.7, stretch 0.4). */
export const GOAL_LEVEL: Record<Weight, Level> = { core: 'Advanced', support: 'Intermediate', stretch: 'Beginner' }
export const goalLevel = (s: Pick<Skill, 'weight' | 'readOnly'>): Level | null => (s.readOnly ? null : GOAL_LEVEL[s.weight])
/** "Goal asks for Advanced" once the card is proven but below what the goal needs; null when it's enough or not started. */
export function asksFor(s: Skill, proof: Proof = s.proof): string | null {
  const now = levelOf(s, proof)
  const want = goalLevel(s)
  if (!now || !want || LEVEL_N[now] >= LEVEL_N[want] || proof === 'practising') return null
  return `Goal asks for ${want}`
}
/** The card's headline: the word and, when it has one, the level. "Proven · Intermediate". */
export function proofLabel(s: Skill, proof: Proof = s.proof) {
  if (s.readOnly) return 'Read only'
  const lv = levelOf(s, proof)
  return lv ? `${PROOF_WORD[proof]} · ${lv}` : PROOF_WORD[proof]
}
/** MOD-08's evidence line, filled by code from the tally; the stored sentence is the fallback. */
export function evidenceLine(s: Skill, proof: Proof = s.proof): string {
  if (s.readOnly) return 'Read only: no test yet'
  if (s.checkable === false) return 'No test for this yet. Teach it back in two lines?'
  if (proof === 'claimed') return 'You said you know it. Not tested yet.'
  if (proof === 'new') return 'Not tested yet.'
  const t = s.tally
  if (!t) return s.ev.endsWith('.') ? s.ev : `${s.ev}.`
  if (proof === 'practising') return `${t.right} of ${t.total} right${t.hinted ? `, ${t.hinted} with a hint` : ''}.`
  if (proof === 'fading') return `Proven in ${t.month ?? 'the past'}. ${t.right} of ${t.total} since.`
  return `${t.right} of ${t.total} without hints. ${t.strength ?? 'Strong'} evidence.`
}

const c = (code: string, t: string, open = false): Course => ({ code, t, open })
const DSA = c('CS201', 'Data Structures')
const ALG = c('CS204', 'Algorithms')
const OCW = c('MIT 6.006', 'Introduction to Algorithms', true)
const OS = c('CS310', 'Operating Systems')
const DB = c('CS340', 'Database Systems')
const NET = c('CS330', 'Computer Networks')
const NPT = c('NPTEL', 'Programming in C++', true)
const ENT = c('MG301', 'Entrepreneurship')
const PM = c('MG305', 'Product Management')
const DES = c('DS210', 'Design Thinking')
const ACC = c('MG201', 'Accounting for Managers')
const NEW = c('MIT 15.390', 'New Enterprises', true)
const NENT = c('NPTEL', 'Entrepreneurship Essentials', true)

const PERSONAS_SEED: Record<PersonaId, Persona> = {
  sde: {
    id: 'sde',
    goal: 'SDE-ready',
    aim: 'Backend at a product company',
    by: 'August 2027',
    chips: ['Explain recursion', 'Why this order?', 'Plan my week'],
    steps: [
      { id: 'gap', label: 'Between classes', cta: 'Start, 5 min', title: 'What’s true of every left child?', why: 'One question from yesterday, then you’re free.', mood: 'asking' },
      { id: 'bus', label: 'A bus ride', cta: 'Start, 10 min', title: 'Where does a new key go?', why: 'You missed two of these yesterday, and trees come up in round one.', mood: 'listening' },
      { id: 'free', label: 'A free period', cta: 'Start, 30 min', title: 'Trees, then four past papers', why: 'Enough practice to count this one as proven.', mood: 'almost' }
    ],
    later: [
      { id: 'tonight', mood: 'tonight', t: 'Tonight’s cards', s: 'Six, all from yesterday', href: 'board', say: 'Six cards, then sleep. I’ll keep them short.' },
      { id: 'midsem', mood: 'deadline', t: 'OS mid-sem in 19 days', s: 'I’ve started saving time', href: 'map', say: 'Nineteen days. Scheduling starts this week.' },
      { id: 'shaky', mood: 'notYet', t: 'Recursion is fading', s: 'Review it to keep the card', href: 'board/recursion', say: 'The base case is where it goes wrong. Ten minutes fixes it.' },
      { id: 'moved', mood: 'replan', t: 'I moved Databases up', s: 'You said backend, so it’s first', href: 'map', say: 'Backend roles test SQL early, so I moved it to Sem 5. You can undo that.' }
    ],
    branches: [
      {
        id: 'dsa', t: 'Data structures', why: 'Round one of almost every interview', credits: 8,
        skills: [
          { id: 'arrays', t: 'Arrays', art: 'stack', weight: 'core', proof: 'proven', ev: '5 of 5 without hints', tally: { right: 5, total: 5 }, papers: [9, 10], courses: [DSA] },
          { id: 'recursion', t: 'Recursion', art: 'loop', weight: 'core', proof: 'fading', ev: 'Proven in August, 2 of 4 since', tally: { right: 2, total: 4, month: 'August' }, papers: [7, 10], courses: [DSA, NPT] },
          { id: 'bst', t: 'Search trees', art: 'tree', weight: 'core', proof: 'practising', ev: 'One right placement after a walk-through', tally: { right: 1, total: 2, hinted: 1 }, papers: [8, 10], courses: [DSA, OCW] },
          { id: 'graphs', t: 'Graphs', art: 'globe', weight: 'core', proof: 'new', ev: 'Not tested yet', papers: [6, 10], courses: [ALG, OCW] }
        ],
        more: { id: 'balancing', t: 'Balancing', art: 'shield', weight: 'stretch', proof: 'new', ev: 'A deeper chapter on rotations', courses: [OCW], price: 120 }
      },
      {
        id: 'systems', t: 'Systems', why: 'Asked as theory in most tests', credits: 12,
        skills: [
          { id: 'sched', t: 'Scheduling', art: 'schedule', weight: 'core', proof: 'practising', ev: '3 of 5 on the last set', tally: { right: 3, total: 5, hinted: 1 }, papers: [10, 10], courses: [OS] },
          { id: 'sql', t: 'Databases', art: 'chart', weight: 'core', proof: 'new', ev: 'No course taken yet', courses: [DB] },
          { id: 'net', t: 'Networks', art: 'bus', weight: 'support', proof: 'new', ev: 'Not tested yet', courses: [NET] }
        ],
        more: { id: 'dist', t: 'Distributed basics', art: 'cards', weight: 'stretch', proof: 'new', ev: 'A deeper chapter on consensus', courses: [NET], price: 180 }
      },
      {
        id: 'build', t: 'Building', why: 'The thing you talk about in the room', credits: 4,
        skills: [
          { id: 'git', t: 'Code review', art: 'code', weight: 'support', proof: 'proven', ev: 'Two reviewed pull requests', tally: { right: 2, total: 2, strength: 'Medium' }, courses: [c('CS299', 'Software Lab')] },
          { id: 'project', t: 'A deployed project', art: 'sprout', weight: 'core', proof: 'new', ev: 'Nothing shipped yet', checkable: false, courses: [c('CS299', 'Software Lab')] }
        ],
        more: { id: 'design', t: 'System design', art: 'lamp', weight: 'stretch', proof: 'new', ev: 'A deeper chapter on scaling a service', courses: [DB], price: 200 }
      },
      {
        id: 'interview', t: 'Interviews', why: 'Where the rest gets tested for real', credits: 0, needs: ['dsa', 'systems'],
        skills: [
          { id: 'timed', t: 'Timed sets', art: 'bell', weight: 'core', proof: 'new', ev: '70% on a timed medium set is the bar', courses: [ALG] },
          { id: 'mock', t: 'Mock rounds', art: 'exam', weight: 'core', proof: 'new', ev: 'Two cleared on the rubric', courses: [] }
        ],
        more: { id: 'retake', t: 'One extra mock', art: 'bolt', weight: 'stretch', proof: 'new', ev: 'Another attempt at a round', courses: [], price: 80 }
      }
    ]
  },
  pm: {
    id: 'pm',
    goal: 'Founder-ready',
    aim: 'Your first product, with real users',
    by: 'May 2027',
    chips: ['Is my idea any good?', 'What should I build first?', 'Plan my week'],
    steps: [
      { id: 'gap', label: 'Between classes', cta: 'Start, 5 min', title: 'Who has this problem most?', why: 'One question from yesterday, then you’re free.', mood: 'asking' },
      { id: 'bus', label: 'A bus ride', cta: 'Start, 10 min', title: 'What makes a good interview question?', why: 'Your last two questions led the witness. Three people said yes to be polite.', mood: 'listening' },
      { id: 'free', label: 'A free period', cta: 'Start, 30 min', title: 'Turn ten notes into one insight', why: 'Enough practice to count this one as proven.', mood: 'almost' }
    ],
    later: [
      { id: 'tonight', mood: 'tonight', t: 'Tonight’s cards', s: 'Six, all from yesterday', href: 'board', say: 'Six cards, then sleep. I’ll keep them short.' },
      { id: 'talks', mood: 'deadline', t: 'Five interviews by Friday', s: 'You’ve done two', href: 'map', say: 'Two down. I can give you a script for the next three.' },
      { id: 'shaky', mood: 'notYet', t: 'Metrics is fading', s: 'Review it to keep the card', href: 'board/metrics', say: 'You keep reaching for signups. Retention is the one that tells you.' },
      { id: 'moved', mood: 'replan', t: 'I moved Prototyping back', s: 'Customers come first', href: 'map', say: 'You haven’t talked to enough people to know what to build. You can undo that.' }
    ],
    branches: [
      {
        id: 'customers', t: 'Customers', why: 'Everything else depends on this', credits: 4,
        skills: [
          { id: 'problem', t: 'Framing a problem', art: 'query', weight: 'core', proof: 'proven', ev: 'Rubric: 8 of 10 on two write-ups', tally: { right: 2, total: 2, strength: 'Medium' }, courses: [DES] },
          { id: 'interviews', t: 'Customer interviews', art: 'chai', weight: 'core', proof: 'practising', ev: 'Two logged, one led the witness', tally: { right: 1, total: 2 }, courses: [DES, NEW] },
          { id: 'segments', t: 'Picking a segment', art: 'chart', weight: 'support', proof: 'new', ev: 'Not tested yet', courses: [PM] }
        ],
        more: { id: 'jtbd', t: 'Jobs to be done', art: 'cards', weight: 'stretch', proof: 'new', ev: 'A deeper chapter on why people switch', courses: [NEW], price: 90 }
      },
      {
        id: 'product', t: 'Product', why: 'Deciding what to build, and what not to', credits: 8,
        skills: [
          { id: 'metrics', t: 'Metrics', art: 'loop', weight: 'core', proof: 'fading', ev: 'Proven in September, 1 of 3 since', tally: { right: 1, total: 3, month: 'September' }, courses: [PM] },
          { id: 'priority', t: 'Prioritising', art: 'stack', weight: 'support', proof: 'practising', ev: '2 of 3 on trade-off cases', tally: { right: 2, total: 3 }, courses: [PM] },
          { id: 'proto', t: 'Prototyping', art: 'pencil', weight: 'core', proof: 'new', ev: 'Nothing tested with users yet', courses: [DES] }
        ],
        more: { id: 'pricing', t: 'Pricing tests', art: 'bolt', weight: 'stretch', proof: 'new', ev: 'A deeper chapter on willingness to pay', courses: [NEW], price: 140 }
      },
      {
        id: 'business', t: 'Business', why: 'Whether it can pay for itself', credits: 8,
        skills: [
          { id: 'unit', t: 'Unit economics', art: 'schedule', weight: 'core', proof: 'new', ev: 'No course taken yet', courses: [ACC] },
          { id: 'gtm', t: 'Getting users', art: 'globe', weight: 'support', proof: 'new', ev: 'Not tested yet', readOnly: true, courses: [ENT, NENT] },
          { id: 'pitch', t: 'Pitching', art: 'bell', weight: 'core', proof: 'new', ev: 'One pitch scored on the rubric is the bar', courses: [ENT] }
        ],
        more: { id: 'terms', t: 'Term sheets', art: 'book', weight: 'stretch', proof: 'new', ev: 'A deeper chapter on fundraising', courses: [NEW], price: 160 }
      },
      {
        id: 'launch', t: 'Launch', why: 'Where the rest gets tested for real', credits: 0, needs: ['customers', 'product'],
        skills: [
          { id: 'mvp', t: 'A first version', art: 'sprout', weight: 'core', proof: 'new', ev: 'Ten real users is the bar', courses: [ENT] },
          { id: 'mockpitch', t: 'Mock investor round', art: 'exam', weight: 'core', proof: 'new', ev: 'Two cleared on the rubric', courses: [] }
        ],
        more: { id: 'retakep', t: 'One extra mock', art: 'bolt', weight: 'stretch', proof: 'new', ev: 'Another attempt at a round', courses: [], price: 80 }
      }
    ]
  }
}

const read = (): PersonaId => {
  try {
    return localStorage.getItem('funda-persona') === 'pm' ? 'pm' : 'sde'
  } catch {
    return 'sde'
  }
}
/** Everything a student can change, in one store. Components call `useTrack(journey)`. */
export const journey = proxy({
  personas: PERSONAS_SEED,
  personaId: read() as PersonaId,
  streak: 6,
  points: 340,
  shelves: {} as Record<string, Shelf | undefined>,
  added: {} as Record<string, boolean>
})
export const PERSONAS = journey.personas
let lastPersona = journey.personaId
subscribe(journey, () => {
  if (journey.personaId === lastPersona) return
  lastPersona = journey.personaId
  try {
    localStorage.setItem('funda-persona', journey.personaId)
  } catch {
    /* private window: it just won't be remembered */
  }
})
export const persona = () => journey.personas[journey.personaId]
/* Review P4: one name per goal. /mvp calls each journey by its name everywhere the student sees it; / keeps the
   prototype's goal words. App sets `edition.mvp`. */
export const NAMES: Record<PersonaId, string> = { sde: 'Backend engineer', pm: 'Product founder' }
export const edition = { mvp: false }
export const goalName = (id: PersonaId = journey.personaId) => (edition.mvp ? NAMES[id] : journey.personas[id].goal)

/* ── points ─────────────────────────────────────────────
   Earned only when something is tested, spent only on going deeper. They can't buy a proven card and never gate a core skill. */
export const multiplier = () => multiplierAt(journey.streak)
export function multiplierAt(days: number) {
  return days >= 14 ? 1.5 : days >= 7 ? 1.3 : days >= 3 ? 1.2 : 1
}
export const nextMultiplier = () => (journey.streak >= 14 ? null : journey.streak >= 7 ? { days: 14, x: 1.5 } : journey.streak >= 3 ? { days: 7, x: 1.3 } : { days: 3, x: 1.2 })
export const earns = (s: Skill) => Math.round(10 * WEIGHT[s.weight] * multiplier())
export const maths = (s: Skill) => `${WEIGHT_WORD[s.weight]} ×${WEIGHT[s.weight]} · streak ×${multiplier()} = ${earns(s)}`

export const findSkill = (id: string) => Object.values(journey.personas).flatMap((p) => p.branches).flatMap((b) => [...b.skills, b.more]).find((s) => s.id === id)
const NEXT: Record<Proof, Proof> = { new: 'practising', claimed: 'practising', practising: 'proven', fading: 'proven', proven: 'proven' }
/** A check passed: this is the only way points come in, and the only thing that moves a card forward. Returns what it paid. */
export function award(id: string, ev: string, moves = true) {
  const s = findSkill(id)
  if (!s) return 0
  const got = earns(s)
  journey.points += got
  if (moves && s.proof !== NEXT[s.proof]) s.tally = undefined
  if (moves) s.proof = NEXT[s.proof]
  s.ev = ev
  return got
}
/** What the first short check found, written onto the real cards. */
export function setProof(id: string, proof: Proof, ev: string) {
  const s = findSkill(id)
  if (!s) return
  /* the tally described the old state; the new line comes from `ev` until code counts again (MOD-08) */
  if (s.proof !== proof) s.tally = undefined
  s.proof = proof
  s.ev = ev
}

/* ── the branches you've changed ──────────────────────── */
export type Shelf = 'archived' | 'pruned'
const shelves = journey.shelves
const added = journey.added

export const shelfOf = (b: Branch) => shelves[b.id]
export const skillsOf = (b: Branch) => (added[b.more.id] ? [...b.skills, b.more] : b.skills)
export const canExtend = (b: Branch) => !added[b.more.id]
export const activeBranches = () => persona().branches.filter((b) => !shelves[b.id])
export const shelved = () => persona().branches.filter((b) => shelves[b.id])
export const activeSkills = () => activeBranches().flatMap(skillsOf)

function readinessWith(off: string | null, on: string | null = null) {
  let got = 0
  let all = 0
  for (const b of persona().branches) {
    const away = b.id === on ? false : b.id === off || !!shelves[b.id]
    for (const s of b.skills) {
      if (s.weight === 'stretch' || !testable(s)) continue
      all += WEIGHT[s.weight]
      if (!away) got += WEIGHT[s.weight] * PROOF_VALUE[s.proof]
    }
  }
  return all ? Math.round((got / all) * 100) : 0
}
export const readiness = () => readinessWith(null)
export const toGo = () => persona().branches.flatMap((b) => b.skills).filter((s) => s.weight !== 'stretch' && testable(s) && s.proof !== 'proven').length
/** DAT-02: cards readiness leaves out because code can't test them, shown beside it as "{n} read, not tested". */
export const untested = () => activeSkills().filter((s) => s.weight !== 'stretch' && !testable(s)).length
export const proven = () => activeSkills().filter((s) => s.proof === 'proven').length

export interface Impact { title: string; line: string; ok: boolean; cta: string }
export function impactOf(b: Branch, action: Shelf | 'restore'): Impact {
  const now = readiness()
  if (action === 'restore') return { title: `Bring back ${b.t}?`, line: `${goalName()} goes from ${now}% to ${readinessWith(null, b.id)}%. Your evidence was kept.`, ok: true, cta: 'Bring it back' }
  const after = readinessWith(b.id)
  const blocker = activeBranches().find((x) => x.needs?.includes(b.id))
  if (action === 'pruned' && blocker) return { title: `I can’t cut ${b.t}`, line: `${blocker.t} is built on it. You can archive it for now, or cut ${blocker.t} first.`, ok: false, cta: 'Archive instead' }
  if (action === 'archived') return { title: `Archive ${b.t}?`, line: `${goalName()} pauses at ${after}% and these cards stop fading. You can bring it back any time.`, ok: true, cta: 'Archive' }
  return { title: `Cut ${b.t} from the plan?`, line: `${goalName()} would stop at ${after}%${b.credits ? `, and ${b.credits} credits free up` : ''}. Your cards stay in your collection.`, ok: true, cta: 'Cut it' }
}
export function shelve(b: Branch, to: Shelf) {
  shelves[b.id] = to
}
export function restore(b: Branch) {
  shelves[b.id] = undefined
}
/** Buys a deeper card onto a branch. It says no when you're short, and nothing else costs points. */
export function extend(b: Branch) {
  const price = b.more.price ?? 0
  if (added[b.more.id] || journey.points < price) return false
  journey.points -= price
  added[b.more.id] = true
  return true
}
/** The next deeper chapter on offer: the first branch that can still grow. */
export const nextUnlock = () => activeBranches().filter(canExtend).map((b) => b.more)[0] ?? null
