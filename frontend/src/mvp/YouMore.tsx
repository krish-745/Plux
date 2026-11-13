/**
 * What You adds on /mvp: observations (YOU-03), the proof heatmap (YOU-02) and contest on any card (YOU-04).
 * Observations state behaviour, never a label or a condition (YOU-06), and the student can dismiss or correct each.
 */
import { useState, type CSSProperties } from 'react'
import Icon from '@/base/Icon'
import { TransitionGroup } from '@/base/Transition'
import { cx } from '@/base/cx'
import { PROOF_WORD, journey, type Skill } from '@/base/journey'
import { useTrack } from '@/base/store'
import CheckSheet from './CheckSheet'
import { TEST_OUT } from './checks'
import { provenBy, record } from './log'

/** Where each row on "What I know about you" came from, and how sure Funda is of it (YOU-01). */
export const SOURCES: Record<string, { src: string; str: 'Strong' | 'Medium' | 'Weak' }> = {
  Goal: { src: 'You said, 3 Nov', str: 'Strong' },
  Why: { src: 'You said in onboarding', str: 'Strong' },
  'Best time': { src: 'From 14 sessions', str: 'Medium' },
  'Watch out for': { src: 'From 6 checks', str: 'Medium' }
}

const OBS = {
  sde: [
    { id: 'o1', t: 'You’ve skipped the last three Graphs sessions.', from: 'From your last 3 plans' },
    { id: 'o2', t: 'You ask for the walk-through before trying on tree problems.', from: 'From 5 Board sessions' },
    { id: 'o3', t: 'You get more right before 9 pm: 8 in 10, against 5 in 10 later.', from: 'From 40 answers' }
  ],
  pm: [
    { id: 'o1', t: 'You’ve moved the interview step three times this week.', from: 'From your last 3 plans' },
    { id: 'o2', t: 'You reach for signups when a question asks about retention.', from: 'From 3 checks' },
    { id: 'o3', t: 'You finish more sessions on weekday mornings.', from: 'From 18 sessions' }
  ]
}

export function Observations() {
  useTrack(journey)
  const [gone, setGone] = useState<string[]>([])
  const [fixing, setFixing] = useState('')
  const [draft, setDraft] = useState('')
  const [fixed, setFixed] = useState<Record<string, string>>({})
  const list = OBS[journey.personaId].filter((o) => !gone.includes(o.id))
  return (
    <section data-req="YOU-03">
      {/* Y3: the tab already says this; the heading stays for screen readers only. */}
      <h3 className="mv-sr">What I’ve noticed</h3>
      {list.length === 0 ? (
        <p className="muted">Nothing noticed right now. I’ll only mention a pattern once I’ve seen it a few times.</p>
      ) : (
        <TransitionGroup tag="ul" name="forget" className="knows mv-obs">
          {list.map((o) => (
            <li key={o.id}>
              <span className="know-i">
                <Icon name="spark" size={18} />
              </span>
              <small>{fixed[o.id] ? 'You corrected this' : o.from}</small>
              {fixing === o.id ? (
                <form
                  className="know-edit"
                  onSubmit={(e) => {
                    e.preventDefault()
                    if (draft.trim()) {
                      setFixed((f) => ({ ...f, [o.id]: draft.trim() }))
                      record('corrections', draft.trim(), `Your correction to “${o.t}”`)
                    }
                    setFixing('')
                  }}
                >
                  <input value={draft} onChange={(e) => setDraft(e.target.value)} placeholder="What’s actually going on?" aria-label="Correct this" autoFocus />
                  <button className="pill small paper">Save</button>
                </form>
              ) : (
                <>
                  <b>{fixed[o.id] ?? o.t}</b>
                  <span className="know-acts">
                    <button className="pill small ghosted" onClick={() => (setFixing(o.id), setDraft(''))}>
                      <Icon name="pen" size={13} /> Correct
                    </button>
                    <button className="pill small ghosted" onClick={() => setGone((g) => [...g, o.id])}>
                      Dismiss
                    </button>
                  </span>
                </>
              )}
            </li>
          ))}
        </TransitionGroup>
      )}
    </section>
  )
}

/** YOU-02: proof by day, the last twelve weeks. Sample data, fixed so it reads the same every time. */
export function Heatmap() {
  const days = Array.from({ length: 84 }, (_, i) => {
    const v = (i * 37 + (i % 7) * 11) % 10
    return i > 78 ? 2 : v < 4 ? 0 : v < 7 ? 1 : v < 9 ? 2 : 3
  })
  const proved = days.filter((d) => d > 0).length
  return (
    <figure className="mv-heat" data-req="YOU-02" aria-label={`Proof by day: something proven on ${proved} of the last 84 days`}>
      <div className="mv-heat-grid">
        {days.map((d, i) => (
          <i key={i} data-v={d} style={{ '--i': i } as CSSProperties} />
        ))}
      </div>
      <figcaption>
        Proof by day, last 12 weeks. Something proven on {proved} of 84 days. <span className="mv-key">Less <i data-v="0" /><i data-v="1" /><i data-v="2" /><i data-v="3" /> More</span>
      </figcaption>
    </figure>
  )
}

/** YOU-04: on any card, "I know this" offers a three-question test-out and "This is wrong" records the objection. */
export function Contest({ skill }: { skill: Skill }) {
  const [testing, setTesting] = useState(false)
  const [objecting, setObjecting] = useState(false)
  const [said, setSaid] = useState('')
  const [draft, setDraft] = useState('')
  const qs = TEST_OUT[skill.id]
  return (
    <div className="mv-contest" data-req="YOU-04">
      {said ? (
        <small className="mv-said">{said}</small>
      ) : objecting ? (
        <form
          className="know-edit"
          onSubmit={(e) => {
            e.preventDefault()
            record('objections', `“${skill.t}: ${PROOF_WORD[skill.proof]}” is wrong`, draft.trim() || 'No reason given')
            setSaid('Objection noted. I’ll look again.')
            setObjecting(false)
          }}
        >
          <input value={draft} onChange={(e) => setDraft(e.target.value)} placeholder="What’s wrong?" aria-label={`What’s wrong about ${skill.t}?`} autoFocus />
          <button className="pill small paper">Send</button>
        </form>
      ) : (
        <span className={cx('mv-contest-acts')}>
          {/* Y4: real buttons, not underlined text. */}
          {qs && skill.proof !== 'proven' && (
            <button className="pill small mv-c-know" onClick={() => setTesting(true)}>
              I know this
            </button>
          )}
          <button className="pill small ghosted mv-c-wrong" onClick={() => setObjecting(true)}>
            This is wrong
          </button>
        </span>
      )}
      {testing && qs && (
        <CheckSheet
          title={`Prove ${skill.t} in one sitting`}
          lead="Three questions, each harder than the last. Get all three and the card is yours, and its lessons come out of your plan."
          questions={qs}
          onDone={(right) => {
            if (right === qs.length) {
              provenBy(skill.id, skill.t, `Tested out: ${right} of ${qs.length}`)
              setSaid('Tested out. Proven.')
            } else setSaid(`${right} of ${qs.length} on the test-out. Still in your plan.`)
          }}
          onClose={() => setTesting(false)}
        />
      )}
    </div>
  )
}
