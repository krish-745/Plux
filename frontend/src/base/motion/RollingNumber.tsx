'use client'
/*
 * A number that counts, the way iOS rolls one: every digit is a reel of 0–9 that turns to its new place, the right way
 * round. Going up, a reel turns upward and carries over (39 → 40 rolls the 9 through to 0 while the 3 ticks to 4);
 * counting down turns it the other way, so a timer ticks down a reel. Only the reels whose digit changed move, each a
 * beat behind the one to its right, the way a counter carries. Signs, separators and units (%, :, d, " min") stay put.
 * A digit that appears (9 → 10) rises in; one that goes away falls out.
 *
 * Motion: transform only, on --m-spring-soft (one small settle) over --m-roll. Reduced motion: no turning; the new
 * value is simply there. Screen readers get the whole value once, never the reels.
 */
import { useLayoutEffect, useRef, type CSSProperties } from 'react'
import './rolling-number.css'

type Reel = { key: number; pos: number; digit: number }
const isDigit = (c: string) => c >= '0' && c <= '9'

/** Position on a 30-cell reel (0–9 three times over). The middle copy, 10–19, is home between turns. */
function turn(at: number, to: number, up: boolean) {
  // Two changes inside one turn: start the next from the middle copy, so a reel never runs off its strip.
  const from = at < 9 || at > 20 ? 10 + (at % 10) : at
  const d = from % 10
  if (d === to) return from
  const steps = up ? (to - d + 10) % 10 : -((d - to + 10) % 10)
  return from + steps
}

let seq = 0

export function RollingNumber({ value, className, label }: { value: number | string; className?: string; label?: string }) {
  const text = String(value)
  const prev = useRef<{ text: string; num: number | null; reels: Reel[] }>({ text: '', num: null, reels: [] })
  const numeric = Number(text.replace(/[^0-9.-]/g, ''))
  const num = Number.isFinite(numeric) && /\d/.test(text) ? numeric : null

  // Work out the reels for this text during render, aligned from the right so units and places keep their reel.
  if (prev.current.text !== text) {
    const before = prev.current
    const up = before.num === null || num === null ? true : num >= before.num
    // A timer (m:ss) counts down even when its seconds wrap: the whole value going down decides the turn.
    const old = before.reels
    const digits = Array.from(text).filter(isDigit)
    const reels: Reel[] = digits.map((c, i) => {
      const fromEnd = digits.length - i
      const was = old[old.length - fromEnd]
      const digit = Number(c)
      if (!was || before.text === '') return { key: ++seq, pos: 10 + digit, digit }
      return { key: was.key, pos: turn(was.pos, digit, up), digit }
    })
    prev.current = { text, num, reels }
  }
  const reels = prev.current.reels

  // After a reel's turn lands, put it back on its middle copy without animating, ready for the next turn. Each reel
  // on its own: one still rolling (a beat behind) keeps going.
  const root = useRef<HTMLSpanElement>(null)
  useLayoutEffect(() => {
    const el = root.current
    if (!el) return
    el.dataset.live = ''
    const off = (e: TransitionEvent) => {
      const strip = e.target as HTMLElement
      if (!strip.classList.contains('rn-strip')) return
      const reel = prev.current.reels.find((x) => String(x.key) === strip.dataset.key)
      if (!reel || reel.pos === 10 + reel.digit) return
      reel.pos = 10 + reel.digit
      strip.style.transition = 'none'
      strip.style.transform = cell(reel.pos)
      void strip.offsetHeight
      strip.style.transition = ''
    }
    el.addEventListener('transitionend', off)
    return () => el.removeEventListener('transitionend', off)
  }, [])

  let r = 0
  const changedFromRight = reels.length
  return (
    <span ref={root} className={`rn ${className ?? ''}`} role="img" aria-label={label ?? text}>
      {Array.from(text).map((c, i) => {
        if (!isDigit(c)) {
          return (
            <span key={`s${i}-${c}`} className="rn-sym" aria-hidden>
              {c}
            </span>
          )
        }
        const reel = reels[r++]!
        // Each reel a beat behind the one to its right, as a counter carries.
        const delay = (changedFromRight - r) * 28
        return (
          <span key={reel.key} className="rn-reel" aria-hidden style={{ '--rn-delay': `${delay}ms` } as CSSProperties}>
            <span className="rn-strip" data-key={reel.key} style={{ transform: cell(reel.pos) }}>
              {STRIP}
            </span>
            <span className="rn-sizer">{c}</span>
          </span>
        )
      })}
    </span>
  )
}

/** The strip is 30 cells tall, so one cell is a thirtieth of it. */
const cell = (pos: number) => `translateY(${(-pos * 100) / 30}%)`
const STRIP = Array.from({ length: 30 }, (_, i) => <span key={i}>{i % 10}</span>)

export default RollingNumber
