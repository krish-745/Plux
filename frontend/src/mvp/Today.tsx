/**
 * Today's new parts on /mvp (NAV-07, LOOP-28, `03d` §1 and §2, `04b` Part B):
 *
 *   FirstQuestion  every open starts on one loaded question, with "Not now" (LOOP-28). No score.
 *   WeekBar        the one number (proofs this week) with the weekly ring, and the "Also waiting" line with counts.
 *   DailyDeck      the swipe deck: recall, teach-back, chocolate problem, outside check-in, insider, quest.
 *   TodoList       Plux's proposed to-dos: kind, why, place, time, how it's checked; Accept or Skip with a reason.
 *   Comeback       "Back. One question to warm up?", the stamp, an optional "what got in the way?", then a smaller Today.
 *
 * Every rule is in deck.ts. These only draw it.
 */
import { useEffect, useRef, useState, type CSSProperties, type PointerEvent as RPointerEvent } from 'react'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { activeSkills, journey } from '@/base/journey'
import { useTrack } from '@/base/store'
import { feel, rest } from '@/base/theme'
import { KIND_WORD, SKIP_WHY, GOT_IN_WAY, acceptTodo, answer, todaysDeck, checkTodo, comeback, deckState, finish, examWeek, gotInWay, keepCard, left, openTodos, pass, proofDays, skip, skipTodo, teachBack, todos, warmUp, week, type DeckCard, type Todo } from './deck'
import { log, openChanges } from './log'
import { isSaved, notebook, saveDeckMistake } from './notebook'
import { packsQuiet, rhythm, spend, unopened, packs } from './rhythm'
import { ProtoPicker, useVariant } from './ProtoPicker'
import './screens-b.css'

/* ── the weekly ring and the one number (NAV-07, ECO-04) ── */
export function WeekRing({ size = 44 }: { size?: number }) {
  useTrack(week)
  const n = proofDays()
  return (
    <svg className="b-ring" viewBox="0 0 44 44" width={size} height={size} aria-hidden="true">
      {Array.from({ length: week.target }, (_, i) => {
        const gap = 0.05
        const a0 = (i / week.target + gap / 2) * Math.PI * 2 - Math.PI / 2
        const a1 = ((i + 1) / week.target - gap / 2) * Math.PI * 2 - Math.PI / 2
        const r = 18
        const d = `M${22 + r * Math.cos(a0)} ${22 + r * Math.sin(a0)}A${r} ${r} 0 0 1 ${22 + r * Math.cos(a1)} ${22 + r * Math.sin(a1)}`
        return <path key={i} d={d} data-on={i < n || undefined} />
      })}
    </svg>
  )
}

/** One object: the ring with proofs this week, then "Also waiting" with counts, each opening its own page. */
export function WeekBar({ small = false }: { small?: boolean }) {
  useTrack(week, log, deckState, todos, journey, packs)
  const deck = left(todaysDeck())
  const changes = openChanges().length
  const tds = openTodos().filter((t) => t.state === 'open').length
  const waiting = [
    { href: '#today/deck', n: small ? Math.min(deck.length, 2) : deck.length, one: 'card in the deck', many: 'cards in the deck' },
    { href: '#today/coming', n: small ? 0 : tds, one: 'to-do', many: 'to-dos' },
    { href: '#today/changes', n: changes, one: 'change', many: 'changes' },
    /* PACK-09: in exam weeks packs charge quietly and don't ask for attention here */
    { href: '#today/packs', n: small || packsQuiet() ? 0 : unopened().length, one: 'pack', many: 'packs' }
  ].filter((w) => w.n > 0)
  const days = proofDays()
  return (
    <div className="b-week" data-req="NAV-07 ECO-04">
      <a className="b-week-n" href="#today/week" aria-label={`${week.proofs} proofs this week, ${days} of ${week.target} days`}>
        <WeekRing />
        <span>
          <b>{week.proofs}</b>
          <small>{week.proofs === 1 ? 'proof' : 'proofs'} this week</small>
        </span>
      </a>
      {waiting.length > 0 && (
        <p className="b-also">
          <span>Also waiting</span>
          {waiting.map((w) => (
            <a key={w.href} href={w.href}>
              <b>{w.n}</b> {w.n === 1 ? w.one : w.many}
            </a>
          ))}
        </p>
      )}
    </div>
  )
}

/* ── LOOP-28: the question at the door ── */
const ASKED = 'funda-door-q'
export const doorAsked = () => {
  try {
    return sessionStorage.getItem(ASKED) === '1'
  } catch {
    return false
  }
}
const markAsked = () => {
  try {
    sessionStorage.setItem(ASKED, '1')
  } catch {
    /* fine: it asks again next time */
  }
}

/** One question, already loaded: the deck's first recall. Answer or "Not now", then Today. No score shows. */
export function FirstQuestion({ card, onDone, warm }: { card: DeckCard; onDone: () => void; warm?: boolean }) {
  const [picked, setPicked] = useState<number | null>(null)
  const q = card.q!
  const done = () => {
    markAsked()
    onDone()
  }
  return (
    <section className="b-door" aria-label={warm ? 'Warm-up question' : 'Today’s first question'} data-req={warm ? 'CMB-03' : 'LOOP-28'}>
      <p className="b-say">{warm ? 'Back. One question to warm up?' : `${card.title} first, one question to start.`}</p>
      <h1>{q.q}</h1>
      <div className="b-door-opts">
        {q.options.map((o, i) => (
          <button
            key={o}
            className={cx('pick short', { on: picked === i, right: picked !== null && i === q.right, miss: picked === i && i !== q.right })}
            disabled={picked !== null}
            onClick={(e) => {
              setPicked(i)
              /* CMB-02: the warm-up counts as a proof-day but pays no points; the door question is a normal recall */
              if (warm) {
                if (i === q.right) pass()
              } else answer(card, i, true)
              spend(1.5, i === q.right, i === q.right ? 10 : 0)
              feel(i === q.right ? 'right' : 'notYet', e.currentTarget)
            }}
          >
            <b>{o}</b>
          </button>
        ))}
      </div>
      {picked === null ? (
        <button className="b-quiet" onClick={done}>
          Not now
        </button>
      ) : (
        <div className="b-door-after">
          <p>{picked === q.right ? 'That one’s still yours.' : `It’s “${q.options[q.right]}”. It comes back in a few days.`}</p>
          <button className="pill accent" onClick={done}>
            {warm ? 'Next' : 'On to today'}
          </button>
        </div>
      )}
    </section>
  )
}

/* ── the Daily Deck (DLY-01 to DLY-07) ── */
const VARIANTS = ['Stack', 'Spread'] as const
type Variant = (typeof VARIANTS)[number]
const THROW = 110

export function DailyDeck() {
  useTrack(deckState, journey, week, rhythm)
  const [variant, setVariant] = useVariant(VARIANTS)
  const [round, setRound] = useState(0)
  const all = todaysDeck()
  const rest = left(all)
  const quiet = examWeek()
  const top = rest[0]
  const passed = Object.values(deckState.done).filter((d) => d === 'pass').length
  return (
    <section className={cx('b-deck', `v-${variant.toLowerCase()}`)} aria-label="Daily deck" data-req="DLY-01 DLY-02 DLY-03 DLY-04 DLY-05 DLY-07">
      <p className="b-deck-head">
        {/* WHEN-01: the deck is labelled for the student's own moment. */}
        {quiet ? 'Exam week: a short deck, no quests.' : `Your ${rhythm.moment} deck: ${all.length} cards, about ${all.length + 1} minutes.`}
        {rest.length > 0 && <span className="b-count">{all.length - rest.length + 1} of {all.length}</span>}
      </p>
      {all.length === 0 ? (
        <div className="b-ghost-wrap">
          <div className="b-card b-ghost" aria-hidden="true" />
          <p className="b-empty">Nothing due today. A new card starts the deck.</p>
          <a className="pill accent" href="#board">
            Start a card
          </a>
        </div>
      ) : top ? (
        variant === 'Stack' ? (
          <div className="b-stack" key={round}>
            {rest.slice(1, 3).reverse().map((c, i, a) => (
              <div key={c.id} className="b-card b-under" style={{ '--d': a.length - i } as CSSProperties} aria-hidden="true" />
            ))}
            <Swipe key={top.id} card={top} />
          </div>
        ) : (
          <div className="b-spread" key={round}>
            {all.map((c) => (
              <div key={c.id} className={cx('b-spread-slot', { now: c.id === top.id, gone: !!deckState.done[c.id] })}>
                {c.id === top.id ? <div className={cx('b-card', `k-${c.kind}`)}><Play card={c} /></div> : <MiniCard card={c} />}
              </div>
            ))}
          </div>
        )
      ) : (
        <div className="b-finished">
          <WeekRing size={72} />
          <h2>Deck done.</h2>
          <p>
            {passed} {passed === 1 ? 'proof' : 'proofs'} from it. {proofDays()} of {week.target} days this week.
          </p>
          <a className="pill accent" href="#today">
            Back to today
          </a>
        </div>
      )}
      <ProtoPicker names={VARIANTS} value={variant} onChange={(v: Variant) => setVariant(v)} onReplay={() => setRound((r) => r + 1)} />
    </section>
  )
}

function MiniCard({ card }: { card: DeckCard }) {
  return (
    <div className={cx('b-card mini', `k-${card.kind}`, deckState.done[card.id])} aria-hidden="true">
      <small>{KIND_WORD[card.kind]}</small>
      <b>{card.title}</b>
    </div>
  )
}

/** The top card, draggable: right says yes (got it, keep, accept), left says not now. Buttons do the same for keys. */
function Swipe({ card }: { card: DeckCard }) {
  const el = useRef<HTMLDivElement>(null)
  const start = useRef<{ x: number; id: number } | null>(null)
  const [dx, setDx] = useState(0)
  const [gone, setGone] = useState<'l' | 'r' | null>(null)
  /* null: the face. true or false: open on the question, with the student's own say-so (the confidence tap, DLY-06) */
  const [open, setOpen] = useState<boolean | null>(null)
  const yes = () => {
    if (card.kind === 'insider' || card.kind === 'quest' || card.kind === 'checkin') return fly('r', () => keepCard(card))
    setOpen(true)
  }
  /* "Not sure" on a recall still asks, marked unsure; everywhere else a left swipe is "not now" */
  const no = () => (card.kind === 'recall' ? setOpen(false) : fly('l', () => skip(card)))
  function fly(dir: 'l' | 'r', then: () => void) {
    setGone(dir)
    window.setTimeout(then, matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 220)
  }
  const down = (e: RPointerEvent) => {
    if (open !== null || (e.target as HTMLElement).closest('button, a, textarea')) return
    start.current = { x: e.clientX, id: e.pointerId }
    el.current?.setPointerCapture(e.pointerId)
  }
  const move = (e: RPointerEvent) => start.current && setDx(e.clientX - start.current.x)
  const up = () => {
    if (!start.current) return
    start.current = null
    if (dx > THROW) yes()
    else if (dx < -THROW) no()
    setDx(0)
  }
  const style = { '--dx': `${dx}px`, '--rot': `${dx / 18}deg` } as CSSProperties
  return (
    <div
      ref={el}
      className={cx('b-card b-top', `k-${card.kind}`, { dragging: dx !== 0, open: open !== null, [`gone-${gone}`]: gone })}
      style={style}
      onPointerDown={down}
      onPointerMove={move}
      onPointerUp={up}
      onPointerCancel={up}
    >
      {open !== null ? <Play card={card} flat sure={open} /> : <Face card={card} onYes={yes} onNo={no} />}
      <span className="b-hint r" style={{ opacity: Math.max(0, Math.min(1, dx / THROW)) }} aria-hidden="true">{card.kind === 'quest' ? 'Accept' : card.kind === 'insider' ? 'Keep' : 'Got it'}</span>
      <span className="b-hint l" style={{ opacity: Math.max(0, Math.min(1, -dx / THROW)) }} aria-hidden="true">{card.kind === 'insider' ? 'Meh' : 'Not now'}</span>
    </div>
  )
}

const YES: Record<DeckCard['kind'], string> = { recap: 'Open it', recall: 'Got it', teach: 'Teach it', chocolate: 'Open it', checkin: 'Did it', insider: 'Keep', quest: 'Accept' }
const NO: Record<DeckCard['kind'], string> = { recap: 'Not now', recall: 'Not sure', teach: 'Not now', chocolate: 'Skip', checkin: 'Not yet', insider: 'Meh', quest: 'Not this week' }

/** The face of a card: what it is, why it's here, and the two answers. "Got it" is the confidence tap (DLY-06). */
function Face({ card, onYes, onNo }: { card: DeckCard; onYes: () => void; onNo: () => void }) {
  return (
    <>
      <small className="b-card-kind">
        {KIND_WORD[card.kind]}
        {card.optional && ' · optional'}
      </small>
      <h2>{card.title}</h2>
      <p>{card.line}</p>
      {card.source && <p className="b-src">Source: {card.source}</p>}
      {card.due && <p className="b-src">Due {card.due}</p>}
      <div className="b-card-acts">
        <button className="pill small mv-quiet" onClick={onNo}>
          {NO[card.kind]}
        </button>
        <button className="pill small accent" onClick={onYes}>
          {YES[card.kind]}
        </button>
      </div>
    </>
  )
}

/** The card's play: one question (recall, chocolate), or two lines to teach back. */
function Play({ card, flat = false, sure: said }: { card: DeckCard; flat?: boolean; sure?: boolean }) {
  /* Spread has no face, so it asks first; Stack's face already asked */
  const [sure, setSure] = useState<boolean | null>(said ?? (card.kind === 'recall' ? null : true))
  const [picked, setPicked] = useState<number | null>(null)
  const [text, setText] = useState('')
  const [taught, setTaught] = useState<boolean | null>(null)
  const next = () => finish(card)
  if (card.kind === 'insider' || card.kind === 'quest' || card.kind === 'checkin')
    return flat ? null : <Face card={card} onYes={() => keepCard(card)} onNo={() => skip(card)} />
  if (card.kind === 'teach')
    return (
      <div className="b-play">
        <small className="b-card-kind">{KIND_WORD.teach}</small>
        <h2>{card.title}</h2>
        {taught === null ? (
          <form
            onSubmit={(e) => {
              e.preventDefault()
              setTaught(teachBack(card, text))
            }}
          >
            <label htmlFor={`tb-${card.id}`}>Two lines, as if to a junior</label>
            <textarea id={`tb-${card.id}`} rows={3} value={text} onChange={(e) => setText(e.target.value)} />
            <div className="b-card-acts">
              <button type="button" className="pill small mv-quiet" onClick={() => skip(card)}>
                Not now
              </button>
              <button className="pill small accent" disabled={!text.trim()}>
                Check it
              </button>
            </div>
          </form>
        ) : (
          <>
            <p>{taught ? 'That covers it. In progress now, and a question gets written for next time.' : 'Close. Say who uses it and where it runs.'}</p>
            <div className="b-card-acts">
              {!taught && (
                <button className="pill small mv-quiet" onClick={() => setTaught(null)}>
                  Try again
                </button>
              )}
              <button className="pill small accent" onClick={next}>
                Next card
              </button>
            </div>
          </>
        )}
      </div>
    )
  const q = card.q!
  return (
    <div className="b-play">
      <small className="b-card-kind">{KIND_WORD[card.kind]} · {card.title}</small>
      {sure === null ? (
        <>
          <h2>Do you know it?</h2>
          <p>Say first, then one question checks.</p>
          <div className="b-card-acts">
            <button className="pill small mv-quiet" onClick={() => setSure(false)}>
              Not sure
            </button>
            <button className="pill small accent" onClick={() => setSure(true)}>
              Got it
            </button>
          </div>
        </>
      ) : (
        <>
          <h2>{q.q}</h2>
          <div className="b-opts">
            {q.options.map((o, i) => (
              <button
                key={o}
                className={cx('b-opt', { right: picked !== null && i === q.right, miss: picked === i && i !== q.right })}
                disabled={picked !== null}
                onClick={(e) => {
                  setPicked(i)
                  answer(card, i, !!sure)
                  spend(1.5, i === q.right, i === q.right ? (card.kind === 'chocolate' ? 20 : 10) : 0)
                  feel(i === q.right ? 'right' : 'notYet', e.currentTarget)
                }}
              >
                {o}
              </button>
            ))}
          </div>
          {picked !== null && (
            <div className="b-card-acts">
              <p className="b-after">{card.retry ? (picked === q.right ? 'Got it this time. Practice, so it doesn’t count as proof.' : 'Still not it. The fresh one next is the real check.') : picked === q.right ? (card.kind === 'chocolate' ? 'Solved alone. Strong evidence.' : 'Held. One proof for the week.') : 'Not this time. It comes back sooner, nothing lost.'}</p>
              {picked !== q.right && !card.retry && card.skill && <SaveMiss card={card} pick={picked} />}
              <button className="pill small accent" onClick={next}>
                Next card
              </button>
            </div>
          )}
        </>
      )}
    </div>
  )
}

/** NB-04 in the deck: a miss can be saved; it files in the notebook and comes back first when its card is due (NB-07). */
function SaveMiss({ card, pick }: { card: DeckCard; pick: number }) {
  useTrack(notebook)
  const done = isSaved(`deck-${card.skill}-${card.q!.q}`)
  return (
    <button className={cx('pill small', done ? 'mv-quiet' : 'ghosted')} disabled={done} onClick={() => saveDeckMistake(card.skill!, card.title, card.q!, pick)}>
      {done ? 'Saved to your notebook' : 'Save the mistake'}
    </button>
  )
}

/* ── to-dos (TODO-01 to TODO-04) ── */
export function TodoList() {
  useTrack(todos, journey)
  const list = openTodos()
  return (
    <section className="b-todos" aria-label="To-dos" data-req="TODO-01 TODO-02 TODO-03 TODO-04">
      {list.length === 0 ? (
        <div className="b-ghost-wrap">
          <div className="b-todo b-ghost" aria-hidden="true" />
          <p className="b-empty">No to-dos right now. When one fits your plan, it shows up here.</p>
          <a className="pill accent" href="#map">
            See your plan
          </a>
        </div>
      ) : (
        list.map((t) => <TodoCard key={t.id} t={t} />)
      )}
    </section>
  )
}

function TodoCard({ t }: { t: Todo }) {
  const [why, setWhy] = useState(false)
  const [asking, setAsking] = useState(false)
  return (
    <article className={cx('b-todo', t.state)}>
      <header>
        <small className="b-card-kind">{t.kind}</small>
        {t.state === 'accepted' && <small className="b-on-plan"><Icon name="check" size={13} /> On your plan</small>}
      </header>
      <h3>{t.t}</h3>
      <dl className="b-facts">
        <div>
          <dt>Where</dt>
          <dd>{t.where}</dd>
        </div>
        <div>
          <dt>When</dt>
          <dd>{t.when}</dd>
        </div>
        <div>
          <dt>Checked by</dt>
          <dd>{t.check}</dd>
        </div>
      </dl>
      {why && (
        <p className="b-why" role="note">
          {t.path.join(' → ')}. From {t.source}.
        </p>
      )}
      {asking ? (
        <div className="b-reasons" role="group" aria-label="Why skip it?">
          {SKIP_WHY.map((r) => (
            <button key={r} className="pill small" onClick={(e) => (skipTodo(t.id, r), feel('replan', e.currentTarget))}>
              {r}
            </button>
          ))}
        </div>
      ) : t.state === 'accepted' ? (
        <div className="b-card-acts start">
          {/* TODO-03: the return check is what turns outside work into evidence */}
          <a className="pill small accent" href={t.skill ? `#board/${t.skill}` : '#you'} onClick={() => checkTodo(t.id)}>
            {t.skill ? 'Did it: 2-minute check' : 'Did it: two lines'}
          </a>
          <button className="b-quiet" onClick={() => setWhy(!why)} aria-expanded={why}>
            Why this?
          </button>
        </div>
      ) : (
        <div className="b-card-acts start">
          <button className="pill small accent" onClick={(e) => (acceptTodo(t.id), feel('saved', e.currentTarget))}>
            Accept
          </button>
          <button className="pill small mv-quiet" onClick={() => setAsking(true)}>
            Skip this
          </button>
          <button className="b-quiet" onClick={() => setWhy(!why)} aria-expanded={why}>
            Why this?
          </button>
        </div>
      )}
    </article>
  )
}

/* ── the comeback (CMB-03) ── */
export function Comeback() {
  useTrack(comeback)
  const [note, setNote] = useState('')
  const warm = warmUp(activeSkills())
  /* the "Glad you're back" pose (`03b`): happy, softer, never a count of the gap */
  useEffect(() => rest('right'), [])
  if (comeback.stage === 'warm' && warm) return <FirstQuestion card={warm} warm onDone={() => (comeback.stage = 'why')} />
  return (
    <section className="b-back" aria-label="Welcome back" data-req="CMB-02 CMB-03">
      <span className="b-stamp" aria-hidden="true">
        <Icon name="sunrise" size={28} />
      </span>
      <h1>Glad you’re back.</h1>
      {note ? (
        <p className="b-note">{note}</p>
      ) : (
        <>
          <p className="b-sub">What got in the way? Optional.</p>
          <div className="b-reasons" role="group" aria-label="What got in the way?">
            {GOT_IN_WAY.map((r) => (
              <button key={r} className="pill small" onClick={() => setNote(gotInWay(r))}>
                {r}
              </button>
            ))}
          </div>
        </>
      )}
      <button
        className={note ? 'pill accent' : 'b-quiet'}
        onClick={() => {
          comeback.stage = 'done'
        }}
      >
        {note ? 'On to today' : 'Skip'}
      </button>
    </section>
  )
}
