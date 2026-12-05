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

export type Task = { kind: TaskKind; title: string; line?: string; skill?: SetCard; mins?: number; note?: string; optional?: boolean }
export type TaskSize = 'full' | 'deck'

const box = (top: number, side: number, height: number) => ({ top: `${top}%`, left: `${side}%`, right: `${side}%`, height: `${height}%` })

/** `size="deck"` keeps the emblem, the tab and the title (Today's wheel, a trail); `full` adds the line and the foot. */
export function TaskCard({ t, size = 'full', w, onOpen, still, children }: { t: Task; size?: TaskSize; w: number; onOpen?: () => void; still?: boolean; children?: ReactNode }) {
  const full = size === 'full'
  return (
    <div className={`kt-hold k-${t.kind} s-${size}`} style={{ '--w': `${w}px` } as CSSProperties}>
      <FoilCard
        foil={false}
        pop={kindArt(t.kind)}
        width={w}
        radius={Math.max(6, Math.round(w * 0.06))}
        tiltMax={still ? 0 : full ? 12 : 9}
        hoverScale={still ? 1 : 1.04}
        idle={false}
        glare={0.18}
        popLift={full ? 18 : 8}
        window={full ? box(12, 7, 38) : box(14, 7, 50)}
        popBox={full ? box(11, 15, 40) : box(13, 12, 52)}
        onOpen={onOpen}
        alt={`${KIND_WORD[t.kind]}: ${t.title}`}
      >
        <div className="kt-face">
          <span className="kt-tab">{KIND_WORD[t.kind]}{t.optional ? <em> · optional</em> : null}</span>
          <div className="kt-body">
            <b className="kt-title">{t.title}</b>
            {full && t.line ? <p className="kt-line">{t.line}</p> : null}
          </div>
          {full ? (
            <div className="kt-foot">
              {t.skill ? <span className="kt-skill"><SkillCoin c={t.skill} s={Math.round(w * 0.11)} />{t.skill.name}</span> : <span />}
              <span className="kt-note">{t.note ?? (t.mins ? `${t.mins} min` : '')}</span>
            </div>
          ) : null}
          {children}
        </div>
      </FoilCard>
    </div>
  )
}
