'use client'
/**
 * Stepping into a match. Every match starts on the glass kit's slide: stepping into the ring is a commitment, never a
 * tap. A timed room says the clock is starting; the rest say they are stepping in. `onEnter` may return a promise (the
 * bell): the slide waits on it, then says Go and its check glides to the middle (`settle="center"`), where `onSettled`
 * hears it come to rest: the page turns out of it.
 *
 * The house rules sit right under it as small facts, an icon and a word each, so the student knows the terms before
 * the gesture, not after.
 */
import Icon from '@/base/Icon'
import { GlassSlideToConfirm } from '@/base/glass'
import { cx } from '@/base/cx'
import { COUNTS_WORD, type Opponent } from './types'
import './arena-kit.css'

const RULE_ICON: [RegExp, string][] = [
  [/notebook closed|closed/i, 'lock'],
  [/hint/i, 'bulb'],
  [/code|marked/i, 'code'],
  [/voice|talk/i, 'mic'],
  [/turn/i, 'cycle'],
  [/past paper|paper/i, 'checked-doc'],
  [/flag|save/i, 'flag'],
  [/days? before/i, 'calendar'],
]
const iconFor = (r: string) => RULE_ICON.find(([re]) => re.test(r))?.[1] ?? 'check'

export function HouseRules({ rules, className }: { rules: string[]; className?: string }) {
  return (
    <ul className={cx('ak-rules', className)} aria-label="The terms">
      {rules.map((r) => (
        <li key={r}><Icon name={iconFor(r)} size={14} />{r}</li>
      ))}
    </ul>
  )
}

/** The terms as marks, an icon each, the words one hover away: quiet facts on the key, not a sentence under it. */
export function TermMarks({ rules }: { rules: string[] }) {
  return (
    <ul className="ak-terms" aria-label="The terms">
      {rules.map((r) => (
        <li key={r} data-tip={r} aria-label={r} tabIndex={0}><Icon name={iconFor(r)} size={15} /></li>
      ))}
    </ul>
  )
}

export function EnterKey({ o, onEnter, onSettled, disabled, rules }: { o: Opponent; onEnter: () => unknown; onSettled?: (slider: HTMLElement) => void; disabled?: boolean; rules?: string[] }) {
  return (
    <div className="ak-enter" data-timed={o.timed ? '' : undefined}>
      <GlassSlideToConfirm key={o.id} size="lg" pendingLabel={o.timed ? 'Clock starting' : 'Stepping in'} successLabel="Go" settle="center" onSettled={onSettled} resetAfter={2600} onConfirm={onEnter} disabled={disabled} className="ak-slide">
        {`Slide to start · ${o.mins} min`}
      </GlassSlideToConfirm>
      <span className="ak-enter-foot">
        <span className="ui-status" data-state={o.counts === 'checks' ? 'done' : 'idle'}>{COUNTS_WORD[o.counts]}</span>
        {rules && rules.length > 0 && <TermMarks rules={rules} />}
      </span>
    </div>
  )
}
