'use client'
/**
 * Answer choices for a question on the board: each answer is drawn as the thing it is, not as a word on a pill.
 * A number is a numeral in the board's hand, a fraction stands as a fraction, a list of values is a row of the board's
 * own cells, and anything longer is a line of text. Each sits on a chalk-outlined tile with its key (1–4) in the corner;
 * the tiles are dealt in one after another. Read-only (`picked` without `onPick`) shows someone's answer, as Plux's
 * planted one in "Catch it?".
 */
import { useEffect, type CSSProperties, type ReactNode } from 'react'
import { cx } from './cx'
import './answers.css'

export type Choice = { id: string; label: string }

/** What an answer looks like, read off its label. Pure, so tests can check it. */
export function answerShape(label: string): { kind: 'num' | 'frac' | 'cells' | 'text'; parts: string[] } {
  const s = label.trim()
  const frac = /^(-?\d+)\s*\/\s*(\d+)$/.exec(s)
  if (frac) return { kind: 'frac', parts: [frac[1]!, frac[2]!] }
  if (/^[-+]?\d[\d,]*(\.\d+)?%?$/.test(s) && !/,\s/.test(s)) return { kind: 'num', parts: [s] }
  const items = s.split(/\s*,\s*/)
  if (items.length >= 3 && items.every((x) => x.length > 0 && x.length <= 4)) return { kind: 'cells', parts: items }
  return { kind: 'text', parts: [s] }
}

function Face({ label }: { label: string }): ReactNode {
  const { kind, parts } = answerShape(label)
  if (kind === 'num') return <span className="ans-num">{parts[0]}</span>
  if (kind === 'frac')
    return (
      <span className="ans-frac" aria-label={`${parts[0]} over ${parts[1]}`}>
        <span>{parts[0]}</span>
        <i aria-hidden="true" />
        <span>{parts[1]}</span>
      </span>
    )
  if (kind === 'cells')
    return (
      <span className="ans-cells" aria-label={parts.join(', ')}>
        {parts.map((p, i) => (
          <span key={i} aria-hidden="true">{p}</span>
        ))}
      </span>
    )
  return <span className="ans-text">{label}</span>
}

export default function AnswerChoices({
  choices,
  onPick,
  picked,
  label = 'Your answer',
  keys = true,
  className
}: {
  choices: readonly Choice[]
  /** Without it the choices only show (someone else's answer). */
  onPick?: (id: string) => void
  /** The marked one: someone's pick, ringed. */
  picked?: string
  label?: string
  /** 1–4 pick from the keyboard, never while typing or with a modifier. */
  keys?: boolean
  className?: string
}) {
  const live = !!onPick
  useEffect(() => {
    if (!live || !keys) return
    const onKey = (e: KeyboardEvent) => {
      const t = e.target as HTMLElement
      if (e.metaKey || e.ctrlKey || e.altKey || ['INPUT', 'TEXTAREA', 'SELECT'].includes(t.tagName) || t.isContentEditable) return
      const n = Number(e.key)
      if (!Number.isInteger(n) || n < 1 || n > choices.length) return
      e.preventDefault()
      onPick!(choices[n - 1]!.id)
    }
    addEventListener('keydown', onKey)
    return () => removeEventListener('keydown', onKey)
  }, [live, keys, choices, onPick])
  /* rows of cells sit four across, smaller, so arrays line up to compare; long text takes two across */
  const cells = choices.some((c) => answerShape(c.label).kind === 'cells')
  const wide = !cells && choices.some((c) => answerShape(c.label).kind === 'text' && c.label.length > 18)
  return (
    <div className={cx('ans', { wide, cells, still: !live }, className)} role="group" aria-label={label} style={{ '--n': Math.min(choices.length, wide ? 2 : 4) } as CSSProperties}>
      {choices.map((c, i) => {
        const body = (
          <>
            {live && keys && choices.length <= 9 && <kbd className="ans-key" aria-hidden="true">{i + 1}</kbd>}
            <Face label={c.label} />
          </>
        )
        return live ? (
          <button key={c.id} type="button" className={cx('ans-tile', { picked: c.id === picked })} style={{ '--i': i } as CSSProperties} aria-label={c.label} onClick={() => onPick!(c.id)}>
            {body}
          </button>
        ) : (
          <span key={c.id} className={cx('ans-tile', { picked: c.id === picked })} style={{ '--i': i } as CSSProperties} aria-label={c.id === picked ? `${c.label}, picked` : c.label}>
            {body}
          </span>
        )
      })}
    </div>
  )
}
