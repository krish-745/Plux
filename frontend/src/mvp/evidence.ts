/**
 * Evidence per card, and the rule that turns it into a proof state (CARD-03..11), in code.
 * Default bar (CARD-09): two strong passes on different items, one of them an unseen variant done alone.
 * A grade or mark alone lands Practising with a test-out offered (CARD-08, D018). Nothing weak ever proves (CARD-11).
 * Points follow strength (PTS-02, PTS-03, D016): strong pays in full, medium half, a shown answer nothing.
 */
import { proxy } from 'valtio/vanilla'
import { earns, journey, setProof, type Proof } from '@/base/journey'

export type Strength = 'strong' | 'medium' | 'weak'
export interface Evidence { card: string; what: string; strength: Strength; item: string; right: boolean; unseenAlone?: boolean; day: number; grade?: boolean }

export const evidence = proxy({ list: [] as Evidence[], paid: [] as string[] })

/** The bar for a card: met when two strong right passes on different items exist, one an unseen variant done alone. */
export function meetsBar(list: Evidence[]) {
  const strong = list.filter((e) => e.right && e.strength === 'strong' && !e.grade)
  const items = new Set(strong.map((e) => e.item))
  return items.size >= 2 && strong.some((e) => e.unseenAlone)
}

/** Proof state from a card's evidence, before any review dates (CARD-06..09). */
export function proofOf(list: Evidence[], before: Proof): Proof {
  if (meetsBar(list)) return 'proven'
  if (before === 'proven' || before === 'fading') return before
  if (list.some((e) => e.right && (e.strength !== 'weak' || e.grade))) return 'practising'
  if (list.some((e) => e.right)) return 'claimed'
  return before
}

/** What a check pays: strong in full, medium half, weak or shown nothing. Each item pays once (PTS-05). */
export function payFor(card: { weight: 'core' | 'support' | 'stretch' } & Parameters<typeof earns>[0], e: Evidence) {
  if (!e.right || e.grade) return 0
  if (e.item === 'sayback') return 15 // PTS-04
  const full = earns(card)
  return e.strength === 'strong' ? full : e.strength === 'medium' ? Math.round(full / 2) : 0
}

/** ECO-09: a fixed reward when a card first reaches proven, by the level it's proven at, paid once per card. The
 *  frozen cards carry no Intermediate marker yet, so a card is Beginner unless it is proven at Advanced (MOD-01). */
export const LEVEL_UP = { beginner: 25, intermediate: 60, advanced: 120 } as const
export const levelUpFor = (s: { advanced?: boolean }) => (s.advanced ? LEVEL_UP.advanced : LEVEL_UP.beginner)

const findSkill = (id: string) => Object.values(journey.personas).flatMap((p) => p.branches).flatMap((b) => [...b.skills, b.more]).find((s) => s.id === id)

/** Records evidence on a card, pays for it, and moves the card only as far as the evidence allows. Returns points paid. */
export function record(e: Omit<Evidence, 'day'>, day = 0) {
  const full: Evidence = { ...e, day }
  evidence.list.push(full)
  const s = findSkill(e.card)
  if (!s) return 0
  let paid = 0
  const key = `${e.card}:${e.item}`
  if (!evidence.paid.includes(key)) {
    paid = payFor(s, full)
    if (paid) {
      journey.points += paid
      evidence.paid.push(key)
    }
  }
  const mine = evidence.list.filter((x) => x.card === e.card)
  const next = proofOf(mine, s.proof)
  /* ECO-09: the level-up pays once, the first time the card reaches proven. */
  const up = `${e.card}:levelup`
  if (next === 'proven' && s.proof !== 'proven' && !evidence.paid.includes(up)) {
    const bonus = levelUpFor(s)
    journey.points += bonus
    evidence.paid.push(up)
    paid += bonus
  }
  setProof(e.card, next, `${e.what}, ${e.strength} evidence`)
  return paid
}

/** A card's evidence, newest first, for the card back (CARD-02). */
export const evidenceFor = (card: string) => evidence.list.filter((e) => e.card === card).slice().reverse()

export function resetEvidence() {
  evidence.list = []
  evidence.paid = []
}
