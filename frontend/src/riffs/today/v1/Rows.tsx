/**
 * Everything that isn't the deck: two quiet sections of hairline rows (agentiquette.dev's chapter list). A row says
 * its one fact; opening it (one at a time, like a trip planner's cards) shows the evidence and the actions.
 */
import { useRef, useState, type CSSProperties, type PointerEvent, type ReactNode } from 'react'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { toast } from '@/base/glass'
import { CHANGES, DAYS, DAY, DAY_LABEL, EXAMS, NO_DATE, PACKS, RECKON, SKIP_WHY, TODOS, TYPE_WORD, WEATHER, WEEK, type Pack, type Todo } from './data'
import { act, proofDays, proofs, today, waitingCount } from './state'

function Row({ id, icon, tint, title, sub, meta, children, dim }: { id: string; icon: string; tint?: string; title: ReactNode; sub: ReactNode; meta?: ReactNode; children?: ReactNode; dim?: boolean }) {
  useTrack(today)
  const open = today.row === id
  return (
    <li className={cx('td-r', open && 'open', dim && 'dim')}>
      <button className="td-r-head" aria-expanded={open} onClick={() => (today.row = open ? null : id)}>
        <span className="td-r-ic" style={{ '--tint': tint ?? 'var(--soft)' } as CSSProperties}><Icon name={icon} size={20} /></span>
        <span className="td-r-text"><span className="td-r-t">{title}</span><span className="td-r-s">{sub}</span></span>
        {meta && <span className="td-r-meta">{meta}</span>}
        <Icon name="chev" size={16} className="td-r-chev" />
      </button>
      <div className={cx('td-fold', open && 'open')}><div><div className="td-r-body">{children}</div></div></div>
    </li>
  )
}

/* ── waiting on you ── */
function TodoRow({ t }: { t: Todo }) {
  useTrack(today)
  const st = today.todos[t.id]
  const [skipping, setSkipping] = useState(false)
  const [checking, setChecking] = useState(false)
  const [ans, setAns] = useState<string | null>(null)
  const sub = st === 'added' ? `On your plan · ${t.when}` : st === 'skipped' ? `Skipped · ${today.skipWhy[t.id]}` : st === 'proven' ? 'Proven' : `${TYPE_WORD[t.type]} · ${t.when}`
  return (
    <Row id={t.id} icon={t.type === 'campus' ? 'megaphone' : t.kind === 'Read' ? 'book' : 'code'} tint={t.type === 'campus' ? 'var(--c-pis)' : 'var(--c-blue)'} title={`${t.kind}: ${t.t}`} sub={sub} dim={st === 'skipped'}>
      <p className="td-path">{t.path.join('  ›  ')}</p>
      <p className="td-note">{t.where} · {t.source}</p>
      <p className="td-note">How it comes back: {t.check}.</p>
      {st === 'open' && !skipping && (
        <div className="td-acts">
          <button className="pill small accent" onClick={() => { act.todo(t.id, 'added'); toast('On your plan', { description: t.when, action: { label: 'Undo', onAction: () => act.todo(t.id, 'open') } }) }}>Add to plan</button>
          <button className="pill small ghosted" onClick={() => setSkipping(true)}>Skip</button>
        </div>
      )}
      {skipping && st === 'open' && (
        <div className="td-acts">
          <span className="td-note">Why?</span>
          {SKIP_WHY.map((w) => <button key={w} className="pill small ghosted" onClick={() => { act.todo(t.id, 'skipped', w); setSkipping(false) }}>{w}</button>)}
        </div>
      )}
      {st === 'skipped' && <div className="td-acts"><button className="td-link" onClick={() => act.todo(t.id, 'open')}>Undo</button></div>}
      {st === 'added' && t.q && !checking && <div className="td-acts"><button className="pill small ghosted" onClick={() => setChecking(true)}>Did it? Take the check</button></div>}
      {st === 'added' && t.q && checking && (
        <div className="td-check">
          <p className="td-q small">{t.q.ask}</p>
          <div className="td-opts">{t.q.options.map((o) => <button key={o} disabled={!!ans} className={cx('pill small ghosted', ans === o && 'picked', ans && o === t.q!.right && 'is-right')} onClick={() => { setAns(o); if (o === t.q!.right) setTimeout(() => act.todo(t.id, 'proven'), 900) }}>{o}</button>)}</div>
          {ans && <p className="td-note">{ans === t.q.right ? 'Right. That one counts.' : `It’s ${t.q.right}. ${t.q.says}`}</p>}
        </div>
      )}
    </Row>
  )
}

function AddOwn() {
  const [t, setT] = useState('')
  return (
    <li className="td-r td-own">
      <form className="td-r-head" onSubmit={(e) => { e.preventDefault(); act.addOwn(t); setT('') }}>
        <span className="td-r-ic"><Icon name="plus" size={20} /></span>
        <input value={t} onChange={(e) => setT(e.target.value)} placeholder="Add your own to-do" aria-label="Add your own to-do" />
        {t.trim() && <button className="pill small accent" type="submit">Add</button>}
      </form>
    </li>
  )
}

/* ── this week ── */
function WeekDots() {
  useTrack(today)
  const done = new Set([...WEEK.proofDays, ...(today.stepDone ? [DAY.idx] : [])])
  return (
    <span className="td-dots" aria-label={`${proofDays(today)} proof-days this week`}>
      {DAYS.map((d, i) => <i key={d} className={cx(done.has(i) && 'on', i === DAY.idx && 'now', DAY_LABEL[i] && 'ev')} />)}
    </span>
  )
}

function PackObj({ p }: { p: Pack }) {
  useTrack(today)
  const st = today.packs[p.tier]
  const [pull, setPull] = useState(0)
  const from = useRef<number | null>(null)
  const down = (e: PointerEvent) => { if (st !== 'ready') return; from.current = e.clientX; (e.target as Element).setPointerCapture(e.pointerId) }
  const move = (e: PointerEvent) => { if (from.current == null) return; setPull(Math.max(0, Math.min(1, (e.clientX - from.current) / 120))) }
  const up = () => { if (pull > 0.85) { act.openPack(p.tier); toast(`${p.word} pack opened`, { description: p.contents[0] }) } from.current = null; setPull(0) }
  return (
    <div className={cx('td-pack', p.tier, st)} style={{ '--pull': pull } as CSSProperties}>
      <div className="td-pack-top" onPointerDown={down} onPointerMove={move} onPointerUp={up} onPointerCancel={up}>
        <span className="td-pack-word">{p.word}</span>
        {st === 'ready' && <span className="td-pack-hint">Drag across to open</span>}
      </div>
      {st === 'open' ? (
        <ul className="td-pack-in">{p.contents.map((c) => <li key={c}>{c}</li>)}</ul>
      ) : (
        <div className="td-pack-charge">
          <span className="td-dots">{Array.from({ length: p.need }, (_, i) => <i key={i} className={cx(i < p.have && 'on')} />)}</span>
          <span className="td-faint">{p.every}</span>
        </div>
      )}
    </div>
  )
}

export default function Rows() {
  useTrack(today)
  const s = today
  const proposed = CHANGES.find((c) => c.tier === 'proposed')!
  const applied = CHANGES.filter((c) => c.tier === 'applied')
  const live = applied.filter((c) => s.changes[c.id] === 'applied').length
  const ready = PACKS.find((p) => s.packs[p.tier] === 'ready')
  const silver = PACKS.find((p) => p.tier === 'silver')!
  const next = EXAMS[0]!
  const waiting = waitingCount(s)
  return (
    <div className="td-lists">
      <section aria-labelledby="td-wait">
        <header className="td-sec"><h2 id="td-wait">Waiting on you</h2><span>{waiting || 'Nothing'}</span></header>
        <ul>
          {TODOS.map((t) => <TodoRow key={t.id} t={t} />)}
          {s.own.map((o, i) => <Row key={o + i} id={`own-${i}`} icon="pen" title={o} sub="Yours · no date yet"><div className="td-acts"><button className="td-link" onClick={() => s.own.splice(i, 1)}>Remove</button></div></Row>)}
          <Row id="c-timed" icon="calendar" tint="var(--primary)" title={`Plux asks: ${proposed.what}?`} sub={s.changes[proposed.id] === 'approved' ? 'Added to Thursdays' : s.changes[proposed.id] === 'declined' ? 'Not added' : proposed.why} dim={s.changes[proposed.id] === 'declined'}>
            <p className="td-note">From {proposed.source}.</p>
            <div className="td-acts">
              {s.changes[proposed.id] === 'proposed' ? <>
                <button className="pill small accent" onClick={() => act.change(proposed.id, 'approved')}>Yes, add it</button>
                <button className="pill small ghosted" onClick={() => act.change(proposed.id, 'declined')}>No</button>
              </> : <button className="td-link" onClick={() => act.change(proposed.id, 'proposed')}>Undo</button>}
            </div>
          </Row>
          <Row id="changes" icon="cycle" title={live ? `Plux changed ${live} ${live === 1 ? 'thing' : 'things'}` : 'Changes undone'} sub={live ? applied.filter((c) => s.changes[c.id] === 'applied').map((c) => c.what).join(' · ') : 'Your plan is as you left it'}>
            {applied.map((c) => (
              <div key={c.id} className={cx('td-change', s.changes[c.id] === 'undone' && 'dim')}>
                <div><p>{c.what}</p><p className="td-faint">{c.why} From {c.source.toLowerCase()}.</p></div>
                <button className="td-link" onClick={() => act.change(c.id, s.changes[c.id] === 'undone' ? 'applied' : 'undone')}>{s.changes[c.id] === 'undone' ? 'Redo' : 'Undo'}</button>
              </div>
            ))}
          </Row>
          <AddOwn />
        </ul>
      </section>

      <section aria-labelledby="td-week">
        <header className="td-sec"><h2 id="td-week">This week</h2><span>{proofs(s)} proofs</span></header>
        <ul>
          <Row id="week" icon="sunrise" tint="var(--primary)" title={`${proofDays(s)} of ${WEEK.target} proof-days`} sub={`Today’s line: ${WEEK.stopMin} min, then Plux stops asking`} meta={<WeekDots />}>
            <div className="td-week">
              {DAYS.map((d, i) => {
                const on = WEEK.proofDays.includes(i) || (i === DAY.idx && s.stepDone)
                const lab = DAY_LABEL[i]
                return <div key={d} className={cx('td-day', on && 'on', i === DAY.idx && 'now', i > DAY.idx && 'later')}><span>{d}</span><i />{lab && <em className={lab.kind}>{lab.word}</em>}</div>
              })}
            </div>
            <div className="td-reckon">
              <p><b>{RECKON.planned}</b> planned · <b>{RECKON.proven}</b> proven · <b>1</b> changed: {RECKON.changed.toLowerCase()}</p>
              <p className="td-note">{RECKON.pattern}</p>
              {s.habit === null ? (
                <div className="td-acts"><span className="td-note">Plan around it?</span>
                  <button className="pill small ghosted" onClick={() => (s.habit = true)}>Yes</button>
                  <button className="pill small ghosted" onClick={() => (s.habit = false)}>No</button>
                </div>
              ) : <div className="td-acts"><span className="td-note">{s.habit ? 'Steps land after dinner on those days.' : 'Not used.'}</span><button className="td-link" onClick={() => (s.habit = null)}>Undo</button></div>}
            </div>
          </Row>
          <Row id="packs" icon="pack" tint="var(--c-mar)" title={ready ? `${ready.word} pack is ready` : 'Packs are charging'} sub={`Silver needs ${silver.need - silver.have} more proof-day`}>
            <div className="td-packs">{PACKS.map((p) => <PackObj key={p.tier} p={p} />)}</div>
            <p className="td-faint">Packs charge on proof-days. Nothing in them expires.</p>
          </Row>
          <Row id="exams" icon="flag" tint="var(--c-lav)" title={`${next.course} ${next.what.split(':')[0]!.toLowerCase()} in ${next.inDays} days`} sub={`${next.what.split(': ')[1] ?? ''}, ${next.when}`}>
            {EXAMS.map((e) => <div key={e.id} className="td-exam"><span>{e.course} · {e.what}</span><span className="td-faint">{e.when} · {e.inDays} days</span></div>)}
            <div className="td-exam">
              <span>{NO_DATE.course} · Mid-sem</span>
              {s.examDate ? <span className="td-faint">{s.examDate} <button className="td-link" onClick={() => (s.examDate = null)}>Change</button></span> : <span className="td-faint">No date yet</span>}
            </div>
            {!s.examDate && <div className="td-acts"><span className="td-note">When is it?</span>{NO_DATE.options.map((o) => <button key={o} className="pill small ghosted" onClick={() => (s.examDate = o)}>{o}</button>)}</div>}
          </Row>
          {s.scenario !== 'exam' && (
            <Row id="weather" icon="storm" tint="var(--c-pis)" title={WEATHER.title} sub={s.smallWeekend ? 'Small days on Saturday and Sunday' : WEATHER.line}>
              <p className="td-note">What slips:</p>
              <ul className="td-ul">{WEATHER.slips.map((x) => <li key={x}>{x}</li>)}</ul>
              <div className="td-acts">
                {s.smallWeekend ? <button className="td-link" onClick={() => (s.smallWeekend = false)}>Undo</button>
                  : <button className="pill small accent" onClick={() => (s.smallWeekend = true)}>Use small days</button>}
              </div>
            </Row>
          )}
        </ul>
      </section>
    </div>
  )
}
