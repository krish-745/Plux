/**
 * Today's peek (review H1): under Something else, three tiles in the original prototype's card styles. Each shows the
 * one item that matters, not a count: the change waiting on you (decided in place), the next dated thing, and your
 * cards with the journey ring. The rest of each is one tap away on its subpage.
 */
import Icon from '@/base/Icon'
import { PROOF_WORD, activeSkills, journey, persona, type Skill } from '@/base/journey'
import { useTrack } from '@/base/store'
import ChalkArt from './ChalkArt'
import { useCardStyle } from '@/base/SkillCard'
import { DeckFace } from './PlainCard'
import { ChangeCard } from './ChangeCards'
import { STEPS } from './OutsideStep'
import { dayLabel, log, openChanges } from './log'
import { JOURNEY_NAME, readinessOf } from './readiness'
import { EmptyState } from '@/base/motion/EmptyState'

const ORDER: Record<Skill['proof'], number> = { fading: 0, practising: 1, proven: 2, claimed: 3, new: 4 }
/* The pile's colours follow the cards' own: tan to review, blue in practice, green proven. */
const TONE: Record<Skill['proof'], string> = { fading: 'tan', practising: 'blue', proven: 'pis', claimed: 'lav', new: 'lav' }

function More({ n, href, what }: { n: number; href: string; what: string }) {
  return n > 0 ? (
    <a className="mv-peek-more" href={href} aria-label={`${n} more ${what}`}>
      {n} more <Icon name="chev" size={14} />
    </a>
  ) : (
    <a className="mv-peek-more" href={href} aria-label={`All ${what}`}>
      All <Icon name="chev" size={14} />
    </a>
  )
}

/** `next` is the first thing on Coming up's own list after the outside step, so the peek shows the next two (V5). */
export default function PeekTiles({ coming, next }: { coming: number; next?: { t: string; s: string; href: string } }) {
  useTrack(journey, log)
  const changes = openChanges()
  const first = changes.find((c) => c.state === 'proposed') ?? changes[0]
  const step = STEPS[journey.personaId]
  const plain = useCardStyle() === 'plain'
  const deck = [...activeSkills()].sort((a, b) => ORDER[a.proof] - ORDER[b.proof])
  const top = deck[0]
  const p = persona()
  return (
    <nav className="mv-peek" aria-label="More on Today">
      <section className="mv-peek-tile changes" aria-label="Changes">
        <header>
          <h2>Changes</h2>
          <More n={changes.length - (first ? 1 : 0)} href="#today/changes" what="changes" />
        </header>
        {first ? <ChangeCard key={first.id} c={first} compact /> : <EmptyState scene="clear" size="inline">Nothing new. When I move something in your plan, it shows up here first.</EmptyState>}
      </section>

      <section className="mv-peek-tile" aria-label="Coming up">
        <header>
          <h2>Coming up</h2>
          <More n={coming - (next ? 2 : 1)} href="#today/coming" what="things coming up" />
        </header>
        <div className="mv-peek-list">
          <a className="row-card mv-peek-row" href="#today/coming">
            <span className="row-copy">
              <b>{step.t}</b>
              <small>Due {dayLabel(log.today + step.due).split(' ')[0]}</small>
            </span>
            <Icon name="chev" size={18} className="row-go" />
          </a>
          {next && (
            <a className="row-card mv-peek-row" href={`#${next.href}`}>
              <span className="row-copy">
                <b>{next.t}</b>
                <small>{next.s}</small>
              </span>
              <Icon name="chev" size={18} className="row-go" />
            </a>
          )}
        </div>
      </section>

      <section className="mv-peek-tile" aria-label="Your cards">
        <header>
          <h2>Your cards</h2>
          <More n={0} href="#today/cards" what="cards" />
        </header>
        <a className="row-card mv-peek-row mv-peek-cards" href="#today/cards">
          <span className={plain ? 'mv-pile pc-pile' : 'mv-pile'} aria-hidden="true">
            {deck.slice(0, 3).reverse().map((s, i, a) => (
              <i key={s.id} className={plain ? undefined : TONE[s.proof]} style={{ rotate: `${(a.length - 1 - i) * -7}deg`, translate: `${(a.length - 1 - i) * -3}px 0` }}>
                {plain ? <DeckFace skill={s} as="div" /> : i === a.length - 1 && <ChalkArt id={s.id} art={s.art} proof={s.proof} locked={!!s.price && s.proof === 'new'} size={42} />}
              </i>
            ))}
          </span>
          <span className="row-copy">
            <b>{top ? top.t : 'No cards yet'}</b>
            {top && <span className="mv-peek-state">{PROOF_WORD[top.proof]}</span>}
            <small className="mv-peek-ring">
              <svg className="h-ring" viewBox="0 0 44 44" aria-hidden="true">
                <circle cx="22" cy="22" r="18" />
                <circle className="v" pathLength="1" cx="22" cy="22" r="18" style={{ strokeDasharray: `${readinessOf(p.id) / 100} 1` }} />
              </svg>
              {JOURNEY_NAME[p.id]}, {readinessOf(p.id)}%
            </small>
          </span>
        </a>
      </section>
    </nav>
  )
}
