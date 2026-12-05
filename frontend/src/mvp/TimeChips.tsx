/**
 * "How long have you got?" as minutes (H-T). It starts on the next gap in your day, and says so; "Other" takes any
 * number. The step above follows whatever you pick.
 */
import { useState } from 'react'
import { Radio, RadioGroup } from '@ui-sdk/react/radio'
import { cx } from '@/base/cx'
import { NEXT_GAP, TIME_CHIPS } from './next'

export default function TimeChips({ minutes, onChange }: { minutes: number; onChange: (m: number) => void }) {
  const preset = (TIME_CHIPS as readonly number[]).includes(minutes)
  const [typing, setTyping] = useState(!preset)
  return (
    <div className="mv-time">
      <div className="mv-time-chips">
        <span className="mv-time-lead" aria-hidden="true">I have</span>
        <RadioGroup className="mv-time-set" aria-label="How long have you got?" value={!typing && preset ? String(minutes) : null} onValueChange={(v) => v != null && (setTyping(false), onChange(Number(v)))}>
          {TIME_CHIPS.map((m) => (
            <Radio key={m} value={String(m)} className={cx('mv-time-chip', { on: !typing && minutes === m })}>
              {m} min
            </Radio>
          ))}
        </RadioGroup>
        {typing ? (
          <label className="mv-time-chip on mv-time-other">
            <input
              autoFocus
              onFocus={(e) => e.currentTarget.select()}
              type="number"
              inputMode="numeric"
              min={1}
              max={180}
              defaultValue={preset ? 15 : minutes}
              aria-label="Minutes you have"
              onChange={(e) => {
                const v = Math.round(Number(e.target.value))
                if (v >= 1 && v <= 180) onChange(v)
              }}
            />
            min
          </label>
        ) : (
          <button type="button" className="mv-time-chip" onClick={() => (setTyping(true), onChange(15))}>
            Other
          </button>
        )}
      </div>
      <small className="mv-time-cap">
        Next gap: {NEXT_GAP.minutes} min, at {NEXT_GAP.at}
      </small>
    </div>
  )
}
