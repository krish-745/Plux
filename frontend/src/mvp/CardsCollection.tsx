/**
 * Your cards as a collection (review K10): the ones you earned most recently first, then every branch as a group with
 * its count, so "how far have I got" is read off the cards themselves, not a list of rows.
 */
import { PROOF_WORD, journey, persona, skillsOf, type Skill } from '@/base/journey'
import SkillCard from '@/base/SkillCard'
import { useTrack } from '@/base/store'
import { evidence } from './evidence'
import { openSkillCard } from './openCard'
import { Deal } from '@/base/motion/Deal'

/** Proven cards, newest proof first: a card with fresh evidence leads, the rest keep the plan's order. */
export function recentlyEarned(): Skill[] {
  const all = persona().branches.flatMap(skillsOf).filter((s) => s.proof === 'proven')
  const last = (id: string) => Math.max(-1, ...evidence.list.filter((e) => e.card === id).map((e) => e.day))
  return all.slice().sort((a, b) => last(b.id) - last(a.id)).slice(0, 4)
}

function Slot({ s }: { s: Skill }) {
  return (
    <li>
      <button type="button" className="sc-slot" aria-label={`${s.t}: ${PROOF_WORD[s.proof]}. Open the card`} onClick={(e) => openSkillCard(e.currentTarget, s)}>
        <SkillCard skill={s} />
      </button>
    </li>
  )
}

export default function CardsCollection() {
  useTrack(journey)
  useTrack(evidence)
  const recent = recentlyEarned()
  return (
    <div className="mv-coll">
      {recent.length > 0 && (
        <section aria-label="Recently earned">
          <h3>Recently earned</h3>
          {/* The newest cards are dealt in, once, as the collection opens. */}
          <Deal as="ol" className="mv-coll-row" from="left">
            {recent.map((s) => (
              <Slot key={s.id} s={s} />
            ))}
          </Deal>
        </section>
      )}
      {persona().branches.map((b) => {
        const cards = skillsOf(b)
        const done = cards.filter((s) => s.proof === 'proven').length
        return (
          <section key={b.id} aria-label={b.t}>
            <h3>
              {b.t} <small>· {done} of {cards.length} proven</small>
            </h3>
            <ol className="mv-coll-row">
              {cards.map((s) => (
                <Slot key={s.id} s={s} />
              ))}
            </ol>
          </section>
        )
      })}
    </div>
  )
}
