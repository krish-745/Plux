"use client"

// The admin console's chart kit: inline SVG, no chart library (every dependency justifies itself against the PS's
// 5 GB, CPU-only limit). Rules from the dataviz method: colour comes from --viz-1..5 in a fixed order and follows
// the series, never its rank; one y-axis; thin marks; a legend for 2+ series and direct end labels up to 4; a
// hover layer on every plot; a table view one tap away (light-mode hues sit under 3:1, so labels or the table are
// required). Text wears text tokens, never the series colour.

import * as React from "react"

export type Point = { day: number; value: number | null }
export type Series = { id: string; name: string; points: Point[] }

const SLOTS = ["var(--viz-1)", "var(--viz-2)", "var(--viz-3)", "var(--viz-4)", "var(--viz-5)"]
export const seriesColor = (i: number) => SLOTS[i % SLOTS.length]

type Fmt = (v: number) => string
export const fmt = {
  int: ((v) => Math.round(v).toLocaleString()) as Fmt,
  one: ((v) => (Math.round(v * 10) / 10).toLocaleString()) as Fmt,
  pct: ((v) => `${Math.round(v * 100)}%`) as Fmt,
  usd: ((v) => (v < 0.01 && v > 0 ? `$${v.toFixed(4)}` : `$${v.toFixed(2)}`)) as Fmt,
  ms: ((v) => (v >= 1000 ? `${(v / 1000).toFixed(1)} s` : `${Math.round(v)} ms`)) as Fmt,
  min: ((v) => `${Math.round(v)} min`) as Fmt,
}

function useWidth<T extends HTMLElement>(): [React.RefObject<T | null>, number] {
  const ref = React.useRef<T | null>(null)
  const [w, setW] = React.useState(0)
  React.useLayoutEffect(() => {
    const el = ref.current
    if (!el) return
    const ro = new ResizeObserver(([e]) => setW(Math.floor(e.contentRect.width)))
    ro.observe(el)
    setW(Math.floor(el.getBoundingClientRect().width))
    return () => ro.disconnect()
  }, [])
  return [ref, w]
}

function niceTicks(min: number, max: number, n = 4, integer = false): number[] {
  if (!(max > min)) return [min]
  const raw = (max - min) / n
  const mag = 10 ** Math.floor(Math.log10(raw))
  let step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => s >= raw) ?? raw
  if (integer) step = Math.max(1, Math.ceil(step)) // counts: never 0.25 steps that print as "1, 1, 1"
  const out: number[] = []
  for (let v = Math.ceil(min / step) * step; v <= max + 1e-9; v += step) out.push(Math.round(v * 1e6) / 1e6)
  return out
}

function Tooltip({ x, y, width, children }: { x: number; y: number; width: number; children: React.ReactNode }) {
  const left = Math.min(Math.max(x + 12, 0), Math.max(width - 180, 0))
  return (
    <div
      role="status"
      className="pointer-events-none absolute z-10 w-max max-w-[180px] rounded-md border bg-popover px-2.5 py-1.5 text-xs text-popover-foreground shadow-sm"
      style={{ left, top: Math.max(y - 8, 0) }}
    >
      {children}
    </div>
  )
}

function Legend({ series }: { series: { name: string }[] }) {
  if (series.length < 2) return null
  return (
    <ul className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted-foreground">
      {series.map((s, i) => (
        <li key={s.name} className="flex items-center gap-1.5">
          <span aria-hidden className="inline-block size-2.5 rounded-full" style={{ background: seriesColor(i) }} />
          {s.name}
        </li>
      ))}
    </ul>
  )
}

/** A table of the same numbers, for screen readers, print and anyone who'd rather read than squint. */
export function DataTable({ head, rows }: { head: string[]; rows: (string | number)[][] }) {
  return (
    <details className="text-xs">
      <summary className="cursor-pointer text-muted-foreground select-none hover:text-foreground">Show as a table</summary>
      <div className="mt-2 max-h-64 overflow-auto rounded-md border">
        <table className="w-full border-collapse tabular-nums">
          <thead className="sticky top-0 bg-muted">
            <tr>{head.map((h) => <th key={h} className="px-2 py-1 text-left font-medium">{h}</th>)}</tr>
          </thead>
          <tbody>
            {rows.map((r, i) => (
              <tr key={i} className="border-t">
                {r.map((c, j) => <td key={j} className="px-2 py-1">{c}</td>)}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </details>
  )
}

const PAD = { l: 40, r: 12, t: 10, b: 22 }

/** Change over time. `series` share one y-axis (never two); pass a second chart for a second unit. */
export function LineChart({
  series,
  height = 180,
  format = fmt.one,
  xLabel = "Day",
  yMin,
  yMax,
  title,
}: {
  series: Series[]
  height?: number
  format?: Fmt
  xLabel?: string
  yMin?: number
  yMax?: number
  title?: string
}) {
  const [ref, width] = useWidth<HTMLDivElement>()
  const [hover, setHover] = React.useState<number | null>(null)
  const days = Array.from(new Set(series.flatMap((s) => s.points.map((p) => p.day)))).sort((a, b) => a - b)
  const vals = series.flatMap((s) => s.points.map((p) => p.value)).filter((v): v is number => v != null)
  const empty = !days.length || !vals.length
  const lo = yMin ?? Math.min(0, ...vals)
  const hi = yMax ?? (vals.length ? Math.max(...vals) : 1)
  const ticks = niceTicks(lo, hi === lo ? lo + 1 : hi, 4, vals.every((v) => Number.isInteger(v)))
  const top = Math.max(hi, ticks[ticks.length - 1] ?? hi)
  const labelled = series.length <= 4
  const padR = labelled && series.length > 1 ? 64 : PAD.r
  const iw = Math.max(width - PAD.l - padR, 10)
  const ih = height - PAD.t - PAD.b
  const d0 = days[0] ?? 0
  const d1 = days[days.length - 1] ?? 1
  const x = (d: number) => PAD.l + (d1 === d0 ? iw / 2 : ((d - d0) / (d1 - d0)) * iw)
  const y = (v: number) => PAD.t + ih - ((v - lo) / (top - lo || 1)) * ih
  const path = (pts: Point[]) => {
    let out = ""
    let pen = false
    for (const p of pts) {
      if (p.value == null) { pen = false; continue }
      out += `${pen ? "L" : "M"}${x(p.day).toFixed(1)},${y(p.value).toFixed(1)}`
      pen = true
    }
    return out
  }
  const onMove = (e: React.PointerEvent<SVGRectElement>) => {
    const r = (e.currentTarget as SVGRectElement).getBoundingClientRect()
    const px = e.clientX - r.left + PAD.l
    let best = 0
    days.forEach((d, i) => { if (Math.abs(x(d) - px) < Math.abs(x(days[best]) - px)) best = i })
    setHover(best)
  }
  const hd = hover != null ? days[hover] : null
  return (
    <figure className="flex flex-col gap-2">
      {title && <figcaption className="text-sm font-medium">{title}</figcaption>}
      <Legend series={series} />
      <div ref={ref} className="relative w-full" style={{ height }}>
        {empty ? (
          <p className="grid h-full place-items-center text-sm text-muted-foreground">No data yet</p>
        ) : width > 0 && (
          <svg width={width} height={height} role="img" aria-label={title ?? series.map((s) => s.name).join(", ")}>
            {ticks.map((t) => (
              <g key={t}>
                <line x1={PAD.l} x2={PAD.l + iw} y1={y(t)} y2={y(t)} stroke="var(--viz-grid)" strokeWidth={1} />
                <text x={PAD.l - 6} y={y(t)} dy="0.32em" textAnchor="end" className="fill-muted-foreground text-[10px] tabular-nums">{format(t)}</text>
              </g>
            ))}
            {[d0, d1].map((d, i) => (
              <text key={i} x={x(d)} y={height - 6} textAnchor={i ? "end" : "start"} className="fill-muted-foreground text-[10px] tabular-nums">
                {xLabel} {Math.round(d * 10) / 10}
              </text>
            ))}
            {series.map((s, i) => (
              <path key={s.id} d={path(s.points)} fill="none" stroke={seriesColor(i)} strokeWidth={2} strokeLinejoin="round" strokeLinecap="round" />
            ))}
            {labelled && series.length > 1 && series.map((s) => {
              const last = [...s.points].reverse().find((p) => p.value != null)
              return last ? (
                <text key={s.id} x={x(last.day) + 6} y={y(last.value as number)} dy="0.32em" className="fill-foreground text-[10px]">
                  {s.name.length > 9 ? s.name.slice(0, 8) + "…" : s.name}
                </text>
              ) : null
            })}
            {hd != null && (
              <g>
                <line x1={x(hd)} x2={x(hd)} y1={PAD.t} y2={PAD.t + ih} stroke="var(--viz-axis)" strokeWidth={1} />
                {series.map((s, i) => {
                  const p = s.points.find((q) => q.day === hd)
                  return p?.value != null ? (
                    <circle key={s.id} cx={x(hd)} cy={y(p.value)} r={4} fill={seriesColor(i)} stroke="var(--card)" strokeWidth={2} />
                  ) : null
                })}
              </g>
            )}
            <rect x={PAD.l} y={PAD.t} width={iw} height={ih} fill="transparent" onPointerMove={onMove} onPointerLeave={() => setHover(null)} />
          </svg>
        )}
        {hd != null && (
          <Tooltip x={x(hd)} y={PAD.t} width={width}>
            <p className="font-medium">{xLabel} {Math.round(hd * 10) / 10}</p>
            {series.map((s, i) => {
              const p = s.points.find((q) => q.day === hd)
              return (
                <p key={s.id} className="flex items-center gap-1.5 tabular-nums">
                  <span aria-hidden className="inline-block size-2 rounded-full" style={{ background: seriesColor(i) }} />
                  {series.length > 1 && <span className="text-muted-foreground">{s.name}</span>}
                  <span>{p?.value == null ? "—" : format(p.value)}</span>
                </p>
              )
            })}
          </Tooltip>
        )}
      </div>
      {!empty && (
        <DataTable
          head={[xLabel, ...series.map((s) => s.name)]}
          rows={days.map((d) => [Math.round(d * 10) / 10, ...series.map((s) => {
            const v = s.points.find((p) => p.day === d)?.value
            return v == null ? "—" : format(v)
          })])}
        />
      )}
    </figure>
  )
}

export type Bar = { label: string; value: number; note?: string }

/** Magnitude by category: horizontal bars, labels readable at phone width, values at the bar's end. */
export function BarChart({ bars, format = fmt.int, title, max }: { bars: Bar[]; format?: Fmt; title?: string; max?: number }) {
  const [hover, setHover] = React.useState<number | null>(null)
  const top = max ?? Math.max(1e-9, ...bars.map((b) => b.value))
  return (
    <figure className="flex flex-col gap-2">
      {title && <figcaption className="text-sm font-medium">{title}</figcaption>}
      {!bars.length ? (
        <p className="text-sm text-muted-foreground">No data yet</p>
      ) : (
        <ul className="flex flex-col gap-1.5">
          {bars.map((b, i) => (
            <li
              key={b.label}
              className="grid grid-cols-[minmax(0,9rem)_1fr_auto] items-center gap-2 text-xs"
              onPointerEnter={() => setHover(i)}
              onPointerLeave={() => setHover(null)}
              title={b.note}
            >
              <span className="truncate text-muted-foreground">{b.label}</span>
              <span className="relative h-3">
                <span
                  className="absolute inset-y-0 left-0 rounded-r-[4px] transition-[width] duration-200"
                  style={{ width: `${Math.max((b.value / top) * 100, b.value > 0 ? 1 : 0)}%`, background: seriesColor(0), opacity: hover == null || hover === i ? 1 : 0.55 }}
                />
              </span>
              <span className="tabular-nums">{format(b.value)}</span>
            </li>
          ))}
        </ul>
      )}
    </figure>
  )
}

/** Counts in ordered bins (hour of day, a histogram): vertical columns with a hover value. */
export function ColumnChart({ bins, format = fmt.int, title, height = 120, labelEvery = 1 }: {
  bins: Bar[]; format?: Fmt; title?: string; height?: number; labelEvery?: number
}) {
  const [hover, setHover] = React.useState<number | null>(null)
  const top = Math.max(1e-9, ...bins.map((b) => b.value))
  return (
    <figure className="flex flex-col gap-2">
      {title && <figcaption className="text-sm font-medium">{title}</figcaption>}
      <div className="relative flex items-end gap-[2px]" style={{ height }} onPointerLeave={() => setHover(null)}>
        {bins.map((b, i) => (
          <div key={b.label} className="flex h-full flex-1 flex-col justify-end" onPointerEnter={() => setHover(i)}>
            <div
              className="w-full rounded-t-[4px]"
              style={{ height: `${(b.value / top) * 100}%`, minHeight: b.value > 0 ? 2 : 0, background: seriesColor(0), opacity: hover == null || hover === i ? 1 : 0.55 }}
            />
          </div>
        ))}
        {hover != null && (
          <div className="pointer-events-none absolute -top-1 right-0 rounded-md border bg-popover px-2 py-1 text-xs shadow-sm tabular-nums">
            {bins[hover].label}: {format(bins[hover].value)}
          </div>
        )}
      </div>
      <div className="flex gap-[2px] text-[10px] text-muted-foreground">
        {bins.map((b, i) => <span key={b.label} className="flex-1 text-center">{i % labelEvery === 0 ? b.label : ""}</span>)}
      </div>
      <DataTable head={["Bin", "Value"]} rows={bins.map((b) => [b.label, format(b.value)])} />
    </figure>
  )
}

/** Parts of one whole (pattern labels across the cohort): one segmented bar, legend kept, counts in it. */
export function SegmentBar({ parts, title }: { parts: { label: string; count: number }[]; title?: string }) {
  const total = parts.reduce((a, p) => a + p.count, 0)
  return (
    <figure className="flex flex-col gap-2">
      {title && <figcaption className="text-sm font-medium">{title}</figcaption>}
      <div className="flex h-4 w-full overflow-hidden rounded-[4px] bg-muted" role="img" aria-label={parts.map((p) => `${p.label} ${p.count}`).join(", ")}>
        {parts.filter((p) => p.count > 0).map((p) => {
          const i = parts.indexOf(p)
          return (
            <div
              key={p.label}
              title={`${p.label}: ${p.count} of ${total}`}
              className="h-full border-r-2 border-card last:border-r-0"
              style={{ width: `${(p.count / (total || 1)) * 100}%`, background: seriesColor(i) }}
            />
          )
        })}
      </div>
      <ul className="flex flex-wrap gap-x-4 gap-y-1 text-xs">
        {parts.map((p, i) => (
          <li key={p.label} className="flex items-center gap-1.5">
            <span aria-hidden className="inline-block size-2.5 rounded-full" style={{ background: seriesColor(i) }} />
            <span className="text-muted-foreground">{p.label}</span>
            <span className="tabular-nums">{p.count}</span>
          </li>
        ))}
      </ul>
    </figure>
  )
}

/** A tiny trend beside a number. No axes; the number next to it carries the value. */
export function Sparkline({ points, width = 96, height = 28 }: { points: Point[]; width?: number; height?: number }) {
  const vals = points.map((p) => p.value).filter((v): v is number => v != null)
  if (vals.length < 2) return <span className="inline-block" style={{ width, height }} aria-hidden />
  const lo = Math.min(...vals)
  const hi = Math.max(...vals)
  const d0 = points[0].day
  const d1 = points[points.length - 1].day
  const x = (d: number) => 2 + ((d - d0) / (d1 - d0 || 1)) * (width - 4)
  const y = (v: number) => height - 2 - ((v - lo) / (hi - lo || 1)) * (height - 4)
  const d = points.filter((p) => p.value != null).map((p, i) => `${i ? "L" : "M"}${x(p.day).toFixed(1)},${y(p.value as number).toFixed(1)}`).join("")
  return (
    <svg width={width} height={height} aria-hidden className="shrink-0">
      <path d={d} fill="none" stroke={seriesColor(0)} strokeWidth={1.5} strokeLinejoin="round" strokeLinecap="round" />
    </svg>
  )
}

/** A headline number. `count` and `tag` are required by the console rule: every number says how many and what kind. */
export function StatTile({ label, value, sub, tag, trend }: {
  label: string; value: string; sub?: string; tag?: string; trend?: Point[]
}) {
  return (
    <div className="flex min-w-0 flex-col gap-1 rounded-lg border bg-card p-3">
      <div className="flex items-center justify-between gap-2">
        <span className="truncate text-xs text-muted-foreground">{label}</span>
        {tag && <span className="shrink-0 rounded-full bg-muted px-1.5 py-0.5 text-[10px] text-muted-foreground">{tag}</span>}
      </div>
      <div className="flex items-end justify-between gap-2">
        <span className="font-heading text-2xl tabular-nums leading-none">{value}</span>
        {trend && <Sparkline points={trend} />}
      </div>
      {sub && <span className="text-xs text-muted-foreground">{sub}</span>}
    </div>
  )
}
