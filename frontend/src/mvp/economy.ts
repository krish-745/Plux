/**
 * The rewards on You (`03d` §2, R-194): the stamp book (ECO-11), chalk tiers (ECO-12) and the shop with its limits
 * (ECO-02, ECO-03). Pure rules on sample data; no model and no network.
 *
 * The wallet is `journey.points`. The lifetime total is everything ever earned: the wallet plus everything spent, so
 * spending lowers the wallet and never the tier.
 */
import { proxy } from 'valtio/vanilla'
import { findSkill, journey } from '@/base/journey'

/* ── ECO-11: stamps ─────────────────────────────────────── */

export const STAMPS = [
  { id: 'First try', line: 'No hints, first attempt' },
  { id: 'Clutch', line: 'Right when the odds were under 35%' },
  { id: 'Level up', line: 'A card reached its next level' },
  { id: 'Called it', line: 'You said you knew it, then proved it' },
  { id: 'Beat your ghost', line: 'A timed set past your own best' },
  { id: 'Week kept', line: 'Your proof-days, all of them' },
  { id: 'Comeback', line: 'Back after a slip' }
] as const
export type StampId = (typeof STAMPS)[number]['id']

/* ── ECO-02: the shop ───────────────────────────────────── */

export type ItemId = 'hint' | 'second-look' | 'pack' | 'freeze' | 'character' | 'theme'
export interface ShopItem { id: ItemId; t: string; price: number; limit?: string; icon: string }
/** Prices from `03d` ECO-02 (marked untested there). Deeper cards are bought on Plan's branches, at their own price. */
export const SHOP: ShopItem[] = [
  { id: 'hint', t: 'A hint on an optional card', price: 15, limit: 'Hints on cards your goal needs stay free', icon: 'bulb' },
  { id: 'second-look', t: 'A second look: 48 more hours on a quest', price: 40, limit: 'Quests only', icon: 'clock' },
  { id: 'pack', t: 'An extra bronze pack', price: 150, limit: 'One a week', icon: 'pack' },
  { id: 'freeze', t: 'A streak freeze', price: 200, limit: 'Hold at most 2', icon: 'flame' },
  { id: 'character', t: 'Another role-play character', price: 500, icon: 'mic' },
  { id: 'theme', t: 'A Board theme or something for Plux to wear', price: 300, icon: 'spark' }
]

export const economy = proxy({
  /** Spent in the shop, all time. Deeper cards count from `journey.added`. */
  spent: 520,
  stamps: { 'First try': 9, Clutch: 2, 'Level up': 3, 'Called it': 1, 'Beat your ghost': 0, 'Week kept': 4, Comeback: 1 } as Record<StampId, number>,
  freezes: 1,
  /** The week number an extra pack was last bought in. */
  packWeek: -1 as number,
  bought: [] as { id: ItemId; day: number }[]
})

const deeperSpent = () => Object.keys(journey.added).filter((id) => journey.added[id]).reduce((n, id) => n + (findSkill(id)?.price ?? 0), 0)
export const lifetime = () => journey.points + economy.spent + deeperSpent()

/* ── ECO-12: chalk tiers ────────────────────────────────── */

/** Tier n needs 100 × n² in all, up to tier 10 at 10,000; after that, a star for every 2,000 more. */
export const tierAt = (n: number) => 100 * n * n
export function tierOf(total: number) {
  const tier = Math.min(10, Math.floor(Math.sqrt(Math.max(0, total) / 100)))
  const stars = tier === 10 ? Math.floor((total - tierAt(10)) / 2000) : 0
  const next = tier < 10 ? tierAt(tier + 1) : tierAt(10) + (stars + 1) * 2000
  const from = tier < 10 ? tierAt(tier) : tierAt(10) + stars * 2000
  return { tier, stars, next, toNext: next - total, part: (total - from) / (next - from) }
}
/** Each tier unlocks a chalk colour for the Board (tier 0 is plain white). */
export const CHALK = ['#f4f1ea', '#f2d27a', '#9fd8c3', '#f3a6a0', '#a9c4f5', '#d8b4f0', '#f6b26b', '#8fe08a', '#7fd4f0', '#f0a8d8', '#ffd700']
export const chalkName = ['White', 'Butter', 'Mint', 'Coral', 'Sky', 'Lilac', 'Apricot', 'Lime', 'Lagoon', 'Rose', 'Gold']

/* ── buying ─────────────────────────────────────────────── */

const weekOf = (day: number) => Math.floor(day / 7)
/** Why an item can't be bought right now, in words, or null when it can. The goal is never behind a price (ECO-03). */
export function cantBuy(item: ShopItem, day: number): string | null {
  if (item.id === 'freeze' && economy.freezes >= 2) return 'You hold 2 already'
  if (item.id === 'pack' && economy.packWeek === weekOf(day)) return 'Back next week'
  if (journey.points < item.price) return `${item.price - journey.points} short`
  return null
}
export function buy(item: ShopItem, day: number) {
  if (cantBuy(item, day)) return false
  journey.points -= item.price
  economy.spent += item.price
  if (item.id === 'freeze') economy.freezes++
  if (item.id === 'pack') economy.packWeek = weekOf(day)
  economy.bought.push({ id: item.id, day })
  return true
}

/** A stamp collected: counted in the book. Stamps pay nothing (ECO-11). */
export function collect(s: StampId) {
  economy.stamps[s] = (economy.stamps[s] ?? 0) + 1
}

export function resetEconomy() {
  economy.spent = 520
  economy.stamps = { 'First try': 9, Clutch: 2, 'Level up': 3, 'Called it': 1, 'Beat your ghost': 0, 'Week kept': 4, Comeback: 1 }
  economy.freezes = 1
  economy.packWeek = -1
  economy.bought = []
}
