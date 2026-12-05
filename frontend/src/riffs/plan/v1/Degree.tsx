/**
 * Degree: eight terms side by side, then the cup. Each term is a tile whose fill rises to the SPI you got; one dashed
 * line across them all is your target. The terms ahead show, as an amber edge, the SPI each needs to reach it, so the
 * CPI runway is the row itself. Each tile carries its cards and how many are proven. The cup fills as far as you're
 * ready. What comes after it (a peek, not a plan) and the letter you wrote yourself open only when you ask.
 * With no CGPA the plan can't draw the heights, so the tiles stay empty and it asks for it (T132).
 */
import { useState, type CSSProperties } from 'react'
import { Popover, PopoverContent, PopoverTrigger } from '@ui-sdk/react/popover'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { toast } from '@/base/glass'
import { FACTS, FORECAST, GOALS, LETTER, NEXT_GOAL, PEEK, PROOF_WORD, SKIPS, stop } from './data'
import { act, plan, runwayOf, setCgpa, terms } from './state'
import { Ask, Head, TrailCard } from './parts'
import { Tally } from './Today'
import './degree.css'

/** the SPI scale a tile's height spans */
const LO = 6.5
const HI = 9.5
const lvl = (spi: number) => `${Math.max(0, Math.min(1, (spi - LO) / (HI - LO))) * 100}%`

export default function DegreeDist() {
  useTrack(plan)
  const r = runwayOf()
  const known = plan.cgpa != null
  const need = r && !r.already ? r.need : null
  const lead = GOALS.find((g) => g.id === plan.lead)!

  return (
    <>
      <Head title="Your degree, to the cup" sub={<><b>{FORECAST.ready}% ready</b> for {lead.t} now, likely {FORECAST.likely[0]} to {FORECAST.likely[1]}% by {FORECAST.by}.</>}>
        <button type="button" className="pill small" onClick={() => act.open({ k: 'goals' })}><Icon name="flag" size={14} />{lead.t}<span className="pd-more">and {GOALS.length - 1} more goals</span></button>
        <button type="button" className="pill small ghosted" onClick={() => act.open({ k: 'runway' })}>CPI runway</button>
      </Head>

      <div className="pd-row" style={{ '--pd-target': lvl(plan.target) } as CSSProperties}>
        <div className="pd-terms">
          {known && <span className="pd-target" aria-hidden="true"><span>Target CPI {plan.target.toFixed(1)}</span></span>}
          {terms().map((t, i) => {
            const cards = t.cards.map((id) => stop(id)).filter((c) => !!c)
            const proven = cards.filter((c) => c.state === 'proven').length
            const spi = t.spi ?? (t.state === 'ahead' ? need : null)
            return (
              <div key={t.n} className={cx('pd-term', t.state)} style={{ '--pd-i': i } as CSSProperties}>
                <button type="button" className="pd-term-open" onClick={() => act.open({ k: 'terms', term: t.n })}
                  aria-label={`${t.n}: ${t.spi ? `SPI ${t.spi}` : t.state === 'now' ? 'this term' : need ? `needs SPI ${need.toFixed(2)}` : 'ahead'}, ${proven} of ${cards.length} cards proven`} />
                {known && spi != null && <span className={cx('pd-fill', t.state === 'ahead' && 'need')} style={{ height: lvl(spi) }} aria-hidden="true" />}
                <span className="pd-term-h" aria-hidden="true"><b>{t.n}</b>{t.state === 'now' && <span className="pl-here">Now</span>}</span>
                <span className="pd-spi" aria-hidden="true">
                  {t.spi && known ? <><b>{t.spi.toFixed(1)}</b><span>SPI</span></> : t.spi ? <span>SPI not given</span>
                    : t.state === 'now' ? <span>Grades not out yet</span>
                    : known && need ? <><b className="need">{need.toFixed(2)}</b><span>needed</span></> : <span>Ahead</span>}
                </span>
                {cards.length > 0 && (
                  <span className="pd-cards">
                    <span className="pd-fan" title={cards.map((c) => `${c.t}: ${PROOF_WORD[c.state]}`).join('\n')}>
                      {cards.map((c, k) => <TrailCard key={c.id} id={c.id} w={24} label={false} style={{ '--pd-k': k, '--pd-n': cards.length } as CSSProperties} className="pd-fan-card" />)}
                    </span>
                    <Tally n={proven} of={cards.length}>{proven} of {cards.length}</Tally>
                  </span>
                )}
              </div>
            )
          })}
        </div>
        <Goal />
      </div>

      {!known && <AskCgpa />}

      <div className="pd-end">
        <LeftOut />
        <Letter />
      </div>
    </>
  )
}

/** the cup: how ready you are for your lead goal, what the job is like, and (only if asked) what comes after */
function Goal() {
  const lead = GOALS.find((g) => g.id === plan.lead)!
  return (
    <div className="pd-goal">
      <button type="button" className="pd-cup-btn" onClick={() => act.open({ k: 'goals' })} aria-label={`${lead.t}: ${FORECAST.ready}% ready`}><Cup ready={FORECAST.ready} /></button>
      <b className="pd-goal-t">{lead.t}</b>
      <span className="pd-goal-n">{FORECAST.ready}% ready</span>
      <div className="pd-goal-links">
        <Popover>
          <PopoverTrigger className="pl-link">What the job is like</PopoverTrigger>
          <PopoverContent className="ui-pop pl-pop pd-facts" side="left" sideOffset={12}>
            {FACTS.map((f) => (
              <div key={f.t} className="pd-fact">
                <p>{f.t}</p>
                {f.src ? <span className="pl-cite"><Icon name="book" size={13} />{f.src}</span> : <span className="pl-cite held">Source not recorded</span>}
              </div>
            ))}
          </PopoverContent>
        </Popover>
        <Popover>
          <PopoverTrigger className="pl-link pd-after-link">And after?</PopoverTrigger>
          <PopoverContent className="ui-pop pl-pop pd-after" side="left" sideOffset={12}>
            <span className="pd-after-k">A peek, not a plan</span>
            <ol className="pd-peek">{PEEK.map((p, i) => <li key={p} style={{ '--pd-i': i } as CSSProperties}>{p}</li>)}</ol>
            <p className="pd-404"><b>404</b> You’re on your own from here.</p>
            <button type="button" className="pl-link" onClick={() => toast(`${NEXT_GOAL} is on your goals`, { description: 'Exploring, not your lead' })}>Add {NEXT_GOAL} as a goal</button>
          </PopoverContent>
        </Popover>
      </div>
    </div>
  )
}

function Cup({ ready }: { ready: number }) {
  const top = 10
  const bot = 54
  const fill = bot - ((bot - top) * ready) / 100
  return (
    <svg className="pd-cup-svg" width="96" height="110" viewBox="0 0 80 92" aria-hidden="true">
      <defs><clipPath id="pd-bowl"><path d="M14 10H66V30C66 45 54 56 40 56C26 56 14 45 14 30Z" /></clipPath></defs>
      <rect x="0" y={fill} width="80" height={bot - fill + 4} clipPath="url(#pd-bowl)" className="pd-cup-fill" />
      <path d="M14 10H66V30C66 45 54 56 40 56C26 56 14 45 14 30Z" className="pd-cup-line" />
      <path d="M14 16H7V24C7 31 11 35 17 36" className="pd-cup-line" />
      <path d="M66 16H73V24C73 31 69 35 63 36" className="pd-cup-line" />
      <path d="M40 56V70M27 80H53M31 70H49L51 80H29Z" className="pd-cup-line" />
    </svg>
  )
}

/** T132: with no CGPA the plan can't draw the heights, so it asks */
function AskCgpa() {
  const [v, setV] = useState('')
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState<string | null>(null)
  const n = Number(v)
  const ok = v !== '' && n > 0 && n <= 10
  // live: POST /profile {cgpa}, and the screen changes only on success (setCgpa); offline it stays local
  const save = async () => {
    if (!ok || busy) return
    setBusy(true); setErr(null)
    const r = await setCgpa(n)
    setBusy(false)
    if (r.ok) toast(`CGPA ${n} saved`, { description: 'Each term now shows the SPI it needs' })
    else setErr(r.error)
  }
  return (
    <div className="pd-ask">
      <Ask
        q="What’s your CGPA so far?"
        why="Without it the plan can’t work out the SPI each term needs. You can change it later on You."
        yes={<form className="pd-cgpa" onSubmit={(e) => { e.preventDefault(); void save() }}>
          <input className="ui-input pd-cgpa-in" inputMode="decimal" placeholder="7.73" aria-label="Your CGPA" value={v} onChange={(e) => setV(e.target.value)} />
          <button type="submit" className="pill accent small" disabled={!ok || busy}>Save</button>
        </form>}
      />
      {err && <p className="pl-note" role="alert">{err}</p>}
    </div>
  )
}

/** the note you left yourself: closed until you open it */
function Letter() {
  useTrack(plan)
  const [edit, setEdit] = useState(false)
  const [v, setV] = useState(plan.letter ?? LETTER)
  const save = () => { plan.letter = v.trim() || LETTER; setEdit(false) }
  return (
    <Popover onOpenChange={(o) => !o && setEdit(false)}>
      <PopoverTrigger className="pd-note-btn"><Icon name="book" size={15} />A note you wrote yourself</PopoverTrigger>
      <PopoverContent className="ui-pop pl-pop pd-note" side="top" sideOffset={10}>
        {edit ? (
          <form onSubmit={(e) => (e.preventDefault(), save())} className="pd-letter-form">
            <textarea className="ui-textarea" rows={3} aria-label="Your note to yourself" value={v} onChange={(e) => setV(e.target.value)} autoFocus />
            <span className="pd-letter-acts"><button type="submit" className="pill small accent">Save</button><button type="button" className="pill small ghosted" onClick={() => (setV(plan.letter ?? LETTER), setEdit(false))}>Cancel</button></span>
          </form>
        ) : (
          <>
            <p className="pd-note-t">{plan.letter ?? LETTER}</p>
            <span className="pd-note-foot">From when you started<button type="button" className="pl-link" onClick={() => setEdit(true)}>Change it</button></span>
          </>
        )}
      </PopoverContent>
    </Popover>
  )
}

function LeftOut() {
  useTrack(plan)
  const add = (id: string, t: string) => {
    act.addBack(id)
    toast(`${t} is back on your plan`, { description: 'Thursday, 9 pm', action: { label: 'Undo', onAction: () => act.undoAddBack(id) } })
  }
  return (
    <section className="pd-col" aria-labelledby="pd-left">
      <h2 className="pd-h" id="pd-left">Left out on purpose</h2>
      <p className="pd-why">Your goal doesn’t need these. Course topics are never cut.</p>
      <ul className="pd-skips">
        {SKIPS.map((s) => {
          const on = plan.added.includes(s.id)
          return (
            <li key={s.id} className={cx('pd-skip', on && 'on')}>
              <span className="pd-skip-t"><b>{s.t}</b><span>{on ? `On Thursday, ${s.mins} min` : `In ${s.n} of ${s.of} papers`}</span></span>
              {on ? <button type="button" className="pill small ghosted" onClick={() => act.undoAddBack(s.id)}><Icon name="undo" size={14} />Undo</button>
                : <button type="button" className="pill small ghosted" onClick={() => add(s.id, s.t)}>Add it back</button>}
            </li>
          )
        })}
      </ul>
    </section>
  )
}
