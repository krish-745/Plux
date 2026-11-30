/**
 * The peak of a lesson (review K9): the card you just proved draws itself in, stroke by stroke (about 600ms), and only
 * then says "Proven" with the evidence that did it. Replay draws it again. "Open it" tears the card's pack open
 * (`celebrate`, the holo thread's openPack: src/mvp/holo/Pack.tsx), the full moment, once the student asks for it.
 */
import { useEffect, useState } from 'react'
import { journey, type Skill } from '@/base/journey'
import CardFront from './CardFront'
import { useCardStyle } from '@/base/SkillCard'
import { DeckFace } from './PlainCard'
import { openPack } from './holo/Pack'

const findSkill = (id: string): Skill | undefined =>
  Object.values(journey.personas)
    .flatMap((p) => p.branches)
    .flatMap((b) => [...b.skills, b.more])
    .find((s) => s.id === id)

/**
 * The card's pack: it tears open, the card rises out in its foil and settles in the open view. Resolves once the
 * student has put the card back (to `home`, or it fades out) or left the screen.
 */
export async function celebrate(card: string | Skill, home?: Element | null): Promise<void> {
  const skill = typeof card === 'string' ? findSkill(card) : card
  if (skill) await openPack({ ...skill, proof: 'proven' }, { home })
}

export default function ProvenReveal({ card, title, line }: { card: string; title: string; line: string }) {
  const [n, setN] = useState(0)
  const [ready, setReady] = useState(false)
  const plain = useCardStyle() === 'plain'
  useEffect(() => {
    let live = true
    void celebrate(card).then(() => live && setReady(true))
    return () => {
      live = false
    }
  }, [card])
  const skill = findSkill(card)
  if (!skill || !ready) return null
  return (
    <div className="mv-reveal" key={n}>
      <div className="mv-reveal-card" id={`reveal-${skill.id}`}>
        {plain ? <DeckFace skill={skill} proof="proven" as="div" /> : <CardFront skill={skill} proof="proven" as="div" draw />}
      </div>
      <div className="mv-reveal-copy">
        <small>Proven</small>
        <h2>{title}</h2>
        <p>{line}</p>
        <button type="button" className="pill small outline mv-reveal-again" onClick={() => setN(n + 1)}>
          Replay the card
        </button>
        <button type="button" className="pill small outline mv-reveal-again" onClick={() => celebrate(skill, document.getElementById(`reveal-${skill.id}`))}>
          Open it
        </button>
      </div>
    </div>
  )
}
