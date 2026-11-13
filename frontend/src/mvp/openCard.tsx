/**
 * Opening a card (C2): its back, centred, about 360px, over a dim backdrop. One action closes it: the backdrop, Escape,
 * or the close button. Focus goes into the card and comes back to the card you opened.
 *
 * This is the hook, not the motion. The holo thread (src/mvp/holo/) owns how a card flies out and tilts in the light;
 * when it lands, `openSkillCard` points at its openSkill() and this static layer goes away. Callers only ever call
 * `openSkillCard(element, skill)`.
 */
import { useEffect, useRef } from 'react'
import { proxy, ref } from 'valtio'
import { PROOF_WORD, type Skill } from '@/base/journey'
import { useTrack } from '@/base/store'
import Icon from '@/base/Icon'
import CardBack from './CardBack'

const open = proxy({ skill: null as Skill | null })
/** where focus goes back to; kept out of the store, it is not state anyone renders */
let from: HTMLElement | null = null

export function openSkillCard(el: Element, skill: Skill) {
  from = el.closest('button, a, [tabindex]') as HTMLElement | null
  open.skill = ref(skill)
}
export function closeSkillCard() {
  const back = from
  open.skill = null
  from = null
  back?.focus()
}

/** Mounted once by App on /mvp. */
export function OpenCardStatic() {
  useTrack(open)
  const box = useRef<HTMLDivElement>(null)
  const s = open.skill
  useEffect(() => {
    if (!s) return
    box.current?.focus()
    const key = (e: KeyboardEvent) => e.key === 'Escape' && closeSkillCard()
    /* leaving the screen puts the card back */
    const away = () => ((open.skill = null), (from = null))
    addEventListener('keydown', key)
    addEventListener('hashchange', away)
    return () => (removeEventListener('keydown', key), removeEventListener('hashchange', away))
  }, [s])
  if (!s) return null
  return (
    <div className="mv-open" onClick={(e) => e.target === e.currentTarget && closeSkillCard()}>
      <div ref={box} className="mv-open-card" role="dialog" aria-modal="true" aria-label={`${s.t}, ${PROOF_WORD[s.proof]}`} tabIndex={-1}>
        <CardBack skill={s} />
        <button type="button" className="mv-open-x" aria-label="Close the card" onClick={closeSkillCard}>
          <Icon name="close" size={16} />
        </button>
      </div>
    </div>
  )
}
