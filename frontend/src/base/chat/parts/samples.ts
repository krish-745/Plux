// Sample data for the chat parts (Studio and tests). Made up, about a student revising chemistry and maths.
import type { Chunk, CommandGroup, ContextItem, Doc, FindMessage, Memory, SavedPrompt, Source, ThreadInfo, Todo } from './types'

/** A fixed "now" so times read the same in every render: 4 Dec 2026, 16:00 local. */
export const SAMPLE_NOW = new Date(2026, 11, 4, 16, 0).getTime()
const ago = (min: number) => SAMPLE_NOW - min * 60_000

export const SAMPLE_SOURCES: Source[] = [
  { id: 's1', n: 1, kind: 'pdf', title: 'Chemical kinetics, chapter 4', where: 'Your textbook, page 112', snippet: 'The rate constant k rises with temperature; the Arrhenius equation k = A·e^(−Ea/RT) says by how much.' },
  { id: 's2', n: 2, kind: 'note', title: 'Kinetics, lecture 6', where: 'Your notes, 28 Nov', snippet: 'Rule of thumb from class: about 10 °C warmer roughly doubles the rate for many reactions.' },
  { id: 's3', n: 3, kind: 'slides', title: 'Activation energy', where: 'Course slides, slide 9', snippet: 'A catalyst lowers Ea; it does not change ΔH or where the equilibrium sits.' }
]

export const SAMPLE_CITED =
  'Warmer means faster: the rate constant grows with temperature, and the Arrhenius equation tells you by how much [1]. Your class used a rule of thumb, about double for every 10 °C [2]. A catalyst works differently. It lowers the energy barrier and leaves the equilibrium alone [3].'

export const SAMPLE_CHUNKS: Chunk[] = [
  { id: 'c1', source: 'Chemical kinetics, chapter 4', where: 'Page 112', kind: 'pdf', match: 'close', excerpt: 'The rate constant k rises with temperature; the Arrhenius equation k = A·e^(−Ea/RT) says by how much.' },
  { id: 'c2', source: 'Kinetics, lecture 6', where: '28 Nov', kind: 'note', match: 'close', excerpt: 'About 10 °C warmer roughly doubles the rate for many reactions. Not a law, a habit of numbers.' },
  { id: 'c3', source: 'Activation energy', where: 'Slide 9', kind: 'slides', match: 'related', excerpt: 'A catalyst lowers Ea; it does not change ΔH or where the equilibrium sits.' },
  { id: 'c4', source: 'Past paper, 2024', where: 'Question 7b', kind: 'pdf', match: 'loose', excerpt: 'Sketch the Maxwell–Boltzmann curve at two temperatures and mark Ea on both.' }
]

export const SAMPLE_DOCS: Doc[] = [
  { id: 'd1', name: 'Chemical kinetics.pdf', kind: 'pdf', where: 'Page 112' },
  { id: 'd2', name: 'Kinetics, lecture 6', kind: 'note', where: 'Rate laws' },
  { id: 'd3', name: 'Activation energy', kind: 'slides', where: 'Slide 9' },
  { id: 'd4', name: 'Old lab report.pdf', kind: 'pdf', missing: true }
]

export const SAMPLE_MEMORIES: Memory[] = [
  { id: 'm1', text: 'You learn best from a worked example before the rule.', from: 'This chat', at: ago(3) },
  { id: 'm2', text: 'Your chemistry exam is on 18 December.', from: 'Plan', at: ago(60 * 26) },
  { id: 'm3', text: 'Evenings after 9 pm are for light review only.', from: 'Settings chat', at: ago(60 * 24 * 3) },
  { id: 'm4', text: 'Integration by parts still feels shaky.', from: 'Maths check', at: ago(60 * 24 * 5) },
  { id: 'm5', text: 'You prefer short answers with one example.', from: 'This chat', at: ago(60 * 24 * 12) }
]

export const SAMPLE_TODOS: Todo[] = [
  { id: 't1', label: 'Find what you have on reaction rates', state: 'pending' },
  { id: 't2', label: 'Check which parts you got wrong last time', state: 'pending' },
  { id: 't3', label: 'Pick one worked example to start with', state: 'pending' },
  { id: 't4', label: 'Write three questions for after', state: 'pending' }
]

export const SAMPLE_COMMANDS: CommandGroup[] = [
  {
    id: 'ask',
    label: 'Ask Plux',
    items: [
      { id: 'explain', label: 'Explain what’s selected', icon: 'bulb', keys: ['E'] },
      { id: 'quiz', label: 'Quiz me on this page', icon: 'flag', keywords: ['test', 'question'] },
      { id: 'summary', label: 'Sum up this chat', icon: 'notes', keywords: ['summary'] }
    ]
  },
  {
    id: 'chat',
    label: 'This chat',
    items: [
      { id: 'new', label: 'New chat', icon: 'plus', keys: ['⌘', 'N'] },
      { id: 'find', label: 'Find in chat', icon: 'magnifier', keys: ['⌘', 'F'] },
      { id: 'prompts', label: 'Saved prompts', icon: 'book' },
      { id: 'memory', label: 'What Plux remembers', icon: 'bulb', keywords: ['memory', 'forget'] }
    ]
  },
  {
    id: 'go',
    label: 'Go to',
    items: [
      { id: 'today', label: 'Today', icon: 'home' },
      { id: 'plan', label: 'Plan', icon: 'map' },
      { id: 'board', label: 'Board', icon: 'board' }
    ]
  }
]

export const SAMPLE_CONTEXT: ContextItem[] = [
  { id: 'x1', label: 'Kinetics, lecture 6', kind: 'note', icon: 'notes' },
  { id: 'x2', label: 'Arrhenius card', kind: 'card', icon: 'card-pair' },
  { id: 'x3', label: '“lowers Ea”', kind: 'selection', icon: 'quotes' }
]

export const SAMPLE_PROMPTS: SavedPrompt[] = [
  { id: 'p1', title: 'Explain like a friend', tag: 'Explain', text: 'Explain this like a friend who took the course last year. One example, no jargon.' },
  { id: 'p2', title: 'Quiz me, three questions', tag: 'Practice', text: 'Ask me three questions on this, one at a time, and wait for my answer each time.' },
  { id: 'p3', title: 'Where did I go wrong?', tag: 'Review', text: 'Look at my last answer and tell me the first step where it went wrong.' },
  { id: 'p4', title: 'Make it a card', tag: 'Board', text: 'Turn this into one flash card: a question on the front, a short answer on the back.' },
  { id: 'p5', title: 'Plan 20 minutes', tag: 'Plan', text: 'I have 20 minutes. Plan what to do with this topic, in order.' }
]

export const SAMPLE_THREADS: ThreadInfo[] = [
  { id: 'th1', title: 'Reaction rates', last: 'A catalyst lowers the barrier and leaves the equilibrium alone.', at: ago(2) },
  { id: 'th2', title: 'Integration by parts', last: 'Pick u as the part that gets simpler when you differentiate.', at: ago(60 * 5) },
  { id: 'th3', title: 'Week plan', last: 'Moved Thursday’s review to Friday morning.', at: ago(60 * 22) },
  { id: 'th4', title: 'Organic naming', last: 'Longest chain first, then number from the end nearest a branch.', at: ago(60 * 24 * 3) },
  { id: 'th5', title: 'Mock exam debrief', last: 'Question 4 cost the most marks. Start there.', at: ago(60 * 24 * 9), archived: true }
]

export const SAMPLE_FIND: FindMessage[] = [
  { id: 'f1', role: 'user', text: 'Why does a warmer reaction go faster?' },
  { id: 'f2', role: 'assistant', text: 'More molecules have enough energy to react. The rate constant grows with temperature, so the rate does too.' },
  { id: 'f3', role: 'user', text: 'And what does a catalyst change?' },
  { id: 'f4', role: 'assistant', text: 'A catalyst lowers the energy barrier, so the rate goes up at the same temperature. The equilibrium stays where it was.' },
  { id: 'f5', role: 'user', text: 'So the rate changes but not the equilibrium?' },
  { id: 'f6', role: 'assistant', text: 'Yes. Rate is how fast you get there; equilibrium is where you end up.' }
]
