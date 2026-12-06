/**
 * Arena: Market-making. Four rounds. Each round one die of three is shown; you quote a bid and an ask, the server's
 * market engine (bank/games/market_making) fills them against its traders, and you see the fills and your position.
 * The hidden value (the sum of the three dice plus a drift you never see) and the P&L stay on the server until the end:
 * the browser sends quotes and shows what comes back. Prices are in half-points, so 21 reads as 10.5.
 */
import { useEffect, useState } from 'react'
import { cx } from '@/base/cx'
import Icon from '@/base/Icon'
import { toast } from '@/base/glass'
import { StudioBar, StudioReport, TapeMove, type StudioCheck } from '@/base/arena'
import { finishMarket, quoteMarket, said, startMarket, type ApiLevel, type MarketDone, type MarketFill, type MarketRun, type MarketState } from './api'
import type { GoalId } from './data'
import { Loading, Notice, useMoved } from './Wait'
import './studio/game.css'
import './market.css'

/** half-points as the player thinks of them: 21 is 10.5 */
const half = (n: number) => (n % 2 ? `${(n - 1) / 2}.5` : String(n / 2))
const signed = (n: number) => (n < 0 ? `−${-n}` : `+${n}`)
const PIPS: Record<number, number[]> = { 1: [4], 2: [0, 8], 3: [0, 4, 8], 4: [0, 2, 6, 8], 5: [0, 2, 4, 6, 8], 6: [0, 2, 3, 5, 6, 8] }
const Die = ({ n }: { n: number | null }) => (
  <span className={cx('mk-die', n === null && 'is-hidden')} aria-label={n === null ? 'Hidden die' : `A ${n}`}>
    {n === null ? <b>?</b> : Array.from({ length: 9 }, (_, i) => <i key={i} data-on={PIPS[n]!.includes(i) ? '' : undefined} />)}
  </span>
)

export default function MarketRoom({ goal, levels, onLeave }: { goal: GoalId; levels: Record<string, ApiLevel>; onLeave: () => void }) {
  const [run, setRun] = useState(0)
  const [set, setSet] = useState<MarketRun | 'loading' | 'failed'>('loading')
  useEffect(() => {
    let alive = true
    setSet('loading')
    startMarket().then((r) => alive && setSet(r)).catch(() => alive && setSet('failed'))
    return () => { alive = false }
  }, [run])
  if (set === 'loading') return <Loading steps={[{ label: 'Opening the market', secs: 1 }]} />
  if (set === 'failed') return <Notice title="The market didn’t open." line="The server couldn’t be reached. Nothing was started and nothing counts." onRetry={() => setRun((r) => r + 1)} onLeave={onLeave} />
  return <Run key={set.run_id} goal={goal} levels={levels} first={set} onLeave={onLeave} again={() => setRun((r) => r + 1)} />
}

function Run({ goal, levels, first, onLeave, again }: { goal: GoalId; levels: Record<string, ApiLevel>; first: MarketRun; onLeave: () => void; again: () => void }) {
  const [st, setSt] = useState<MarketState>(first)
  const [fills, setFills] = useState<MarketFill[] | null>(null)
  const [bid, setBid] = useState('')
  const [ask, setAsk] = useState('')
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState('')
  const [result, setResult] = useState<MarketDone | 'failed' | null>(null)

  const b = Number(bid), a = Number(ask)
  const valid = bid !== '' && ask !== '' && Number.isInteger(b) && Number.isInteger(a) && b >= 0 && a <= 100 && b < a
  const send = () => {
    if (!valid || busy || st.done) return
    setBusy(true); setErr('')
    quoteMarket(first.run_id, b, a)
      .then(({ fills: f, ...next }) => { setFills(f); setSt(next); setBid(''); setAsk('') })
      .catch((e) => setErr(said(e)))
      .finally(() => setBusy(false))
  }
  const finish = () => finishMarket(first.run_id).then(setResult).catch(() => setResult('failed'))
  useEffect(() => { if (st.done && result === null) finish() }, [st.done])

  if (st.done && result === 'failed') return <Notice title="Your market didn’t get scored." line="The server couldn’t be reached, so nothing counts yet. Try the score again." onRetry={() => { setResult(null); finish() }} onLeave={onLeave} />
  if (st.done && result === null) return <Loading steps={[{ label: 'Settling the market', secs: 1 }]} />
  if (result && result !== 'failed') return <End done={result} goal={goal} levels={levels} onLeave={onLeave} again={again} />

  const dice = [0, 1, 2].map((i) => st.dice_shown[i] ?? null)
  return (
    <main className="ar1-room mk-room">
      <StudioBar
        icon="scale"
        word="Market"
        brief={<>Quote a bid and an ask on the sum of three dice, in half-points (21 is 10.5). One die shows each round. <b>{st.turns} rounds</b>, code checks the P&amp;L.</>}
        onLeave={() => { onLeave(); toast('Left the market. It didn’t count.') }}
        end={<span className="mk-round" aria-live="polite">Round <b>{st.turn}</b> of {st.turns}</span>}
      />
      <section className="mk-stage" aria-label={`Round ${st.turn} of ${st.turns}`}>
        <div className="mk-board">
          <div className="mk-dice">{dice.map((n, i) => <Die key={i} n={n} />)}</div>
          <p className="mk-line">
            {st.new_die !== null ? <>Die {st.turn} shows <b>{st.new_die}</b>.</> : <>No new die this round.</>}
            {' '}Before any die, a fair sum is {st.prior} half-points.
          </p>
          <p className="mk-pos">Position <b>{signed(st.inventory)}</b> of {st.inventory_limit} · cash <b>{signed(st.cash)}</b></p>
        </div>

        <form className="mk-quote" onSubmit={(e) => { e.preventDefault(); send() }}>
          <label>Bid, you buy at<input className="ui-input" inputMode="numeric" value={bid} onChange={(e) => setBid(e.target.value.trim())} placeholder="e.g. 19" autoFocus /></label>
          <label>Ask, you sell at<input className="ui-input" inputMode="numeric" value={ask} onChange={(e) => setAsk(e.target.value.trim())} placeholder="e.g. 23" /></label>
          <button type="submit" className="pill small accent" disabled={!valid || busy}>{busy ? 'Quoting' : 'Quote it'}</button>
        </form>
        {err && <p className="mk-err" role="alert">{err}</p>}
        {bid !== '' && ask !== '' && !valid && <p className="mk-hint">Whole numbers, with the bid below the ask.</p>}

        {fills && (
          <p className="mk-last" aria-live="polite">
            {fills.length ? <>Last round: {fills.map((f, i) => <span key={i} data-side={f.side}>{f.side === 'buy' ? 'bought from you' : 'sold to you'} at {f.price}{f.size > 1 ? ` ×${f.size}` : ''}</span>)}</> : 'Last round: nobody traded.'}
          </p>
        )}
        <Tape rounds={st.rounds} />
      </section>
    </main>
  )
}

function Tape({ rounds }: { rounds: MarketState['rounds'] }) {
  if (!rounds.length) return null
  return (
    <ol className="mk-tape" aria-label="Your rounds">
      {rounds.map((r, i) => (
        <li key={i}>
          <span className="mk-n">Round {i + 1}</span>
          <b>{r.bid} / {r.ask}</b>
          <span className="mk-fills">{r.fills.length ? r.fills.map((f, j) => <i key={j} data-side={f.side}>{f.side === 'buy' ? 'bought' : 'sold'} {f.price}</i>) : 'no trades'}</span>
        </li>
      ))}
    </ol>
  )
}

function End({ done, goal, levels, onLeave, again }: { done: MarketDone; goal: GoalId; levels: Record<string, ApiLevel>; onLeave: () => void; again: () => void }) {
  const m = done.metrics
  const moves = useMoved(goal, ['Probability', 'Numbers'], levels, true)
  const checks: StudioCheck[] = [
    { id: 'pnl', label: 'Finished in profit', pass: done.pnl > 0, note: `P&L ${signed(done.pnl)} half-points` },
    { id: 'spread', label: 'Spreads inside 2 to 6', pass: m.spread_discipline === 1, note: `${Math.round(m.spread_discipline * done.rounds.length)} of ${done.rounds.length} rounds` },
    { id: 'inv', label: 'Kept the position small', pass: m.max_abs_inventory <= 5, note: `most you held was ${m.max_abs_inventory}` },
  ]
  return (
    <main className="ar1-room is-end mk-end">
      <StudioReport
        saved="Recorded in your Arena record"
        title={<>{done.headline}.</>}
        sub={<>The three dice were <b>{done.dice.join(', ')}</b>, a sum of <b>{done.sum}</b>. With the drift you couldn’t see, the true value settled at <b>{half(done.fair)}</b>.</>}
        artefact={
          <div className="mk-art">
            <Tape rounds={done.rounds} />
            <p className="mk-pos">Lost to informed traders: <b>{m.adverse_selection}</b> · average spread <b>{m.average_spread}</b></p>
            <div className="gm1-moved">
              <h2>What it changed</h2>
              {moves === null ? <p>Reading your levels</p> : moves.map((x) => <TapeMove key={x.k} k={x.k} from={x.from} to={x.to} />)}
              <p>One run never proves a skill on its own. This room is practice, so it lifts a level to Solid at most.</p>
            </div>
          </div>
        }
        checks={checks}
        next={done.pnl <= 0 ? 'Widen the spread a little when a die moves the sum, and lean your quote toward what it showed.' : !checks[2]!.pass ? 'Shift both prices against your position to bring it back toward zero.' : 'Run it again; the dice will differ.'}
        acts={<button type="button" className="pill small accent" onClick={again}><Icon name="arrow" size={14} /> Run it again</button>}
        onLeave={onLeave}
      />
    </main>
  )
}
