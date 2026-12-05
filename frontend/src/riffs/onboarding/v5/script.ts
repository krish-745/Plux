/**
 * Riff v2's conversation. Step shapes follow the backend's onboarding contract (`prototype/api/onboarding.py` on
 * wbs/6.4-unified-backend); the ORDER follows PRD v2 03c: who, consent, background, a strength and its test-out,
 * the goal, rapid fire, time, voice, then finish. The draft route asks goal, claims, then one check.
 * The frontend never calls a model and this riff calls no backend yet, so options and questions here are SAMPLES
 * in the contract's shapes. When it's wired, `GET /api/onboarding/options` replaces PROGRAMMES, GOALS and SUBJECTS,
 * and `check/next` replaces BANK.
 *
 * `describe()` writes the pass's lines from the answers. No endpoint exists for it yet (research B3); it is code,
 * built from what the student chose to share, never grades, behind an async seam a backend call can take over.
 */
import { DONT, type Q } from '@/mvp/onboard'

/* ── the contract's options, live from GET /api/onboarding/options (loadOptions fills these in place) ───────── */

export interface Programme { id: string; /** The backend's own name: what the background step sends. */ name: string; short: string; covered: boolean }
export const PROGRAMMES: Programme[] = []
export const programme = (id: string | null) => PROGRAMMES.find((p) => p.id === id) ?? null

/** Short ids the copy and the pass lines key on (progEcon, progOther, "switching lanes"), from the backend's names. */
const PROG_IDS: [RegExp, string, string][] = [
  [/Computer Science/i, 'cse', 'CSE'],
  [/Artificial Intelligence|Data Science/i, 'aids', 'AI & DS'],
  [/Mechanical/i, 'me', 'Mechanical'],
  [/Economics/i, 'econ', 'Economics'],
  [/Chemical/i, 'chem', 'Chemical'],
  [/Other B\.?Tech/i, 'other', 'Other B.Tech'],
  [/M\.?Tech/i, 'mtech', 'M.Tech']
]
export function toProgramme(p: { name: string; covered: boolean }): Programme {
  const hit = PROG_IDS.find(([re]) => re.test(p.name))
  return { id: hit?.[1] ?? p.name, name: p.name, short: hit?.[2] ?? p.name, covered: p.covered }
}

export interface Goal { id: string; name: string; /** false: Plux gives guidance but can't plan it yet (sharpen). */ mapped: boolean; short: string }
export const GOALS: Goal[] = []
export const NOT_SURE = 'not_sure'
export const goal = (id: string | null) => GOALS.find((g) => g.id === id) ?? null
/** How many questions the backend's check asks at most. */
export const LIMITS = { checkCap: 3 }

/** Fills PROGRAMMES, GOALS and LIMITS from the backend's options (in place, so every importer sees them). */
export function setOptions(o: { programmes: { name: string; covered: boolean }[]; goals: { id: string; name: string; plan_mode: string }[]; limits: { check_cap: number } }) {
  PROGRAMMES.splice(0, PROGRAMMES.length, ...o.programmes.map(toProgramme))
  GOALS.splice(0, GOALS.length, ...o.goals.map((g) => ({
    id: g.id, name: g.name, mapped: g.plan_mode !== 'guidance', short: g.name.split(/\s+/)[0]!.toLowerCase()
  })))
  LIMITS.checkCap = o.limits.check_cap
}

/** The strengths the backend can test out today (GET /{draft}/teachable): names shown, codes sent. */
export const TEACH_CODES = new Map<string, string>()
export function setTeachable(rows: { code: string; name: string }[]) {
  TEACHABLE.splice(0, TEACHABLE.length, ...rows.map((r) => r.name))
  TEACH_CODES.clear()
  for (const r of rows) TEACH_CODES.set(r.name, r.code)
}

/** Semester 1 to 8. July to December is odd, so a student in their second year in December is in semester 3. */
export const isOddTerm = (now = new Date()) => now.getMonth() >= 6
export const termLabel = (now = new Date()) => {
  const y = now.getFullYear()
  return isOddTerm(now) ? `${y}–${String(y + 1).slice(2)} · odd sem` : `${y - 1}–${String(y).slice(2)} · even sem`
}
export const semestersNow = (now = new Date()) => (isOddTerm(now) ? [1, 3, 5, 7] : [2, 4, 6, 8])

/** Earlier core courses, pre-ticked as passed (the contract's `past_cores`, source "assumed"), as the backend sent
    them for this programme and semester (setCores). Names shown; codes sent as `not_passed`. */
const CORES = new Map<string, { code: string; name: string }[]>()
export const setCores = (prog: string, semester: number, rows: { code: string; name: string }[]) => CORES.set(`${prog}|${semester}`, rows)
export const coreRows = (prog: string | null, semester: number | null) => (prog && semester ? CORES.get(`${prog}|${semester}`) ?? [] : [])
export const pastCores = (prog: string | null, semester: number | null) => coreRows(prog, semester).map((c) => c.name)

/** The goal's subjects, most relevant first (the contract shows ten). Sample names. */
export const SUBJECTS: Record<string, string[]> = {
  GOAL_SDE: ['Data Structures', 'Algorithms', 'Databases', 'Operating Systems', 'Computer Networks', 'Object-Oriented Design', 'Discrete Mathematics', 'System Design'],
  GOAL_AI: ['Probability and Statistics', 'Linear Algebra', 'Machine Learning', 'Data Structures', 'Algorithms', 'Deep Learning', 'Optimisation', 'Databases'],
  GOAL_QUANT: ['Probability and Statistics', 'Expected Value', 'Combinatorics', 'Mental Maths', 'Algorithms', 'Linear Algebra', 'Data Structures'],
  GOAL_GATE_CS: ['Data Structures', 'Algorithms', 'Operating Systems', 'Databases', 'Computer Networks', 'Theory of Computation', 'Discrete Mathematics', 'Digital Logic'],
  GOAL_DESIGNER: ['Design Research', 'Interaction Design', 'Usability', 'Prototyping', 'Visual Design', 'Problem Framing'],
  GOAL_FOUNDER: ['Problem Framing', 'Customer Interviews', 'Metrics', 'Unit Economics', 'Prioritising', 'Pitching']
}

export const LEARN_BY = [
  { id: 'short_video', name: 'Short videos' },
  { id: 'reading', name: 'Reading' },
  { id: 'practice', name: 'Practice problems' }
]
export const VOICES = [
  { id: 'warm', name: 'Warm and encouraging', sample: 'First try, no hints. Strong evidence, all yours.' },
  { id: 'brief', name: 'Short and to the point', sample: 'First try, no hints. Strong.' }
]

/* ── the profile the steps fill ─────────────────────────── */

export interface Profile {
  consent: boolean
  name: string
  programme: string | null
  semester: number | null
  /** Earlier cores the student unticked (the contract's `not_passed`). */
  notPassed: string[]
  /** null: not asked; 'unknown' is an answer and is never zero (T132). Never shown on the pass. */
  cgpa: number | 'unknown' | null
  /** Grade points (0 to 10) for earlier cores they passed, by course code (the contract's `grades`). Never on the pass. */
  grades: Record<string, number>
  lead: string | null
  others: string[]
  /** The goal the first plan uses when the lead is "not sure" (the contract's `sharpen`). */
  planGoal: string | null
  /** What they'd teach a junior (a subject), or null for nothing yet. */
  teach: string | null
  /** The test-out's result on it. */
  proof: Proof | null
  hours: number | null
  session: number | null
  learnBy: string[]
  voice: string | null
  /** What they'd put on their pass themselves. Optional. */
  about: string
}

export const EMPTY: Profile = {
  consent: false, name: '', programme: null, semester: null, notPassed: [], cgpa: null, grades: {}, lead: null, others: [], planGoal: null,
  teach: null, proof: null, hours: null, session: null, learnBy: [], voice: null, about: ''
}

/* ── parsing typed answers ──────────────────────────────── */

/** "hey i'm riya sharma!" → "Riya". The contract takes a first name or a nickname: letters, no numbers, no email. */
export function parseName(raw: string): string {
  if (/@|\d/.test(raw)) return ''
  const cleaned = raw
    .replace(/[^\p{L}\s'-]/gu, ' ')
    .replace(/\b(hi|hey|hello|yo|i'?m|i am|im|my|name'?s|name is|call me|it'?s|this is|its|just)\b/giu, ' ')
    .trim()
  const first = cleaned.split(/\s+/).find((w) => w.length > 1) ?? ''
  if (!first || first.length > 40) return ''
  return first.charAt(0).toLocaleUpperCase() + first.slice(1)
}

/** A typed grade point: a number from 0 to 10, else undefined (left blank or not a grade). */
export function parseGradePoint(raw: string): number | undefined {
  const s = raw.trim().replace(',', '.')
  if (!/^\d{1,2}(\.\d{1,2})?$/.test(s)) return undefined
  const n = Number(s)
  return n >= 0 && n <= 10 ? n : undefined
}

/** "8.4", "8,4/10", "around 7" → a number in (0, 10]. Anything else, "idk" included, is unknown: never zero (T132). */
export function parseCgpa(raw: string): number | 'unknown' {
  const m = raw.replace(',', '.').match(/(\d{1,2}(?:\.\d{1,2})?)/)
  if (!m) return 'unknown'
  const n = Number(m[1])
  return n > 0 && n <= 10 ? n : 'unknown'
}

/** Typed programme: "cse", "mech", "comp sci" → an id. */
export function parseProgramme(raw: string): string | null {
  const s = raw.toLowerCase()
  if (/\b(ai|data science|aids|ai ?& ?ds)\b/.test(s)) return 'aids'
  if (/\b(cse|cs|comp(uter)? ?sci(ence)?)\b/.test(s)) return 'cse'
  if (/\b(mech(anical)?|me)\b/.test(s)) return 'me'
  if (/\b(econ(omics)?|bs)\b/.test(s)) return 'econ'
  if (/b\.? ?tech|civil|chem|electrical|ee|ece/.test(s)) return 'other'
  return null
}

/* ── the check (samples in the contract's shape; the backend picks items adaptively) ── */

/** A question. Live ones carry the backend's item id and format; `right` is unknown until graded (empty). */
export interface Item extends Q { subject: string; source: string; itemId?: string; format?: string }
const S = (subject: string, source: string, q: Q): Item => ({ ...q, subject, source })

/** A backend question (check/next or testout/next) as the Diagnostic shows it. The key never reaches the browser:
    `right` stays empty and the backend grades the pick. */
export function toItem(n: { subject?: { code: string; name: string }; question?: { item_id: string; format: string; text: string; stem: string | null; options: string[] | null } }): Item {
  const q = n.question!
  return {
    skill: n.subject?.code ?? '', subject: n.subject?.name ?? '', source: 'Checked question',
    ask: [q.stem, q.text].filter((x) => x && x.trim()).join('\n\n'),
    options: (q.options ?? []).map(String), right: '', itemId: q.item_id, format: q.format
  }
}
const SRC = 'Sample item · riff v2'
export const BANK: Item[] = [
  S('Data Structures', SRC, { skill: 'arrays', ask: 'What is a[2] if a = [4, 9, 1, 7]?', options: ['4', '9', '1', DONT], right: '1' }),
  S('Data Structures', SRC, { skill: 'arrays', ask: 'Finding a value in an unsorted array of n items takes, at worst…', options: ['1 step', 'log n steps', 'n steps', DONT], right: 'n steps' }),
  S('Data Structures', SRC, { skill: 'bst', ask: 'A search tree has 8 at the top, 3 to its left, and 6 right of 3. Where does 7 go?', options: ['Left of 6', 'Right of 6', 'Left of 8', DONT], right: 'Right of 6' }),
  S('Algorithms', SRC, { skill: 'recursion', ask: 'What does this print?', code: 'def f(n):\n    if n == 0: return 0\n    return n + f(n - 1)\n\nprint(f(3))', options: ['3', '5', '6', DONT], right: '6' }),
  S('Algorithms', SRC, { skill: 'recursion', ask: 'Every recursive function needs a…', options: ['Loop', 'Base case', 'Global variable', DONT], right: 'Base case' }),
  S('Algorithms', SRC, { skill: 'graphs', ask: 'Shortest path in an unweighted graph: which search?', options: ['Depth-first', 'Breadth-first', 'Binary search', DONT], right: 'Breadth-first' }),
  S('Databases', SRC, { skill: 'sql', ask: 'Which keeps only groups with more than 5 rows?', options: ['WHERE', 'HAVING', 'ORDER BY', DONT], right: 'HAVING' }),
  S('Operating Systems', SRC, { skill: 'sched', ask: 'Round robin gives each process…', options: ['A fixed time slice', 'The CPU until it ends', 'The shortest job first', DONT], right: 'A fixed time slice' }),
  S('Computer Networks', SRC, { skill: 'net', ask: 'Which one keeps packets in order?', options: ['UDP', 'TCP', 'IP', DONT], right: 'TCP' }),
  S('Probability and Statistics', SRC, { skill: 'prob', ask: 'Two fair coins. What is the chance of at least one head?', options: ['1/2', '3/4', '1/4', DONT], right: '3/4' }),
  S('Probability and Statistics', SRC, { skill: 'prob', ask: 'A test is 90% accurate and the condition is rare. A positive result means…', options: ['90% chance you have it', 'Less than 90%, often far less', 'Exactly 10%', DONT], right: 'Less than 90%, often far less' }),
  S('Probability and Statistics', SRC, { skill: 'stats', ask: 'One huge salary joins a team of ten. Which barely moves?', options: ['The mean', 'The median', 'The total', DONT], right: 'The median' }),
  S('Expected Value', SRC, { skill: 'ev', ask: 'A fair die pays its face value in rupees. What is the expected payout?', options: ['₹3', '₹3.5', '₹4', DONT], right: '₹3.5' }),
  S('Combinatorics', SRC, { skill: 'comb', ask: 'How many ways to pick 2 of 5 people?', options: ['10', '20', '25', DONT], right: '10' }),
  S('Linear Algebra', SRC, { skill: 'la', ask: 'A 3×2 matrix times a 2×4 matrix gives a…', options: ['3×4 matrix', '2×2 matrix', 'It can’t be multiplied', DONT], right: '3×4 matrix' }),
  S('Machine Learning', SRC, { skill: 'ml', ask: 'Training accuracy 99%, test accuracy 60%. The model is most likely…', options: ['Underfitting', 'Overfitting', 'Well tuned', DONT], right: 'Overfitting' }),
  S('Problem Framing', SRC, { skill: 'problem', ask: 'Which of these is a problem, not a solution?', options: ['We need an app', 'Students miss deadlines', 'Add a calendar', DONT], right: 'Students miss deadlines' }),
  S('Problem Framing', SRC, { skill: 'problem', ask: 'Three friends said they’d use it. What do you know?', options: ['People want it', 'Three people were polite', 'It will grow', DONT], right: 'Three people were polite' }),
  S('Problem Framing', SRC, { skill: 'problem', ask: 'Which question gets you the most honest answer?', options: ['Would you pay for this?', 'How did you solve this last time?', 'Do you like the idea?', DONT], right: 'How did you solve this last time?' }),
  S('Customer Interviews', SRC, { skill: 'interviews', ask: 'Best first question in a customer interview?', options: ['Would you use this?', 'Tell me about the last time…', 'What features do you want?', DONT], right: 'Tell me about the last time…' }),
  S('Metrics', SRC, { skill: 'metrics', ask: 'Which one is a vanity metric?', options: ['Total signups', 'Week-4 retention', 'Paid conversions', DONT], right: 'Total signups' }),
  S('Metrics', SRC, { skill: 'metrics', ask: 'Signups are up 40%, but weekly users are flat. What do you check first?', options: ['Ad spend', 'Whether new signups come back', 'App store rating', DONT], right: 'Whether new signups come back' }),
  S('Metrics', SRC, { skill: 'metrics', ask: '100 signed up in week 1. 20 came back in week 4. Week-4 retention is…', options: ['80%', '20%', '4%', DONT], right: '20%' }),
  S('Unit Economics', SRC, { skill: 'unit', ask: 'You make ₹200 a user and spend ₹300 to get one. You…', options: ['Grow faster', 'Lose money on each user', 'Break even', DONT], right: 'Lose money on each user' }),
  S('Usability', SRC, { skill: 'ux', ask: 'Five users try your prototype and three get stuck on one screen. First move?', options: ['Add a tooltip', 'Watch where they stop and why', 'Test with 50 more', DONT], right: 'Watch where they stop and why' }),
  S('Interaction Design', SRC, { skill: 'ixd', ask: 'A delete with no undo should…', options: ['Ask to confirm', 'Just happen', 'Be hidden', DONT], right: 'Ask to confirm' })
]

/**
 * Day 0 follows PRD v2 (03c §3.1): a strength first ("What could you teach a junior?") and three questions on it,
 * then the goal, then rapid fire on the goal's top subjects. Evidence before the goal: it lands in under 3 minutes.
 */
/** Filled from the backend (setTeachable): courses with enough checked questions for a test-out. */
export const TEACHABLE: string[] = []
export const TESTOUT_N = 3
export const testoutQueue = (subject: string) => BANK.filter((i) => i.subject === subject).slice(0, TESTOUT_N)

/** Rapid fire: one question per top subject of the goal, skipping the test-out's subject, 3 to 8 (R-020). */
export const RAPID_MIN = 3
export const RAPID_MAX = 8
export function rapidQueue(goalId: string | null, skip: string | null): Item[] {
  const subs = (goalId ? SUBJECTS[goalId] ?? [] : []).filter((s) => s !== skip)
  return subs.map((s) => BANK.find((i) => i.subject === s)).filter((i): i is Item => !!i).slice(0, RAPID_MAX)
}
/** Stop when one more answer won't change week one: a gap found after the minimum, or the queue is done. */
export const rapidDone = (answers: Answer[], queue: Item[]) =>
  answers.length >= Math.min(RAPID_MAX, queue.length) || (answers.length >= RAPID_MIN && answers.some((a) => !isRight(a)))
/** The gap week one starts on: the first miss. */
export const gapOf = (answers: Answer[]) => answers.find((a) => !isRight(a))?.item.subject ?? null

export type Proof = 'new' | 'practising' | 'proven'
/** The test-out's result: three right with none a guess proves it; two right is in progress (MOD-01). */
export function testoutProof(answers: Answer[]): Proof {
  const clean = answers.filter((a) => isRight(a) && a.sure).length
  if (answers.length >= TESTOUT_N && clean === TESTOUT_N) return 'proven'
  return answers.filter(isRight).length >= 2 ? 'practising' : 'new'
}

/** `correct` and `answer` come from the backend's grading when the question was live. */
export interface Answer { item: Item; pick: string; dontKnow: boolean; sure: boolean; correct?: boolean; answer?: string | null }
export const isRight = (a: Answer) => a.correct ?? (!a.dontKnow && a.pick === a.item.right)

/** The contract's per-answer line: what happened, then on. */
/** How long the last answer's feedback stays: long enough to read, longer for longer text (1.8 s to 6 s). Reduced
    motion doesn't shorten it: it's reading time, not animation. */
export const feedbackHoldMs = (text: string) => Math.min(6000, Math.max(1800, 1200 + text.length * 45))

export const answerLine = (a: Answer) => {
  const right = a.answer ?? a.item.right
  return isRight(a) ? 'Right.' : a.dontKnow ? 'Noted. Your plan will cover it.' : right ? `Not this time. The answer: ${right}.` : 'Not this time.'
}

export interface SubjectResult { subject: string; right: number; asked: number; level: 'strong' | 'mixed' | 'needs_work' }
/** Per subject, in the contract's words: "2 of 2 right in Algorithms." Only what happened, never "you know this". */
export function summary(answers: Answer[]): SubjectResult[] {
  const by = new Map<string, Answer[]>()
  for (const a of answers) by.set(a.item.subject, [...(by.get(a.item.subject) ?? []), a])
  return [...by].map(([subject, as]) => {
    const right = as.filter(isRight).length
    const share = right / as.length
    return { subject, right, asked: as.length, level: share === 1 ? 'strong' : share === 0 ? 'needs_work' : 'mixed' }
  })
}
export const resultWords = (r: SubjectResult) => `${r.right} of ${r.asked} right in ${r.subject}.`

/** The goal the plan is built for: the lead when the backend can plan it, else what the sharpen step picked. */
export const planGoalOf = (p: Profile) => (p.lead && p.lead !== NOT_SURE && goal(p.lead)?.mapped !== false ? p.lead : p.planGoal)

/* ── the pass's lines ───────────────────────────────────── */

export interface PassText {
  /** One line under the name, in Plux's hand. */
  intro: string
  /** Small stamps, at most three. */
  tags: string[]
}

const HOOKS: [RegExp, string][] = [
  [/\b(night|2 ?am|3 ?am|late|nocturnal|owl)\b/i, 'night owl'],
  [/\b(chai|tea)\b/i, 'runs on chai'],
  [/\b(coffee|espresso)\b/i, 'runs on coffee'],
  [/\b(football|soccer)\b/i, 'football on weekends'],
  [/\bcricket\b/i, 'cricket nerd'],
  [/\b(gym|lift|run(ning)?|marathon)\b/i, 'gets the steps in'],
  [/\b(guitar|piano|music|sing|band|playlist)\b/i, 'has a playlist for it'],
  [/\b(game|gaming|valorant|chess)\b/i, 'one more round'],
  [/\b(read|books?|novels?)\b/i, 'always mid-book'],
  [/\b(cook|bake|food)\b/i, 'cooks at midnight'],
  [/\b(draw|sketch|paint|art)\b/i, 'sketches in margins'],
  [/\b(startup|side ?project|hackathon)\b/i, 'ships side projects'],
  [/\b(fest|club|society|council)\b/i, 'runs a club'],
  [/\b(anime|manga)\b/i, 'anime after midnight'],
  [/\b(travel|trek|hike|mountains?)\b/i, 'trek ready'],
  [/\b(sleep|nap)\b/i, 'professional napper']
]
export const hooksIn = (about: string) => HOOKS.filter(([re]) => re.test(about)).map(([, t]) => t)

/** A stable pick, so the same answers always draw the same card. */
function seed(s: string) {
  let h = 2166136261
  for (const c of s) h = Math.imul(h ^ c.charCodeAt(0), 16777619)
  return Math.abs(h)
}
const pick = <T,>(xs: T[], s: string) => xs[seed(s) % xs.length]!

const WHO: Record<string, string[]> = {
  cse: ['CSE', 'Computer science'], aids: ['AI & DS', 'Data science'], me: ['Mechanical', 'Mech'], econ: ['Economics', 'Econ'], other: ['B.Tech', 'Engineering'],
  chem: ['Chemical', 'Chem'], mtech: ['M.Tech', 'Postgrad']
}
const YEAR = ['First-year', 'First-year', 'Second-year', 'Second-year', 'Third-year', 'Third-year', 'Final-year', 'Final-year']
const HEADING: Record<string, string[]> = {
  GOAL_SDE: ['writing software for a living', 'shipping real code'],
  GOAL_AI: ['building with AI', 'training models, not just using them'],
  GOAL_QUANT: ['pricing risk for a living', 'thinking in expected value'],
  GOAL_GATE_CS: ['cracking GATE CS', 'aiming at a top M.Tech seat'],
  GOAL_DESIGNER: ['designing things people get', 'sweating the details'],
  GOAL_FOUNDER: ['building something of their own', 'founder in the making']
}
const STYLE: Record<string, string> = { short_video: 'learns in short clips', reading: 'reads the docs', practice: 'learns by doing' }

/** "Mech, then software." The switch is the interesting part, so name it. */
const switching = (p: Profile) => p.programme === 'me' && ['GOAL_SDE', 'GOAL_AI'].includes(planGoalOf(p) ?? '')

/**
 * The pass's own lines, written from what the student chose to share: programme, semester, goals, what they'd teach, how they
 * like to learn, and their own words. Never grades, CGPA or check scores. Deterministic for now; a backend call can
 * take this seam over with the same input and output.
 */
export async function describe(p: Profile): Promise<PassText> {
  const bits: string[] = []
  const who = p.programme ? pick(WHO[p.programme] ?? ['Student'], p.name + p.programme) : null
  if (who && p.semester) bits.push(`${YEAR[p.semester - 1]} ${who.toLowerCase()} student`)
  else if (who) bits.push(`${who} student`)
  const g = planGoalOf(p)
  if (switching(p)) bits.push('switching lanes into software')
  else if (g) bits.push(pick(HEADING[g] ?? ['finding their lane'], p.name + g))
  else if (p.lead === NOT_SURE) bits.push('keeping a few doors open')
  const intro = bits.length ? `${bits[0]!.charAt(0).toUpperCase()}${bits[0]!.slice(1)}${bits[1] ? `, ${bits[1]}` : ''}.` : ''
  const tags = [...hooksIn(p.about)]
  if (p.teach) tags.push(`teaches ${p.teach.toLowerCase()}`)
  if (p.learnBy[0]) tags.push(STYLE[p.learnBy[0]]!)
  if (p.hours && p.hours >= 10) tags.push('all in')
  return { intro, tags: [...new Set(tags)].slice(0, 3) }
}

export const initials = (name: string) => (name.trim()[0] ?? '?').toUpperCase()

/* ── hours a week: any whole hour 1 to 30, on a pill whose labels sit evenly like a segmented control ── */
export const HOUR_LABELS = [3, 5, 8, 12, 20] as const
export const HOURS_MIN = 1
export const HOURS_MAX = 30
/** The scale's joints: 1 at the left end, each label at the centre of its fifth, 30 at the right end. */
const JOINTS: [number, number][] = [[HOURS_MIN, 0], ...HOUR_LABELS.map((h, k) => [h, (k + 0.5) / HOUR_LABELS.length] as [number, number]), [HOURS_MAX, 1]]
/** Where an hour sits along the pill, 0 to 1. */
export function hourFrac(h: number) {
  const v = Math.min(HOURS_MAX, Math.max(HOURS_MIN, h))
  for (let i = 1; i < JOINTS.length; i++) {
    const [h0, f0] = JOINTS[i - 1]!
    const [h1, f1] = JOINTS[i]!
    if (v <= h1) return f0 + ((v - h0) / (h1 - h0)) * (f1 - f0)
  }
  return 1
}
/** The hour at a point along the pill, unrounded. */
export function fracHour(f: number) {
  const v = Math.min(1, Math.max(0, f))
  for (let i = 1; i < JOINTS.length; i++) {
    const [h0, f0] = JOINTS[i - 1]!
    const [h1, f1] = JOINTS[i]!
    if (v <= f1) return h0 + ((v - f0) / (f1 - f0)) * (h1 - h0)
  }
  return HOURS_MAX
}
/** Magnetic: within 0.75 h of a label it lands on the label; otherwise on the nearest whole hour. */
export function snapHour(raw: number) {
  const near = HOUR_LABELS.find((l) => Math.abs(raw - l) <= 0.75)
  return near ?? Math.min(HOURS_MAX, Math.max(HOURS_MIN, Math.round(raw)))
}
