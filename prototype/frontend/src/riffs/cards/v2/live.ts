/**
 * Cards v2, live: the student's own cards from GET /api/students/{sid}/model, drawn through the design system's card
 * bridge (cardOf, proofOf, detailOf). Pure: no fetch, no store.
 * Topics outside the syllabus come with `outside: true` and a name equal to a card face ("Customer interviews"), so
 * cardOf finds their art by name. A topic may also name the skill card it feeds (`card`, a set id): its face is that
 * card's, with the topic's own name under it.
 */
import { SET, cardOf, proofOf, type Detail, type Proof, type SetCard } from '@/base/cards'
import type { Skill } from '@/base/journey'

export type ModelState = 'not_started' | 'you_said_so' | 'practising' | 'proven' | 'review_due'
export type RawModelTopic = { topic: string; name?: string; state: ModelState; for_goal?: boolean; outside?: boolean; card?: string | null; progress?: { evidence?: string } | null; evidence_source?: string | null; claim_level?: string | null; diagnostic_pct?: number | null }
export type Group = 'goal' | 'outside' | 'other'
export type OwnCard = { id: string; t: string; card: SetCard; proof: Proof; group: Group; skill: Skill; state: ModelState; said?: string }
/** Where a topic's proof comes from, in words: "You said intermediate; your diagnostic on 29 Nov showed 72%", "From your diagnostic, 1 Nov 2026". */
export function saidOf(t: Pick<RawModelTopic, 'evidence_source' | 'claim_level'>): string | undefined {
  const e = (t.evidence_source ?? '').trim()
  if (!e) return undefined
  const w = /^you said$/i.test(e) && t.claim_level ? `${e} ${t.claim_level}` : e
  return w[0]!.toUpperCase() + w.slice(1)
}
/** The word under a card: a claim says so, a diagnostic says where the proof came from, else the rung's word. */
export const stateWord = (c: Pick<OwnCard, 'state' | 'said'>, rung: string) =>
  c.state === 'you_said_so' ? 'You said so' : c.state === 'proven' && /diagnostic/i.test(c.said ?? '') ? 'Proven by your diagnostic' : rung

const FACE: Record<ModelState, Skill['proof']> = { not_started: 'new', you_said_so: 'claimed', practising: 'practising', proven: 'proven', review_due: 'fading' }
export const GROUP_WORD: Record<Group, string> = { goal: 'For your goal', outside: 'Outside your courses', other: 'Other topics' }
const ORDER: Group[] = ['goal', 'outside', 'other']

export function ownCard(t: RawModelTopic): OwnCard {
  const name = t.name ?? t.topic
  const skill: Skill = { id: t.topic, t: name, art: 'bolt', weight: 'core', proof: FACE[t.state] ?? 'new', ev: t.progress?.evidence ?? '', courses: [] }
  const group: Group = t.outside ? 'outside' : t.for_goal ? 'goal' : 'other'
  const fed = t.card ? SET.find((k) => k.id === t.card) : undefined
  return { id: t.topic, t: name, card: fed ?? cardOf(skill), proof: proofOf(skill), group, skill, state: t.state, said: saidOf(t) }
}

/** Every topic the model holds, goal cards first, then outside the syllabus, then the rest; model order inside each. */
export function ownCards(topics: RawModelTopic[] | undefined): OwnCard[] {
  const all = (topics ?? []).map(ownCard)
  return ORDER.flatMap((g) => all.filter((c) => c.group === g))
}

/** The card the page leads with: the first one for the goal (or outside the syllabus) still to prove, else the first. */
export function leadCard(cards: OwnCard[]): OwnCard | undefined {
  return cards.find((c) => c.group !== 'other' && c.proof !== 'proven' && c.proof !== 'advanced') ?? cards[0]
}

export type RawPack = { tier: 'bronze' | 'silver' | 'gold'; have?: number; need?: number }

/* ── one collectible per skill card ──
   The set has 53 skill cards; /model has a row per syllabus topic, and a topic names the card it feeds (`card`) when it
   feeds one. A card is collected once: its topics are its moves, its rung is the best of theirs. A topic that feeds no
   card yet is not a card, so it is listed by name, never drawn as a blank face. */
const RANK: Record<Proof, number> = { new: 0, shaky: 1, progress: 2, proven: 3, advanced: 4 }
export type SetGroup = OwnCard & { topics: OwnCard[]; detail: Detail }

/** The student's skill cards from the topics that feed one, goal cards first. Topics with no card come back in `loose`. */
export function setCards(topics: RawModelTopic[] | undefined): { cards: SetGroup[]; loose: OwnCard[] } {
  const by = new Map<string, OwnCard[]>()
  const loose: OwnCard[] = []
  for (const t of topics ?? []) {
    const own = ownCard(t)
    const fed = t.card ? own.card : own.card.art ? own.card : null
    if (!fed) { loose.push(own); continue }
    by.set(fed.id, [...(by.get(fed.id) ?? []), own])
  }
  const cards: SetGroup[] = [...by.values()].map((list) => {
    /* the best rung; among equals, a claim beats nothing (so a card the student said they know says so) */
    const SAY: Record<ModelState, number> = { not_started: 0, you_said_so: 1, review_due: 2, practising: 3, proven: 4 }
    const best = list.reduce((a, b) => (RANK[b.proof] > RANK[a.proof] || (RANK[b.proof] === RANK[a.proof] && SAY[b.state] > SAY[a.state]) ? b : a))
    const group: Group = list.some((c) => c.group === 'goal') ? 'goal' : list.some((c) => c.group === 'outside') ? 'outside' : 'other'
    const proven = list.filter((c) => RANK[c.proof] >= RANK.proven)
    const detail: Detail = {
      moves: list.slice(0, 3).map((c) => c.t),
      done: Math.min(3, list.slice(0, 3).filter((c) => RANK[c.proof] >= RANK.proven).length),
      foot: [['Topics', String(list.length)], ['Proven', `${proven.length} of ${list.length}`], ['Counts for', group === 'goal' ? 'Your goal' : group === 'outside' ? 'Outside' : 'Courses']],
      course: '',
      record: [...new Set([best.said, ...list.map((c) => c.said), ...list.map((c) => c.skill.ev)].filter((x): x is string => !!x))].slice(0, 2),
      next: best.proof === 'proven' || best.proof === 'advanced' ? 'A timed set for Advanced' : `A quick check on ${list.find((c) => RANK[c.proof] < RANK.proven)?.t ?? best.t}`,
    }
    return { ...best, id: best.card.id, t: best.card.name, group, topics: list, detail }
  })
  return { cards: ORDER.flatMap((g) => cards.filter((c) => c.group === g)), loose }
}
