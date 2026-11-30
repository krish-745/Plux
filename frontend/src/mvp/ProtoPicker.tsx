/**
 * Dev/experiment harness chrome (`?dev` or `?exp`): the prototype skill's variant picker, and break-ui's
 * Demo data / Worst case toggle. The choice lives in the URL (`?v=<variant>`, `?data=worst`), so a reload keeps it.
 * Nothing here ships to a student without `?dev` or `?exp`.
 */
import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import './exp/exp.css'

export const isDev = () => typeof location !== 'undefined' && /[?&]dev\b/.test(location.search)
export const showPicker = () => typeof location !== 'undefined' && /[?&](dev|exp)\b/.test(location.search)
const param = (k: string) => (typeof location === 'undefined' ? null : new URLSearchParams(location.search).get(k))
/** `?data=worst` swaps the sample data for break-ui's worst case at the data boundary. */
export const worstCase = () => param('data') === 'worst'

function setParam(k: string, v: string | null) {
  const u = new URL(location.href)
  if (v === null) u.searchParams.delete(k)
  else u.searchParams.set(k, v)
  history.replaceState(null, '', u)
}

/** The variant in use: `?v=<name>` or 1-based `?v=<n>` when it names one, else the first. */
export function useVariant<T extends string>(names: readonly T[], key = 'v'): [T, (v: T) => void] {
  const read = () => {
    const raw = param(key)
    if (!raw) return names[0]!
    const byName = names.find((n) => n === raw)
    if (byName) return byName
    const idx = Number(raw)
    if (Number.isInteger(idx) && idx >= 1 && idx <= names.length) return names[idx - 1]!
    return names[0]!
  }
  const [v, setV] = useState<T>(read)
  useEffect(() => {
    setV(read())
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [names.join('|')])
  return [v, (n: T) => (setParam(key, n), setV(n))]
}

export function ProtoPicker<T extends string>({
  names,
  value,
  onChange,
  onReplay,
  label,
  position
}: {
  names: readonly T[]
  value: T
  onChange: (v: T) => void
  onReplay?: () => void
  label?: string
  position?: 'top' | 'bottom'
}) {
  const nav = useRef<HTMLElement>(null)
  const hi = useRef<HTMLSpanElement>(null)
  const [ready, setReady] = useState(false)
  const [worst, setWorst] = useState(worstCase)
  useLayoutEffect(() => {
    const el = nav.current?.querySelector<HTMLElement>('[data-active]')
    if (el && hi.current) {
      hi.current.style.width = `${el.offsetWidth}px`
      hi.current.style.transform = `translateX(${el.offsetLeft}px)`
    }
  }, [value, names])
  useEffect(() => {
    const id = requestAnimationFrame(() => setReady(true))
    const onKey = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement).closest('input, textarea, select')) return
      const i = names.indexOf(value)
      if (e.key === 'ArrowRight' && e.altKey) onChange(names[(i + 1) % names.length]!)
      else if (e.key === 'ArrowLeft' && e.altKey) onChange(names[(i - 1 + names.length) % names.length]!)
      else if (e.altKey && /^[1-9]$/.test(e.key)) {
        const idx = Number(e.key) - 1
        if (idx < names.length) onChange(names[idx]!)
      } else if ((e.key === 'r' || e.key === 'R') && !e.metaKey && !e.ctrlKey && !e.altKey && onReplay) {
        onReplay()
      }
    }
    window.addEventListener('keydown', onKey)
    return () => (cancelAnimationFrame(id), window.removeEventListener('keydown', onKey))
  }, [names, value, onChange, onReplay])
  if (!showPicker()) return null
  return (
    <nav ref={nav} className="proto-picker" aria-label={label ? `${label} variants` : 'Prototype variants'} data-ready={ready || undefined} data-position={position}>
      <span ref={hi} className="proto-picker-highlight" aria-hidden="true" />
      {label && <span className="proto-picker-tag">{label}</span>}
      {names.map((n) => (
        <button key={n} className="proto-picker-item" data-active={n === value || undefined} aria-current={n === value || undefined} onClick={() => onChange(n)}>
          {n}
        </button>
      ))}
      <span className="proto-picker-divider" aria-hidden="true" />
      <button
        className="proto-picker-item"
        aria-pressed={worst}
        onClick={() => {
          setParam('data', worst ? null : 'worst')
          setWorst(!worst)
          location.reload()
        }}
      >
        {worst ? 'Worst case' : 'Demo data'}
      </button>
      {onReplay && (
        <button className="proto-picker-item proto-picker-replay" aria-label="Replay animation (R)" onClick={onReplay}>
          ↻
        </button>
      )}
    </nav>
  )
}
