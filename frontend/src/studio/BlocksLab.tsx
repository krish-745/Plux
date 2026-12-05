'use client'
/*
 * Building blocks: the motion parts every screen builds on, shown live. Counting numbers, a dealt row and empty
 * states. Arena and Notebook are still moving in the wires, so these are the parts their pages will be made of,
 * not the pages.
 */
import { useEffect, useState } from 'react'
import { RollingNumber } from '@/base/motion/RollingNumber'
import { Deal } from '@/base/motion/Deal'
import { EmptyState, type Scene } from '@/base/motion/EmptyState'
import { ScenarioCard, TurnCount, PastResults, clock } from '@/base/ds/Arena'

const ROLES = [
  { glyph: 'T', kind: 'interviewer' as const, title: 'Technical round', who: 'Backend interviewer, mid-size product company', brief: 'Five questions on backend design. It asks follow-ups and won\u2019t help you.', chips: ['5 questions', '15 min'] },
  { glyph: 'P', kind: 'prof' as const, title: 'Meet a professor', who: 'Runs a systems lab; you want a summer project', brief: 'Ask for a summer project. It wants to know what you\u2019ve built.', chips: ['12 turns', '15 min'] },
  { glyph: '₹', kind: 'investor' as const, title: 'Seed pitch', who: 'An angel who has heard 40 pitches this month', brief: 'Two minutes to pitch, then questions on the numbers.', chips: ['12 turns', '10 min'] }
]

const SCENES: { scene: Scene; title: string; line: string; act?: string }[] = [
  { scene: 'tray', title: 'Nothing saved yet', line: 'Save a line from any lesson and it files itself here.', act: 'Open a lesson' },
  { scene: 'deck', title: 'Nothing due today', line: 'A new card starts the deck.', act: 'Start a card' },
  { scene: 'trail', title: 'No stops yet', line: 'Pick a goal and the trail draws itself.', act: 'Pick a goal' },
  { scene: 'list', title: 'No to-dos right now', line: 'When one fits your plan, it shows up here.' },
  { scene: 'search', title: 'No match', line: 'No item matches both filters. Loosen one.' },
  { scene: 'lock', title: 'Closed during the check', line: 'Your notes open again when it ends.' },
  { scene: 'results', title: 'No results yet', line: 'Your first mock lands here with its feedback.', act: 'Start a mock' },
  { scene: 'offline', title: 'Couldn’t reach the server', line: 'Nothing is lost. Try again in a moment.', act: 'Try again' },
  { scene: 'clear', title: 'All seen', line: 'When Plux moves something in your plan, it shows up here first.' }
]

function Numbers() {
  const [n, setN] = useState(37)
  const [pts, setPts] = useState(1290)
  const [left, setLeft] = useState(75)
  const [run, setRun] = useState(true)
  useEffect(() => {
    if (!run) return
    const t = setInterval(() => setLeft((l) => (l <= 0 ? 75 : l - 1)), 1000)
    return () => clearInterval(t)
  }, [run])
  return (
    <div className="bl-nums">
      <figure className="bl-num">
        <span className="bl-big">
          <RollingNumber value={n} />
        </span>
        <figcaption>Streak</figcaption>
        <div className="bl-btns">
          <button type="button" className="pill small" onClick={() => setN((x) => Math.max(0, x - 1))}>
            −1
          </button>
          <button type="button" className="pill small" onClick={() => setN((x) => x + 1)}>
            +1
          </button>
        </div>
      </figure>
      <figure className="bl-num">
        <span className="bl-big">
          <RollingNumber value={pts.toLocaleString('en-IN')} label={`${pts} points`} />
        </span>
        <figcaption>Points, carrying</figcaption>
        <div className="bl-btns">
          <button type="button" className="pill small" onClick={() => setPts((x) => x + 37)}>
            +37
          </button>
          <button type="button" className="pill small" onClick={() => setPts((x) => x + 712)}>
            +712
          </button>
        </div>
      </figure>
      <figure className="bl-num">
        <span className="bl-big">
          <RollingNumber value={clock(left)} />
        </span>
        <figcaption>Timer, counting down</figcaption>
        <div className="bl-btns">
          <button type="button" className="pill small" onClick={() => setRun((r) => !r)}>
            {run ? 'Pause' : 'Run'}
          </button>
        </div>
      </figure>
    </div>
  )
}

function Dealt() {
  const [round, setRound] = useState(0)
  return (
    <>
      <Deal deal={round} from="left" className="bl-deal">
        {ROLES.map((r, i) => (
          <ScenarioCard key={r.title} role={r} brief={r.brief} chips={r.chips} primary={i === 0} />
        ))}
      </Deal>
      <button type="button" className="pill small" onClick={() => setRound((r) => r + 1)}>
        Deal again
      </button>
    </>
  )
}

function Meters() {
  const [k, setK] = useState(0)
  return (
    <div className="bl-meters" key={k}>
      <TurnCount used={9} />
      <PastResults results={[{ title: 'Campus interview', when: 'Yesterday', state: 'done', level: 3, agreed: '3 of 4 agreed' }]} />
      <button type="button" className="pill small" onClick={() => setK((x) => x + 1)}>
        Show again
      </button>
    </div>
  )
}

export default function BlocksLab() {
  const [again, setAgain] = useState(0)
  return (
    <>
      <section className="ds-sec bl-sec">
        <h2>Building blocks · numbers</h2>
        <p className="st-note">
          A number counts the way a phone rolls one: each digit is a reel that turns to its new place. Going up turns it up and carries (39 to 40 rolls the 9 through to 0); a timer turns down. Only the digits that change move, each a beat behind the one on its right.
        </p>
        <Numbers />
      </section>

      <section className="ds-sec bl-sec">
        <h2>Building blocks · dealing</h2>
        <p className="st-note">A row of cards is dealt from one deck: each card leaves the deck turned a little, slides to its place and squares up. The hand speeds up as it goes, and the whole deal lands inside half a second. For a row that arrives, not for every render.</p>
        <Dealt />
      </section>

      <section className="ds-sec bl-sec">
        <h2>Building blocks · meters</h2>
        <p className="st-note">Dashes fill one after another as they appear, so a score reads as counted, not printed.</p>
        <Meters />
      </section>

      <section className="ds-sec bl-sec">
        <h2>Building blocks · empty states</h2>
        <p className="st-note">One drawn object that says what will arrive, one title, one line on how it fills, one action at most. Each puts itself together once as it appears; hover it for a small gesture. Inline ones sit inside a list or a tile.</p>
        <button type="button" className="pill small" onClick={() => setAgain((a) => a + 1)}>
          Play entrances
        </button>
        <div className="bl-empties" key={again}>
          {SCENES.map((s) => (
            <figure key={s.scene} className="bl-empty">
              <EmptyState scene={s.scene} title={s.title} action={s.act && <button type="button" className="pill small">{s.act}</button>}>
                {s.line}
              </EmptyState>
              <figcaption>{s.scene}</figcaption>
            </figure>
          ))}
          <figure className="bl-empty is-wide">
            <EmptyState scene="trail" size="inline">No cards in this stretch yet.</EmptyState>
            <EmptyState scene="tray" size="inline">Nothing changed today. Anything Plux moves shows up here, with Undo.</EmptyState>
            <figcaption>inline</figcaption>
          </figure>
        </div>
      </section>
    </>
  )
}
