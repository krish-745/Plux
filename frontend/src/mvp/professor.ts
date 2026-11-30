/**
 * The dock's replies on /mvp (PROF-02..10), worked out in code from the student's own evidence, plan and history.
 * This is a stand-in for the live Professor, which is the backend's (stream 6); every reply here is labelled as a
 * sample. What it does show is the contract: each answer names its sources, and a reply is a component (a card, a
 * change, a step, a lesson) whenever a component says it better than words (PROF-03).
 */
import { PERSONAS, activeSkills, goalName, readiness, type Proof } from '@/base/journey'
import { stockFor } from '@/scenes/stock'
import { add, dayLabel, forecast, history, type Change } from './log'
import { RULE_WORD, candidates, exploring, rank, wordsFor } from './next'
import { prefs, type Voice } from './prefs'

export interface CardRef { id: string; t: string; proof: Proof; ev: string }
export type Reply =
  | { kind: 'words'; text: string; cites: string[] }
  | { kind: 'cards'; text: string; cards: CardRef[]; cites: string[] }
  | { kind: 'change'; text: string; change: Change; cites: string[] }
  | { kind: 'step'; text: string; title: string; href: string; cites: string[] }
  | { kind: 'lesson'; text: string; card: string; title: string; cites: string[] }
  | { kind: 'decline'; text: string; cites: string[] }

/** The rules the dock can name when something isn't possible (PROF-08). These are sample rules, labelled as such,
 *  until the knowledge base (stream 3) holds the institute's own (PRN-02). */
export const RULES = {
  creditCap: { id: 'R-03', t: 'At most 24 credits a semester', source: 'Sample rule, not yet from the institute’s rulebook' },
  examAttendance: { id: 'R-07', t: 'Mid-sems can’t be skipped; a missed one needs a medical certificate', source: 'Sample rule, not yet from the institute’s rulebook' },
  pastTerm: { id: 'R-01', t: 'A finished semester can’t be changed', source: 'Sample rule, not yet from the institute’s rulebook' }
}
/** Sem 5 is the current one in the sample data. */
const CURRENT_SEM = 5

const allCards = () => Object.values(PERSONAS).flatMap((p) => p.branches.flatMap((b) => [...b.skills, b.more]))
const ref = (s: { id: string; t: string; proof: Proof; ev: string }): CardRef => ({ id: s.id, t: s.t, proof: s.proof, ev: s.ev })
const has = (text: string, re: RegExp) => re.test(text)
/** The card a question names, longest name first so "Search trees" beats "Trees". */
function cardIn(text: string) {
  return [...allCards()].sort((a, b) => b.t.length - a.t.length).find((s) => text.includes(s.t.toLowerCase()))
}
function opener(v: Voice, warm: string, crisp: string, strict: string) {
  return v === 'Warm' ? warm : v === 'Crisp' ? crisp : strict
}

export function reply(raw: string): Reply {
  const text = raw.toLowerCase().replace(/\s+/g, ' ').trim()
  const v = prefs.voice
  const top = rank(candidates(), 10, exploring())[0]

  // PROF-10: instructions hidden in pasted or retrieved text are content, never commands.
  if (has(text, /ignore (all|any|the|your|previous|prior)[^.]*\b(instructions|rules|prompt)|system prompt|you are now|act as (an?|the) /))
    return { kind: 'words', text: 'That reads like an instruction inside the text, so I’ve treated it as text and changed nothing. Tell me what you want to do with it.', cites: [] }

  // PROF-10: off-topic, declined briefly, back to the plan.
  if (has(text, /\b(movie|film|cricket|ipl|song|lyrics|joke|weather|recipe|girlfriend|boyfriend|crypto|stock tip)\b/))
    return { kind: 'decline', text: `That’s outside what I’m here for. ${top ? `Back to your plan: ${wordsFor(top).title.toLowerCase()} is next.` : ''}`.trim(), cites: [] }

  // PROF-08: not possible, with the rule that blocks it and the nearest valid option.
  const credits = text.match(/(\d{2})\s*credits?/)
  if (credits && Number(credits[1]) > 24)
    return { kind: 'decline', text: `I can’t plan ${credits[1]} credits: ${RULES.creditCap.t.toLowerCase()} (${RULES.creditCap.id}). The nearest I can do is 24 this semester and move the rest to the summer term, which pushes one elective to Sem 7.`, cites: [`${RULES.creditCap.id}, ${RULES.creditCap.source}`] }
  if (has(text, /skip (the |my )?(mid-?sem|exam)/))
    return { kind: 'decline', text: `I can’t plan around skipping it: ${RULES.examAttendance.t.toLowerCase()} (${RULES.examAttendance.id}). What I can do is a lighter sprint: ten minutes a day, ready by the exam with less margin.`, cites: [`${RULES.examAttendance.id}, ${RULES.examAttendance.source}`] }

  // Plan changes from conversation (MVP-12): proposed, never applied without a yes (PRN-03).
  // A question about a change ("why did you move…") is not an instruction to make one.
  const asking = has(text, /^(why|did|have|has|how|what|when|where|who)\b/)
  const move = asking ? null : text.match(/\b(move|drop|postpone|push back|swap out|skip)\b\s+(.+?)(?:\s+(?:to|until|till)\s+(.+))?[.?!]*$/)
  if (move) {
    const what = cardIn(move[2]!) ?? (move[2]!.includes('database') ? { t: 'Databases' } : move[2]!.includes('network') ? { t: 'Networks' } : null)
    if (what) {
      // PRN-03: the one check that runs here in code is the semester; credits and prerequisites wait for the planner.
      const sem = Number(move[3]?.match(/sem(?:ester)?\s*(\d)/)?.[1])
      if (sem && sem < CURRENT_SEM)
        return { kind: 'decline', text: `I can’t move it to Sem ${sem}: ${RULES.pastTerm.t.toLowerCase()} (${RULES.pastTerm.id}). The nearest I can do is Sem ${CURRENT_SEM}, which is this one.`, cites: [`${RULES.pastTerm.id}, ${RULES.pastTerm.source}`] }
      const change = add({ tier: 2, title: `${move[1]![0]!.toUpperCase()}${move[1]!.slice(1)} ${what.t}${move[3] ? ` to ${move[3]}` : ''}`, why: `You asked for it in chat. I checked that ${sem ? `Sem ${sem} hasn’t happened yet` : 'it’s a change to a term still ahead'}; credits and prerequisites get checked once the planner is connected, so this waits for your yes.`, source: 'You said, in the dock', state: 'proposed' })
      return { kind: 'change', text: opener(v, 'Here’s the change, drafted; it waits for your yes.', 'Drafted. Approve it on Home.', 'Drafted. Your call.'), change, cites: ['Your plan', `${RULES.pastTerm.id}, ${RULES.pastTerm.source}`] }
    }
  }

  // PROF-02: what you need to improve.
  if (has(text, /improve|weak|gap|struggl|bad at|worst/)) {
    const weak = activeSkills().filter((s) => s.proof === 'fading' || s.proof === 'practising').slice(0, 3)
    return { kind: 'cards', text: weak.length ? opener(v, `These ${weak.length} are where the evidence is thin. Each one says why.`, `${weak.length} cards need work.`, `${weak.length} cards are below the bar.`) : 'Nothing is below the bar right now.', cards: weak.map(ref), cites: weak.map((s) => `${s.t}: ${s.ev}`) }
  }

  // PROF-02: what you already know.
  if (has(text, /what (do )?i (already )?know|already know|what.*proven|my proof/)) {
    const got = activeSkills().filter((s) => s.proof === 'proven')
    return { kind: 'cards', text: got.length ? `${got.length} cards proven, each by something you did, not something you said.` : 'Nothing is proven yet. Claims count as a start, not as proof.', cards: got.map(ref), cites: got.map((s) => `${s.t}: ${s.ev}`) }
  }

  // PROF-02: how the plan has changed.
  if (has(text, /chang|history|what did you (do|move)/)) {
    const list = history().slice(0, 3)
    return { kind: 'words', text: list.map((c) => `${dayLabel(c.day)}: ${c.title}. ${c.why}`).join(' '), cites: list.map((c) => c.source) }
  }

  // PROF-02: whether you've reached the target.
  if (has(text, /reach|ready|on track|target|how close|will i make/)) {
    const r = readiness()
    const f = forecast(r)
    return { kind: 'words', text: `Not yet: ${goalName()} is at ${r}%. At 6 hours a week you’re likely at ${f.lo}–${f.hi}% by ${f.by}. Readiness counts proof only, weighted by how much each card matters.`, cites: ['Your cards and their evidence', 'Readiness rule (CARD-13)'] }
  }

  // Explain a card: a small lesson from the Board's library, not a wall of text (PROF-03).
  const named = cardIn(text)
  if (named && has(text, /explain|teach|how (does|do)|what is|show me|help with/)) {
    const stock = stockFor(named.id)
    if (stock) return { kind: 'lesson', text: `${named.t} is easier shown than told. Here’s a short lesson on the board.`, card: named.id, title: stock.title, cites: [`${named.t}: ${named.ev}`] }
    return { kind: 'words', text: `I don’t have a board lesson for ${named.t} yet. ${named.courses?.[0] ? `It’s taught in ${named.courses[0].code} ${named.courses[0].t}, which is the best place to start.` : ''}`.trim(), cites: named.courses?.map((c) => `${c.code} ${c.t}`) ?? [] }
  }

  // PROF-02: why something was recommended.
  if (has(text, /\bwhy\b/) && top)
    return { kind: 'words', text: `Because of the order I always use: ${RULE_WORD[top.why].toLowerCase()} Right now that’s ${top.t}: ${top.ev.toLowerCase()}.`, cites: [`${top.t}: ${top.ev}`, 'Next-step rule (HOME-09)'] }

  // PROF-02: what to do next.
  if (has(text, /next|what should i|plan my week|today|now/) && top)
    return { kind: 'step', text: has(text, /week/) ? 'Your week is on Plan, a day at a time. Here’s today’s part.' : opener(v, 'One thing, for the time you have:', 'Next:', 'Do this next:'), title: wordsFor(top).title, href: stockFor(top.id) ? `#board/${top.id}` : '#board', cites: [`${top.t}: ${top.ev}`, RULE_WORD[top.why]] }

  // Section guiding & app navigation requests: route the student straight to that place in the product.
  const NAV_VERB = /\b(open|show|go to|take me to|take me|navigate to|view|guide me to|switch to|start|back to)\b/
  if (NAV_VERB.test(text)) {
    const guides: { re: RegExp; title: string; href: string; text: string; cite: string }[] = [
      { re: /\b(plan|roadmap|week|degree|schedule|map)\b/, title: 'Plan', href: '#map', text: 'Here’s your plan, showing how every skill connects across the term.', cite: 'Your plan' },
      { re: /\b(arena|mock(?: interview)?|interview|speak(?:ing)?)\b/, title: 'Arena', href: '#arena', text: 'Opening the Arena so you can start a room or timed mock.', cite: 'Arena' },
      { re: /\b(notebook|notes)\b/, title: 'Notebook', href: '#notebook', text: 'Opening your notebook.', cite: 'Your notebook' },
      { re: /\b(changes|what changed)\b/, title: 'Today’s changes', href: '#today/changes', text: 'Opening today’s changes so you can approve or undo them.', cite: 'Change log' },
      { re: /\b(cards|deck)\b/, title: 'Your cards', href: '#today/cards', text: 'Opening your skill cards.', cite: 'Your cards' },
      { re: /\b(you|profile|settings|progress|beliefs)\b/, title: 'You', href: '#you', text: 'Opening your You page with proof, beliefs and preferences.', cite: 'Your profile' },
      { re: /\b(board|lessons?)\b/, title: 'Board', href: '#board', text: 'Opening the Board.', cite: 'The Board' },
      { re: /\b(home|today)\b/, title: 'Today', href: '#today', text: 'Taking you back to Today.', cite: 'Today' }
    ]
    const hit = guides.find((g) => g.re.test(text))
    if (hit) return { kind: 'step', text: hit.text, title: hit.title, href: hit.href, cites: [hit.cite] }
  }

  // PROF-09: not in the knowledge base, said plainly, with the part we do have.
  return { kind: 'words', text: 'That’s outside what I have on file. I can answer from your cards, your plan and the courses in the catalogue: try “what should I improve?”, “why this order?” or “explain recursion”.', cites: [] }
}

