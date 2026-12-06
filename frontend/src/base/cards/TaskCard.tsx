'use client'
/**
 * The task card: something to do, not something you own. Today's deck, the week on Plan and a pack's contents use it.
 * Paper stock, never the skill card's dark stock, and never foil. Each kind has its own frame (a ticket for a check-in, an envelope
 * for an insider card, the Board's slate for teach-back, a ruled page for a recap) and its own clay emblem, which lifts off the card
 * as it tilts. The skill it serves shows only as that skill's coin in the corner, so a task never borrows a skill's art.
 */
import type { CSSProperties, ReactNode } from 'react'
import FoilCard from './FoilCard'
import { SkillCoin } from './SkillCard'
import type { SetCard } from './set'
import { familyArt, type FamilyKey } from './family'
import './cards.css'

export type TaskKind =
  | 'step' | 'warm' | 'recall' | 'recap' | 'teach' | 'insider' | 'chocolate' | 'quest' | 'checkin' | 'mistake'
  | 'boss' | 'cosmetic' | 'freeze' | 'monthrecap' | 'roleplay' | 'elite'

/** The word on each kind's tab, and where its emblem lives. Pack-only kinds (boss to elite) come out of packs. */
export const KIND_WORD: Record<TaskKind, string> = {
  step: 'Your step', warm: 'Warm-up', recall: 'Recall', recap: 'Class recap', teach: 'Teach it back', insider: 'Insider',
  chocolate: 'Hard one', quest: 'Quest', checkin: 'Check-in', mistake: 'Your mistake',
  boss: 'Boss challenge', cosmetic: 'Cosmetic', freeze: 'Streak freeze', monthrecap: 'Your month', roleplay: 'Role play', elite: 'Elite insider',
}
const PACK_ONLY = new Set<TaskKind>(['boss', 'cosmetic', 'freeze', 'monthrecap', 'roleplay', 'elite'])
export const kindArt = (k: TaskKind) => `/assets/cards/${PACK_ONLY.has(k) ? 'items' : 'kinds'}/${k}.webp`

/** `family`: the subject's field (bg/<family>.webp) behind the emblem, for a topic with no skill card (family.ts). */
export type Task = { kind: TaskKind; title: string; line?: string; skill?: SetCard; mins?: number; note?: string; optional?: boolean; family?: FamilyKey }
/** `mini` is the face alone, the kind's field and its emblem, for 48 to 72px places (Today's wheel); its title lives beside it. */
export type TaskSize = 'full' | 'deck' | 'mini'

const box = (top: number, side: number, height: number) => ({ top: `${top}%`, left: `${side}%`, right: `${side}%`, height: `${height}%` })

/** What rides in front of the emblem: the kind's band across the top, the title big at the bottom, the skill and the minutes under it. */
function Over({ t, size }: { t: Task; size: TaskSize }) {
  const right = t.note ?? (t.mins ? `${t.mins} min` : '')
  return (
    <div className={`kt-over s-${size}`}>
      <div className="kt-band"><span>{KIND_WORD[t.kind]}</span>{size === 'full' && right ? <span className="kt-hp">{right}</span> : null}</div>
      <b className="kt-title">{t.title}</b>
      {size === 'full' && t.skill ? <span className="kt-skill"><SkillCoin c={t.skill} s={28} />{t.skill.name}{t.optional ? <i> · if you like</i> : null}</span> : null}
    </div>
  )
}

/**
 * Pokémon has Trainer and Energy cards beside its Pokémon: the same game, a different build. A task is our energy card: a full-art
 * field in its kind's colour with light rays from the middle, its clay emblem big and lifting off as the card tilts, the kind on a
 * band across the top and the title big at the bottom. The skill it serves is its creature, small, under the title. No foil, ever.
 */
export function TaskCard({ t, size = 'full', w, onOpen, still, children }: { t: Task; size?: TaskSize; w: number; onOpen?: () => void; still?: boolean; children?: ReactNode }) {
  const full = size === 'full'
  const right = t.note ?? (t.mins ? `${t.mins} min` : '')
  return (
    <div className={`kt-hold k-${t.kind} s-${size}${t.family ? ` f-${t.family} has-fam` : ''}`} style={{ '--w': `${w}px`, ...(t.family ? { '--fam': `url(${familyArt(t.family)})` } : {}) } as CSSProperties}>
      <FoilCard
        foil={false}
        pop={kindArt(t.kind)}
        width={w}
        radius={Math.max(9, Math.round(w * 0.12))}
        tiltMax={still ? 0 : full ? 14 : 10}
        hoverScale={still ? 1 : 1.04}
        idle={false}
        glare={0.3}
        popLift={full ? 28 : 12}
        window={box(2.6, 3.6, 94.8)}
        popBox={full ? box(9, 6, 56) : size === 'mini' ? box(14, 2, 70) : box(10, 4, 62)}
        over={size === 'mini' ? undefined : <Over t={t} size={size} />}
        onOpen={onOpen}
        alt={`${KIND_WORD[t.kind]}: ${t.title}${right ? `, ${right}` : ''}`}
      >
        {children}
      </FoilCard>
    </div>
  )
}
