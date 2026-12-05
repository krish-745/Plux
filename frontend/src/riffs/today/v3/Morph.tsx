/**
 * Morphing in place: a state change rewrites what's inside an element, never swaps the element. Nothing below moves
 * with a jump, and a temporary state (running, answered, added) lives where the thing it replaced was.
 *   MorphPill   one button for every state: its label re-forms (SwapText) and its width tweens to the new label.
 *   AutoHeight  a box whose height tweens to its content, so the lists under the column glide instead of jumping.
 *   FoldX       a group that folds away sideways (the minutes picker once a step starts).
 */
import { useLayoutEffect, useRef, useState, type ReactNode } from 'react'
import SwapText from '@/base/SwapText'
import { cx } from '@/base/cx'

export function MorphPill({ label, onClick, disabled, quiet }: { label: string; onClick?: () => void; disabled?: boolean; quiet?: boolean; hidden?: boolean }) {
  const ghost = useRef<HTMLSpanElement>(null)
  const btn = useRef<HTMLButtonElement>(null)
  const [w, setW] = useState<number | undefined>()
  useLayoutEffect(() => {
    const g = ghost.current
    const b = btn.current
    if (!g || !b) return
    const cs = getComputedStyle(b)
    setW(Math.ceil(g.offsetWidth + parseFloat(cs.paddingLeft) + parseFloat(cs.paddingRight) + 2))
  }, [label])
  return (
    <button ref={btn} className={cx('pill matte td-morph', quiet ? 'ghosted' : 'accent')} style={{ width: w }} disabled={disabled} onClick={onClick}>
      <SwapText text={label} />
      <span ref={ghost} className="td-ghost" aria-hidden="true">{label}</span>
    </button>
  )
}

export function AutoHeight({ children, className }: { children: ReactNode; className?: string }) {
  const inner = useRef<HTMLDivElement>(null)
  const [h, setH] = useState<number | undefined>()
  useLayoutEffect(() => {
    const el = inner.current
    if (!el) return
    const ro = new ResizeObserver(() => setH(el.offsetHeight))
    ro.observe(el)
    setH(el.offsetHeight)
    return () => ro.disconnect()
  }, [])
  return (
    <div className={cx('td-autoh', className)} style={{ height: h }}>
      <div ref={inner}>{children}</div>
    </div>
  )
}

export function FoldX({ open, children }: { open: boolean; children: ReactNode }) {
  return <div className={cx('td-foldx', open && 'open')} aria-hidden={!open}><div>{children}</div></div>
}
