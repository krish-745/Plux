/**
 * Cards v2, live: the student's own cards from GET /api/students/{sid}/model, drawn through the design system's card
 * bridge (cardOf, proofOf, detailOf). Pure: no fetch, no store.
 * Topics outside the syllabus come with `outside: true` and a name equal to a card face ("Customer interviews"), so
 * cardOf finds their art by name. A topic may also name the skill card it feeds (`card`, a set id): its face is that
 * card's, with the topic's own name under it.
 */
import { SET, cardOf, proofOf, type Proof, type SetCard } from '@/base/cards'
import type { Skill } from '@/base/journey'

export type ModelState = 'not_started' | 'you_said_so' | 'practising' | 'proven' | 'review_due'
export type RawModelTopic = { topic: string; name?: string; state: ModelState; for_goal?: boolean; outside?: boolean; card?: string | null; progress?: { evidence?: string } | null }
export type Group = 'goal' | 'outside' | 'other'
export type OwnCard = { id: string; t: string; card: SetCard; proof: Proof; group: Group; skill: Skill }

const FACE: Record<ModelState, Skill['proof']> = { not_started: 'new', you_said_so: 'claimed', practising: 'practising', proven: 'proven', review_due: 'fading' }
export const GROUP_WORD: Record<Group, string> = { goal: 'For your goal', outside: 'Outside your courses', other: 'Other topics' }
const ORDER: Group[] = ['goal', 'outside', 'other']

export function ownCard(t: RawModelTopic): OwnCard {
  const name = t.name ?? t.topic
  const skill: Skill = { id: t.topic, t: name, art: 'bolt', weight: 'core', proof: FACE[t.state] ?? 'new', ev: t.progress?.evidence ?? '', courses: [] }
  const group: Group = t.outside ? 'outside' : t.for_goal ? 'goal' : 'other'
  const fed = t.card ? SET.find((k) => k.id === t.card) : undefined
  return { id: t.topic, t: name, card: fed ?? cardOf(skill), proof: proofOf(skill), group, skill }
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
