/*
 * Board kinds for round 3. Every answer is computed here from the data (BRD-12: a weak model can make a dull lesson but
 * can't mark a right answer wrong). Data is fixture data. The R-140 four are NOT in /mvp yet; the seven explainers are.
 */
import { useMemo, useState, type ReactNode } from 'react'

export interface KindDef {
  id: string
  name: string
  title: string
  card: string
  /** r140: new checked kind (not built). built: one of the seven added in PRD v2. */
  tier: 'r140' | 'built'
  draw: (p: { answered: boolean }) => ReactNode
  ask: AskDef
}
type AskDef =
  | { kind: 'choose'; prompt: string; options: string[]; answer: string; why: (pick: string) => string }
  | { kind: 'order'; prompt: string; items: string[]; answer: string[]; why: (got: string[]) => string }

/* ---------- R-140: graph traversal (BFS) ---------- */
const G: Record<string, string[]> = { A: ['C', 'E'], C: ['A', 'B'], E: ['A', 'D'], B: ['C', 'F'], D: ['E', 'F'], F: ['B', 'D'] }
const POS: Record<string, [number, number]> = { A: [70, 180], C: [230, 80], E: [230, 280], B: [400, 80], D: [400, 280], F: [550, 180] }
export function bfs(start: string) {
  const seen = new Set([start]); const q = [start]; const out: string[] = []
  while (q.length) { const n = q.shift()!; out.push(n); for (const m of [...G[n]!].sort()) if (!seen.has(m)) { seen.add(m); q.push(m) } }
  return out
}
function GraphDraw({ picked, onPick }: { picked: string[]; onPick?: (n: string) => void }) {
  const edges = Object.entries(G).flatMap(([a, ns]) => ns.filter((b) => a < b).map((b) => [a, b] as const))
  return (
    <svg viewBox="0 0 620 360" className="bf-svg">
      {edges.map(([a, b]) => <line key={a + b} x1={POS[a]![0]} y1={POS[a]![1]} x2={POS[b]![0]} y2={POS[b]![1]} className="bf-edge" />)}
      {Object.keys(G).map((n) => {
        const i = picked.indexOf(n)
        return (
          <g key={n} className="bf-node" role="button" tabIndex={onPick ? 0 : -1} data-mark={i >= 0 ? '' : undefined} onClick={() => onPick?.(n)} aria-label={`Node ${n}`}>
            <circle cx={POS[n]![0]} cy={POS[n]![1]} r={26} />
            <text x={POS[n]![0]} y={POS[n]![1] + 7}>{n}</text>
            {i >= 0 && <text x={POS[n]![0] + 30} y={POS[n]![1] - 22} className="bf-note">{i + 1}</text>}
          </g>
        )
      })}
    </svg>
  )
}

/* ---------- R-140: insertion sort trace ---------- */
const ARR = [5, 2, 4, 1]
export function insertionPasses(a: number[]) {
  const x = [...a]; const passes: number[][] = []
  for (let i = 1; i < x.length; i++) { const k = x[i]!; let j = i - 1; while (j >= 0 && x[j]! > k) { x[j + 1] = x[j]!; j-- } x[j + 1] = k; passes.push([...x]) }
  return passes
}
const PASSES = insertionPasses(ARR)

/* ---------- R-140: probability tree ---------- */
const PT = { rain: 0.3, lateIfRain: 0.6, lateIfDry: 0.2 }
const pLate = +(PT.rain * PT.lateIfRain + (1 - PT.rain) * PT.lateIfDry).toFixed(2)

/* ---------- R-140: confusion matrix ---------- */
const CM = { tp: 40, fp: 10, fn: 20, tn: 30 }
const precision = +(CM.tp / (CM.tp + CM.fp)).toFixed(2)
const recall = +(CM.tp / (CM.tp + CM.fn)).toFixed(2)

/* ---------- Built: the seven explainers ---------- */
const TL = [{ label: 'Mid-sem', date: '2026-12-19' }, { label: 'Quiz 2', date: '2026-12-05' }, { label: 'Project due', date: '2027-01-10' }, { label: 'Quiz 1', date: '2026-11-21' }]
const TL_ORDER = [...TL].sort((a, b) => a.date.localeCompare(b.date)).map((e) => e.label)
const QUOTE = [{ text: 'I lose the receipts every month', kind: 'pain' }, { text: 'An app should do this for me', kind: 'wish' }, { text: 'Accountants are overpriced', kind: 'opinion' }, { text: 'I filed late twice last year', kind: 'fact' }]
const ARG = { claim: 'Students will pay for exam notes', reasons: [{ text: '62 of 80 surveyed bought notes last term', kind: 'survey' }, { text: 'My roommate would buy them', kind: 'anecdote' }, { text: 'Notes sell on the campus group every week', kind: 'data' }, { text: 'Everyone hates making notes', kind: 'none' }] }
const ARG_RANK = ['none', 'anecdote', 'survey', 'data']
const CASES = [{ who: 'Hostel canteen', cac: 1200, ltv: 900 }, { who: 'Coaching centre', cac: 3000, ltv: 9600 }, { who: 'Single tutor', cac: 800, ltv: 1000 }]
const FLOW = { input: 72, checks: [{ op: '>=', v: 90, then: 'Grade A' }, { op: '>=', v: 75, then: 'Grade B' }], otherwise: 'Grade C' }
const flowOut = FLOW.checks.find((c) => FLOW.input >= c.v)?.then ?? FLOW.otherwise
const CHART = [{ w: 'Wk 1', v: 6 }, { w: 'Wk 2', v: 9 }, { w: 'Wk 3', v: 4 }, { w: 'Wk 4', v: 7 }]
const biggestDrop = CHART.slice(1).reduce((best, p, i) => (CHART[i]!.v - p.v > best.d ? { w: p.w, d: CHART[i]!.v - p.v } : best), { w: '', d: -1 }).w
const CODE = { from: 1, to: 4 }
const codeOut = Array.from({ length: CODE.to - CODE.from + 1 }, (_, i) => CODE.from + i).reduce((a, b) => a + b * b, 0)

const shuffle = (xs: string[]) => [...xs].sort()

export const KINDS: KindDef[] = [
  {
    id: 'graph', name: 'Graph traversal', title: 'Which nodes does a BFS visit first?', card: 'Graphs', tier: 'r140',
    draw: () => null,
    ask: { kind: 'order', prompt: 'Tap the nodes in the order a breadth-first search from A visits them (neighbours in A–Z order).', items: Object.keys(G), answer: bfs('A'), why: (got) => { const want = bfs('A'); const k = got.findIndex((x, i) => x !== want[i]); return k < 0 ? 'Right. One ring at a time: A, then its neighbours, then theirs.' : `At step ${k + 1} a BFS visits ${want[k]}: it finishes each ring before starting the next.` } },
  },
  {
    id: 'sort', name: 'Sorting trace', title: 'What does the array look like after pass 2?', card: 'Sorting', tier: 'r140',
    draw: ({ answered }) => (
      <div className="bk-rows">
        <div className="bk-arr"><span className="c">Start</span>{ARR.map((v, i) => <b key={i}>{v}</b>)}</div>
        <div className="bk-arr"><span className="c">Pass 1</span>{PASSES[0]!.map((v, i) => <b key={i}>{v}</b>)}</div>
        <div className="bk-arr"><span className="c">Pass 2</span>{answered ? PASSES[1]!.map((v, i) => <b key={i}>{v}</b>) : ARR.map((_, i) => <b key={i} className="q">?</b>)}</div>
      </div>
    ),
    ask: { kind: 'choose', prompt: 'Insertion sort. Pick the array after pass 2.', options: shuffle([PASSES[1]!.join(' '), '1 2 4 5', '2 5 4 1', '4 2 5 1']), answer: PASSES[1]!.join(' '), why: (p) => (p === PASSES[1]!.join(' ') ? 'Right. Pass 2 slides 4 in between 2 and 5; 1 hasn’t moved yet.' : p === '1 2 4 5' ? 'That’s the end. After pass 2, only the first three are in order.' : 'Pass 2 takes the third item, 4, and slides it left past every bigger one.') },
  },
  {
    id: 'prob', name: 'Probability tree', title: 'How likely is it you’re late?', card: 'Probability', tier: 'r140',
    draw: ({ answered }) => (
      <div className="bk-tree">
        <div className="bk-br"><b>Rain {PT.rain}</b><span>Late {PT.lateIfRain} → {answered ? (PT.rain * PT.lateIfRain).toFixed(2) : '?'}</span><span>On time {(1 - PT.lateIfRain).toFixed(1)}</span></div>
        <div className="bk-br"><b>Dry {(1 - PT.rain).toFixed(1)}</b><span>Late {PT.lateIfDry} → {answered ? ((1 - PT.rain) * PT.lateIfDry).toFixed(2) : '?'}</span><span>On time {(1 - PT.lateIfDry).toFixed(1)}</span></div>
      </div>
    ),
    ask: { kind: 'choose', prompt: 'P(late), over both branches.', options: shuffle([String(pLate), String(PT.lateIfRain), String(+(PT.rain * PT.lateIfRain).toFixed(2)), String(+(PT.lateIfRain + PT.lateIfDry).toFixed(2))]), answer: String(pLate), why: (p) => (p === String(pLate) ? `Right: ${PT.rain}×${PT.lateIfRain} + ${(1 - PT.rain).toFixed(1)}×${PT.lateIfDry} = ${pLate}.` : 'Multiply along each branch, then add the branches that end in Late.') },
  },
  {
    id: 'cm', name: 'Confusion matrix', title: 'How good is the model, really?', card: 'Evaluation', tier: 'r140',
    draw: () => (
      <div className="bk-cm">
        <span /><span className="c">Said yes</span><span className="c">Said no</span>
        <span className="c">Was yes</span><b>{CM.tp}</b><b>{CM.fn}</b>
        <span className="c">Was no</span><b>{CM.fp}</b><b>{CM.tn}</b>
      </div>
    ),
    ask: { kind: 'choose', prompt: 'Precision: of the ones it said yes to, how many were yes?', options: shuffle([String(precision), String(recall), String(+((CM.tp + CM.tn) / 100).toFixed(2)), '0.4']), answer: String(precision), why: (p) => (p === String(precision) ? `Right: ${CM.tp} of ${CM.tp + CM.fp}.` : p === String(recall) ? `That’s recall (${CM.tp} of ${CM.tp + CM.fn}): it counts the real yeses, not the ones it said yes to.` : 'Read the “Said yes” column only.') },
  },
  {
    id: 'timeline', name: 'Timeline', title: 'Which comes first?', card: 'Timelines', tier: 'built',
    draw: () => null,
    ask: { kind: 'order', prompt: 'Tap the four in date order.', items: TL.map((e) => e.label), answer: TL_ORDER, why: (got) => (got.join() === TL_ORDER.join() ? 'Right. The dates are in the data; code checked the order.' : `${TL_ORDER[0]} is first (${TL.find((e) => e.label === TL_ORDER[0])!.date}).`) },
  },
  {
    id: 'quote', name: 'Source quote', title: 'Which line is a pain?', card: 'Interviews', tier: 'built',
    draw: () => <div className="bk-quote">{QUOTE.map((q) => <p key={q.text}>“{q.text}”</p>)}<span className="c">· a shop owner, interview 3</span></div>,
    ask: { kind: 'choose', prompt: 'A pain is something that already hurts.', options: QUOTE.map((q) => q.text), answer: QUOTE.find((q) => q.kind === 'pain')!.text, why: (p) => { const k = QUOTE.find((q) => q.text === p)!.kind; return k === 'pain' ? 'Right: it happens every month.' : `That one is a ${k}.` } },
  },
  {
    id: 'argument', name: 'Argument map', title: 'Which reason is weakest?', card: 'Arguments', tier: 'built',
    draw: () => <div className="bk-arg"><b>{ARG.claim}</b>{ARG.reasons.map((r) => <span key={r.text}>{r.text}</span>)}</div>,
    ask: { kind: 'choose', prompt: 'Weakest = least backing.', options: ARG.reasons.map((r) => r.text), answer: [...ARG.reasons].sort((a, b) => ARG_RANK.indexOf(a.kind) - ARG_RANK.indexOf(b.kind))[0]!.text, why: (p) => { const k = ARG.reasons.find((r) => r.text === p)!.kind; return k === 'none' ? 'Right: nothing backs it.' : `That one has ${k === 'anecdote' ? 'an anecdote' : k} behind it.` } },
  },
  {
    id: 'cases', name: 'Case cards', title: 'Is a customer worth it?', card: 'Unit economics', tier: 'built',
    draw: () => <div className="bk-cases">{CASES.map((c) => <div key={c.who} className="bk-case"><b>{c.who}</b><span className="c">Costs ₹{c.cac} to win</span><span className="c">Brings ₹{c.ltv} over time</span></div>)}</div>,
    ask: { kind: 'choose', prompt: 'Which one brings the most per rupee spent winning it?', options: CASES.map((c) => c.who), answer: [...CASES].sort((a, b) => b.ltv / b.cac - a.ltv / a.cac)[0]!.who, why: (p) => { const c = CASES.find((x) => x.who === p)!; return c.who === 'Coaching centre' ? 'Right: 3.2 rupees back for every rupee.' : `${(c.ltv / c.cac).toFixed(1)} back per rupee; the coaching centre gives 3.2.` } },
  },
  {
    id: 'flow', name: 'Flowchart', title: 'Where does 72 go?', card: 'Control flow', tier: 'built',
    draw: () => <div className="bk-flow"><b>score = {FLOW.input}</b>{FLOW.checks.map((c) => <span key={c.v}>score {c.op} {c.v}? → {c.then}</span>)}<span>else → {FLOW.otherwise}</span></div>,
    ask: { kind: 'choose', prompt: 'Follow the checks top to bottom.', options: ['Grade A', 'Grade B', 'Grade C'], answer: flowOut, why: (p) => (p === flowOut ? 'Right: it fails both checks and falls to else.' : `${FLOW.input} isn’t ${p === 'Grade A' ? '≥ 90' : '≥ 75'}.`) },
  },
  {
    id: 'chart', name: 'Chart', title: 'Which week dropped most?', card: 'Reading data', tier: 'built',
    draw: () => <div className="bk-chart">{CHART.map((p) => <div key={p.w}><i style={{ height: p.v * 14 }} /><span className="c">{p.w}</span></div>)}</div>,
    ask: { kind: 'choose', prompt: 'Compared with the week before.', options: CHART.slice(1).map((p) => p.w), answer: biggestDrop, why: (p) => (p === biggestDrop ? 'Right: 9 down to 4.' : 'Look for the biggest step down, not the lowest bar.') },
  },
  {
    id: 'code', name: 'Code', title: 'What does this print?', card: 'Loops', tier: 'built',
    draw: () => <pre className="bk-code">{`total = 0\nfor i in range(${CODE.from}, ${CODE.to + 1}):\n    total += i * i\nprint(total)`}</pre>,
    ask: { kind: 'choose', prompt: 'Run it in your head.', options: shuffle([String(codeOut), '10', '16', '14']), answer: String(codeOut), why: (p) => (p === String(codeOut) ? 'Right: 1 + 4 + 9 + 16.' : p === '10' ? 'That adds i, not i × i.' : 'range stops before 5, and each step adds i × i.') },
  },
]

/** One kind, with its graded ask. The key is computed above; the drawing reveals only after an answer. */
export function KindLesson({ k, onDone }: { k: KindDef; onDone?: (ok: boolean) => void }) {
  const [pick, setPick] = useState<string | null>(null)
  const [order, setOrder] = useState<string[]>([])
  const a = k.ask
  const answered = a.kind === 'choose' ? pick !== null : order.length === a.items.length
  const ok = a.kind === 'choose' ? pick === a.answer : order.join() === a.answer.join()
  const why = useMemo(() => (answered ? (a.kind === 'choose' ? a.why(pick!) : a.why(order)) : ''), [answered, pick, order, a])
  const tap = (n: string) => {
    if (a.kind !== 'order' || order.includes(n) || answered) return
    const next = [...order, n]
    setOrder(next)
    if (next.length === a.items.length) onDone?.(next.join() === a.answer.join())
  }
  return (
    <div className="bf-scene">
      <span className="c">{k.tier === 'r140' ? 'New checked kind (R-140) · not in /mvp yet' : 'Checked lesson'} · {k.name}</span>
      <h2 className="bf-chalk">{k.title}</h2>
      <div className="bk-draw">
        {k.id === 'graph' ? <GraphDraw picked={order} onPick={tap} /> : k.id === 'timeline' ? (
          <div className="bk-tl">{TL.map((e) => <button key={e.label} className="bk-ev" data-on={order.includes(e.label) ? '' : undefined} onClick={() => tap(e.label)}>{order.includes(e.label) && <b>{order.indexOf(e.label) + 1}</b>}{e.label}{answered && <span className="c">{e.date}</span>}</button>)}</div>
        ) : k.draw({ answered })}
      </div>
      <div className="bk-ask">
        <span className="s soft">{a.prompt}</span>
        {a.kind === 'choose' && (
          <div className="row wrap" style={{ ['--g' as string]: '8px' }}>
            {a.options.map((o) => <button key={o} className="chip" data-on={pick === o ? '' : undefined} disabled={answered} onClick={() => (setPick(o), onDone?.(o === a.answer))}>{o}</button>)}
          </div>
        )}
        {a.kind === 'order' && !answered && <span className="c">{order.length} of {a.items.length} tapped</span>}
        {answered && (
          <div className="bk-why" data-ok={ok ? '' : undefined}>
            <span className="s">{why}</span>
            <button className="btn txt" onClick={() => (setPick(null), setOrder([]))}>{ok ? 'Again' : 'Try again'}</button>
          </div>
        )}
      </div>
    </div>
  )
}
