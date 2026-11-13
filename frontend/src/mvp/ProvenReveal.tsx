/**
 * The peak of a lesson (review K9): the card you just proved draws itself in, stroke by stroke (about 600ms), and only
 * then says "Proven" with the evidence that did it. Replay draws it again. No confetti: the card is the reward.
 */
import { useState } from 'react'
import { journey, type Skill } from '@/base/journey'
import CardFront from './CardFront'

const findSkill = (id: string): Skill | undefined =>
  Object.values(journey.personas)
    .flatMap((p) => p.branches)
    .flatMap((b) => [...b.skills, b.more])
    .find((s) => s.id === id)

export default function ProvenReveal({ card, title, line }: { card: string; title: string; line: string }) {
  const [n, setN] = useState(0)
  const skill = findSkill(card)
  if (!skill) return null
  return (
    <div className="mv-reveal" key={n}>
      <div className="mv-reveal-card">
        <CardFront skill={skill} proof="proven" as="div" draw />
      </div>
      <div className="mv-reveal-copy">
        <small>Proven</small>
        <h2>{title}</h2>
        <p>{line}</p>
        <button type="button" className="pill small outline mv-reveal-again" onClick={() => setN(n + 1)}>
          Replay the card
        </button>
      </div>
    </div>
  )
}
