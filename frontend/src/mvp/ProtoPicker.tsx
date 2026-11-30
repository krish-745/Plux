/**
 * Dev-only harness chrome (`?dev`): the prototype skill's variant picker, and break-ui's Demo data / Worst case toggle.
 * The picker's look is the prototype skill's PICKER.md, copied as is; it is not part of the design under test.
 * The choice lives in the URL (`?v=<variant>`, `?data=worst`), so a reload keeps it. Nothing here ships to a student.
 */
import { useEffect, useLayoutEffect, useRef, useState } from 'react'

export const isDev = () => typeof location !== 'undefined' && /[?&]dev\b/.test(location.search)
const param = (k: string) => (typeof location === 'undefined' ? null : new URLSearchParams(location.search).get(k))
/** `?data=worst` swaps the sample data for break-ui's worst case at the data boundary. */
export const worstCase = () => param('data') === 'worst'

function setParam(k: string, v: string | null) {
  const u = new URL(location.href)
  if (v === null) u.searchParams.delete(k)
  else u.searchParams.set(k, v)
  history.replaceState(null, '', u)
}

/** The variant in use: `?v=` when it names one, else the first (the pick). */
export function useVariant<T extends string>(names: readonly T[]): [T, (v: T) => void] {
  const read = () => (names.find((n) => n === param('v')) ?? names[0]!) as T
  const [v, setV] = useState<T>(read)
  return [v, (n: T) => (setParam('v', n), setV(n))]
}

export function ProtoPicker<T extends string>({ names, value, onChange, onReplay }: { names: readonly T[]; value: T; onChange: (v: T) => void; onReplay?: () => void }) {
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
  }, [value])
  useEffect(() => {
    const id = requestAnimationFrame(() => setReady(true))
    const onKey = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement).closest('input, textarea')) return
      const i = names.indexOf(value)
      if (e.key === 'ArrowRight' && e.altKey) onChange(names[(i + 1) % names.length]!)
      if (e.key === 'ArrowLeft' && e.altKey) onChange(names[(i - 1 + names.length) % names.length]!)
    }
    window.addEventListener('keydown', onKey)
    return () => (cancelAnimationFrame(id), window.removeEventListener('keydown', onKey))
  }, [names, value, onChange])
  if (!isDev()) return null
  return (
    <nav ref={nav} className="proto-picker" aria-label="Prototype variants" data-ready={ready || undefined}>
      <span ref={hi} className="proto-picker-highlight" aria-hidden="true" />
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
