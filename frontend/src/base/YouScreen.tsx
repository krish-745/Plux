/** You: your own professor, and everything it knows about you. */
import { useEffect, useRef, useState, type CSSProperties } from 'react'
import Guide, { type GuideHandle } from './Guide'
import Icon from './Icon'
import Tabs from './Tabs'
import TiltCard from './TiltCard'
import { TransitionGroup } from './Transition'
import { cx } from './cx'
import { PROOF_WORD, activeSkills, journey, persona } from './journey'
import { reveal } from './reveal'
import { useTrack } from './store'
import { COLOURS, setAccent, theme } from './theme'
import { useMvp } from '@/mvp/edition'
import VoicePick from '@/mvp/VoicePick'
import { Contest, Heatmap, Observations, SOURCES } from '@/mvp/YouMore'

type Know = { k: string; v: string; i: string; c: string }
const knowsFor = (): Know[] => {
  const sde = journey.personaId === 'sde'
  return [
    { k: 'Goal', v: persona().aim, i: 'flag', c: 'blue' },
    { k: 'Why', v: sde ? '“I want to build the thing, not support it.”' : '“I want to find out if people actually want this.”', i: 'spark', c: 'lav' },
    { k: 'Best time', v: 'After class, around 20 minutes', i: 'clock', c: 'pis' },
    { k: 'Watch out for', v: sde ? 'Turns left too early in tree problems' : 'Asks questions that lead the witness', i: 'map', c: 'mar' }
  ]
}
const BAR = { proven: 0.92, fading: 0.55, practising: 0.42, claimed: 0.12, new: 0 }

export default function YouScreen() {
  useTrack(journey, theme)
  const mvp = useMvp()
  const [knows, setKnows] = useState(knowsFor)
  /* /mvp: one question per view, like the Board. What I know is first because it's what the student can correct. */
  const [part, setPart] = useState<'know' | 'proof' | 'noticed' | 'sound'>('know')
  const show = (k: typeof part) => !mvp || part === k
  const key = `${journey.personaId}|${persona().aim}`
  const seen = useRef(key)
  useEffect(() => {
    if (seen.current === key) return
    seen.current = key
    setKnows(knowsFor())
  }, [key])
  const proof = activeSkills()
    .filter((s) => s.proof !== 'new')
    .slice(0, 5)
    .map((s) => ({ t: s.t, s: PROOF_WORD[s.proof], v: BAR[s.proof], skill: s }))
  const guide = useRef<GuideHandle>(null)
  const [editing, setEditing] = useState('')
  const [draft, setDraft] = useState('')

  function edit(k: string, v: string) {
    setEditing(k)
    setDraft(v)
    guide.current?.settle('listening')
  }
  function save(i: number) {
    if (draft.trim()) setKnows((list) => list.map((n, j) => (j === i ? { ...n, v: draft.trim() } : n)))
    setEditing('')
    guide.current?.settle(null)
    guide.current?.feel('saved')
  }
  /* Y2 on /mvp: Remove leaves an Undo in the row's place until the next remove. */
  const [removed, setRemoved] = useState<{ n: Know; at: number } | null>(null)
  function forget(i: number) {
    if (mvp) setRemoved({ n: knows[i]!, at: i })
    setKnows((list) => list.filter((_, j) => j !== i))
    guide.current?.feel('forgot')
  }
  function unforget() {
    if (!removed) return
    setKnows((list) => [...list.slice(0, removed.at), removed.n, ...list.slice(removed.at)])
    setRemoved(null)
    guide.current?.feel('saved')
  }
  type Row = Know | { undo: Know }
  const rows: Row[] = removed && mvp ? [...knows.slice(0, removed.at), { undo: removed.n }, ...knows.slice(removed.at)] : knows
  function colour(id: string) {
    setAccent(id)
    guide.current?.react('cheer')
  }

  return (
    <main className={cx('scene you', { mv: mvp })}>
      <aside className="you-left">
        <TiltCard width={320} height={400} corner={28}>
          <div className="me">
            <h4>
              Riya’s
              <br />
              Funda
            </h4>
            <small>{persona().aim}</small>
            <div className="me-disc">
              <Guide ref={guide} size={168} tone="Moon" />
            </div>
          </div>
        </TiltCard>
        <div className="swatches" role="radiogroup" aria-label="Your colour">
          {COLOURS().map((c) => (
            <button key={c.id} className={cx('swatch', { on: theme.accentId === c.id })} role="radio" aria-checked={theme.accentId === c.id} aria-label={c.label} style={{ background: c.dot }} onClick={() => colour(c.id)} />
          ))}
        </div>
      </aside>

      <section className="you-right">
        <div ref={reveal} className="t-stagger">
          <h1 className="t-stagger-line t-stagger-line--1">What I know about you</h1>
          <p className="lead t-stagger-line t-stagger-line--2">Everything here shapes your plan. Change or remove anything.</p>
        </div>
        {mvp && (
          <div className="mv-you-nav">
            <Tabs
              label="About you"
              options={[
                { id: 'know', label: 'What I know' },
                { id: 'proof', label: 'Your proof' },
                { id: 'noticed', label: 'What I’ve noticed' },
                { id: 'sound', label: 'How I sound' }
              ]}
              value={part}
              quiet
              onChange={(v) => setPart(v as typeof part)}
            />
          </div>
        )}
        {show('know') && (
        <TransitionGroup tag="ul" name="forget" className={cx('knows', { 'mv-beliefs': mvp })}>
          {rows.map((r) => {
            if ('undo' in r)
              return (
                <li key={`undo-${r.undo.k}`} className="mv-b-undo" role="status">
                  <span>
                    Removed <b>{r.undo.k}</b>. It no longer shapes your plan.
                  </span>
                  <button className="pill small ghosted" onClick={unforget}>
                    <Icon name="undo" size={13} /> Undo
                  </button>
                </li>
              )
            const n = r
            const i = knows.indexOf(n)
            return (
            <li key={n.k} className={n.c}>
              <span className="know-i">
                <Icon name={n.i} size={18} />
              </span>
              <small>{n.k}</small>
              {editing === n.k ? (
                <form
                  className="know-edit"
                  onSubmit={(e) => {
                    e.preventDefault()
                    save(i)
                  }}
                >
                  <input value={draft} onChange={(e) => setDraft(e.target.value)} aria-label={n.k} autoFocus />
                  <button className="pill small paper">Save</button>
                </form>
              ) : (
                <>
                  {mvp ? (
                    /* Y1: the belief and where it came from on one line. */
                    <p className="mv-b-v">
                      <b>{n.v}</b>
                      {SOURCES[n.k] && (
                        <small className="mv-src-line" data-req="YOU-01">
                          {SOURCES[n.k]!.src} · <i data-str={SOURCES[n.k]!.str}>{SOURCES[n.k]!.str}</i>
                        </small>
                      )}
                    </p>
                  ) : (
                    <b>{n.v}</b>
                  )}
                  <span className="know-acts">
                    <button className={cx('pill small ghosted', { 'mv-b-edit': mvp })} aria-label={mvp ? `Edit ${n.k}` : undefined} onClick={() => edit(n.k, n.v)}>
                      <Icon name="pen" size={13} /> Edit
                    </button>
                    <button className={cx('pill small ghosted', { 'mv-b-remove': mvp })} aria-label={mvp ? `Remove ${n.k}` : undefined} onPointerEnter={() => guide.current?.feel('forgetting')} onClick={() => forget(i)}>
                      {mvp ? 'Remove' : 'Forget'}
                    </button>
                  </span>
                </>
              )}
            </li>
            )
          })}
        </TransitionGroup>
        )}

        {mvp && part === 'noticed' && <Observations />}

        {show('proof') && (
        <>
        <h3 className={cx({ 'mv-sr': mvp })}>Proof so far</h3>
        {mvp && <Heatmap />}
        <div className={cx('proof', { 'mv-proof': mvp })}>
          {proof.map((p, i) => (
            <div key={p.t} className="proof-item">
              <b>{p.t}</b>
              <i>
                <u style={{ '--v': p.v, '--d': `${500 + i * 90}ms` } as CSSProperties} />
              </i>
              <small>{p.s}</small>
              {mvp && <Contest skill={p.skill} />}
            </div>
          ))}
        </div>
        </>
        )}
        {mvp && part === 'sound' && <VoicePick />}
      </section>
    </main>
  )
}
