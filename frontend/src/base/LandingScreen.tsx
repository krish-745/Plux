import { useEffect, useState } from 'react'
import CardStack from './CardStack'
import Dim from './Dim'
import Face from './Face'
import Guide from './Guide'
import Icon from './Icon'
import Logo from './Logo'
import Sky from './Sky'
import Stream from './Stream'
import { cx } from './cx'
import type { MoodId } from './moods'
import { reveal } from './reveal'
import { useMvp } from '@/mvp/edition'

/* The hero is a real exchange: the board and the professor's face move with each line. */
const SCRIPT: { line: string; mood: MoodId; at: number }[] = [
  { line: 'Binary search trees today.', mood: 'listening', at: 900 },
  { line: 'Where does 7 go?', mood: 'asking', at: 2600 },
  { line: 'Not yet. At 3 you turned left.', mood: 'notYet', at: 5200 },
  { line: 'Walk it down with me.', mood: 'listening', at: 7600 },
  { line: 'There. Bigger than 6, so right of it.', mood: 'right', at: 10000 }
]
const NODES = [
  { x: 150, y: 30, t: '8' },
  { x: 80, y: 90, t: '3' },
  { x: 220, y: 90, t: '10' },
  { x: 40, y: 150, t: '1' },
  { x: 120, y: 150, t: '6' }
]

/* One professor, many faces. Each is a moment in the product, never decoration. */
const MOMENTS: { t: string; s: string; mood: MoodId; say: string }[] = [
  { t: 'You open a new board', s: 'Nothing on it yet', mood: 'newBoard', say: 'Blank board. What are we working out?' },
  { t: 'It’s building your lesson', s: 'Every step is named', mood: 'thinking', say: 'Pulling this week’s past papers.' },
  { t: 'You’re talking', s: 'Interrupt it any time', mood: 'listening', say: 'Go on, I’m listening.' },
  { t: 'Your answer’s off', s: 'It finds where you turned', mood: 'notYet', say: 'Not yet. Show me what you did at 3.' },
  { t: 'You got it first try', s: 'That counts for more', mood: 'firstTry', say: 'First try. Okay, show-off.' },
  { t: 'An exam is close', s: 'The plan moves before you panic', mood: 'deadline', say: 'OS in 19 days. I’ve started saving time.' },
  { t: 'Your plan changed', s: 'It says what, why and how to undo it', mood: 'note', say: 'I moved Databases up. Undo if you’d rather not.' },
  { t: 'You’ve really got it', s: 'Proven means shown, not clicked', mood: 'proven', say: 'That one’s proven. I saw you do it.' },
  { t: 'It’s late', s: 'Short sets before bed', mood: 'tonight', say: 'Six cards, then sleep.' },
  { t: 'You delete a memory', s: 'It’s your record', mood: 'forgot', say: 'Gone. I’ve forgotten it.' }
]
const FAQ: { q: string; a: string; mood: MoodId }[] = [
  { q: 'Is it another chatbot?', mood: 'recheck', a: 'No. It teaches on a board, asks you to work things out, and checks that you did before it counts anything as learned.' },
  { q: 'What happens when I fall behind?', mood: 'replan', a: 'The plan changes, and it tells you what changed and why. You can undo any of it.' },
  { q: 'Can I see what it knows about me?', mood: 'sheepish', a: 'Yes. Everything sits on one page, where you can edit or delete it.' }
]
const YOURS = [
  { n: 'Asha’s', line: 'GATE in 140 days, graphs first', c: 'lav', art: 'chart' },
  { n: 'Dev’s', line: 'Analyst roles, SQL before cases', c: 'ink', art: 'code' },
  { n: 'Meher’s', line: 'UPSC, forty minutes a night', c: 'mar', art: 'pillar' },
  { n: 'Yours?', line: 'Tell it your goal', c: 'pis', art: 'sprout' }
]
const CHANGES: { t: string; s: string; mood: MoodId }[] = [
  { t: 'I moved Databases up to Sem 5', s: 'You said backend, so it comes before electives.', mood: 'replan' },
  { t: 'Trees are back on Thursday', s: 'You needed a walk-through on Tuesday.', mood: 'note' },
  { t: 'OS mid-sem is in 19 days', s: 'I’ve started saving time for it.', mood: 'deadline' }
]

/* /mvp: the loop in three steps, each a real moment from the product, instead of five long sections. */
const LOOP: { n: string; t: string; s: string; mood: MoodId }[] = [
  { n: '1', t: 'One next step', s: 'For the time you have, with the reason it was chosen. Never a list of ten.', mood: 'listening' },
  { n: '2', t: 'Prove it on the board', s: 'A short lesson, then one you do alone. Only that counts as proof.', mood: 'proven' },
  { n: '3', t: 'The plan keeps up', s: 'When the evidence changes, so does the plan. It says what, why, and lets you undo it.', mood: 'replan' }
]

export default function LandingScreen() {
  const mvp = useMvp()
  const [undone, setUndone] = useState(false)
  const [beat, setBeat] = useState(-1)
  const heroLine = SCRIPT[beat]?.line ?? ''
  const heroMood: MoodId = SCRIPT[beat]?.mood ?? 'thinking'
  const [moment, setMoment] = useState(0)
  const [touched, setTouched] = useState(false)
  const now = MOMENTS[moment]!
  function pick(i: number) {
    setTouched(true)
    setMoment(i)
  }
  const [open, setOpen] = useState(0)

  useEffect(() => {
    const timers = SCRIPT.map((s, i) => window.setTimeout(() => setBeat(i), s.at))
    return () => timers.forEach(clearTimeout)
  }, [])
  useEffect(() => {
    const cycle = window.setInterval(() => {
      if (!touched) setMoment((m) => (m + 1) % MOMENTS.length)
    }, 3400)
    return () => clearInterval(cycle)
  }, [touched])

  return (
    <div className="land">
      <div className="land-sky" aria-hidden="true">
        <Sky />
      </div>

      <header className="land-nav">
        <a className="mark" href="#landing" aria-label="Funda home">
          <Logo height={26} />
        </a>
        <div className="land-right">
          <a href="#today" className="glass-btn">
            Log in
          </a>
          <a href="#welcome" className="pill accent nav">
            Get started
          </a>
        </div>
      </header>

      <section className="land-hero">
        <div ref={reveal} className="t-stagger">
          <h1 className="t-stagger-line t-stagger-line--1">Get ready for what you actually want</h1>
          <p className="t-stagger-line t-stagger-line--2">A professor that plans, teaches and tests, all toward your goal.</p>
        </div>
        <a href="#welcome" className="pill accent go">
          Start with your goal
        </a>

        <div className="demo">
          <svg className="demo-tree" viewBox="0 0 280 200" aria-hidden="true">
            <path className="ink" pathLength={1} d="M150 30L80 90M150 30L220 90M80 90L40 150M80 90L120 150" />
            {beat >= 4 && <path className="ink lit" pathLength={1} d="M120 150L160 186" />}
            {NODES.map((n) => (
              <g key={n.t}>
                <circle cx={n.x} cy={n.y} r="20" />
                <text x={n.x} y={n.y + 7}>
                  {n.t}
                </text>
              </g>
            ))}
            <g className={cx('demo-slot', { on: beat >= 1, done: beat >= 4 })}>
              <circle cx="160" cy="186" r="18" />
              <text x="160" y="193">
                {beat >= 4 ? '7' : '?'}
              </text>
            </g>
          </svg>
          <div className="demo-talk">
            <Guide mood={heroMood} size={96} tone="Moon" />
            {heroLine && (
              <p key={heroLine} className="demo-bubble">
                <Stream text={heroLine} />
              </p>
            )}
          </div>
          <div className="demo-dock glass" aria-hidden="true">
            <span>
              <Icon name="snap" bold size={26} />
            </span>
            <span>
              <Icon name="keyboard" bold size={26} />
            </span>
            <span className="on">
              <Icon name="mic" bold size={26} />
            </span>
          </div>
        </div>
      </section>

      {mvp ? (
        <section className="mv-loop" aria-labelledby="mv-loop-h">
          <h2 id="mv-loop-h">How it works</h2>
          <ol>
            {LOOP.map((l) => (
              <li key={l.n}>
                <span className="mv-loop-n">{l.n}</span>
                <Face mood={l.mood} size={44} />
                <b>{l.t}</b>
                <small>{l.s}</small>
              </li>
            ))}
          </ol>
          <article className="mv-change mv-loop-change" data-tier="2">
            <span className="mv-tier">Plan change · {undone ? 'you undid it' : 'done by Funda'}</span>
            <b>{undone ? 'Databases is back in Sem 6' : 'I moved Databases up to Sem 5'}</b>
            <p>{undone ? 'Your call. I’ll ask again only if the evidence changes.' : 'You said backend at a product company, and backend rounds test SQL early.'}</p>
            <div className="mv-acts">
              <button className="pill small mv-quiet" onClick={() => setUndone((u) => !u)}>
                <Icon name="undo" size={14} /> {undone ? 'Put it back' : 'Undo'}
              </button>
            </div>
          </article>
        </section>
      ) : (
      <>
      <section className="land-moods">
        <div className="lm-stage">
          <Guide mood={now.mood} size={220} tone="Moon" idle={false} />
          <p key={now.say} className="lm-say">
            <Stream text={now.say} />
          </p>
        </div>
        <div className="lm-list">
          <h2>It notices how it’s going</h2>
          <p className="lm-sub">You’ll see it on its face before it says a word.</p>
          <div className="lm-rows">
            {MOMENTS.map((m, i) => (
              <button key={m.t} className={cx('row-card', { on: i === moment })} onPointerEnter={() => pick(i)} onFocus={() => pick(i)} onClick={() => pick(i)}>
                <span className="row-face">
                  <Face mood={m.mood} size={48} />
                </span>
                <span className="row-copy">
                  <b>{m.t}</b>
                  <small>{m.s}</small>
                </span>
              </button>
            ))}
          </div>
        </div>
      </section>

      <section className="land-grad">
        <div className="lg-copy">
          <h2>Stays on the one goal you care about</h2>
          <p>Tell it you want a backend job. Your semester, your daily set and your mock interviews all line up behind that.</p>
          <a href="#welcome" className="pill paper">
            Tell it your goal
          </a>
        </div>
        <div className="lg-demo">
          {CHANGES.map((c) => (
            <article key={c.t} className="row-card">
              <span className="row-face">
                <Face mood={c.mood} size={52} />
              </span>
              <span className="row-copy">
                <b>{c.t}</b>
                <small>{c.s}</small>
              </span>
              <button className="glass-btn small" type="button">
                Undo
              </button>
            </article>
          ))}
        </div>
      </section>

      <section className="land-light">
        <h2>Yours won’t look like anyone else’s</h2>
        <p>It learns what you’re good at, how long you’ve got and what you keep getting wrong.</p>
        <div className="land-fan">
          <CardStack
            cards={YOURS}
            scale={1.5}
            face={(card) => (
              <div className={cx('dk', card.c)}>
                <h4>
                  {card.n}
                  <br />
                  Funda
                </h4>
                <small>{card.line}</small>
                <div className="dk-art">
                  <Dim name={card.art} size={120} />
                </div>
              </div>
            )}
          />
        </div>
      </section>

      </>
      )}

      <section className="land-faq">
        <h2>Fair questions</h2>
        {FAQ.map((f, i) => (
          <div key={f.q} className="t-acc" data-open={open === i}>
            <button aria-expanded={open === i} onClick={() => setOpen(open === i ? -1 : i)}>
              <span className="row-face">
                <Face mood={f.mood} size={48} />
              </span>
              <b>{f.q}</b>
              <span className="acc-x">
                <Icon name="plus" size={20} />
              </span>
            </button>
            <div className="t-acc-panel">
              <div className="t-acc-panel-inner">
                <p>{f.a}</p>
              </div>
            </div>
          </div>
        ))}
        <a href="#welcome" className="pill accent go">
          Get started
        </a>
      </section>
    </div>
  )
}
