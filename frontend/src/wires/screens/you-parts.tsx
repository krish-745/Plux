/*
 * You, round 3: the working parts every You variant is built from. Each variant arranges them differently, but every
 * one carries all of them (the product lead's rule: variants differ in presentation, never in features).
 * State lives in ../fixtures/you.ts and survives a reload.
 */
import { useEffect, useState, useSyncExternalStore, type ReactNode } from 'react'
import { Ring } from '../kit'
import {
  BELIEFS, BRANCHES, CHALK, CHALK_NAME, CHECK_QS, CLAIM, CLAIM_QS, EARNED, EFFORTS, HEAT, INCOMING, LANGS, LANG_SAMPLE, ONE_PAGES, OBSERVED,
  OVERRIDE, PLAN_CHANGES, PROOF_ORDER, PROOF_WORD, READS, SECTIONS, SHOP, STAMPS, STAMP_LAST,
  dayLabel, heatBranch, lifetime, resetYou, set, tierAt, tierOf, useYou,
  type Belief, type Branch, type ShopItem, type YouState,
} from '../fixtures/you'

const cx = (...c: (string | false | undefined | null)[]) => c.filter(Boolean).join(' ')

/* ── Buying: an effect that isn't available is never charged for ───────── */
export function cantBuy(s: YouState, it: ShopItem): string | null {
  if (it.id === 'character') return 'No new character is ready in Arena yet. Nothing is charged until one is.'
  if (it.id === 'second-look' && s.questHours <= 0) return 'No quest is running, so there’s nothing to extend'
  if (it.id === 'freeze' && s.freezes >= 2) return 'You hold 2 already'
  if (it.id === 'pack' && s.packWeekBought) return 'Back next week'
  if (s.points < it.price) return `${it.price - s.points} short`
  return null
}
export function buy(it: ShopItem) {
  set((s) => {
    if (cantBuy(s, it)) return {}
    const base = { points: s.points - it.price, spent: s.spent + it.price, bought: [...s.bought, it.id] }
    if (it.id === 'freeze') return { ...base, freezes: s.freezes + 1 }
    if (it.id === 'pack') return { ...base, packWeekBought: true, packWaiting: s.packWaiting + 1 }
    if (it.id === 'hint') return { ...base, hintOnTries: s.hintOnTries + 1 }
    if (it.id === 'second-look') return { ...base, questHours: s.questHours + 48 }
    if (it.id === 'theme') return { ...base, theme: 'Slate' as const }
    return base
  }, { t: `Bought: ${it.t.split(':')[0]}`, detail: `−${it.price} points. ${it.effect}. Your tier doesn’t drop: spending never lowers it.`, where: it.where })
}

/* ── Proof moves only on a check's result (YOU-10, YOU-11) ────────────── */
type CheckFor = { kind: 'dispute' | 'testout' | 'claim'; id: string; title: string }
let check: CheckFor | null = null
const checkSubs = new Set<() => void>()
const setCheck = (c: CheckFor | null) => ((check = c), checkSubs.forEach((f) => f()))
export const openCheck = (c: CheckFor) => setCheck(c)
const useCheckState = () => useSyncExternalStore((f) => (checkSubs.add(f), () => checkSubs.delete(f)), () => check, () => null)

function finishCheck(c: CheckFor, right: number) {
  const pass = right >= 2
  if (c.kind === 'claim') {
    set(
      (s) => (pass ? { claim: 'proved' as const, stamps: { ...s.stamps, 'Called it': s.stamps['Called it'] + 1 } } : { claim: 'missed' as const }),
      pass
        ? { t: 'Called it: you proved Hashing', detail: 'New stamp in your book. Hashing is In progress now; one more strong pass proves it.', where: 'You' }
        : { t: 'Hashing stays on your plan', detail: `${right} of 3. The check still counts as evidence.`, where: 'Plan' },
    )
    return
  }
  const b = BELIEFS.find((x) => x.id === c.id)!
  set(
    (s) => {
      if (!pass) return {}
      const i = PROOF_ORDER.indexOf(s.beliefs[c.id]!)
      return { beliefs: { ...s.beliefs, [c.id]: PROOF_ORDER[Math.min(3, i + 1)]! } }
    },
    pass
      ? { t: `${b.t} moved up`, detail: `${right} of 3 on the 60-second check. Plux changed what it thinks; your plan follows.`, where: 'Plan' }
      : { t: `${b.t} stays where it was`, detail: `${right} of 3. Plux doesn’t change its mind on a claim alone; the check counts as evidence.`, where: 'You' },
  )
}

/** The 60-second check, over whatever variant is open. Sample questions: a fixture, not a validated check. */
export function CheckLayer() {
  const c = useCheckState()
  const [i, setI] = useState(0)
  const [right, setRight] = useState(0)
  const [picked, setPicked] = useState<number | null>(null)
  const [left, setLeft] = useState(60)
  const [done, setDone] = useState(false)
  useEffect(() => { setI(0); setRight(0); setPicked(null); setLeft(60); setDone(false) }, [c])
  useEffect(() => {
    if (!c || done) return
    const t = window.setInterval(() => setLeft((x) => Math.max(0, x - 1)), 1000)
    return () => window.clearInterval(t)
  }, [c, done])
  if (!c) return null
  const q = (c.kind === 'claim' ? CLAIM_QS : CHECK_QS)[i]!
  const pick = (k: number) => {
    if (picked !== null) return
    setPicked(k)
    const r = right + (k === q.ok ? 1 : 0)
    setRight(r)
    window.setTimeout(() => {
      if (i < 2) { setI(i + 1); setPicked(null) } else { setDone(true); finishCheck(c, r) }
    }, 520)
  }
  return (
    <div className="yo-scrim" role="dialog" aria-label={c.title} onClick={(e) => e.target === e.currentTarget && done && setCheck(null)}>
      <div className="yo-check card up">
        <div className="row between">
          <b className="h3">{c.title}</b>
          <span className="tag num">{done ? 'Done' : `${left}s`}</span>
        </div>
        <div className="yo-check-dots">{[0, 1, 2].map((k) => <i key={k} data-on={k < i || done ? '' : undefined} data-now={k === i && !done ? '' : undefined} />)}</div>
        {!done ? (
          <>
            <p className="h2">{q.q}</p>
            <div className="col" style={{ ['--g' as string]: '8px' }}>
              {q.a.map((a, k) => (
                <button key={a} className={cx('yo-opt', picked !== null && k === q.ok && 'ok', picked === k && k !== q.ok && 'no')} onClick={() => pick(k)}>{a}</button>
              ))}
            </div>
            <p className="c">Mistakes cost nothing here. Feedback comes at the end.</p>
          </>
        ) : (
          <>
            <p className="d2 num">{right} of 3</p>
            <p className="s soft">{right >= 2 ? 'That’s a pass. What Plux thinks of this card moves up, and the plan follows.' : 'Not a pass this time. Nothing moves on a claim alone; this still counts as evidence.'}</p>
            <div className="row"><button className="btn pri" onClick={() => setCheck(null)}>Back to You</button></div>
          </>
        )}
        <p className="c faint">Fixture questions. Real checks come from the question bank.</p>
      </div>
    </div>
  )
}

/* ── What changed: every action on You says what it did, and where ────── */
export function Changes({ max = 4, title = 'What changed' }: { max?: number; title?: string }) {
  const s = useYou()
  return (
    <section className="yo-changes" aria-live="polite">
      <b className="h3">{title}</b>
      {s.changes.length === 0 ? <p className="c">Nothing yet. Buy, keep, forget or prove something and it shows here, with where it took effect.</p> : (
        <ol className="col" style={{ ['--g' as string]: '10px' }}>
          {s.changes.slice(0, max).map((c, k) => (
            <li key={c.id} className={cx('yo-change', k === 0 && 'new')}>
              <span className="row between"><b className="s">{c.t}</b>{c.where && <span className="tag">{c.where}</span>}</span>
              {c.detail && <span className="c">{c.detail}</span>}
            </li>
          ))}
        </ol>
      )}
    </section>
  )
}

/* ── Identity: who, aiming where, and the numbers that are theirs ─────── */
export function Wallet({ compact }: { compact?: boolean }) {
  const s = useYou()
  const t = tierOf(lifetime(s))
  return (
    <div className={cx('yo-wallet', compact && 'compact')}>
      <span className="stat num"><i className="yo-coin" />{s.points} points</span>
      <span className="stat num"><span className="yo-chalk-dot" style={{ background: CHALK[t.tier] }} />{CHALK_NAME[t.tier]} chalk</span>
      <span className="stat num"><StreakRing />{s.streakMode === 'Weekly' ? '6 weeks' : '23 days'}</span>
      {!compact && <span className="stat num">{s.freezes} {s.freezes === 1 ? 'freeze' : 'freezes'}</span>}
    </div>
  )
}
export function StreakRing() {
  const s = useYou()
  const v = s.streakMode === 'Weekly' ? (3 / s.target) * 100 : 100
  return <Ring v={Math.min(100, v)} size={20} stroke={3}>{''}</Ring>
}

/* ── Chalk tiers: a box of eleven sticks, the lifetime total fills it (ECO-12) ── */
export function ChalkBox({ big }: { big?: boolean }) {
  const s = useYou()
  const total = lifetime(s)
  const t = tierOf(total)
  return (
    <div className={cx('yo-chalkbox', big && 'big')}>
      <div className="yo-sticks" role="img" aria-label={`Tier ${t.tier} of 10, ${CHALK_NAME[t.tier]}`}>
        {CHALK.map((c, k) => (
          <i key={c} data-have={k <= t.tier ? '' : undefined} data-next={k === t.tier + 1 ? '' : undefined} style={{ ['--c' as string]: c, ['--p' as string]: k === t.tier + 1 ? t.part : k <= t.tier ? 1 : 0 }} title={`${CHALK_NAME[k]} · ${tierAt(k)} lifetime`} />
        ))}
      </div>
      <div className="col" style={{ ['--g' as string]: '2px' }}>
        <b className="s">{CHALK_NAME[t.tier]} is your newest chalk</b>
        <span className="c num">{total} earned in all. {t.toNext} more for {CHALK_NAME[t.tier + 1] ?? 'a star'}. Spending never lowers this.</span>
      </div>
    </div>
  )
}

/* ── Stamp book: the moments worth keeping, fed by the Board and the Game (ECO-11) ── */
export function StampBook({ cols = 7 }: { cols?: number }) {
  const s = useYou()
  const [open, setOpen] = useState<string | null>(null)
  const st = STAMPS.find((x) => x.id === open)
  return (
    <div className="col">
      <div className="yo-stamps" style={{ ['--cols' as string]: cols }}>
        {STAMPS.map((x, k) => {
          const n = s.stamps[x.id]
          return (
            <button key={x.id} className={cx('yo-stamp', n === 0 && 'empty', open === x.id && 'on')} style={{ ['--rot' as string]: `${((k * 37) % 13) - 6}deg` }} onClick={() => setOpen(open === x.id ? null : x.id)}>
              <span className="yo-seal"><i />{n > 0 && <b className="num">×{n}</b>}</span>
              <span className="s">{x.id}</span>
              <span className="c">{x.src}</span>
            </button>
          )
        })}
      </div>
      {st && <p className="c yo-stamp-why"><b>{st.id}:</b> {st.line}. Last: {STAMP_LAST[st.id]}. Stamps pay nothing.</p>}
    </div>
  )
}

/* ── The shop, with its limits, and where each buy shows up ───────────── */
export function Shop({ layout = 'grid' }: { layout?: 'grid' | 'shelf' | 'list' }) {
  const s = useYou()
  const [why, setWhy] = useState<string | null>(null)
  return (
    <div className="col">
      <div className={cx('yo-shop', layout)}>
        {SHOP.map((it) => {
          const no = cantBuy(s, it)
          const has = s.bought.filter((b) => b === it.id).length
          return (
            <div key={it.id} className={cx('yo-item', no && 'no')}>
              <span className="yo-item-art" aria-hidden><i /></span>
              <b className="s">{it.t}</b>
              <span className="c">{it.limit ?? `Shows in ${it.where}`}</span>
              <span className="row between">
                <span className="num s">{it.price}</span>
                {no ? (
                  <button className="btn sm sec" onClick={() => setWhy(why === it.id ? null : it.id)}>{it.id === 'character' ? 'Not yet' : 'Why not?'}</button>
                ) : (
                  <button className="btn sm pri" onClick={() => buy(it)}>Buy</button>
                )}
              </span>
              {why === it.id && no && <span className="c yo-why">{no}</span>}
              {has > 0 && <span className="c yo-has">Bought {has === 1 ? 'once' : `${has} times`}: {it.effect.toLowerCase()}</span>}
            </div>
          )
        })}
      </div>
      <p className="c">Deeper cards are bought on Plan’s branches. Nothing here is needed for your goal. Prices are untested (ECO-02).</p>
    </div>
  )
}

/** Where purchases took effect: small windows onto Today, the Board and Arena, so a buy visibly does something. */
export function Effects() {
  const s = useYou()
  return (
    <div className="yo-effects">
      <div className="yo-eff">
        <span className="c">Today</span>
        <b className="s">{s.packWaiting ? `${s.packWaiting} bronze pack waiting` : 'No extra pack'}</b>
        {s.packWaiting > 0 && <span className="yo-pack" aria-hidden />}
        <span className="c num">Graph sprint quest: {s.questHours} h left · {s.freezes} {s.freezes === 1 ? 'freeze' : 'freezes'}</span>
      </div>
      <div className={cx('yo-eff', s.theme === 'Slate' && 'slate')}>
        <span className="c">Board</span>
        <b className="s">{s.theme} theme</b>
        <span className="yo-board-mini" aria-hidden><i /><i /><i /></span>
        <span className="c">Tries card: {s.hintOnTries ? `${s.hintOnTries} hint waiting` : 'no hint bought'}</span>
      </div>
      <div className="yo-eff">
        <span className="c">Arena</span>
        <b className="s">3 interviewers</b>
        <span className="c">A fourth isn’t ready, so it isn’t for sale yet.</span>
      </div>
    </div>
  )
}

/* ── Proof by day (YOU-02): 12 weeks, filter by branch, hover a day ──── */
export function Heatmap({ branch, onBranch, cell = 14, fill }: { branch?: Branch | null; onBranch?: (b: Branch | null) => void; cell?: number; fill?: boolean }) {
  const [hover, setHover] = useState<number | null>(null)
  const total = HEAT.reduce((a, b) => a + b, 0)
  return (
    <div className="col" style={{ ['--g' as string]: '10px' }}>
      <div className={cx('yo-heat', fill && 'fill')} style={{ ['--cell' as string]: `${cell}px` }} onMouseLeave={() => setHover(null)}>
        {HEAT.map((v, i) => {
          const dim = branch && heatBranch(i) !== branch
          return <i key={i} data-v={dim ? 0 : v} data-hover={hover === i ? '' : undefined} onMouseEnter={() => setHover(i)} />
        })}
      </div>
      <span className="c num">{hover !== null ? `${dayLabel(hover)}: ${HEAT[hover]} ${HEAT[hover] === 1 ? 'proof' : 'proofs'}, mostly ${heatBranch(hover)}` : `${total} proofs in 12 weeks. Hover a day.`}</span>
      {onBranch && (
        <div className="row wrap" style={{ ['--g' as string]: '6px' }}>
          <button className="chip" data-on={!branch ? '' : undefined} onClick={() => onBranch(null)}>All</button>
          {BRANCHES.map((b) => <button key={b} className="chip" data-on={branch === b ? '' : undefined} onClick={() => onBranch(b)}>{b}</button>)}
        </div>
      )}
    </div>
  )
}

/** Proof per branch: share of each branch's cards proven. */
export function BranchBars({ branch, onBranch }: { branch?: Branch | null; onBranch?: (b: Branch | null) => void }) {
  const s = useYou()
  return (
    <div className="col" style={{ ['--g' as string]: '10px' }}>
      {BRANCHES.map((b) => {
        const cards = BELIEFS.filter((x) => x.b === b)
        const proven = cards.filter((x) => s.beliefs[x.id] === 'proven').length
        return (
          <button key={b} className={cx('yo-bbar', branch === b && 'on')} onClick={() => onBranch?.(branch === b ? null : b)}>
            <span className="row between"><span className="s">{b}</span><span className="c num">{proven} of {cards.length}</span></span>
            <span className="yo-bbar-track">{cards.map((x) => <i key={x.id} data-p={s.beliefs[x.id]} />)}</span>
          </button>
        )
      })}
    </div>
  )
}

/** The two reads, each shown only once there's enough data (R-033, R-127). */
export function Reads() {
  const { sure, solo } = READS
  const soloReady = solo.tried >= solo.min
  return (
    <div className="col" style={{ ['--g' as string]: '14px' }}>
      <div className="row" style={{ ['--g' as string]: '10px' }}>
        <Ring v={Math.round((sure.right / sure.total) * 100)} size={52} stroke={5}>{sure.right}</Ring>
        <span className="col" style={{ ['--g' as string]: '0' }}><b className="s">Sure and right</b><span className="c">When you said “got it”, right {sure.right} of {sure.total}</span></span>
      </div>
      <div className="row" style={{ ['--g' as string]: '10px', opacity: soloReady ? 1 : 0.6 }}>
        <Ring v={soloReady ? 60 : 0} size={52} stroke={5}>{soloReady ? solo.alone : '·'}</Ring>
        <span className="col" style={{ ['--g' as string]: '0' }}><b className="s">Solved alone</b><span className="c">{soloReady ? `${solo.alone} of ${solo.tried} with no hints` : `Shows after ${solo.min} tries. ${solo.tried} so far.`}</span></span>
      </div>
    </div>
  )
}

/* ── What Plux thinks you know (YOU-10), with contest and test-out ────── */
export function BeliefCard({ b, compact }: { b: Belief; compact?: boolean }) {
  const s = useYou()
  const p = s.beliefs[b.id]!
  const moved = p !== b.proof
  return (
    <div className={cx('yo-belief', compact && 'compact')} data-p={p}>
      <span className="yo-belief-art" aria-hidden />
      <b className="s">{b.t}</b>
      <span className="row" style={{ ['--g' as string]: '6px' }}><span className="yo-pword" data-p={p}>{PROOF_WORD[p]}</span>{moved && <span className="tag">moved</span>}</span>
      {!compact && <span className="c">{b.line}</span>}
      {!compact && b.optional && s.hintOnTries > 0 && <span className="c yo-has">A bought hint waits here</span>}
      {p !== 'proven' && (
        <span className="row" style={{ ['--g' as string]: '6px' }}>
          {p === 'new' ? (
            <button className="btn sm sec" onClick={() => openCheck({ kind: 'testout', id: b.id, title: `I know ${b.t}: a 60-second test-out` })}>I know this</button>
          ) : (
            <button className="btn sm sec" onClick={() => openCheck({ kind: 'dispute', id: b.id, title: `That’s wrong about ${b.t}: a 60-second check` })}>That’s wrong</button>
          )}
        </span>
      )}
    </div>
  )
}
export function Beliefs({ branch, compact }: { branch?: Branch | null; compact?: boolean }) {
  const list = BELIEFS.filter((b) => !branch || b.b === branch)
  return <div className={cx('yo-beliefs', compact && 'compact')}>{list.map((b) => <BeliefCard key={b.id} b={b} compact={compact} />)}</div>
}

/** Plux calls your bluff (YOU-11): one offer per claim; Later changes nothing. */
export function ClaimOffer() {
  const s = useYou()
  if (s.claim === 'proved') return <p className="c yo-claim done">You said you knew Hashing, and proved it. Called it is in your stamp book.</p>
  if (s.claim === 'missed') return <p className="c yo-claim done">Hashing stays on your plan. The offer was used; Plux won’t ask again.</p>
  if (s.claim === 'later') return <p className="c yo-claim done">You said you know Hashing. The offer stays here, nothing else changed. <button className="btn txt" onClick={() => set(() => ({ claim: 'open' }))}>Take it now</button></p>
  return (
    <div className="yo-claim">
      <span className="col" style={{ ['--g' as string]: '2px' }}>
        <b className="s">You said you know {CLAIM.t}</b>
        <span className="c">{CLAIM.said} {CLAIM.when}. Prove it in 60 seconds and it skips your plan.</span>
      </span>
      <span className="row" style={{ ['--g' as string]: '6px' }}>
        <button className="btn sm pri" onClick={() => openCheck({ kind: 'claim', id: CLAIM.id, title: `You said you know ${CLAIM.t}` })}>Prove it</button>
        <button className="btn sm txt" onClick={() => set(() => ({ claim: 'later' }))}>Later</button>
      </span>
    </div>
  )
}

/** What Plux noticed (YOU-03): behaviour, never a label; dismiss or correct each. */
export function Observed() {
  const s = useYou()
  const [fixing, setFixing] = useState<string | null>(null)
  const [draft, setDraft] = useState('')
  const list = OBSERVED.filter((o) => !s.dismissed.includes(o.id))
  return (
    <ul className="col" style={{ ['--g' as string]: '10px' }}>
      {list.length === 0 && <li className="c">Nothing noticed right now. You dismissed the rest.</li>}
      {list.map((o) => (
        <li key={o.id} className="yo-obs">
          {fixing === o.id ? (
            <form className="row" onSubmit={(e) => { e.preventDefault(); set((st) => ({ corrected: { ...st.corrected, [o.id]: draft } }), { t: 'You corrected what Plux noticed', detail: `“${draft}”. Plux plans around your words now.`, where: 'Plan' }); setFixing(null) }}>
              <input className="yo-input grow" value={draft} onChange={(e) => setDraft(e.target.value)} autoFocus aria-label="Your correction" />
              <button className="btn sm pri">Save</button>
            </form>
          ) : (
            <>
              <span className="s">{s.corrected[o.id] ? <>“{s.corrected[o.id]}” <span className="c">(your words)</span></> : o.t}</span>
              <span className="row between"><span className="c">{o.from}</span>
                <span className="row" style={{ ['--g' as string]: '4px' }}>
                  <button className="btn sm txt" onClick={() => { setFixing(o.id); setDraft(o.t) }}>Correct</button>
                  <button className="btn sm txt" onClick={() => set((st) => ({ dismissed: [...st.dismissed, o.id] }), { t: 'Dismissed a note from Plux', detail: o.t, where: 'You' })}>Dismiss</button>
                </span>
              </span>
            </>
          )}
        </li>
      ))}
    </ul>
  )
}

/* ── What Plux keeps (KNW-33..35): sections, sources, Keep, Edit, Forget, switches ── */
export function Switches() {
  const s = useYou()
  return (
    <div className="row wrap" style={{ ['--g' as string]: '16px' }}>
      <Seg label="Memory" opts={['On', 'Paused']} v={s.paused ? 'Paused' : 'On'} on={(v) => set(() => ({ paused: v === 'Paused' }), { t: v === 'Paused' ? 'Memory paused' : 'Memory on', detail: v === 'Paused' ? 'Nothing new is kept. What’s here stays.' : 'Plux keeps new things again, with a source line on each.', where: 'You' })} />
      <Seg label="Pick-ups" opts={['On', 'Fewer', 'Off']} v={s.pickUps} on={(v) => set(() => ({ pickUps: v as YouState['pickUps'] }))} />
    </div>
  )
}
export function Seg({ label, opts, v, on }: { label: string; opts: readonly string[]; v: string; on: (v: string) => void }) {
  return (
    <div className="yo-seg" role="radiogroup" aria-label={label}>
      <span className="c">{label}</span>
      <span className="yo-seg-track">{opts.map((o) => <button key={o} role="radio" aria-checked={v === o} data-on={v === o ? '' : undefined} onClick={() => on(o)}>{o}</button>)}</span>
    </div>
  )
}

/** Something said in chat right now: shows Paused writing nothing, and a permitted save landing in its section. */
export function Incoming() {
  const s = useYou()
  if (s.incoming === 'none') return (
    <button className="yo-incoming" onClick={() => set((st) => (st.paused
      ? { incoming: 'blocked' as const }
      : { incoming: 'kept' as const, kept: [{ id: 'k-in', section: INCOMING.section, fact: INCOMING.fact, from: `${INCOMING.from}. Kept because it’s a date you said, not something sensitive`, state: 'kept' as const, day: 61 }, ...st.kept] }),
    s.paused ? { t: 'Not kept: memory is paused', detail: `“${INCOMING.fact}” was said in chat. Nothing was written.`, where: 'You' } : { t: `Plux kept: ${INCOMING.fact}`, detail: 'In “Coming up”, with where it came from. Forget it any time.', where: 'You' })}>
      <span className="c">Try it (fixture): you tell Plux in chat “{INCOMING.fact.toLowerCase()}”</span>
    </button>
  )
  if (s.incoming === 'blocked') return <p className="c yo-incoming done">Memory was paused, so “{INCOMING.fact}” wasn’t kept. <button className="btn txt" onClick={() => set(() => ({ incoming: 'none' }))}>Try again</button></p>
  return <p className="c yo-incoming done">Kept in “Coming up” just now, and listed in What changed.</p>
}

export function KeepList({ sections = SECTIONS, flat }: { sections?: readonly string[]; flat?: boolean }) {
  const s = useYou()
  const [editing, setEditing] = useState<string | null>(null)
  const [draft, setDraft] = useState('')
  const [sure, setSure] = useState(false)
  const rows = s.kept
  return (
    <div className="col" style={{ ['--g' as string]: '14px' }}>
      <Switches />
      {s.paused && <p className="c">Paused. Nothing new is kept; what’s here stays.</p>}
      <Incoming />
      {rows.length === 0 ? <p className="c">Nothing kept. Pin a deadline in chat and Plux will plan around it.</p> : (
        <div className={cx('yo-keep', flat && 'flat')}>
          {sections.map((sec) => {
            const rs = rows.filter((r) => r.section === sec)
            if (!rs.length) return null
            return (
              <div key={sec} className="col" style={{ ['--g' as string]: '6px' }}>
                <span className="c">{sec}</span>
                {rs.map((r) => (
                  <div key={r.id} className={cx('yo-kept', r.state === 'proposed' && 'proposed')}>
                    {editing === r.id ? (
                      <form className="row" onSubmit={(e) => { e.preventDefault(); set((st) => ({ kept: st.kept.map((x) => (x.id === r.id ? { ...x, fact: draft, from: 'You edited it today' } : x)) }), { t: 'You edited what Plux keeps', detail: draft, where: 'You' }); setEditing(null) }}>
                        <input className="yo-input grow" value={draft} onChange={(e) => setDraft(e.target.value)} autoFocus aria-label="Edit" />
                        <button className="btn sm pri">Save</button>
                      </form>
                    ) : (
                      <>
                        <b className="s">{r.fact}{r.checked === 'true' && <span className="tag" style={{ marginLeft: 6 }}>still true</span>}</b>
                        <span className="c">{r.state === 'proposed' ? `${r.from}. Keep it? I’ll plan around it.` : r.from}</span>
                        <span className="row" style={{ ['--g' as string]: '4px' }}>
                          {r.state === 'proposed' && <button className="btn sm pri" onClick={() => set((st) => ({ kept: st.kept.map((x) => (x.id === r.id ? { ...x, state: 'kept' as const, from: 'You tapped Keep this' } : x)) }), { t: `Kept: ${r.fact}`, detail: 'You tapped Keep this. Plux plans around it.', where: 'Plan' })}>Keep this</button>}
                          <button className="btn sm txt" onClick={() => { setEditing(r.id); setDraft(r.fact) }}>Edit</button>
                          <button className="btn sm txt" onClick={() => set((st) => ({ kept: st.kept.filter((x) => x.id !== r.id) }), r.state === 'proposed' ? { t: 'Not kept', detail: 'Not now leaves no row.', where: 'You' } : { t: `Forgotten: ${r.fact}`, detail: 'Out of every chat, summary and plan.', where: 'You' })}>{r.state === 'proposed' ? 'Not now' : 'Forget'}</button>
                        </span>
                      </>
                    )}
                  </div>
                ))}
              </div>
            )
          })}
        </div>
      )}
      {rows.length > 0 && (sure ? (
        <div className="row"><span className="s">Forget all {rows.length}? This can’t be undone.</span>
          <button className="btn sm sec yo-danger" onClick={() => { set(() => ({ kept: [] }), { t: 'Forgot everything', detail: 'Out of every chat, summary and plan.', where: 'You' }); setSure(false) }}>Forget everything</button>
          <button className="btn sm txt" onClick={() => setSure(false)}>Keep them</button></div>
      ) : <button className="btn txt" style={{ alignSelf: 'flex-start' }} onClick={() => setSure(true)}>Forget everything</button>)}
    </div>
  )
}

/** Still true? The model as a stack you work through: keep, correct, or forget, one at a time. */
export function StillTrue({ onDone }: { onDone?: () => void }) {
  const s = useYou()
  const queue = s.kept.filter((r) => r.state === 'kept' && !r.checked)
  const [editing, setEditing] = useState(false)
  const [draft, setDraft] = useState('')
  const top = queue[0]
  const total = s.kept.filter((r) => r.state === 'kept').length
  if (!top) return (
    <div className="yo-stack-done col">
      <b className="h2">All {total} still true</b>
      <span className="c">Plux asks again in two weeks. Change anything any time in What I keep.</span>
      <span className="row"><button className="btn sm sec" onClick={() => set((st) => ({ kept: st.kept.map((r) => ({ ...r, checked: undefined })) }))}>Go through again</button>{onDone && <button className="btn sm txt" onClick={onDone}>Done</button>}</span>
    </div>
  )
  const mark = (patch: Partial<typeof top> | null, change: { t: string; detail?: string }) => {
    set((st) => ({ kept: patch ? st.kept.map((r) => (r.id === top.id ? { ...r, ...patch } : r)) : st.kept.filter((r) => r.id !== top.id) }), { ...change, where: 'You' })
    setEditing(false)
  }
  return (
    <div className="yo-stack">
      {queue.slice(1, 3).reverse().map((r, k) => <div key={r.id} className="yo-stack-card behind" style={{ ['--k' as string]: 2 - k }} aria-hidden />)}
      <div key={top.id} className="yo-stack-card">
        <span className="row between"><span className="c">{top.section}</span><span className="c num">{total - queue.length + 1} of {total}</span></span>
        {editing ? (
          <form className="col" onSubmit={(e) => { e.preventDefault(); mark({ fact: draft, from: 'You corrected it today', checked: 'fixed' }, { t: 'Corrected', detail: draft }) }}>
            <input className="yo-input" value={draft} onChange={(e) => setDraft(e.target.value)} autoFocus aria-label="Correct it" />
            <button className="btn sm pri" style={{ alignSelf: 'flex-start' }}>Save</button>
          </form>
        ) : <b className="h2">{top.fact}</b>}
        <span className="c">{top.from}</span>
        {!editing && (
          <span className="row" style={{ ['--g' as string]: '6px' }}>
            <button className="btn pri" onClick={() => mark({ checked: 'true' }, { t: 'Still true', detail: top.fact })}>Still true</button>
            <button className="btn sec" onClick={() => { setEditing(true); setDraft(top.fact) }}>Correct this</button>
            <button className="btn txt" onClick={() => mark(null, { t: `Forgotten: ${top.fact}`, detail: 'Out of every chat, summary and plan.' })}>Forget</button>
          </span>
        )}
      </div>
    </div>
  )
}

/* ── History: plan changes with why, the override and its cost (PLAN-06, R-343) ── */
export function History() {
  const [open, setOpen] = useState<string | null>('c1')
  return (
    <div className="col" style={{ ['--g' as string]: '10px' }}>
      <div className="yo-override">
        <b className="s">{OVERRIDE.what}</b>
        <span className="c">{OVERRIDE.cost} You chose this on {OVERRIDE.when}.</span>
      </div>
      <ol className="yo-hist">
        {PLAN_CHANGES.map((c) => (
          <li key={c.id}>
            <button className={cx('yo-hist-row', open === c.id && 'on')} onClick={() => setOpen(open === c.id ? null : c.id)}>
              <span className="yo-hist-dot" data-size={c.size} />
              <span className="s grow">{c.what}</span>
              <span className="c num">{dayLabel(c.day + 23)}</span>
            </button>
            {open === c.id && (
              <dl className="yo-hist-why">
                <dt className="c">Based on</dt><dd className="s">{c.based}</dd>
                <dt className="c">You said</dt><dd className="s">{c.you}</dd>
                <dt className="c">Size</dt><dd className="s">{c.size}</dd>
              </dl>
            )}
          </li>
        ))}
      </ol>
    </div>
  )
}

/* ── One pages for end-sems (R-184): drafted from a notebook, downloaded locally ── */
export function OnePages({ shape = 'sheets' }: { shape?: 'sheets' | 'list' }) {
  const s = useYou()
  const [open, setOpen] = useState<string | null>(null)
  const pg = ONE_PAGES.find((p) => p.id === open)
  const download = (id: string) => {
    const p = ONE_PAGES.find((x) => x.id === id)!
    const blob = new Blob([`${p.book} · one page for ${p.exam}\n\n${p.lines.map((l) => `- ${l}`).join('\n')}\n\nFrom: ${p.from}. Sample sheet (fixture).\n`], { type: 'text/plain' })
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob)
    a.download = `${p.book.toLowerCase().replace(/\W+/g, '-')}-one-page.txt`
    a.click()
    URL.revokeObjectURL(a.href)
    set((st) => ({ downloaded: [...new Set([...st.downloaded, id])] }), { t: `Downloaded: ${p.book} one page`, detail: 'Saved on this device. Nothing left the app.', where: 'Notebook' })
  }
  return (
    <div className="col">
      <div className={cx('yo-sheets', shape)}>
        {ONE_PAGES.map((p, k) => (
          <button key={p.id} className={cx('yo-sheet', open === p.id && 'on')} style={{ ['--k' as string]: k }} onClick={() => setOpen(open === p.id ? null : p.id)}>
            <b className="s">{p.book}</b>
            <span className="c">{p.exam}</span>
            {shape === 'sheets' && <span className="yo-sheet-lines" aria-hidden><i /><i /><i /><i /></span>}
            {s.downloaded.includes(p.id) && <span className="tag">On this device</span>}
          </button>
        ))}
      </div>
      {pg && (
        <div className="yo-sheet-open card sunk">
          <span className="row between"><b className="h3">{pg.book}: one page for {pg.exam}</b><button className="btn sm pri" onClick={() => download(pg.id)}>Download</button></span>
          <ul className="col" style={{ ['--g' as string]: '6px' }}>{pg.lines.map((l) => <li key={l} className="s">· {l}</li>)}</ul>
          <span className="c">Drafted from {pg.from.toLowerCase()}. Sample sheet (fixture).</span>
        </div>
      )}
    </div>
  )
}

/* ── Settings: conversation language, effort, streak (LANG-01/02, R-046, R-196) ── */
export function Settings() {
  const s = useYou()
  return (
    <div className="col" style={{ ['--g' as string]: '18px' }}>
      <div className="col" style={{ ['--g' as string]: '8px' }}>
        <Seg label="Plux talks in" opts={LANGS} v={s.lang} on={(v) => set(() => ({ lang: v as YouState['lang'] }), { t: `Plux talks in ${v} now`, detail: 'Cards, the Board and checks stay in English.', where: 'Everywhere' })} />
        <p className="yo-say s"><i className="plux" style={{ ['--sz' as string]: '18px' }} /> {LANG_SAMPLE[s.lang]}</p>
        <span className="c">Teaching stays in English: cards, the Board and checks. Style never changes your plan.</span>
      </div>
      <div className="col" style={{ ['--g' as string]: '6px' }}>
        <Seg label="How hard Plux thinks in chat" opts={EFFORTS.map((e) => e.id)} v={s.effort} on={(v) => set(() => ({ effort: v as YouState['effort'] }))} />
        <span className="c">{EFFORTS.find((e) => e.id === s.effort)!.line}, {EFFORTS.find((e) => e.id === s.effort)!.hint}. Checks, grading and plan changes always get a careful pass.</span>
      </div>
      <div className="col" style={{ ['--g' as string]: '6px' }}>
        <Seg label="Streak counts" opts={['Weekly', 'Daily']} v={s.streakMode} on={(v) => set(() => ({ streakMode: v as YouState['streakMode'] }), { t: `Streak counts ${v.toLowerCase()} now`, detail: 'Your history stays as it was.', where: 'Today' })} />
        {s.streakMode === 'Weekly' && <Seg label="Proof-days a week" opts={['3', '4', '5']} v={String(s.target)} on={(v) => set(() => ({ target: Number(v) }), { t: `Week target: ${v} proof-days`, where: 'Today' })} />}
      </div>
      <span className="c">Off the record lives in the Plux sidebar, beside the chat it covers.</span>
      <button className="btn txt" style={{ alignSelf: 'flex-start' }} onClick={resetYou}>Reset the sample</button>
    </div>
  )
}

/* ── Small shared bits ─────────────────────────────── */
export function Ledger() {
  const s = useYou()
  const max = Math.max(...EARNED)
  const total = lifetime(s)
  return (
    <div className="col" style={{ ['--g' as string]: '10px' }}>
      <div className="yo-ledger" role="img" aria-label="Points earned per week, last 12 weeks">
        {EARNED.map((v, i) => <i key={i} style={{ ['--h' as string]: v / max }} title={`${v} points`} />)}
      </div>
      <span className="row between c num"><span>Earned per week, 12 weeks</span><span>{s.points} to spend · {s.spent} spent · {total} in all</span></span>
    </div>
  )
}

export const Sec = ({ title, aside, children, className }: { title: string; aside?: ReactNode; children: ReactNode; className?: string }) => (
  <section className={cx('yo-sec', className)}>
    <div className="row between"><h2 className="h2">{title}</h2>{aside}</div>
    {children}
  </section>
)
