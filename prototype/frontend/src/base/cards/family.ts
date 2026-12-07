/**
 * The subject a card-less topic belongs to, so its task card draws that family's field (bg/<family>.webp) behind the
 * kind's emblem and a week of card-less topics doesn't read as one face repeated. A topic with a skill card takes
 * that card's family; one without takes its course's (from /plan/semester `feeds`), then its id's prefix. Unknown
 * stays undefined and the card keeps its kind's own field.
 */
import { FAMILIES, SET } from './set'

export type FamilyKey = 'code' | 'math' | 'sys' | 'quant' | 'build' | 'design' | 'prod' | 'exam'
const KEYS = new Set<string>(FAMILIES.map((f) => f.key))
export const familyArt = (f: FamilyKey) => `/assets/cards/bg/${f}.webp`

/* by the course's own words first (most specific first), then its code's department prefix */
const BY_NAME: [RegExp, FamilyKey][] = [
  [/\bdesign|\bux\b|interaction/i, 'design'],
  [/econ|financ|quant|trading|accounting/i, 'quant'],
  [/digital|logic|circuit|electr|signal|computer organi[sz]ation|architecture|operating system|network|embedded|vlsi|microprocessor/i, 'sys'],
  [/mechan|thermo|fluid|dynamics|material|manufactur|civil|chemical|structur|machine design|heat/i, 'build'],
  [/math|statist|probab|calculus|algebra|discrete|optimi[sz]ation|numerical|differential/i, 'math'],
  [/comput|program|algorithm|data|software|artificial|intelligence|machine learning|\bai\b|\bml\b|\bweb\b/i, 'code'],
  [/gate\b|\bgre\b|upsc|entrance/i, 'exam'],
  [/literature|humanit|social|manag|business|entrepreneur|product|market|communication|ethic|psych|philos|language|history/i, 'prod'],
]
const BY_CODE: [RegExp, FamilyKey][] = [
  [/^(CS|CSE|AI|DS|IT)/i, 'code'], [/^(MA|MTH|ST)/i, 'math'], [/^(EE|EC|ECE)/i, 'sys'], [/^(ME|CE|CH|MM)/i, 'build'],
  [/^(EC?ON|FIN)/i, 'quant'], [/^(DE|DES)/i, 'design'], [/^(HS|HSS|MS|MG|MGT)/i, 'prod'],
]
/** A course's family, from its name, else its code's department prefix. */
export function courseFamily(c: { code?: string | null; name?: string | null } | null | undefined): FamilyKey | undefined {
  if (!c) return undefined
  for (const [re, f] of BY_NAME) if (c.name && re.test(c.name)) return f
  for (const [re, f] of BY_CODE) if (c.code && re.test(c.code)) return f
  return undefined
}

const BY_PREFIX: [RegExp, FamilyKey][] = [[/^fnd_/, 'prod'], [/^q_/, 'quant'], [/^d_/, 'design'], [/^(u|h)_/, 'exam']]
export type Course = { code?: string | null; name?: string | null; feeds?: string[] | null }

/**
 * A topic's family: its skill card's, else the course whose `feeds` name it, else its id's prefix.
 * `topic` is the topic id or name as the plan says it; `card` is its skill card id from /model, when it has one.
 */
export function topicFamily(t: { card?: string | null; topic?: string | null; name?: string | null }, courses?: readonly Course[] | null): FamilyKey | undefined {
  const own = t.card ? SET.find((k) => k.id === t.card)?.family : undefined
  if (own && KEYS.has(own)) return own as FamilyKey
  const names = [t.name, t.topic].filter((x): x is string => !!x).map((x) => x.toLowerCase())
  const course = names.length ? courses?.find((c) => c.feeds?.some((f) => names.includes(f.toLowerCase()) || names.some((n) => n.length >= 12 && f.toLowerCase().startsWith(n)))) : undefined
  const viaCourse = courseFamily(course)
  if (viaCourse) return viaCourse
  for (const [re, f] of BY_PREFIX) if (t.topic && re.test(t.topic)) return f
  return undefined
}
