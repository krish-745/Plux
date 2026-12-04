'use client'
/**
 * Stepping into a match. A room with a clock (a mock that counts toward proof) starts on the glass kit's slide: the
 * gesture is the commitment, because once it starts the clock runs and nothing saves until the end. A room without one
 * starts on the page's one paper key, "Start · N min", the same part Today and Plan start a step with.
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

export function EnterKey({ o, onEnter, disabled, rules }: { o: Opponent; onEnter: () => void; disabled?: boolean; rules?: string[] }) {
  return (
    <div className="ak-enter" data-timed={o.timed ? '' : undefined}>
      {o.timed ? (
        <GlassSlideToConfirm key={o.id} size="lg" pendingLabel="Clock starting" successLabel="Go" resetAfter={1800} onConfirm={onEnter} disabled={disabled} className="ak-slide">
          {`Slide to start · ${o.mins} min`}
        </GlassSlideToConfirm>
      ) : (
        <button type="button" className="pill matte accent ak-start" onClick={onEnter} disabled={disabled}>
          Start · {o.mins} min
        </button>
      )}
      <span className="ak-enter-foot">
        <span className="ui-status" data-state={o.counts === 'checks' ? 'done' : 'idle'}>{COUNTS_WORD[o.counts]}</span>
        {rules && rules.length > 0 && <TermMarks rules={rules} />}
      </span>
    </div>
  )
}
