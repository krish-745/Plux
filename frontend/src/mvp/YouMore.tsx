/**
 * What You adds on /mvp: observations (YOU-03), the proof heatmap (YOU-02) and contest on any card (YOU-04).
 * Observations state behaviour, never a label or a condition (YOU-06), and the student can dismiss or correct each.
 */
import { GlassDialog, GlassDialogClose, GlassDialogContent, GlassDialogDescription, GlassDialogFooter, GlassDialogTitle, GlassSelect, GlassSlideToConfirm, GlassSwitch, GlassTabs, toast } from '@/base/glass'
import { useState, type CSSProperties } from 'react'
import Drift from '@/base/Drift'
import Icon from '@/base/Icon'
import { TransitionGroup } from '@/base/Transition'
import { cx } from '@/base/cx'
import { PROOF_WORD, journey, type Skill } from '@/base/journey'
import { useTrack } from '@/base/store'
import CheckSheet from './CheckSheet'
import { TEST_OUT } from './checks'
import { provenBy, record } from './log'
import { EFFORTS, LANGS, SURE_MIN, SOLO_MIN, beliefs, bySection, editRow, forget, forgetEverything, keepRow, listedModels, memory, reads, settings, soloReady, sureReady, type Belief, type PickUps } from './you'
import VoicePick from './VoicePick'
import { arena } from './arena'
import './screens-a.css'
import { EmptyState } from '@/base/motion/EmptyState'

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
  // a stale or live (non-persona) id has no sample observations: show the empty state instead of crashing
  const list = (OBS[journey.personaId as keyof typeof OBS] ?? []).filter((o) => !gone.includes(o.id))
  return (
    <section data-req="YOU-03">
      <h3>What I’ve noticed</h3>
      {list.length === 0 ? (
        <>
          <Drift id="empty-drift-spark" loop={false} className="empty-drift" />
          <p className="muted">Nothing noticed right now. I’ll only mention a pattern once I’ve seen it a few times.</p>
        </>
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
          {qs && skill.proof !== 'proven' && (
            <button className="mv-link" onClick={() => setTesting(true)}>
              I know this
            </button>
          )}
          <button className="mv-link" onClick={() => setObjecting(true)}>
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

/* =====================================================================================
   PRD v2 You (§3.12, §3.14, 03f §5)
   ===================================================================================== */

/** YOU-10: each card as an object with its proof word, the evidence line and why. "That's wrong" never changes the
 *  belief by itself; it starts a 60-second check, and a pass moves it up (YOU-10). A claim gets one offer (YOU-11). */
export function ThinksYouKnow() {
  useTrack(journey)
  const list = beliefs()
  return (
    <section className="fa-beliefs" aria-labelledby="fa-bel-h" data-req="YOU-10">
      <h3 id="fa-bel-h">What I think you know</h3>
      <p className="fa-sub">Each one says why. Disagree and we check it together, in about a minute.</p>
      {list.length === 0 ? (
        <EmptyState scene="deck" title="No cards yet">Pick a goal and they show up here.</EmptyState>
      ) : (
        <ul className="fa-bel-grid">
          {list.map((b, i) => (
            <BeliefCard key={b.skill.id} b={b} i={i} />
          ))}
        </ul>
      )}
    </section>
  )
}

function BeliefCard({ b, i }: { b: Belief; i: number }) {
  const [checking, setChecking] = useState(false)
  const [said, setSaid] = useState('')
  const qs = TEST_OUT[b.skill.id]
  function dispute() {
    if (qs) setChecking(true)
    else {
      record('objections', `“${b.skill.t}: ${b.word}” is wrong`, 'No quick check for this card yet')
      setSaid('No quick check for this one yet. Noted, and I’ll ask you on the Board.')
    }
  }
  return (
    <li className="fa-bel" data-word={b.word} style={{ '--i': i } as CSSProperties} data-dock-subject={JSON.stringify({ kind: 'card', label: b.skill.t, id: b.skill.id })}>
      <div className="fa-bel-top">
        <b title={b.skill.t}>{b.skill.t}</b>
        <span className="fa-word" data-word={b.word}>
          {b.word}
        </span>
      </div>
      <p className="fa-bel-line">{b.line}</p>
      {b.why && <small className="fa-bel-why">{b.why}</small>}
      <div className="fa-bel-acts">
        {said ? (
          <small className="mv-said" role="status">
            {said}
          </small>
        ) : b.claim && qs ? (
          <button type="button" className="pill small accent" onClick={() => setChecking(true)}>
            60 seconds to prove it?
          </button>
        ) : (
          <button type="button" className="pill small ghosted" onClick={dispute}>
            That’s wrong
          </button>
        )}
      </div>
      {checking && qs && (
        <CheckSheet
          title={`${b.skill.t}, in about a minute`}
          lead={`${qs.length} questions. A pass moves it up. A miss shows exactly what was missed.`}
          questions={qs}
          onDone={(right) => {
            if (right === qs.length) {
              provenBy(b.skill.id, b.skill.t, `Checked when you disputed it: ${right} of ${qs.length}`, 'Your “That’s wrong”')
              setSaid(b.claim ? `Called it. ${right} of ${qs.length}, Proven.` : `${right} of ${qs.length}. Moved up to Proven.`)
            } else {
              record('objections', `“${b.skill.t}: ${b.word}” is wrong`, `Checked: ${right} of ${qs.length}`)
              setSaid(`${right} of ${qs.length}. It stays ${b.word} for now.`)
            }
          }}
          onClose={() => setChecking(false)}
        />
      )}
    </li>
  )
}

/** R-033 and R-127: two small reads, each a ring, each shown only once there's enough data to mean something. */
export function Reads() {
  useTrack(arena)
  const r = reads()
  const sure = sureReady(r)
  const solo = soloReady(r)
  return (
    <div className="fa-reads" data-req="R-033">
      <Ring label="Sure and right" ready={sure} n={r.sure.right} of={r.sure.total} line={sure ? `When you said “got it”, you were right ${r.sure.right} of ${r.sure.total} times.` : `Shows after ${SURE_MIN} answers. ${r.sure.total} so far.`} />
      <Ring label="Solved alone" ready={solo} n={r.solo.alone} of={r.solo.tried} line={solo ? `${r.solo.alone} of ${r.solo.tried} with no hints.` : `Shows after ${SOLO_MIN} tries. ${r.solo.tried} so far.`} />
    </div>
  )
}
function Ring({ label, ready, n, of, line }: { label: string; ready: boolean; n: number; of: number; line: string }) {
  const v = ready && of ? n / of : 0
  return (
    <figure className={cx('fa-ring', { 'is-waiting': !ready })}>
      <svg viewBox="0 0 64 64" aria-hidden="true">
        <circle className="fa-ring-track" cx="32" cy="32" r="27" />
        {ready && <circle className="fa-ring-fill" cx="32" cy="32" r="27" pathLength={1} style={{ '--v': v } as CSSProperties} />}
      </svg>
      <span className="fa-ring-num">{ready ? n : '·'}</span>
      <figcaption>
        <b>{label}</b>
        <small>{line}</small>
      </figcaption>
    </figure>
  )
}

const PICKUPS = (['On', 'Fewer', 'Off'] as PickUps[]).map((p) => ({ value: p, label: p }))

/** Forgetting is confirmed in a toast: the row has gone, so the word can't sit where it was. */
function forgetOne(id: string) {
  forget(id)
  toast('Forgotten', { description: 'Out of every chat, summary and plan.' })
}

/** KNW-33: what Plux keeps about you, by section, each row with where it came from. Forget really forgets (KNW-34). */
export function Memory() {
  useTrack(memory)
  const [editing, setEditing] = useState('')
  const [draft, setDraft] = useState('')
  const [confirm, setConfirm] = useState(false)
  const groups = bySection(memory.rows)
  return (
    <section className="fa-mem" aria-labelledby="fa-mem-h" data-req="KNW-33">
      <div className="fa-mem-head">
        <h3 id="fa-mem-h">What I keep</h3>
        <div className="fa-switches">
          <div className="fa-set">
            <small>Pick-ups</small>
            <GlassTabs aria-label="Pick-ups" size="sm" options={PICKUPS} value={memory.pickUps} onValueChange={(p) => (memory.pickUps = p)} />
          </div>
          <div className="fa-set">
            <GlassSwitch size="sm" label="Memory" checked={!memory.paused} onChange={(on) => (memory.paused = !on)} />
          </div>
        </div>
      </div>
      {memory.paused && <p className="fa-sub">Paused. Nothing new is kept; what’s here stays.</p>}
      {groups.length === 0 ? (
        <EmptyState scene="tray" title="Nothing kept yet">Pin a deadline and I’ll plan around it.</EmptyState>
      ) : (
        <div className="fa-mem-panel">
          {groups.map((g) => (
            <div key={g.section} className="fa-mem-sec">
              <h4>{g.section}</h4>
              <TransitionGroup tag="ul" name="forget">
                {g.rows.map((r) => (
                  <li key={r.id} className={cx('fa-mem-row', { 'is-proposed': r.state === 'proposed' })}>
                    {editing === r.id ? (
                      <form
                        className="know-edit"
                        onSubmit={(e) => {
                          e.preventDefault()
                          editRow(r.id, draft)
                          setEditing('')
                        }}
                      >
                        <input value={draft} onChange={(e) => setDraft(e.target.value)} aria-label={`Edit: ${r.fact}`} autoFocus />
                        <button className="pill small paper">Save</button>
                      </form>
                    ) : (
                      <>
                        <b>{r.fact}</b>
                        <small>{r.state === 'proposed' ? `${r.from}. Keep it? I’ll plan around it.` : r.from}</small>
                        <span className="fa-mem-acts">
                          {r.state === 'proposed' && (
                            <button type="button" className="pill small accent" onClick={() => keepRow(r.id)}>
                              Keep this
                            </button>
                          )}
                          <button type="button" className="pill small ghosted" onClick={() => (setEditing(r.id), setDraft(r.fact))}>
                            <Icon name="pen" size={13} /> Edit
                          </button>
                          <button type="button" className="pill small ghosted" onClick={() => (r.state === 'proposed' ? forget(r.id) : forgetOne(r.id))}>
                            {r.state === 'proposed' ? 'Not now' : 'Forget'}
                          </button>
                        </span>
                      </>
                    )}
                  </li>
                ))}
              </TransitionGroup>
            </div>
          ))}
        </div>
      )}
      {groups.length > 0 && (
        <div className="fa-mem-foot">
          <button type="button" className="fa-link" onClick={() => setConfirm(true)}>
            Forget everything
          </button>
          {/* Can't be undone, so it asks in an alert dialog, and the yes is a hold-and-drag, never a stray tap. */}
          <GlassDialog alert open={confirm} onOpenChange={setConfirm}>
            <GlassDialogContent className="fa-forget-all">
              <GlassDialogTitle>Forget all {memory.rows.length}?</GlassDialogTitle>
              <GlassDialogDescription>Out of every chat, summary and plan. This can’t be undone.</GlassDialogDescription>
              <GlassSlideToConfirm size="sm" className="fa-slide" fillClassName="fa-slide-fill" successLabel="Forgotten" onConfirm={() => (forgetEverything(), new Promise((r) => setTimeout(r, 700))).then(() => (setConfirm(false), toast('Forgotten, all of it', { description: 'Out of every chat, summary and plan.' })))}>
                Slide to forget all
              </GlassSlideToConfirm>
              <GlassDialogFooter>
                <GlassDialogClose>Keep them</GlassDialogClose>
              </GlassDialogFooter>
            </GlassDialogContent>
          </GlassDialog>
        </div>
      )}
    </section>
  )
}

/** R-046, MDL-01 to MDL-04: one control, Quick, Balanced or Deep, with a speed hint and never a price. A model menu
 *  shows only when more than one model is listed. Grading and planning keep their floors, so this shapes chat only. */
export function Settings() {
  useTrack(settings)
  const models = listedModels()
  return (
    <section className="fa-settings" aria-labelledby="fa-set-h" data-req="R-046">
      <h3 id="fa-set-h">How I think</h3>
      <div className="fa-efforts" role="radiogroup" aria-labelledby="fa-set-h">
        {EFFORTS.map((e) => (
          <button key={e.id} type="button" role="radio" aria-checked={settings.effort === e.id} className={cx('fa-effort', { on: settings.effort === e.id })} onClick={() => (settings.effort = e.id)}>
            <b>{e.id}</b>
            <small>{e.line}</small>
            <span className="fa-hint">{e.hint}</span>
          </button>
        ))}
      </div>
      <p className="fa-sub">This changes chat only. Checks, grading and plan changes always get a careful pass.</p>
      {models.length > 1 && (
        <GlassSelect className="fa-model" label="Model" options={models.map((m) => ({ value: m, label: m }))} value={settings.model} onValueChange={(m) => m && (settings.model = m)} />
      )}
      <div className="fa-lang" data-req="LANG-01">
        <h3 id="fa-lang-h">Plux talks in</h3>
        <GlassTabs aria-label="Plux talks in" size="sm" options={LANGS.map((l) => ({ value: l, label: l }))} value={settings.lang} onValueChange={(l) => (settings.lang = l)} />
        <p className="fa-sub">Your Board, cards and checks stay in English, the language your exams are in. Technical words stay English in every language.</p>
      </div>
      <VoicePick />
    </section>
  )
}
