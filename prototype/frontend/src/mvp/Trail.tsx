/**
 * The trail (TRL-01, TRL-02, TRL-03, TRL-07): one journey drawn top to bottom. Branches are stretches, cards are stops,
 * the last branch is the milestone. "You are here" is the first card not yet proven. Proven stops are solid, Shaky ones
 * fade. The cup at the bottom fills with readiness. It reads the same journey store as every other Plan view; it is
 * never a second copy of the plan.
 *
 * Q-TRAIL (whether it replaces Plan's main view) is the product lead's call; for now it is a tab.
 * Two variants behind the dev picker (`?dev`): Path (a winding trail, stops either side) and Spine (one straight line,
 * every label on one side, evidence lines shown).
 */
import { useState, type CSSProperties } from 'react'
import { cx } from '@/base/cx'
import { activeBranches, evidenceLine, goalName, journey, proofLabel, readiness, skillsOf, untested, type Skill } from '@/base/journey'
import { useTrack } from '@/base/store'
import { feel } from '@/base/theme'
import { openSkill } from './holo/skill'
import { ProtoPicker, useVariant, worstCase } from './ProtoPicker'
import { goalsFor } from './tags'
import { CupLetter, TrailPast } from './PlanMore'
import { addedBack, trailNotes } from './planRules'
import './screens-b.css'
import { EmptyState } from '@/base/motion/EmptyState'
import { ONBOARDING_HREF } from '@/api/client'

const VARIANTS = ['Path', 'Spine'] as const
/* TRL-03: 3 to 5 career facts in the cup, each with its source or labelled "fun fact, unsourced". Sample data. */
const FACTS: Record<string, { t: string; src?: string }[]> = {
  sde: [
    { t: 'Most backend interviews start with one data-structures problem before any system design.', src: 'Placement reports, 2024' },
    { t: 'In our 10 past placement papers, 9 opened with arrays or trees.', src: 'Placement papers, 2022 to 2025' },
    { t: 'The first on-call shift is usually in the first three months.' }
  ],
  pm: [
    { t: 'Incubator teams that kept a weekly interview habit were the ones still running a year on.', src: 'Incubator cohort notes, 2024' },
    { t: 'Judges at the last three campus pitch days scored the first minute highest.', src: 'Pitch day rubric, E-cell' },
    { t: 'Most first products change their target user at least once.' }
  ]
}
type Variant = (typeof VARIANTS)[number]

interface Stop { s: Skill; i: number }
interface Stretch { id: string; t: string; milestone: boolean; stops: Stop[] }

/* break-ui's worst case, swapped in at the data boundary (`?data=worst`): a long branch name, a long card name,
   Hindi text, a one-card stretch, and an empty one. Dev only. */
function worst(stretches: Stretch[]): Stretch[] {
  const mk = (id: string, t: string, proof: Skill['proof']): Skill => ({ id, t, art: 'tree', weight: 'core', proof, ev: 'Not tested yet', courses: [] })
  let i = 0
  const st = (s: Skill): Stop => ({ s, i: i++ })
  return [
    { id: 'w1', t: 'Distributed systems and consensus protocols for large-scale backends', milestone: false, stops: [st(mk('w-a', 'Arrays', 'proven')), st(mk('w-b', 'Eventually-consistent replication across geographically distributed data centres', 'fading')), st(mk('w-c', 'डेटा संरचनाएँ', 'practising'))] },
    { id: 'w2', t: 'X', milestone: false, stops: [st(mk('w-d', 'Q', 'new'))] },
    { id: 'w3', t: 'Nothing here yet', milestone: false, stops: [] },
    ...stretches.slice(-1)
  ]
}

export default function Trail() {
  useTrack(journey, trailNotes)
  const [variant, setVariant] = useVariant(VARIANTS)
  const [round, setRound] = useState(0)
  const [facts, setFacts] = useState(false)
  const branches = activeBranches()
  let n = 0
  let stretches: Stretch[] = branches.map((b, bi) => ({ id: b.id, t: b.t, milestone: bi === branches.length - 1 && !!b.needs?.length, stops: skillsOf(b).map((s) => ({ s, i: n++ })) }))
  /* TRL-08: a topic added back from the skip list joins the first stretch as a new stop */
  const back = addedBack()
  if (back.length && stretches[0]) {
    stretches[0] = { ...stretches[0], stops: [...stretches[0].stops, ...back.map((x) => ({ s: { id: `skip-${x.id}`, t: x.t, art: 'tree', weight: 'stretch' as const, proof: 'new' as const, ev: 'Not tested yet', courses: [] }, i: n++ }))] }
  }
  if (worstCase()) stretches = worst(stretches)
  const all = stretches.flatMap((x) => x.stops)
  const here = all.find((x) => x.s.proof !== 'proven')?.s.id
  /* TRL-02: the head start is what was proven before the first unproven stop */
  const head = all.findIndex((x) => x.s.id === here)
  const ready = readiness()
  const unread = untested()

  return (
    <div className={cx('b-trail', `v-${variant.toLowerCase()}`)} key={round} data-req="TRL-01 TRL-02 TRL-03 TRL-07">
      {all.length === 0 ? (
        <EmptyState scene="trail" title="No stops yet" action={<a className="pill accent" href={ONBOARDING_HREF}>Pick a goal</a>}>
          Pick a goal and the trail draws itself.
        </EmptyState>
      ) : (
        <ol className="b-trail-list">
          {stretches.map((st) => (
            <li key={st.id} className={cx('b-stretch', { milestone: st.milestone })}>
              <h3>
                {st.milestone && <span className="b-mile">Milestone</span>}
                {st.t}
              </h3>
              {st.stops.length === 0 ? (
                <EmptyState scene="deck" size="inline">No cards in this stretch yet.</EmptyState>
              ) : (
                <ol className="b-stops">
                  {st.stops.map(({ s, i }) => {
                    const goals = goalsFor(s)
                    return (
                      <li key={s.id} className={cx('b-stop', s.proof, { here: s.id === here, head: head > 0 && i < head })} style={{ '--i': i } as CSSProperties}>
                        <button
                          type="button"
                          className="b-node"
                          aria-label={`${s.t}: ${proofLabel(s)}. ${evidenceLine(s)}${s.id === here ? ' You are here.' : ''}`}
                          onClick={(e) => {
                            feel(s.proof === 'proven' ? 'proven' : s.proof === 'fading' ? 'notYet' : 'listening', e.currentTarget)
                            if (!s.id.startsWith('w-') && !s.id.startsWith('skip-')) openSkill(e.currentTarget, s)
                          }}
                        >
                          <i aria-hidden="true" />
                        </button>
                        <span className="b-stop-copy">
                          <b>
                            {s.t}
                            {s.id === here && <span className="b-here">You are here</span>}
                          </b>
                          <small>{proofLabel(s)}</small>
                          {variant === 'Spine' && <small className="b-stop-ev">{evidenceLine(s)}</small>}
                          {goals > 1 && <small className="b-stop-tag">Counts for {goals} goals</small>}
                        </span>
                      </li>
                    )
                  })}
                </ol>
              )}
            </li>
          ))}
        </ol>
      )}
      {head > 0 && <p className="b-head-note">Head start: {head} {head === 1 ? 'stop' : 'stops'} proven before you got here.</p>}
      {/* TRL-03: the cup at the end fills with readiness */}
      <figure className="b-cup">
        <button type="button" className="b-cup-btn" aria-expanded={facts} aria-label={`${goalName()}: ${ready}% ready. ${facts ? 'Hide' : 'Show'} fun facts`} onClick={() => setFacts(!facts)}>
        <svg viewBox="0 0 120 120" width="120" height="120" aria-hidden="true">
          <defs>
            <clipPath id="b-cup-in">
              <path d="M26 30h68l-8 62a10 10 0 0 1-10 9H44a10 10 0 0 1-10-9z" />
            </clipPath>
          </defs>
          <rect className="b-cup-fill" clipPath="url(#b-cup-in)" x="20" width="80" y={30 + 71 * (1 - ready / 100)} height={71 * (ready / 100) + 1} />
          <path className="b-cup-line" d="M26 30h68l-8 62a10 10 0 0 1-10 9H44a10 10 0 0 1-10-9z" />
          <path className="b-cup-line" d="M94 44h6a10 10 0 0 1 0 20h-9" />
        </svg>
        </button>
        <figcaption>
          <b>{goalName()}</b>
          <span>{ready}% ready</span>
          {unread > 0 && <small>{unread} read, not tested</small>}
          {!facts && <small className="b-cup-hint">Tap the cup</small>}
        </figcaption>
        {facts && (
          <ul className="b-facts-list">
            {(FACTS[journey.personaId] ?? []).map((f) => (
              <li key={f.t}>
                {f.t}
                <small>{f.src ? `Source: ${f.src}` : 'Fun fact, unsourced'}</small>
              </li>
            ))}
          </ul>
        )}
        <CupLetter />
      </figure>
      {all.length > 0 && <TrailPast />}
      <ProtoPicker names={VARIANTS} value={variant} onChange={(v: Variant) => setVariant(v)} onReplay={() => setRound((r) => r + 1)} />
    </div>
  )
}
