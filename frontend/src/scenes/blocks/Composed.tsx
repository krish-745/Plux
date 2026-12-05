/**
 * A visual the model composed: blocks in a pattern (src/live/schema/blocks.ts), laid out and drawn here. The spec has
 * already passed its Zod schema; nothing in it sets a position, size, colour or style. Every block carries
 * `data-block="<compose id>.<block id>"`, so focus tags, marks and the pointer can find it.
 *
 * HTML patterns (chain, grid, compare, stack) are CSS grids; SVG patterns (tree, axis) use the shared blocks the
 * checked drawings use (svg.tsx), so everything on the canvas reads as one family.
 */
import { Fragment, type CSSProperties, type ReactNode } from 'react'
import type { z } from 'zod'
import { cx } from '@/base/cx'
import type { Axis as AxisS, Block, Chain as ChainS, CompareP, GridP, Pattern, StackP, TreeP } from '@/live/schema/blocks'
import { FRAME, layoutAxis, layoutTree } from './layout'
import { box, boxExit, connector, ring } from './svg'
import './blocks.css'

type Ctx = { id: string; marked: Set<string>; crisp: boolean }
const key = (c: Ctx, id: string) => `${c.id}.${id}`
const props = (c: Ctx, b: { id: string; tone?: string }, ...extra: (string | false | undefined)[]) => ({
  'data-block': key(c, b.id),
  className: cx('bk', `tone-${b.tone ?? 'plain'}`, { mark: c.marked.has(key(c, b.id)) }, ...extra)
})

/* ── HTML blocks ── */
function Chip({ c, b, n }: { c: Ctx; b: Extract<Block, { block: 'node' | 'step' | 'badge' }>; n?: number }) {
  if (b.block === 'badge')
    return (
      <span {...props(c, b, 'bk-badge')}>
        <span className="bk-badge-l">{b.label}</span>
        <b>{b.value}</b>
      </span>
    )
  if (b.block === 'step')
    return (
      <span {...props(c, b, 'bk-step')}>
        {n !== undefined && <i aria-hidden="true">{n}</i>}
        {b.label}
      </span>
    )
  return <span {...props(c, b, 'bk-node', b.shape === 'round' || (!b.shape && b.label.length <= 3) ? 'round' : 'boxed')}>{b.label}</span>
}

function Arrow({ down, label }: { down: boolean; label?: string }) {
  return (
    <span className={cx('bk-link', { down })} aria-hidden={!label}>
      {label && <small>{label}</small>}
      <svg viewBox="0 0 40 12" className="bk-arrow">
        <path d="M2 6H34M28 1.5L35 6L28 10.5" />
      </svg>
    </span>
  )
}

function ChainV({ c, s }: { c: Ctx; s: z.infer<typeof ChainS> }) {
  const down = s.direction === 'down'
  const steps = s.items.every((b) => b.block === 'step')
  const col = (i: number) => i * 2 + 1
  return (
    <div className={cx('bk-chain', { down })} style={{ '--n': s.items.length } as CSSProperties}>
      {s.items.map((b, i) => (
        <Fragment key={b.id}>
          {i > 0 && <Arrow down={down} label={s.links?.[i - 1] || undefined} />}
          <Chip c={c} b={b} n={steps ? i + 1 : undefined} />
        </Fragment>
      ))}
      {(s.brackets ?? []).map((br) => {
        const from = s.items.findIndex((b) => b.id === br.from)
        const to = s.items.findIndex((b) => b.id === br.to)
        const span = { [down ? 'gridRow' : 'gridColumn']: `${col(from)} / ${col(to) + 1}` } as CSSProperties
        return (
          <span key={br.id} {...props(c, br, 'bk-bracket')} style={span}>
            <small>{br.label}</small>
          </span>
        )
      })}
    </div>
  )
}

function GridV({ c, s }: { c: Ctx; s: z.infer<typeof GridP> }) {
  const band = s.band
  return (
    <table className="bk-grid">
      <thead>
        <tr>
          {s.head.map((h, j) => (
            <th key={h.id} {...props(c, h, band?.col === j && `band-${band.tone}`)} scope="col">
              {h.text}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {s.rows.map((r, i) => (
          <tr key={i} className={cx({ [`band-${band?.tone}`]: band?.row === i })}>
            {r.map((cell, j) => (
              <td key={cell.id} {...props(c, cell, `v-${cell.variant ?? 'plain'}`, band?.col === j && `band-${band.tone}`)}>
                {cell.text}
              </td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  )
}

function CompareV({ c, s }: { c: Ctx; s: z.infer<typeof CompareP> }) {
  return (
    <div className="bk-compare">
      {[s.left, s.right].map((side, k) => (
        <section key={k} className={cx('bk-side', `tone-${side.tone ?? (k ? 'good' : 'accent')}`)}>
          <h3>{side.title}</h3>
          <ul>
            {side.items.map((it) => (
              <li key={it.id} {...props(c, it, 'bk-label')}>
                {it.text}
              </li>
            ))}
          </ul>
        </section>
      ))}
      {s.verdict && <Callout c={c} b={s.verdict} />}
    </div>
  )
}

function Callout({ c, b }: { c: Ctx; b: Extract<Block, { block: 'callout' }> }) {
  return <p {...props(c, b, 'bk-callout', `v-${b.variant ?? 'note'}`)}>{b.text}</p>
}

/** A stack reads top to bottom; a run of code lines is one code block, terms one equation, ticks one timeline. */
function StackV({ c, s }: { c: Ctx; s: z.infer<typeof StackP> }) {
  const runs: Block[][] = []
  for (const b of s.items) {
    const last = runs.at(-1)
    if (last && ['codeline', 'term', 'tick'].includes(b.block) && last[0]!.block === b.block) last.push(b)
    else runs.push([b])
  }
  let n = 0
  return (
    <div className="bk-stack">
      {runs.map((run) => {
        const b = run[0]!
        switch (b.block) {
          case 'codeline':
            return (
              <pre key={b.id} className="bk-code">
                {run.map((l) => l.block === 'codeline' && (
                  <code key={l.id} {...props(c, l, 'bk-line', l.hl && 'hl')} style={{ '--indent': l.indent ?? 0 } as CSSProperties}>
                    {l.text || ' '}
                  </code>
                ))}
              </pre>
            )
          case 'term':
            return (
              <p key={b.id} className="bk-eq">
                {run.map((t) => t.block === 'term' && (
                  <Fragment key={t.id}>
                    <span {...props(c, t, 'bk-term')}>{t.text}</span>
                    {t.op && <span className="bk-op">{t.op}</span>}
                  </Fragment>
                ))}
              </p>
            )
          case 'tick':
            return (
              <ol key={b.id} className="bk-ticks" style={{ '--n': run.length } as CSSProperties}>
                {run.map((t) => t.block === 'tick' && (
                  <li key={t.id} {...props(c, t, 'bk-tick')}>
                    <b>{t.at}</b>
                    <span>{t.text}</span>
                  </li>
                ))}
              </ol>
            )
          case 'callout':
            return <Callout key={b.id} c={c} b={b} />
          case 'label':
            return (
              <p key={b.id} {...props(c, b, 'bk-label', 'solo')}>
                {b.text}
              </p>
            )
          case 'badge':
          case 'step':
            return (
              <div key={b.id} className="bk-row">
                <Chip c={c} b={b} n={b.block === 'step' ? ++n : undefined} />
              </div>
            )
          default:
            return null
        }
      })}
    </div>
  )
}

/* ── SVG patterns ── */
function TreeV({ c, s }: { c: Ctx; s: z.infer<typeof TreeP> }) {
  const l = layoutTree(s)
  const by = new Map(l.nodes.map((n) => [n.id, n]))
  const reach = (n: (typeof l.nodes)[number], to: { x: number; y: number }) => (n.round ? 28 : boxExit({ x: n.cx, y: n.cy }, n.w, n.h, to))
  return (
    <svg className={cx('sb-board bk-svg', { crisp: c.crisp })} viewBox={`0 0 ${FRAME.w} ${Math.max(...l.nodes.map((n) => n.y + n.h)) + 16}`} role="img">
      {l.nodes.map((n) => {
        const p = n.parent ? by.get(n.parent) : undefined
        if (!p) return null
        const a = { x: p.cx, y: p.cy }
        const b = { x: n.cx, y: n.cy }
        return <path key={`e-${n.id}`} className="sb-part sb-edge on ink" pathLength={1} d={connector(a, b, c.crisp, reach(p, b), reach(n, a))} />
      })}
      {l.nodes.map((n, i) => (
        <g key={n.id} {...props(c, n, 'sb-part', 'sb-node', 'on')} style={{ '--d': `${i * 60}ms` } as CSSProperties}>
          <path className="ink" d={n.round ? ring(n.cx, n.cy, n.cx / 7 + n.cy, c.crisp) : box(n.x, n.y, n.w, n.h)} pathLength={1} />
          <text className="write-in" x={n.cx} y={n.cy + (n.round ? 9 : 5)} style={{ fontSize: n.round ? undefined : n.size, fontFamily: n.round ? undefined : 'var(--ui)' }}>
            {n.label}
          </text>
        </g>
      ))}
    </svg>
  )
}

function AxisV({ c, s }: { c: Ctx; s: z.infer<typeof AxisS> }) {
  const l = layoutAxis(s)
  const line = l.points.map((p, i) => `${i ? 'L' : 'M'}${p.x} ${p.y}`).join('')
  return (
    <svg className={cx('sb-board bk-svg bk-axis', { crisp: c.crisp })} viewBox={`0 0 ${FRAME.w} ${FRAME.h}`} role="img" aria-label={`${s.y} against ${s.x}`}>
      {l.band && (
        <g {...props(c, l.band, 'bk-band')}>
          <rect x={l.band.x} y={l.band.y} width={l.band.w} height={l.band.h} rx={6} />
          <text x={l.band.x + l.band.w - 8} y={l.band.y + 18} textAnchor="end">
            {l.band.label}
          </text>
        </g>
      )}
      {l.yTicks.map((t) => (
        <g key={`y${t.v}`} className="bk-tick-y">
          <line x1={l.x0} x2={l.x1} y1={t.y} y2={t.y} />
          <text x={l.x0 - 10} y={t.y + 5}>{t.v}</text>
        </g>
      ))}
      <path className="bk-axis-line" d={`M${l.x0} ${l.y1}V${l.y0}H${l.x1}`} />
      {l.xTicks.map((t, i) => (
        <text key={`x${i}`} className="bk-tick-x" x={t.x} y={l.y0 + 22}>
          {t.v}
        </text>
      ))}
      <text className="bk-axis-name" x={(l.x0 + l.x1) / 2} y={FRAME.h - 8}>{s.x}</text>
      <text className="bk-axis-name" transform={`translate(16 ${(l.y0 + l.y1) / 2}) rotate(-90)`}>{s.y}</text>
      {l.bars.map((b, i) => (
        <g key={b.id} {...props(c, b, 'bk-bar')} style={{ '--d': `${i * 60}ms` } as CSSProperties}>
          <rect x={b.x} y={b.y} width={b.w} height={b.h} rx={8} />
          <text x={b.x + b.w / 2} y={b.y - 8}>{b.value}</text>
        </g>
      ))}
      {s.join && l.points.length > 1 && <path className="bk-join ink" pathLength={1} d={line} />}
      {l.points.map((p, i) => (
        <g key={p.id} {...props(c, p, 'bk-point')} style={{ '--d': `${i * 60}ms` } as CSSProperties}>
          <circle cx={p.x} cy={p.y} r={6} />
          {p.label && <text x={p.x} y={p.y - 14}>{p.label}</text>}
        </g>
      ))}
    </svg>
  )
}

export default function Composed({ id, spec, marked = new Set(), crisp = true }: { id: string; spec: Pattern; marked?: Set<string>; crisp?: boolean }): ReactNode {
  const c: Ctx = { id, marked, crisp }
  const body = (() => {
    switch (spec.pattern) {
      case 'chain':
        return <ChainV c={c} s={spec} />
      case 'tree':
        return <TreeV c={c} s={spec} />
      case 'grid':
        return <GridV c={c} s={spec} />
      case 'axis':
        return <AxisV c={c} s={spec} />
      case 'compare':
        return <CompareV c={c} s={spec} />
      case 'stack':
        return <StackV c={c} s={spec} />
    }
  })()
  return (
    <div className={cx('bk-compose write-in', `bk-${spec.pattern}-wrap`)} data-compose={id}>
      {body}
    </div>
  )
}
