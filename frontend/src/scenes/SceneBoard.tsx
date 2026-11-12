/**
 * Plays one scene through the lesson arc (BRD-02 to BRD-08): why, build, rule, your turn, walk it (only if needed),
 * on your own, say it back. Every answer is marked by the component's own code, help is free but lowers the evidence
 * (BRD-15, PRN-06), and the result is written to the card as evidence with its strength.
 */
import { useEffect, useMemo, useRef, useState } from 'react'
import Guide, { type GuideHandle } from '@/base/Guide'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { evidenceFor, meetsBar, record as recordEvidence } from '@/mvp/evidence'
import { add, log, record } from '@/mvp/log'
import { prefs } from '@/mvp/prefs'
import { componentOf, reveal } from './components'
import SceneView from './SceneView'
import type { Loaded } from './source'
import type { Ask, Scene } from './types'
import { gradeSayBack } from './validate'

export type Strength = 'strong' | 'medium' | 'weak'
export interface Evidence { what: string; strength: Strength; right: boolean }
type Stage = 'intro' | 'play' | 'ask' | 'wrong' | 'walk' | 'right' | 'shown' | 'variant-intro' | 'variant' | 'variant-done' | 'sayback' | 'done'

export const ARC = ['Why this matters', 'Build it', 'The rule', 'Your turn', 'Walk it', 'On your own', 'Say it back']
const HINTS = ['A nudge', 'One step', 'Walk me through it'] as const

/** How strong an answer is, from what help it took (BRD-05, BRD-06, BRD-15). */
export function strengthOf(firstTry: boolean, help: number, shown: boolean): Strength {
  if (shown) return 'weak'
  return firstTry && help === 0 ? 'strong' : 'medium'
}
/** The lesson's evidence in the shape the card's record keeps: each step is a different item, and only the unseen
 *  variant counts as done alone. */
export const asRecords = (card: string, ev: Evidence[]) =>
  ev.map((e) => ({ card, what: e.what, strength: e.strength, right: e.right, item: e.what === 'On your own' ? 'variant' : e.what === 'Say it back' ? 'sayback' : 'turn', unseenAlone: e.what === 'On your own' }))
/** What this lesson alone would do to a card with no other evidence (CARD-09: two strong passes, one unseen and alone). */
export function verdict(ev: Evidence[]) {
  const recs = asRecords('x', ev)
  if (meetsBar(recs.map((r) => ({ ...r, day: 0 })))) return 'proven' as const
  return ev.some((e) => e.right && e.strength !== 'weak') ? ('practising' as const) : ('unchanged' as const)
}

export default function SceneBoard({ loaded, onExit }: { loaded: Loaded; onExit: () => void }) {
  const scene: Scene = loaded.scene
  const comp = componentOf<unknown>(scene.kind)
  const guide = useRef<GuideHandle>(null)
  /* The first lesson a student opens says how lessons work, once (Board first run). */
  const [stage, setStage] = useState<Stage>(prefs.seenLesson ? 'play' : 'intro')
  const [beat, setBeat] = useState(0)
  const [paused, setPaused] = useState(false)
  const [line, setLine] = useState(scene.beats[0]!.say)
  const [help, setHelp] = useState(0)
  const [tries, setTries] = useState(0)
  const [miss, setMiss] = useState('')
  const [walked, setWalked] = useState(0)
  const [evidence, setEvidence] = useState<Evidence[]>([])
  const [said, setSaid] = useState('')
  const [graded, setGraded] = useState<ReturnType<typeof gradeSayBack> | null>(null)
  const [flagged, setFlagged] = useState(false)
  const done = useRef(false)
  const controls = useRef<HTMLDivElement>(null)
  /* When the control that had focus goes away (an answered choice, a finished step), hand focus to what comes next
     instead of dropping it back to the top of the page. */
  useEffect(() => {
    if (stage === 'play' || stage === 'intro' || document.activeElement !== document.body) return
    controls.current?.querySelector<HTMLElement>('textarea, button:not(:disabled), a')?.focus({ preventScroll: true })
  }, [stage])

  const variant = stage === 'variant' || stage === 'variant-done' || stage === 'sayback' || stage === 'done'
  const data = variant ? scene.variant.data : scene.data
  const ask: Ask = variant ? scene.variant.ask : scene.beats.find((b) => b.ask)!.ask!
  const parts = useMemo(() => comp.parts(data as never), [comp, data])
  const options = useMemo(() => comp.options(data as never, ask), [comp, data, ask])
  const right = comp.answer(data as never, ask)
  const walk = useMemo(() => comp.walk(data as never, ask), [comp, data, ask])

  /* What's on the board. While the beats play, only what they've drawn. After that, everything except the parts that
     give the answer away, which appear once it's answered. */
  const answered = stage === 'right' || stage === 'shown' || stage === 'variant-done' || stage === 'sayback' || stage === 'done'
  const shown = useMemo(() => {
    if (stage === 'play') return new Set(scene.beats.slice(0, beat + 1).flatMap((b) => b.draw ?? []))
    if (stage === 'intro') return new Set<string>()
    return new Set(parts.filter((p) => p.t !== 'slot' && (answered || !p.secret)).map((p) => p.id))
  }, [stage, scene.beats, beat, parts, answered])
  const marked = new Set(stage === 'play' ? scene.beats[beat]!.mark ?? [] : [])
  const lit = new Set(answered || stage === 'walk' ? comp.shows(data as never, ask).slice(0, stage === 'walk' ? walked + 1 : undefined) : [])
  const asking = stage === 'ask' || stage === 'wrong' || stage === 'walk' || stage === 'variant'
  const slotParts = parts.some((p) => p.t === 'slot')

  /* The beats play themselves, at reading pace, and stop at the student's turn. Pause stops them (WCAG 2.2.2). */
  useEffect(() => {
    if (stage !== 'play' || paused) return
    const b = scene.beats[beat]!
    setLine(b.say)
    guide.current?.bob()
    if (b.ask) {
      const t = window.setTimeout(() => setStage('ask'), 900)
      return () => clearTimeout(t)
    }
    const t = window.setTimeout(() => setBeat((i) => i + 1), 1400 + b.say.length * 42)
    return () => clearTimeout(t)
  }, [stage, beat, paused, scene.beats])

  const chapter = stage === 'intro' ? 0 : stage === 'play' ? Math.min(beat, 2) : stage === 'walk' || stage === 'wrong' ? 4 : variant ? (stage === 'sayback' || stage === 'done' ? 6 : 5) : stage === 'variant-intro' ? 5 : 3

  function keep(e: Evidence) {
    setEvidence((list) => [...list.filter((x) => x.what !== e.what), e])
  }

  function pick(id: string) {
    if (!asking) return
    const ok = id === right
    if (stage === 'variant') {
      keep({ what: 'On your own', strength: ok ? strengthOf(true, 0, false) : 'medium', right: ok })
      setLine(ok ? 'Right, with no help at all. That’s the proof.' : `Not this time. ${comp.why(data as never, ask, id)}`)
      guide.current?.feel(ok ? 'right' : 'notYet')
      setMiss(ok ? '' : comp.why(data as never, ask, id))
      setStage('variant-done')
      return
    }
    setTries((n) => n + 1)
    if (ok) {
      const s = strengthOf(tries === 0, help, false)
      keep({ what: 'Your turn', strength: s, right: true })
      setLine(tries === 0 && help === 0 ? 'First try, no hints. That counts.' : 'That’s it. It counts, a little less because you had help.')
      guide.current?.feel('right')
      setStage('right')
    } else {
      const why = comp.why(data as never, ask, id)
      setMiss(why)
      setLine(why)
      guide.current?.feel('notYet')
      record('memories', `Missed ${scene.title.toLowerCase()}`, why)
      setStage('wrong')
    }
  }

  function hint() {
    const next = Math.min(help + 1, 3)
    setHelp(next)
    if (next === 1) setLine(`Here’s the rule again: ${scene.rule}`)
    if (next === 2) setLine(walk[0]!)
    if (next === 3) {
      setWalked(0)
      setStage('walk')
      setLine(walk[0]!)
    }
  }
  function stepWalk() {
    if (walked + 1 < walk.length) {
      setWalked((w) => w + 1)
      setLine(walk[walked + 1]!)
      guide.current?.bob()
    } else {
      setStage('ask')
      setLine('Your turn again. Pick the spot.')
    }
  }
  function showMe() {
    keep({ what: 'Your turn', strength: 'weak', right: false })
    setLine(`${walk.at(-1)} I showed you this one, so it counts as practice, not proof.`)
    setStage('shown')
  }
  function toVariant() {
    setStage('variant-intro')
    setLine(scene.variant.say)
  }
  function checkSayBack() {
    const g = gradeSayBack(scene, said)
    setGraded(g)
    keep({ what: 'Say it back', strength: 'medium', right: g.met === g.of })
    setLine(g.met === g.of ? 'That’s the idea, in your words.' : 'Close. One part is missing; it’s marked below.')
  }
  const [result, setResult] = useState<{ proof: string; paid: number } | null>(null)
  function finish() {
    if (done.current) return
    done.current = true
    // Each step goes on the card's record; the record, not this lesson, decides the proof state (CARD-09, CARD-11).
    let paid = 0
    for (const r of asRecords(scene.card, evidence)) paid += recordEvidence(r, log.today)
    const after = evidenceFor(scene.card)
    const proven = meetsBar(after)
    if (proven) add({ tier: 1, title: `${scene.title}: proven on the Board`, why: `Two strong passes, one an unseen one done alone.${paid ? ` +${paid} points.` : ''}`, source: 'The Board', state: 'applied' })
    setResult({ proof: proven ? 'proven' : evidence.some((e) => e.right && e.strength !== 'weak') ? 'practising' : 'unchanged', paid })
    setStage('done')
  }

  const ev = (s: Strength) => ({ strong: 'Strong', medium: 'Medium', weak: 'Weak' })[s]

  return (
    <main className="learn sb">
      <div className="stage">
        <header className="sb-top">
          <button className="pill small" onClick={onExit}>
            <Icon name="exit" size={16} /> All lessons
          </button>
          <ol className="sb-arc" aria-label="Lesson chapters">
            {ARC.map((c, i) => (
              <li key={c} className={cx({ on: i === chapter, past: i < chapter })} aria-current={i === chapter ? 'step' : undefined} title={c}>
                <i aria-hidden="true">{i + 1}</i>
                <span className={i === chapter ? undefined : 'sr-only'}>{c}</span>
              </li>
            ))}
          </ol>
          <span className="sb-origin" title={loaded.origin === 'stock' ? 'Written and checked ahead of time, because no live lesson is connected yet' : 'Written for you just now, then checked in code'}>
            {loaded.origin === 'stock' ? 'Checked lesson' : 'Written for you'}
          </span>
        </header>

        <section className="sb-body">
          <div className="sb-head">
            <small>{comp.name}</small>
            <h1>{variant ? scene.variant.ask.prompt : scene.title}</h1>
          </div>

          {stage === 'intro' ? (
            <section className="sb-first" aria-labelledby="sb-first-h">
              <h2 id="sb-first-h">How a lesson works</h2>
              <ol>
                <li><b>I show it.</b> A minute or two on the board, at your pace. Pause any time.</li>
                <li><b>You try.</b> Hints and a walk-through are always there. Using them is fine; it just counts a little less.</li>
                <li><b>One on your own.</b> A new one, no help. Get that right and the card is proven.</li>
              </ol>
              <p className="sb-seam">
                {loaded.origin === 'stock'
                  ? 'This lesson was written and checked ahead of time. Lessons written live for you, from your goal and your mistakes, aren’t connected yet; when they are, they’ll appear here and pass the same checks.'
                  : 'This lesson was written for you just now, then checked in code before you saw it.'}
              </p>
              <button className="pill accent" onClick={() => ((prefs.seenLesson = true), setStage('play'))}>
                Start the lesson
              </button>
            </section>
          ) : (
          <div className={cx('sb-frame', { asking })}>
            <SceneView
              parts={parts}
              shown={shown}
              marked={marked}
              lit={lit}
              slots={asking && slotParts ? options : []}
              onSlot={pick}
              labels={reveal(scene.kind, data, ask, answered)}
              title={`${comp.name}: ${scene.title}`}
            />
          </div>
          )}

          <div className="sb-voice">
            <Guide ref={guide} size={72} mood={asking ? 'asking' : 'rest'} tone="Moon" />
            <p className="sb-line" role="status" aria-live="polite">{line}</p>
          </div>

          <div className="sb-controls" ref={controls}>
            {stage === 'play' && (
              <div className="sb-row">
                <button className="pill small" onClick={() => setPaused((p) => !p)} aria-pressed={paused}>
                  <Icon name={paused ? 'play' : 'pause'} size={16} /> {paused ? 'Play' : 'Pause'}
                </button>
                <button className="pill small" onClick={() => (scene.beats[beat]!.ask ? setStage('ask') : setBeat((b) => b + 1))}>
                  Next <Icon name="chevron" size={16} className="sb-right" />
                </button>
              </div>
            )}

            {asking && (
              <>
                <p className="sb-prompt">{ask.prompt}</p>
                <div className="sb-options" role="group" aria-label="Your answer">
                  {options.map((o) => (
                    <button key={o.id} className="sb-opt" onClick={() => pick(o.id)}>
                      {o.label}
                    </button>
                  ))}
                </div>
                {stage !== 'variant' && (
                  <div className="sb-help" aria-label="Help">
                    {stage === 'walk' ? (
                      <button className="pill small" onClick={stepWalk}>
                        {walked + 1 < walk.length ? 'Next step' : 'Try it now'}
                      </button>
                    ) : (
                      help < 3 && (
                        <button className="pill small mv-quiet" onClick={hint}>
                          {HINTS[help]}
                        </button>
                      )
                    )}
                    <button className="sb-link" onClick={showMe}>
                      Just show me
                    </button>
                    {help > 0 && <small className="sb-cost">Help used: this counts as medium evidence</small>}
                  </div>
                )}
                {stage === 'variant' && <small className="sb-cost">No hints on this one. That’s what makes it proof.</small>}
              </>
            )}

            {stage === 'walk' && (
              <ol className="sb-walk">
                {walk.slice(0, walked + 1).map((w) => (
                  <li key={w}>{w}</li>
                ))}
              </ol>
            )}

            {(stage === 'right' || stage === 'shown') && (
              <button className="pill accent" onClick={toVariant}>
                One more, on your own <Icon name="arrow" size={18} />
              </button>
            )}
            {stage === 'variant-intro' && (
              <button className="pill accent" onClick={() => (setStage('variant'), setLine(scene.variant.ask.prompt))}>
                Show me the new one
              </button>
            )}
            {stage === 'variant-done' && (
              <button className="pill accent" onClick={() => (setStage('sayback'), setLine(scene.sayBack.prompt))}>
                Last bit: say it back
              </button>
            )}

            {stage === 'sayback' && (
              <form className="sb-say" onSubmit={(e) => (e.preventDefault(), graded ? finish() : checkSayBack())}>
                <label htmlFor="sb-said">{scene.sayBack.prompt}</label>
                <textarea id="sb-said" rows={2} value={said} onChange={(e) => (setSaid(e.target.value), setGraded(null))} placeholder="e.g. one plain sentence, in your words" />
                {graded && (
                  <ul className="sb-check">
                    {graded.items.map((it) => (
                      <li key={it.id} className={cx({ met: it.met })}>
                        <Icon name={it.met ? 'check' : 'close'} size={14} /> {it.label}
                      </li>
                    ))}
                  </ul>
                )}
                <div className="sb-row">
                  <button className="pill accent" type="submit" disabled={!said.trim()}>
                    {graded ? 'Finish the lesson' : 'Check my answer'}
                  </button>
                  {!graded && (
                    <button type="button" className="sb-link" onClick={finish}>
                      Skip
                    </button>
                  )}
                </div>
              </form>
            )}

            {stage === 'done' && (
              <section className="sb-done" aria-label="What this lesson recorded">
                <h2>{result?.proof === 'proven' ? 'Proven. The card moved.' : result?.proof === 'practising' ? 'Practising. One more clean pass proves it.' : 'Not yet. Nothing lost.'}</h2>
                {!!result?.paid && <p className="sb-paid">+{result.paid} points: full for strong, half for medium, none for shown answers.</p>}
                <ul>
                  {evidence.map((e) => (
                    <li key={e.what}>
                      <span>{e.what}</span>
                      <b className={cx('sb-ev', e.strength)}>{e.right ? ev(e.strength) : 'Practice'}</b>
                    </li>
                  ))}
                </ul>
                <div className="sb-row">
                  <button className="pill accent" onClick={onExit}>
                    Back to lessons
                  </button>
                  <button
                    className="sb-link"
                    disabled={flagged}
                    onClick={() => {
                      record('flags', `Lesson: ${scene.title}`, 'Flagged from the end of the lesson')
                      setFlagged(true)
                    }}
                  >
                    {flagged ? 'Flagged for review' : 'Something was wrong here'}
                  </button>
                </div>
              </section>
            )}
          </div>
          {miss && stage === 'variant-done' && <p className="sb-miss">{miss}</p>}
        </section>
      </div>
    </main>
  )
}
