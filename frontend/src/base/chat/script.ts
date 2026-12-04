/*
 * Plux's side of a conversation, played from a script instead of a model. `demoScript` is the Studio's sample: it walks
 * every card and every form kind once. Sample facts (course names, counts) are illustrative and labelled so in the
 * Studio. A real flow (the onboarding) writes its own Script with the same shape.
 */
import type { Answer, Call, AskSpec, Beat, ChatMsg, Opt, Script, ToolPart } from './types'
import { SAMPLE_CHUNKS, SAMPLE_CITED, SAMPLE_SOURCES } from './parts/samples'
import type { Todo } from './parts/types'

/** The answer a card was given, found by its id. */
export function answerOf(msgs: readonly ChatMsg[], id: string): unknown {
  for (const m of msgs) for (const p of m.parts) if (p.type === 'tool' && p.args.id === id && p.result !== undefined) return p.result
  return undefined
}

/** The labels an answer stands for, in the order the options were offered. */
export function labelsOf(answer: unknown, options: readonly Opt[]): string[] {
  const a = answer as Answer | undefined
  if (!a || 'skipped' in a) return []
  if ('text' in a) return a.text ? [a.text] : []
  if ('pick' in a) return options.filter((o) => o.id === a.pick).map((o) => o.label)
  if ('picks' in a) return options.filter((o) => a.picks.includes(o.id)).map((o) => o.label)
  return []
}

/** The form a turn left open: the last `ask` card with no answer yet, if nothing came after it. */
export function pendingAsk(msgs: readonly ChatMsg[]): { msg: ChatMsg; part: ToolPart; spec: AskSpec } | null {
  const msg = msgs[msgs.length - 1]
  if (!msg || msg.role !== 'assistant') return null
  for (let i = msg.parts.length - 1; i >= 0; i--) {
    const p = msg.parts[i]
    if (p?.type === 'tool' && p.name === 'ask') return p.result === undefined ? { msg, part: p, spec: p.args as unknown as AskSpec } : null
  }
  return null
}

const ask = (spec: AskSpec): Beat => ({ tool: 'ask', args: spec as unknown as Record<string, unknown> })

const COURSES: Opt[] = [
  { id: 'ds', label: 'Data Structures', hint: 'exam in 3 weeks' },
  { id: 'sig', label: 'Signals and Systems', hint: 'exam in 5 weeks' },
  { id: 'prob', label: 'Probability', hint: 'quiz on Friday' },
  { id: 'econ', label: 'Economics', hint: 'no exam yet' }
]
const NOTES: Opt[] = [
  { id: 'paper', label: 'Paper notebook' },
  { id: 'photos', label: 'Photos on my phone' },
  { id: 'slides', label: 'Class slides' },
  { id: 'drive', label: 'A shared drive' },
  { id: 'group', label: 'The class group chat' },
  { id: 'tablet', label: 'Tablet notes' },
  { id: 'none', label: 'Nowhere yet' }
]
const QUESTIONS = [
  {
    id: 'hard',
    q: 'Which parts feel shaky?',
    multi: true,
    own: true,
    options: [
      { id: 'trees', label: 'Trees', hint: 'rotations, balancing' },
      { id: 'graphs', label: 'Graphs' },
      { id: 'dp', label: 'Dynamic programming', hint: 'the table part' },
      { id: 'heaps', label: 'Heaps' }
    ]
  },
  {
    id: 'when',
    q: 'When do you study best?',
    options: [
      { id: 'morning', label: 'Mornings', hint: 'before class' },
      { id: 'evening', label: 'Evenings' },
      { id: 'late', label: 'Late nights' }
    ]
  },
  {
    id: 'long',
    q: 'How long can you sit at once?',
    own: true,
    options: [
      { id: '20', label: '20 min', hint: 'a bus ride' },
      { id: '45', label: '45 min' },
      { id: '90', label: '90 min', hint: 'a full lab slot' }
    ]
  }
]

export const SAMPLE_SUGGESTIONS = [
  { prompt: 'Data Structures, 3rd sem', title: 'Data Structures, 3rd sem' },
  { prompt: 'Five courses, two exams soon', title: 'Five courses, two exams soon' },
  { prompt: 'Why does heat speed up a reaction?', title: 'Why does heat speed up a reaction?' }
]

/** Plux opens every form on demand: the Studio's buttons send these. */
export const FORM_PROMPTS: Record<AskSpec['kind'], string> = {
  field: 'Show the one-field form',
  pick: 'Show pick one',
  multi: 'Show search and pick',
  steps: 'Show the question stepper'
}

/** One sample of each form kind, for the Studio's buttons. */
export const SAMPLE_ASKS: Record<AskSpec['kind'], AskSpec> = {
  field: { kind: 'field', id: 'week', title: 'Your week', note: 'Only you see this name.', label: 'Name', placeholder: 'Week 1', skip: true },
  pick: { kind: 'pick', id: 'first', title: 'Start with', note: 'The one you open first tomorrow.', options: COURSES },
  multi: { kind: 'multi', id: 'notes', title: 'Your notes today', note: 'Pick every place they live.', options: NOTES, search: 'Search places', skip: true },
  steps: { kind: 'steps', id: 'shape', title: 'Data Structures', questions: QUESTIONS, skip: true }
}

/** The week the summary card offers, before the student trims it. */
const WEEK = [
  { id: 'lessons', label: '12 lessons', on: true },
  { id: 'checks', label: '6 checks', on: true },
  { id: 'reviews', label: '4 reviews', on: true },
  { id: 'mock', label: '1 mock exam', on: false },
  { id: 'flash', label: 'Flashcards', on: false }
]

function nameOf(msgs: readonly ChatMsg[]) {
  const a = answerOf(msgs, 'week') as Answer | undefined
  return a && 'text' in a && a.text.trim() ? a.text.trim() : 'Week 1'
}

function firstOf(msgs: readonly ChatMsg[]) {
  return labelsOf(answerOf(msgs, 'first'), COURSES)[0] ?? 'Data Structures'
}

/** What Plux looks at before it drafts a week: one line fails once, one waits for the student. */
export const TERM_CALLS: Call[] = [
  { id: 'courses', icon: 'book', doing: 'Reading your courses', done: 'Read your courses', meta: '5 courses', ms: 700, args: { term: 'Autumn', source: 'Your timetable' }, result: { courses: 5, labs: 2 } },
  { id: 'exams', icon: 'clock', doing: 'Checking the exam calendar', done: 'Checked the exam calendar', meta: '2 exams', ms: 900, args: { from: 'today', weeks: 6 }, result: { exams: 2, first: 'Data Structures, 18 Dec' }, fails: { title: 'Couldn’t read the exam calendar', why: 'It didn’t load in time. Try again.' } },
  { id: 'hours', icon: 'list', doing: 'Finding free hours', done: 'Found free hours', meta: '9 a week', ms: 600, args: { around: 'classes and labs' }, result: { hours_a_week: 9, best: 'Tue and Thu evenings' } },
  { id: 'today', icon: 'flag', doing: 'Putting a draft on Today', done: 'Put a draft on Today', ms: 500, args: { where: 'Today', draft: true }, result: { added: 'a draft week' }, asks: { title: 'Put a draft week on Today?', note: 'Only you see it, and you can take it back.', no: 'Left Today as it was' } }
]

const ASK_PLAN: Todo[] = [
  { id: 'p1', label: 'Find what your notes say', state: 'done' },
  { id: 'p2', label: 'Check it against the textbook', state: 'done' },
  { id: 'p3', label: 'Answer, with where each part came from', state: 'done' }
]

export const demoScript: Script = {
  open: [{ say: 'What are you studying this term? A course name is enough.' }],
  suggestions: (msgs) => (msgs.some((m) => m.role === 'user') ? [] : SAMPLE_SUGGESTIONS),
  reply(input, msgs) {
    if (input.kind === 'text') {
      const kind = (Object.keys(FORM_PROMPTS) as AskSpec['kind'][]).find((k) => FORM_PROMPTS[k] === input.text)
      if (kind) return [{ say: 'Here it is.' }, ask({ ...SAMPLE_ASKS[kind], id: `${SAMPLE_ASKS[kind].id}-${msgs.length}` })]
      /* A question: Plux plans, reads the student's notes, and answers with what it read, cited. */
      if (input.text.trim().endsWith('?'))
        return [
          { tool: 'plan', args: { title: 'Plux’s plan', items: ASK_PLAN } },
          { tool: 'search_notes', args: { query: input.text.slice(0, 80) }, result: { chunks: SAMPLE_CHUNKS }, ms: 1100 },
          { say: SAMPLE_CITED, sources: SAMPLE_SOURCES }
        ]
      const files = input.files?.length ?? 0
      return [
        ...(files ? [{ say: `Got ${files === 1 ? 'your file' : `${files} files`}. I read them here; nothing leaves this device.` }] : []),
        { say: 'Let me look at your term.' },
        { tool: 'read_syllabus', args: { course: input.text.slice(0, 60), from: 'Your notes' }, result: { units: 6, exams: 2, next: 'Midterm, 18 Dec' }, ms: 900 },
        { tool: 'calls', args: { id: 'term', calls: TERM_CALLS } }
      ]
    }
    const { id, value } = input
    if (input.tool === 'calls') {
      const ok = (value as { allowed?: boolean }).allowed
      if (id !== 'term') return [{ say: ok ? 'All four done. The draft is on Today.' : 'Done. Today is as you left it.' }]
      return [
        { say: `Two exams in the next three weeks, and about 9 free hours a week. ${ok ? 'A draft is on Today.' : 'Today is as you left it.'}` },
        { say: 'Your week needs a name. Call it something you’ll recognise.' },
        ask(SAMPLE_ASKS.field)
      ]
    }
    if (input.tool === 'summary') {
      const kept = (value as { picks?: string[] }).picks ?? []
      return [
        { say: `Building ${nameOf(msgs)}. It takes a few seconds.` },
        { tool: 'progress', args: { title: 'items added', rows: WEEK.filter((w) => kept.includes(w.id)).map((w) => ({ id: w.id, label: w.label.replace(/^\d+ (.)/, (_, c: string) => c.toUpperCase()), total: Number(w.label.match(/^\d+/)?.[0] ?? 8) })) } },
        { wait: 600 + kept.length * 700 },
        { tool: 'did', args: { doing: 'Putting it on Today', done: `${nameOf(msgs)} is on Today`, href: 'today' } },
        { say: `Done. ${firstOf(msgs)} first, tomorrow at 9. Start there?` }
      ]
    }
    if (id === 'week') return [{ say: `${nameOf(msgs)} it is. Which course comes first?` }, ask(SAMPLE_ASKS.pick)]
    if (id === 'first') return [{ say: `${firstOf(msgs)} first. Where do your notes for it live?` }, ask(SAMPLE_ASKS.multi)]
    if (id === 'notes') return [{ say: `Three quick ones about ${firstOf(msgs)}. One at a time.` }, ask({ ...SAMPLE_ASKS.steps, title: firstOf(msgs) })]
    if (id === 'shape') return [{ say: 'Here’s the week I’d build. Remove what you don’t need.' }, { tool: 'summary', args: { id: 'week-plan', title: `${nameOf(msgs)}, 7 days`, note: 'Picked from what you told me.', items: WEEK } }]
    return [{ say: 'Noted.' }]
  }
}

