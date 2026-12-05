/** The journey as branches off one line. Grow one, set one aside or cut one, and it tells you what that costs before anything moves. */
import { useState, type CSSProperties } from 'react'
import { BackDrift } from './Drift'
import Icon from './Icon'
import SkillCard, { useCardStyle } from './SkillCard'
import { DeckFace } from '@/mvp/PlainCard'
import { Transition, TransitionGroup } from './Transition'
import { cx } from './cx'
import { activeBranches, evidenceLine, proofLabel, canExtend, extend, impactOf, journey, maths, restore, shelfOf, shelve, shelved, skillsOf, type Branch, type Impact, type Shelf, type Skill } from './journey'
import type { MoodId } from './moods'
import { useTrack } from './store'
import { feel } from './theme'
import { useMvp } from '@/mvp/edition'
import { openSkill } from '@/mvp/holo/skill'
import { boardHref } from '@/live/href'

type Ask = { b: Branch; act: Shelf | 'restore'; impact: Impact }
const MOOD: Record<Skill['proof'], MoodId> = { proven: 'proven', practising: 'listening', fading: 'notYet', new: 'notStarted', claimed: 'sheepish' }
const SHELF_WORD: Record<Shelf, string> = { archived: 'Archived', pruned: 'Cut' }

export default function JourneyTree() {
  useTrack(journey)
  const [ask, setAsk] = useState<Ask | null>(null)
  const [sel, setSel] = useState<Skill | null>(null)
  const [short, setShort] = useState('')
  const mvp = useMvp()
  const cardStyle = useCardStyle()
  const plain = mvp && cardStyle === 'plain'

  function open(s: Skill, e: React.MouseEvent) {
    setAsk(null)
    setShort('')
    /* /mvp: the card itself opens, large and in the light */
    if (mvp) {
      setSel(null)
      feel(MOOD[s.proof], e.currentTarget)
      return openSkill(e.currentTarget, s)
    }
    setSel(sel?.id === s.id ? null : s)
    feel(MOOD[s.proof], e.currentTarget)
  }
  function propose(b: Branch, act: Shelf | 'restore') {
    setSel(null)
    setShort('')
    setAsk({ b, act, impact: impactOf(b, act) })
    feel('replan')
  }
  function confirm() {
    const a = ask
    if (!a) return
    if (a.act === 'restore') restore(a.b)
    else if (a.impact.ok) shelve(a.b, a.act)
    else return propose(a.b, 'archived')
    setAsk(null)
    feel(a.act === 'restore' ? 'right' : 'saved')
  }
  function grow(b: Branch, e: React.MouseEvent) {
    setAsk(null)
    setSel(null)
    const need = (b.more.price ?? 0) - journey.points
    const target = e.currentTarget
    if (extend(b)) {
      setShort('')
      feel('right', target)
    } else {
      setShort(`${b.more.t} needs ${need} more points. Passing a check on a core skill gets you there fastest.`)
      feel('almost', target)
    }
  }

  const away = shelved()
  return (
    <div className="jt">
      <TransitionGroup tag="div" name="jt-row" className="jt-rows">
        {activeBranches().map((b) => (
          <section key={b.id} id={`br-${b.id}`} className="jt-branch">
            <header className="jt-head">
              <h2>{b.t}</h2>
              <small>{b.why}</small>
              {mvp && <BranchMeter b={b} />}
              <span className="jt-acts">
                <button className="jt-act" onClick={() => propose(b, 'archived')}>
                  Archive
                </button>
                <button className="jt-act" onClick={() => propose(b, 'pruned')}>
                  Cut
                </button>
              </span>
            </header>
            <TransitionGroup tag="ol" name="jt-card" className="jt-cards">
              {skillsOf(b).map((s) => (
                <li key={s.id}>
                  <button className={cx('sc-slot', { picked: sel?.id === s.id, 'hc-opener': mvp })} aria-label={`${s.t}: ${proofLabel(s)}. ${evidenceLine(s)}`} onClick={(e) => open(s, e)}>
                    <SkillCard skill={s} />
                  </button>
                  {/* the plain card carries no words, so the board names it underneath (ASCII look only, plaincard.css) */}
                  <span className="jt-cap" aria-hidden="true">
                    <b>{s.t}</b>
                    <small>{s.price && s.proof === 'new' ? 'Locked' : proofLabel(s)}</small>
                  </span>
                </li>
              ))}
              {canExtend(b) && (
                <li key="grow">
                  <button className="jt-grow" aria-label={`Add ${b.more.t} for ${b.more.price} points`} onClick={(e) => grow(b, e)}>
                    {plain ? (
                      /* the card to add is the card itself, locked: its own picture, dashed, faint until you pick it */
                      <span className="mv-cf-fill jt-grow-fill">
                        <DeckFace skill={b.more} proof="new" as="div" />
                      </span>
                    ) : (
                      <BackDrift className="jt-grow-back" />
                    )}
                    <Icon name="plus" bold size={20} />
                    <b>{b.more.t}</b>
                    <small>
                      <Icon name="bolt" bold size={12} />
                      {b.more.price}
                    </small>
                  </button>
                  <span className="jt-cap" aria-hidden="true">
                    <b>{b.more.t}</b>
                    <small>
                      <Icon name="bolt" bold size={11} />
                      {b.more.price} to add
                    </small>
                  </span>
                </li>
              )}
            </TransitionGroup>
          </section>
        ))}
      </TransitionGroup>

      {away.length > 0 && (
        <section className="jt-shelf" aria-label="Set aside">
          {away.map((b) => (
            <button key={b.id} className="chip" onClick={() => propose(b, 'restore')}>
              <Icon name="undo" size={15} />
              {b.t}
              <small>{SHELF_WORD[shelfOf(b)!]}</small>
            </button>
          ))}
        </section>
      )}

      <Transition name="swap-text" mode="out-in">
        {ask ? (
          <aside key={`${ask.b.id}${ask.act}`} className="diff jt-bar">
            <div>
              <b>{ask.impact.title}</b>
              <small>{ask.impact.line}</small>
            </div>
            <button className="pill small ghost-d" onClick={() => setAsk(null)}>
              Keep it
            </button>
            <button className="pill small dark" onClick={confirm}>
              {ask.impact.cta}
            </button>
          </aside>
        ) : sel ? (
          <aside key={sel.id} className="diff jt-bar">
            <div>
              <b>
                {sel.t}: {proofLabel(sel)}
              </b>
              <small>
                {evidenceLine(sel)} {maths(sel)} a check
                {sel.courses.length > 0 && <>. Earned through {sel.courses.map((c) => `${c.code} ${c.t}`).join(', ')}</>}.
              </small>
            </div>
            <a href={boardHref(sel.id)} className="pill small dark">
              {sel.proof === 'fading' ? 'Review' : sel.proof === 'new' ? 'Start' : 'Practise'}
            </a>
          </aside>
        ) : short ? (
          <aside key="short" className="diff jt-bar">
            <div>
              <b>Not enough points yet</b>
              <small>{short}</small>
            </div>
          </aside>
        ) : null}
      </Transition>
    </div>
  )
}

/** /mvp: how far this branch is, as proof pips (one per core or supporting card, filled when proven, half when
 * practising) and the count in words, so a branch reads like a level you're clearing. */
function BranchMeter({ b }: { b: Branch }) {
  const cards = skillsOf(b).filter((s) => s.weight !== 'stretch')
  const done = cards.filter((s) => s.proof === 'proven').length
  return (
    <span className="jt-meter" aria-label={`${done} of ${cards.length} proven`} style={{ '--n': cards.length } as CSSProperties}>
      <span className="jt-pips" aria-hidden="true">
        {cards.map((s) => (
          <i key={s.id} data-p={s.proof} />
        ))}
      </span>
      <small>
        {done}/{cards.length} proven
      </small>
    </span>
  )
}
