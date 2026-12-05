'use client'
/**
 * The pack: a sealed Plux wrapper, dark stock with a bronze, silver or gold crimp. It charges on proof-days, not on time (PACK-04),
 * says what's inside in plain words (PACK-05: no hidden odds), and tears open to its cards: task cards for what it gives you to do
 * and, in gold, one skill card with foil. It never holds anything the goal needs.
 */
import { useEffect, useRef, useState, type CSSProperties, type PointerEvent } from 'react'
import Logo from '../Logo'
import { SkillCard, type Proof } from './SkillCard'
import { TaskCard, type Task } from './TaskCard'
import type { SetCard } from './set'
import './cards.css'

export type Tier = 'bronze' | 'silver' | 'gold'
export type PackItem = { task: Task } | { skill: SetCard; proof: Proof }
export const TIER_WORD: Record<Tier, string> = { bronze: 'Bronze pack', silver: 'Silver pack', gold: 'Gold pack' }
/** What each tier holds, in the student's words (03d:36-38). */
export const TIER_HOLDS: Record<Tier, string> = {
  bronze: 'Insider cards, a hard one, maybe a cosmetic',
  silver: 'A quest, an elite insider card, a streak freeze, a cosmetic',
  gold: 'A boss challenge, a foil card, a role play, your month',
}

type Phase = 'shut' | 'tear' | 'open'

export function Pack({ tier, done, need, items, w, onOpened }: { tier: Tier; done: number; need: number; items: PackItem[]; w: number; onOpened?: () => void }) {
  const [phase, setPhase] = useState<Phase>('shut')
  const ref = useRef<HTMLButtonElement>(null)
  const timer = useRef<number | undefined>(undefined)
  const ready = done >= need
  useEffect(() => () => window.clearTimeout(timer.current), [])

  const tilt = (e: PointerEvent<HTMLButtonElement>) => {
    const r = e.currentTarget.getBoundingClientRect()
    e.currentTarget.style.setProperty('--kp-x', `${((e.clientX - r.left) / r.width - 0.5).toFixed(3)}`)
    e.currentTarget.style.setProperty('--kp-y', `${((e.clientY - r.top) / r.height - 0.5).toFixed(3)}`)
  }
  const rest = () => { ref.current?.style.setProperty('--kp-x', '0'); ref.current?.style.setProperty('--kp-y', '0') }
  const open = () => {
    if (!ready || phase !== 'shut') return
    const calm = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    setPhase('tear')
    timer.current = window.setTimeout(() => { setPhase('open'); onOpened?.() }, calm ? 120 : 520)
  }

  const cw = Math.round(w * 0.72)
  return (
    <div className={`kp-hold t-${tier} ph-${phase}${ready ? ' ready' : ''}`} style={{ '--w': `${w}px` } as CSSProperties}>
      {phase !== 'open' ? (
        <button ref={ref} type="button" className="kp" onPointerMove={tilt} onPointerLeave={rest} onClick={open} disabled={!ready}
          aria-label={ready ? `${TIER_WORD[tier]}, ready. Open it` : `${TIER_WORD[tier]}, ${done} of ${need} proof-days`}>
          <span className="kp-glow" aria-hidden="true" />
          <span className="kp-tilt">
            <img className="kp-body" src={`/assets/cards/packs/${tier}.webp`} alt="" draggable={false} />
            <img className="kp-crimp" src={`/assets/cards/packs/${tier}.webp`} alt="" draggable={false} />
            <span className="kp-sheen" aria-hidden="true" />
            <span className="kp-label">
              <Logo variant="braced" height={Math.round(w * 0.13)} />
              <b>{TIER_WORD[tier]}</b>
              {need <= 6 ? (
                <span className="kp-charge" aria-hidden="true">
                  {Array.from({ length: need }, (_, i) => <i key={i} className={i < done ? 'on' : ''} />)}
                </span>
              ) : (
                <span className="kp-charge bar" aria-hidden="true"><i style={{ '--fill': Math.min(1, done / need) } as CSSProperties} /></span>
              )}
              <span className="kp-state">{ready ? 'Ready to open' : `${done} of ${need} proof-days`}</span>
            </span>
          </span>
        </button>
      ) : (
        <div className="kp-out" role="list" aria-label={`Inside the ${TIER_WORD[tier].toLowerCase()}`}>
          {items.map((it, i) => (
            <div key={i} role="listitem" className="kp-card" style={{ '--i': i, '--n': items.length } as CSSProperties}>
              {'task' in it ? <TaskCard t={it.task} w={cw} /> : <SkillCard c={it.skill} proof={it.proof} size="deck" w={cw} />}
            </div>
          ))}
        </div>
      )}
      {phase !== 'open' ? <p className="kp-holds">{TIER_HOLDS[tier]}</p> : null}
    </div>
  )
}
