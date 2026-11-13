/** #dev/holo: one Funda skill card to open, a pack to tear (the moment a card turns Proven), and one card to turn in the light. */
import SkillCard from '@/base/SkillCard'
import { persona } from '@/base/journey'
import HoloCard from './HoloCard'
import { holoOf, openSkill } from './skill'
import { openPack } from './Pack'

const skill = () => persona().branches.flatMap((b) => b.skills).find((s) => s.proof === 'proven') ?? persona().branches[0]!.skills[0]!

export default function HoloDemo() {
  const s = skill()
  return (
    <main className="hc-dev">
      <h1>Holo card</h1>
      <p>Open the small card. Once it lands, move the pointer over it, or press and hold it on a phone.</p>
      <div className="hc-dev-row">
        <button className="sc-slot hc-opener" aria-label={`Open ${s.t}`} onClick={(e) => openSkill(e.currentTarget, s)}>
          <SkillCard skill={s} />
        </button>
        <button className="pill hc-dev-pack" onClick={(e) => openPack(s, { home: e.currentTarget.previousElementSibling })}>
          Prove it: open a pack
        </button>
      </div>
      <HoloCard className="hc-dev-free" active {...holoOf(s)}>
        <SkillCard skill={s} big />
      </HoloCard>
    </main>
  )
}
