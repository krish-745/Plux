/*
 * You, round 3. Its job: the student's own record (what they proved, what Plux believes and keeps about them, what
 * they earned) and every control over it, correctable in place.
 *
 * Every variant carries every item (inventory from /mvp YouScreen, YouMore, Rewards, economy, you.ts and PRD v2):
 *   identity + wallet + weekly streak · proof by day and by branch (YOU-02) · the two reads (R-033, R-127)
 *   what Plux thinks you know, with That's wrong / I know this as a 60-second check (YOU-10, YOU-04)
 *   Plux calls your bluff (YOU-11) · what Plux noticed, dismiss or correct (YOU-03)
 *   What I keep: sections, sources, Keep this, Edit, Forget, Forget everything, Memory and Pick-ups (KNW-33..35)
 *   Still true? as a stack · history of plan changes and the override with its cost (PLAN-06, R-343)
 *   one pages for end-sems, downloaded locally (R-184) · chalk tiers, stamp book fed by Board and Game, the shop
 *   with limits, and where each buy took effect (ECO-02/11/12) · settings: language, effort, streak (LANG, R-046, R-196)
 *   What changed, after every action. State persists across reloads (fixtures/you.ts).
 *
 *   Ledger    round 2's pick, deeper: proof leads, and the rest of You sits in one drawer of tabs below
 *   Specimen  you as one card on a table, labelled by Plux; each label opens its part in a side drawer
 *   Check-in  Plux opens with "still true?": the stack is the page, everything else waits around it
 *   Passport  a book you page through: identity first, then proof, beliefs, keeps, history, stamps, shop
 *   Term      the semester as one timeline; pick a week and every part of You answers for that week
 */
import { useState, type ReactNode } from 'react'
import { In, Plux, type Screen } from '../kit'
import { BELIEFS, BRANCHES, CHALK, HEAT, KEPT, ONE_PAGES, PLAN_CHANGES, dayLabel, heatBranch, lifetime, tierOf, useYou, type Branch } from '../fixtures/you'
import {
  Beliefs, BranchBars, ChalkBox, Changes, CheckLayer, ClaimOffer, Effects, Heatmap, History, KeepList, Ledger as LedgerChart, Observed,
  OnePages, Reads, Sec, Settings, Shop, StampBook, StillTrue, Wallet,
} from './you-parts'
import './you.css'

const cx = (...c: (string | false | undefined | null)[]) => c.filter(Boolean).join(' ')

function Who() {
  return (
    <div className="row" style={{ ['--g' as string]: '14px' }}>
      <span className="yo-avatar" aria-hidden>R</span>
      <span className="col" style={{ ['--g' as string]: '2px' }}>
        <b className="h1">Riya</b>
        <span className="s soft">Backend at a product company, by August 2027 · Sem 5</span>
      </span>
    </div>
  )
}

/* ── 1. Ledger ─────────────────────────────────────── */
const DRAWER = ['What I keep', 'Still true?', 'Noticed', 'History', 'One pages', 'Stamps and chalk', 'Shop', 'Settings'] as const
function LedgerV() {
  const [branch, setBranch] = useState<Branch | null>(null)
  const [tab, setTab] = useState<(typeof DRAWER)[number]>('What I keep')
  return (
    <div className="page yo">
      <In i={0} className="row between"><Who /><Wallet /></In>
      <div className="yo-ledger-grid">
        <In i={1} className="col" style={{ ['--g' as string]: '32px' }}>
          <Sec title="Your proof" aside={<span className="c">Everything here shapes your plan. Change anything.</span>}>
            <Heatmap branch={branch} onBranch={setBranch} fill />
          </Sec>
          <Sec title={branch ? `What Plux thinks you know: ${branch}` : 'What Plux thinks you know'}>
            <ClaimOffer />
            <Beliefs branch={branch} />
          </Sec>
        </In>
        <In i={2} className="col yo-side" style={{ ['--g' as string]: '32px' }}>
          <Sec title="By branch"><BranchBars branch={branch} onBranch={setBranch} /></Sec>
          <Sec title="Two reads"><Reads /></Sec>
          <Sec title="Points"><LedgerChart /></Sec>
          <Changes />
        </In>
      </div>
      <In i={3} className="yo-drawer">
        <nav className="row wrap" style={{ ['--g' as string]: '4px' }}>
          {DRAWER.map((d) => <button key={d} className="chip" data-on={tab === d ? '' : undefined} onClick={() => setTab(d)}>{d}</button>)}
        </nav>
        <div className="yo-drawer-body" key={tab}>
          {tab === 'What I keep' && <KeepList flat />}
          {tab === 'Still true?' && <StillTrue />}
          {tab === 'Noticed' && <Observed />}
          {tab === 'History' && <History />}
          {tab === 'One pages' && <OnePages />}
          {tab === 'Stamps and chalk' && <div className="col" style={{ ['--g' as string]: '24px' }}><ChalkBox big /><StampBook /></div>}
          {tab === 'Shop' && <div className="col" style={{ ['--g' as string]: '20px' }}><Shop /><Effects /></div>}
          {tab === 'Settings' && <Settings />}
        </div>
      </In>
      <CheckLayer />
    </div>
  )
}

/* ── 2. Specimen ───────────────────────────────────── */
type Part = 'proof' | 'know' | 'keep' | 'noticed' | 'history' | 'pages' | 'stamps' | 'shop' | 'settings'
const LABELS: { id: Part; t: string; y: number; side: 'l' | 'r' }[] = [
  { id: 'proof', t: 'Proof', y: 6, side: 'l' },
  { id: 'know', t: 'What Plux thinks you know', y: 28, side: 'l' },
  { id: 'keep', t: 'What Plux keeps', y: 50, side: 'l' },
  { id: 'noticed', t: 'Noticed', y: 72, side: 'l' },
  { id: 'stamps', t: 'Stamps and chalk', y: 2, side: 'r' },
  { id: 'shop', t: 'Shop', y: 22, side: 'r' },
  { id: 'history', t: 'History', y: 42, side: 'r' },
  { id: 'pages', t: 'One pages', y: 62, side: 'r' },
  { id: 'settings', t: 'Settings', y: 82, side: 'r' },
]
function useSummary(): Record<Part, string> {
  const s = useYou()
  const proven = BELIEFS.filter((b) => s.beliefs[b.id] === 'proven').length
  const waiting = s.kept.filter((k) => k.state === 'proposed').length
  const t = tierOf(lifetime(s))
  const stamps = Object.values(s.stamps).reduce((a, b) => a + b, 0)
  return {
    proof: `${HEAT.reduce((a, b) => a + b, 0)} proofs in 12 weeks`,
    know: `${proven} of ${BELIEFS.length} proven${s.claim === 'open' ? ' · 1 claim to prove' : ''}`,
    keep: `${s.kept.length} things${waiting ? ` · ${waiting} waits for your tap` : ''}${s.paused ? ' · paused' : ''}`,
    noticed: `${3 - s.dismissed.length} notes`,
    stamps: `${stamps} stamps · tier ${t.tier}`,
    shop: `${s.points} points to spend`,
    history: `${PLAN_CHANGES.length} changes · 1 override`,
    pages: `${ONE_PAGES.length} sheets for end-sems`,
    settings: `${s.lang} · ${s.effort} · ${s.streakMode.toLowerCase()} streak`,
  }
}
function PartBody({ id }: { id: Part }) {
  const [branch, setBranch] = useState<Branch | null>(null)
  if (id === 'proof') return <div className="col" style={{ ['--g' as string]: '24px' }}><Heatmap branch={branch} onBranch={setBranch} /><BranchBars branch={branch} onBranch={setBranch} /><Reads /></div>
  if (id === 'know') return <div className="col"><ClaimOffer /><Beliefs compact /></div>
  if (id === 'keep') return <div className="col" style={{ ['--g' as string]: '28px' }}><StillTrue /><KeepList /></div>
  if (id === 'noticed') return <Observed />
  if (id === 'history') return <History />
  if (id === 'pages') return <OnePages shape="list" />
  if (id === 'stamps') return <div className="col" style={{ ['--g' as string]: '24px' }}><ChalkBox big /><StampBook cols={4} /><LedgerChart /></div>
  if (id === 'shop') return <div className="col" style={{ ['--g' as string]: '20px' }}><Shop layout="list" /><Effects /></div>
  return <Settings />
}
function SpecimenV() {
  const s = useYou()
  const sum = useSummary()
  const [open, setOpen] = useState<Part | null>(null)
  const t = tierOf(lifetime(s))
  return (
    <div className={cx('page yo yo-spec', open && 'drawer-open')}>
      <div className="yo-spec-table">
        <svg className="yo-spec-lines" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden>
          {LABELS.map((l) => <line key={l.id} x1={l.side === 'l' ? 25 : 75} y1={l.y + 5} x2={l.side === 'l' ? 36 : 64} y2={22 + l.y * 0.55} data-on={open === l.id ? '' : undefined} vectorEffect="non-scaling-stroke" />)}
        </svg>
        <In i={0} className="yo-specimen" style={{ ['--chalk' as string]: CHALK[t.tier] }}>
          <span className="yo-spec-art"><Plux size={56} /></span>
          <b className="h1">Riya</b>
          <span className="s soft">Backend engineer by Aug 2027</span>
          <span className="yo-spec-heat" aria-hidden>{HEAT.slice(-28).map((v, i) => <i key={i} data-v={v} />)}</span>
          <Wallet compact />
          <span className="row wrap" style={{ ['--g' as string]: '4px', justifyContent: 'center' }}>
            {BELIEFS.slice(0, 6).map((b) => <span key={b.id} className="yo-pword" data-p={s.beliefs[b.id]}>{b.t}</span>)}
          </span>
          {s.changes[0] && <span className="yo-spec-last col" key={s.changes[0].id} style={{ ['--g' as string]: '0' }}><b className="s">{s.changes[0].t}</b><span className="c">{s.changes[0].where ? `Took effect in ${s.changes[0].where}` : ''}</span></span>}
        </In>
        {LABELS.map((l, k) => (
          <In key={l.id} i={k + 1} className={cx('yo-label', l.side, open === l.id && 'on')} style={{ top: `${l.y}%` }}>
            <button onClick={() => setOpen(open === l.id ? null : l.id)}>
              <b className="s">{l.t}</b>
              <span className="c">{sum[l.id]}</span>
            </button>
          </In>
        ))}
      </div>
      <aside className={cx('yo-side-drawer', open && 'open')} aria-hidden={!open}>
        {open && (
          <>
            <div className="row between"><h2 className="h2">{LABELS.find((l) => l.id === open)!.t}</h2><button className="btn sm sec" onClick={() => setOpen(null)}>Close</button></div>
            <div className="yo-side-drawer-body" key={open}><PartBody id={open} /></div>
            <Changes max={3} />
          </>
        )}
      </aside>
      <CheckLayer />
    </div>
  )
}

/* ── 3. Check-in ───────────────────────────────────── */
function CheckInV() {
  const s = useYou()
  const [branch, setBranch] = useState<Branch | null>(null)
  const [more, setMore] = useState<'keep' | 'noticed' | 'history' | 'pages' | 'settings'>('keep')
  const left = s.kept.filter((k) => k.state === 'kept' && !k.checked).length
  return (
    <div className="page yo">
      <In i={0} className="row between"><Who /><Wallet /></In>
      <div className="yo-ci">
        <In i={1} className="col yo-ci-main" style={{ ['--g' as string]: '20px' }}>
          <div className="row" style={{ ['--g' as string]: '12px', alignItems: 'flex-start' }}>
            <Plux size={36} />
            <p className="yo-bubble s">{left ? `It’s been two weeks. Here’s what I keep about you. Still true? ${left} to go.` : 'Thanks. That’s everything for this fortnight.'}</p>
          </div>
          <StillTrue />
          <Sec title="And what I think you know"><ClaimOffer /><Beliefs compact branch={branch} /></Sec>
        </In>
        <In i={2} className="col" style={{ ['--g' as string]: '32px' }}>
          <Sec title="Your proof"><Heatmap branch={branch} onBranch={setBranch} cell={11} /><BranchBars branch={branch} onBranch={setBranch} /></Sec>
          <Sec title="Two reads"><Reads /></Sec>
          <Changes max={3} />
        </In>
        <In i={3} className="col" style={{ ['--g' as string]: '32px' }}>
          <Sec title="Chalk"><ChalkBox /></Sec>
          <Sec title="Stamp book"><StampBook cols={3} /></Sec>
          <Sec title="Shop"><Shop layout="list" /></Sec>
          <Effects />
        </In>
      </div>
      <In i={4} className="yo-drawer">
        <nav className="row wrap" style={{ ['--g' as string]: '4px' }}>
          {([['keep', 'Everything I keep'], ['noticed', 'Noticed'], ['history', 'History'], ['pages', 'One pages'], ['settings', 'Settings']] as const).map(([k, t]) => (
            <button key={k} className="chip" data-on={more === k ? '' : undefined} onClick={() => setMore(k)}>{t}</button>
          ))}
        </nav>
        <div className="yo-drawer-body" key={more}>
          {more === 'keep' && <KeepList flat />}
          {more === 'noticed' && <Observed />}
          {more === 'history' && <History />}
          {more === 'pages' && <OnePages />}
          {more === 'settings' && <Settings />}
        </div>
      </In>
      <CheckLayer />
    </div>
  )
}

/* ── 4. Passport ───────────────────────────────────── */
function PassportId() {
  const s = useYou()
  const t = tierOf(lifetime(s))
  return (
    <div className="col" style={{ ['--g' as string]: '18px' }}>
      <div className="row" style={{ ['--g' as string]: '16px', alignItems: 'flex-start' }}>
        <span className="yo-photo" style={{ ['--chalk' as string]: CHALK[t.tier] }}><Plux size={44} /></span>
        <dl className="yo-id">
          <dt className="c">Name</dt><dd className="h2">Riya</dd>
          <dt className="c">Going for</dt><dd className="s">Backend at a product company, by August 2027</dd>
          <dt className="c">Plux talks in</dt><dd className="s">{s.lang}</dd>
        </dl>
      </div>
      <Wallet />
      <p className="c">Everything in this book shapes your plan. Change or remove anything.</p>
    </div>
  )
}
function PassProof() {
  const [branch, setBranch] = useState<Branch | null>(null)
  return <div className="col" style={{ ['--g' as string]: '20px' }}><Heatmap branch={branch} onBranch={setBranch} cell={12} /><BranchBars branch={branch} onBranch={setBranch} /><Reads /></div>
}
const SPREADS: { t: string; lt: string; rt: string; l: () => ReactNode; r: () => ReactNode }[] = [
  { t: 'You', lt: 'Holder', rt: 'Proof', l: () => <PassportId />, r: () => <PassProof /> },
  { t: 'Beliefs', lt: 'What Plux thinks you know', rt: 'You said, Plux noticed', l: () => <Beliefs compact />, r: () => <div className="col" style={{ ['--g' as string]: '20px' }}><ClaimOffer /><Observed /></div> },
  { t: 'Keeps', lt: 'What Plux keeps', rt: 'Still true?', l: () => <KeepList flat />, r: () => <StillTrue /> },
  { t: 'History', lt: 'What changed in your plan', rt: 'One pages', l: () => <History />, r: () => <OnePages shape="list" /> },
  { t: 'Stamps', lt: 'Stamp book', rt: 'Chalk', l: () => <StampBook cols={3} />, r: () => <div className="col" style={{ ['--g' as string]: '24px' }}><ChalkBox big /><LedgerChart /></div> },
  { t: 'Shop', lt: 'Shop', rt: 'Where it shows', l: () => <Shop layout="list" />, r: () => <div className="col" style={{ ['--g' as string]: '24px' }}><Effects /><Changes max={3} /></div> },
  { t: 'Settings', lt: 'Settings', rt: 'What changed', l: () => <Settings />, r: () => <Changes max={6} /> },
]
function PassportV() {
  const [p, setP] = useState(0)
  const [dir, setDir] = useState(1)
  const go = (n: number) => { if (n < 0 || n >= SPREADS.length) return; setDir(n > p ? 1 : -1); setP(n) }
  const sp = SPREADS[p]!
  return (
    <div className="page yo yo-pass-page">
      <div className="yo-pass">
        <nav className="yo-pass-tabs" aria-label="Pages">
          {SPREADS.map((x, k) => <button key={x.t} data-on={k === p ? '' : undefined} onClick={() => go(k)}>{x.t}</button>)}
        </nav>
        <div className="yo-book" key={p} data-dir={dir < 0 ? 'back' : 'fwd'}>
          <section className="yo-leaf l"><span className="c yo-leaf-t">{sp.lt}</span>{sp.l()}<span className="yo-folio c num">{p * 2 + 1}</span></section>
          <section className="yo-leaf r"><span className="c yo-leaf-t">{sp.rt}</span>{sp.r()}<span className="yo-folio c num">{p * 2 + 2}</span></section>
        </div>
        <div className="row between yo-pass-foot">
          <button className="btn sm sec" disabled={p === 0} onClick={() => go(p - 1)}>Back a page</button>
          <span className="c num">{p + 1} of {SPREADS.length}</span>
          <button className="btn sm sec" disabled={p === SPREADS.length - 1} onClick={() => go(p + 1)}>Next page</button>
        </div>
      </div>
      <CheckLayer />
    </div>
  )
}

/* ── 5. Term ───────────────────────────────────────── */
const STAMP_WEEKS: Record<number, string[]> = { 3: ['Called it'], 6: ['Comeback'], 9: ['Clutch', 'Week kept'], 10: ['Level up'], 11: ['First try'] }
const weekOf = (day: number) => Math.min(11, Math.floor((day - 6) / 7))
function TermV() {
  const s = useYou()
  const [wk, setWk] = useState(11)
  const [branch, setBranch] = useState<Branch | null>(null)
  const weekDays = (w: number) => HEAT.slice(w * 7, w * 7 + 7)
  const keptIn = (w: number) => s.kept.filter((k) => weekOf(k.day) === w)
  const changesIn = (w: number) => PLAN_CHANGES.filter((c) => weekOf(c.day) === w)
  const proofs = weekDays(wk).reduce((a, b) => a + b, 0)
  const top = [...new Set(weekDays(wk).map((_, d) => heatBranch(wk * 7 + d)))].slice(0, 2)
  const weeks = Array.from({ length: 12 }, (_, w) => w)
  return (
    <div className="page yo">
      <In i={0} className="row between"><Who /><Wallet /></In>
      <In i={1} className="yo-term">
        <div className="yo-term-rows">
          <span className="c">Proof</span>
          <div className="yo-term-track">{weeks.map((w) => (
            <button key={w} className={cx('yo-term-wk', w === wk && 'on')} onClick={() => setWk(w)} aria-label={`Week of ${dayLabel(w * 7)}`}>
              <span className="yo-term-bar" style={{ ['--h' as string]: weekDays(w).reduce((a, b) => a + b, 0) / 20 }} />
            </button>
          ))}</div>
          <span className="c">Stamps</span>
          <div className="yo-term-track">{weeks.map((w) => <span key={w} className={cx('yo-term-cell', w === wk && 'on')}>{(STAMP_WEEKS[w] ?? []).map((x) => <i key={x} className="yo-mini-seal" title={x} />)}</span>)}</div>
          <span className="c">Plux learned</span>
          <div className="yo-term-track">{weeks.map((w) => <span key={w} className={cx('yo-term-cell', w === wk && 'on')}>{KEPT.filter((k) => weekOf(k.day) === w).map((k) => <i key={k.id} className="yo-mini-pin" title={k.fact} />)}</span>)}</div>
          <span className="c">Plan changed</span>
          <div className="yo-term-track">{weeks.map((w) => <span key={w} className={cx('yo-term-cell', w === wk && 'on')}>{changesIn(w).map((c) => <i key={c.id} className="yo-mini-dot" data-size={c.size} title={c.what} />)}</span>)}</div>
          <span />
          <div className="yo-term-track">{weeks.map((w) => <span key={w} className="c num yo-term-date">{w % 2 === 0 ? dayLabel(w * 7) : ''}</span>)}</div>
        </div>
        <div className="yo-term-ahead">
          <span className="c">Ahead</span>
          {ONE_PAGES.slice(0, 2).map((p) => <span key={p.id} className="yo-exam"><b className="s">{p.exam}</b><span className="c">One page ready</span></span>)}
        </div>
      </In>
      <In i={2} className="yo-week card sunk" key={wk}>
        <b className="h2">Week of {dayLabel(wk * 7)}</b>
        <div className="yo-week-cols">
          <span className="col" style={{ ['--g' as string]: '2px' }}><span className="c">Proved</span><b className="s num">{proofs} {proofs === 1 ? 'proof' : 'proofs'}, mostly {top.join(' and ')}</b></span>
          <span className="col" style={{ ['--g' as string]: '2px' }}><span className="c">Stamps</span><b className="s">{(STAMP_WEEKS[wk] ?? ['None']).join(', ')}</b></span>
          <span className="col" style={{ ['--g' as string]: '2px' }}><span className="c">Plux learned</span><b className="s">{keptIn(wk).map((k) => k.fact).join('; ') || 'Nothing new'}</b></span>
          <span className="col" style={{ ['--g' as string]: '2px' }}><span className="c">Plan changed</span><b className="s">{changesIn(wk).map((c) => c.what).join('; ') || 'Nothing'}</b></span>
        </div>
      </In>
      <div className="yo-term-grid">
        <In i={3} className="col" style={{ ['--g' as string]: '32px' }}>
          <Sec title="What Plux thinks you know">
            <div className="row wrap" style={{ ['--g' as string]: '4px' }}>{BRANCHES.map((b) => <button key={b} className="chip line" data-on={branch === b ? '' : undefined} onClick={() => setBranch(branch === b ? null : b)}>{b}</button>)}</div>
            <ClaimOffer />
            <Beliefs compact branch={branch} />
          </Sec>
          <Sec title="Two reads"><Reads /></Sec>
          <Sec title="Noticed"><Observed /></Sec>
          <Sec title="History"><History /></Sec>
        </In>
        <In i={4} className="col" style={{ ['--g' as string]: '32px' }}>
          <Sec title="What Plux keeps"><KeepList /></Sec>
          <Sec title="Still true?"><StillTrue /></Sec>
        </In>
        <In i={5} className="col" style={{ ['--g' as string]: '32px' }}>
          <Changes />
          <Sec title="Chalk"><ChalkBox /></Sec>
          <Sec title="Stamp book"><StampBook cols={3} /></Sec>
          <Sec title="Shop"><Shop layout="list" /><Effects /></Sec>
          <Sec title="One pages"><OnePages shape="list" /></Sec>
          <Sec title="Settings"><Settings /></Sec>
        </In>
      </div>
      <CheckLayer />
    </div>
  )
}

export const you: Screen = {
  id: 'you',
  label: 'You',
  tab: 'You',
  variants: [
    { name: 'Ledger', axis: 'proof leads; the rest of You sits in one drawer of tabs', render: () => <LedgerV /> },
    { name: 'Specimen', axis: 'you as one card, labelled by Plux; each label opens its part', render: () => <SpecimenV /> },
    { name: 'Check-in', axis: 'Plux opens with “still true?”; the stack is the page', render: () => <CheckInV /> },
    { name: 'Passport', axis: 'a book you page through, identity first', render: () => <PassportV /> },
    { name: 'Term', axis: 'the semester as one timeline; pick a week and You answers for it', render: () => <TermV /> },
  ],
}
