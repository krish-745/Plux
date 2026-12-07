/**
 * The cards Plux puts in the chat, one per step. Each is an object the student acts on, not a paragraph (design
 * skill: objects, not chat). A card is live until answered; then the answer stays as the student's message.
 *
 * Built from the design system's own parts, never restyled: the CTA ladder in look-ascii.css (one key per card,
 * `.pill.accent`; picks are `.pill.small`, `.picked` when on; quiet is `.pill.ghost`), and ui-sdk's segmented
 * control, checkbox and meter styled in ui.css. In-page things are flat: the card is stock with a hairline.
 */
import { useRef, useState, type CSSProperties, type KeyboardEvent, type PointerEvent, type ReactNode } from 'react'
import { Checkbox, CheckboxIndicator } from '@ui-sdk/react/checkbox'
import { Progress, ProgressIndicator, ProgressLabel, ProgressTrack } from '@ui-sdk/react/progress'
import { SegmentedControl, SegmentedControlIndicator, SegmentedControlItem } from '@ui-sdk/react/segmented-control'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { t } from './copy'
import type { ApiReveal } from './api'
import { HOUR_LABELS, HOURS_MAX, HOURS_MIN, fracHour, hourFrac, snapHour, GOALS, LEARN_BY, NOT_SURE, PROGRAMMES, TEACHABLE, VOICES, isOddTerm, parseGradePoint, pastCores, resultWords, type SubjectResult } from './script'
import { hideUnbuilt } from '@/base/demoFlags'

const i = (n: number) => ({ '--i': n }) as CSSProperties

function Card({ children, label }: { children: ReactNode; label: string }) {
  return (
    <div className="v2-card" role="group" aria-label={label}>
      {children}
    </div>
  )
}

/** The card's one key. */
function Go({ children, onClick, off }: { children: ReactNode; onClick: () => void; off?: boolean }) {
  return (
    <button type="button" className="pill accent matte v2-go" disabled={off} onClick={onClick}>
      {children}
      <Icon name="arrow" size={18} />
    </button>
  )
}
function Quiet({ children, onClick }: { children: ReactNode; onClick: () => void }) {
  return (
    <button type="button" className="pill ghosted matte" onClick={onClick}>
      {children}
    </button>
  )
}
function Pick({ on, n, onClick, children, className }: { on: boolean; n: number; onClick: () => void; children: ReactNode; className?: string }) {
  return (
    <button type="button" className={cx('pill small v2-pick', className, { picked: on })} style={i(n)} aria-pressed={on} onClick={onClick}>
      {children}
    </button>
  )
}
function Seg<T extends string | number>({ label, items, value, onChange, show, now }: {
  label: string; items: T[]; value: T | null; onChange: (v: T) => void; show: (v: T) => string; now?: (v: T) => boolean
}) {
  return (
    <SegmentedControl className="ui-seg v2-seg" aria-label={label} value={value === null ? '' : String(value)} onValueChange={(v) => v && onChange(items.find((x) => String(x) === v)!)}>
      <SegmentedControlIndicator className="ui-seg-ind" />
      {items.map((x) => (
        <SegmentedControlItem key={String(x)} value={String(x)} className="ui-seg-item" data-now={now?.(x) || undefined}>
          {show(x)}
        </SegmentedControlItem>
      ))}
    </SegmentedControl>
  )
}
function Check({ on, onChange, children, n }: { on: boolean; onChange: (v: boolean) => void; children: ReactNode; n: number }) {
  return (
    <label className="v2-check" style={i(n)}>
      <Checkbox className="ui-check" checked={on} onCheckedChange={(v) => onChange(v as boolean)}>
        <CheckboxIndicator className="ui-check-ind">
          <Icon name="check" size={14} />
        </CheckboxIndicator>
      </Checkbox>
      <span>{children}</span>
    </label>
  )
}

export function Consent({ onDone }: { onDone: () => void }) {
  const [a, setA] = useState(false)
  const [b, setB] = useState(false)
  return (
    <Card label="Consent">
      <Check n={0} on={a} onChange={setA}>{t('consentAdult')}</Check>
      <Check n={1} on={b} onChange={setB}>{t('consentKeep')}</Check>
      <Go off={!(a && b)} onClick={onDone}>{t('consentGo')}</Go>
    </Card>
  )
}

export function Background({ onDone }: { onDone: (programme: string, semester: number) => void }) {
  const [prog, setProg] = useState<string | null>(null)
  const [sem, setSem] = useState<number | null>(null)
  const odd = isOddTerm()
  return (
    <Card label="Programme and semester">
      <span className="v2-card-label">{t('progLabel')}</span>
      <div className="v2-opts">
        {PROGRAMMES.map((p, n) => (
          <Pick key={p.id} n={n} on={prog === p.id} onClick={() => setProg(p.id)}>{p.short}</Pick>
        ))}
      </div>
      <span className="v2-card-label">{t('semLabel')}</span>
      <Seg label={t('semLabel')} items={[1, 2, 3, 4, 5, 6, 7, 8]} value={sem} onChange={setSem} show={String} now={(n) => (n % 2 === 1) === odd} />
      <Go off={!prog || !sem} onClick={() => prog && sem && onDone(prog, sem)}>{t('progGo')}</Go>
    </Card>
  )
}

export function Cores({ programme, semester, onDone }: { programme: string; semester: number; onDone: (notPassed: string[]) => void }) {
  const all = pastCores(programme, semester)
  const [off, setOff] = useState<string[]>([])
  return (
    <Card label="Earlier core courses">
      <div className="v2-opts">
        {all.map((c, n) => (
          <Pick key={c} n={Math.min(n, 8)} className="v2-tick" on={!off.includes(c)} onClick={() => setOff((o) => (o.includes(c) ? o.filter((x) => x !== c) : [...o, c]))}>
            <Icon name={off.includes(c) ? 'close' : 'check'} size={14} />
            {c}
          </Pick>
        ))}
      </div>
      <Go onClick={() => onDone(off)}>{t('coresGo')}</Go>
    </Card>
  )
}

export function Grades({ onPick }: { onPick: (way: 'upload' | 'type' | 'skip', file?: string) => void }) {
  return (
    <Card label="Grades">
      <div className="v2-row">
        {!hideUnbuilt && (
        <label className="pill matte v2-file">
          <Icon name="snap" size={18} />
          {t('gradesUpload')}
          <input type="file" accept="application/pdf,image/*" onChange={(e) => e.target.files?.[0] && onPick('upload', e.target.files[0].name)} />
        </label>
        )}
        <button type="button" className="pill matte" onClick={() => onPick('type')}>{t('gradesType')}</button>
        <Quiet onClick={() => onPick('skip')}>{t('gradesSkip')}</Quiet>
      </div>
    </Card>
  )
}

/** T262: a grade point per earlier core they passed, all optional. Only filled rows are sent (background.grades). */
export function CoreGrades({ rows, onDone }: { rows: { code: string; name: string }[]; onDone: (grades: Record<string, number>) => void }) {
  const [typed, setTyped] = useState<Record<string, string>>({})
  const bad = rows.some((r) => (typed[r.code] ?? '').trim() !== '' && parseGradePoint(typed[r.code]!) === undefined)
  const send = () => {
    const out: Record<string, number> = {}
    for (const r of rows) {
      const g = parseGradePoint(typed[r.code] ?? '')
      if (g !== undefined) out[r.code] = g
    }
    onDone(out)
  }
  return (
    <Card label="Grades by course">
      <span className="v2-card-label">{t('gradesLabel', { cgpa_max: 10 })}</span>
      <table className="v2-rows">
        <tbody>
          {rows.map((r, n) => (
            <tr key={r.code} style={i(n)}>
              <td>{r.name}</td>
              <td className="v2-num">
                <input className="pill matte" inputMode="decimal" size={4} aria-label={`Grade point for ${r.name}`} aria-invalid={(typed[r.code] ?? '').trim() !== '' && parseGradePoint(typed[r.code]!) === undefined}
                  value={typed[r.code] ?? ''} onChange={(e) => setTyped((x) => ({ ...x, [r.code]: e.target.value }))} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <div className="v2-row">
        <Go off={bad} onClick={send}>{t('gradesTypedGo')}</Go>
        <Quiet onClick={() => onDone({})}>{t('gradesSkip')}</Quiet>
      </div>
    </Card>
  )
}

/** T205's review: proposed rows, edited or confirmed before anything is saved. Sample rows: the riff reads nothing. */
export function Review({ rows, onDone }: { rows: { term: number; course: string; grade: string }[]; onDone: () => void }) {
  return (
    <Card label="Transcript rows">
      <span className="v2-card-label">{t('readSample')}</span>
      <table className="v2-rows">
        <tbody>
          {rows.map((r, n) => (
            <tr key={r.course} style={i(n)}>
              <td>Sem {r.term}</td>
              <td>{r.course}</td>
              <td className="v2-num">{r.grade}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <Go onClick={onDone}>{t('readGo')}</Go>
    </Card>
  )
}

/** A strength first (LOOP-23): topics code can test today, or "Nothing yet", which is a real path (03c §3.1, 4). */
export function Teach({ onDone }: { onDone: (topic: string | null) => void }) {
  return (
    <Card label="A topic to teach">
      <span className="v2-card-label">{t('teachHint')}</span>
      <div className="v2-opts">
        {TEACHABLE.map((s, k) => (
          <Pick key={s} n={k} on={false} onClick={() => onDone(s)}>{s}</Pick>
        ))}
      </div>
      <div className="v2-row">
        <Quiet onClick={() => onDone(null)}>{t('teachNone')}</Quiet>
      </div>
    </Card>
  )
}

export function Goals({ onDone }: { onDone: (lead: string, others: string[]) => void }) {
  const [picks, setPicks] = useState<string[]>([])
  function tap(id: string) {
    if (id === NOT_SURE) return setPicks((p) => (p[0] === NOT_SURE ? [] : [NOT_SURE]))
    setPicks((p) => {
      const q = p.filter((x) => x !== NOT_SURE)
      if (q.includes(id)) return q.filter((x) => x !== id)
      return q.length >= 3 ? q : [...q, id]
    })
  }
  return (
    <Card label="Goals">
      <span className="v2-card-label">{t('goalHint', { also_max: 2 })}</span>
      <div className="v2-opts">
        {GOALS.map((g, n) => {
          const at = picks.indexOf(g.id)
          return (
            <Pick key={g.id} n={n} on={at >= 0} onClick={() => tap(g.id)}>
              {g.name}
              {at >= 0 && <small className="v2-rank">{at === 0 ? t('goalMain') : t('goalAlso')}</small>}
            </Pick>
          )
        })}
        <Pick n={GOALS.length} className="v2-unsure" on={picks[0] === NOT_SURE} onClick={() => tap(NOT_SURE)}>{t('goalNotSure')}</Pick>
      </div>
      <Go off={!picks.length} onClick={() => onDone(picks[0]!, picks.slice(1))}>{t('goalGo')}</Go>
    </Card>
  )
}

export function Sharpen({ onDone }: { onDone: (goal: string) => void }) {
  return (
    <Card label="First plan">
      <div className="v2-opts">
        {GOALS.filter((g) => g.mapped).map((g, n) => (
          <Pick key={g.id} n={n} on={false} onClick={() => onDone(g.id)}>{g.name}</Pick>
        ))}
      </div>
    </Card>
  )
}

export function Offer({ go, later, onPick }: { go: string; later: string; onPick: (go: boolean) => void }) {
  return (
    <Card label={go}>
      <div className="v2-row">
        <Go onClick={() => onPick(true)}>{go}</Go>
        <Quiet onClick={() => onPick(false)}>{later}</Quiet>
      </div>
    </Card>
  )
}

const TONE = { strong: 'good', mixed: 'warn', needs_work: 'bad' } as const
export function Results({ rows }: { rows: SubjectResult[] }) {
  return (
    <Card label="Check results">
      <div className="v2-results">
        {rows.map((r, n) => (
          <Progress key={r.subject} className="ui-progress ui-meter" data-tone={TONE[r.level]} value={Math.round((r.right / r.asked) * 100)} style={i(n)}>
            <ProgressLabel className="ui-progress-label">{resultWords(r)}</ProgressLabel>
            <ProgressTrack className="ui-progress-track">
              <ProgressIndicator className="ui-progress-ind" />
            </ProgressTrack>
          </Progress>
        ))}
      </div>
    </Card>
  )
}

/**
 * Hours a week: one pill row like One sitting, with any whole hour from 1 to 30. The five labels sit where the old
 * segments did; drag the bubble (it settles on each hour, and onto a label within 0.75 h of it), or tap anywhere to
 * jump there. Arrow keys step an hour, Page keys a label. No default: the student sets it.
 */
const PAD = 14
function Hours({ value, onChange }: { value: number | null; onChange: (h: number) => void }) {
  const track = useRef<HTMLDivElement>(null)
  const [drag, setDrag] = useState(false)
  const at = (e: PointerEvent) => {
    const r = track.current!.getBoundingClientRect()
    return snapHour(fracHour((e.clientX - r.left - PAD) / (r.width - PAD * 2)))
  }
  const down = (e: PointerEvent<HTMLDivElement>) => {
    e.currentTarget.setPointerCapture(e.pointerId)
    setDrag(true)
    onChange(at(e))
  }
  const move = (e: PointerEvent<HTMLDivElement>) => drag && onChange(at(e))
  const up = () => setDrag(false)
  const key = (e: KeyboardEvent) => {
    const h = value ?? 8
    const next = { ArrowRight: h + 1, ArrowUp: h + 1, ArrowLeft: h - 1, ArrowDown: h - 1, Home: HOURS_MIN, End: HOURS_MAX,
      PageUp: HOUR_LABELS.find((l) => l > h) ?? HOURS_MAX, PageDown: [...HOUR_LABELS].reverse().find((l) => l < h) ?? HOURS_MIN }[e.key]
    if (next == null) return
    e.preventDefault()
    onChange(value == null ? h : Math.min(HOURS_MAX, Math.max(HOURS_MIN, next)))
  }
  const pos = (h: number) => `calc(${PAD}px + (100% - ${PAD * 2}px) * ${hourFrac(h)})`
  return (
    <div
      ref={track}
      className="v2-hours"
      data-drag={drag || undefined}
      role="slider"
      tabIndex={0}
      aria-label={t('timeHours')}
      aria-valuemin={HOURS_MIN}
      aria-valuemax={HOURS_MAX}
      aria-valuenow={value ?? undefined}
      aria-valuetext={value == null ? 'Not set' : `${value} hours a week`}
      onPointerDown={down}
      onPointerMove={move}
      onPointerUp={up}
      onPointerCancel={up}
      onKeyDown={key}
    >
      {Array.from({ length: HOURS_MAX - HOURS_MIN + 1 }, (_, k) => k + HOURS_MIN).map((h) => (
        <i key={h} className={cx('v2-hours-tick', (HOUR_LABELS as readonly number[]).includes(h) && 'label')} style={{ left: pos(h) }} aria-hidden="true" />
      ))}
      {HOUR_LABELS.map((h) => (
        <span key={h} className="v2-hours-label" style={{ left: pos(h) }} data-on={value === h || undefined} data-near={(value != null && value !== h && Math.abs(hourFrac(value) - hourFrac(h)) < 0.14) || undefined} aria-hidden="true">{h} h</span>
      ))}
      {value != null && <span className="v2-hours-bubble" style={{ left: pos(value) }} aria-hidden="true">{value} h</span>}
    </div>
  )
}

const SITTING = [15, 25, 45, 60]
export function Time({ onDone }: { onDone: (hours: number, session: number, learnBy: string[]) => void }) {
  const [h, setH] = useState<number | null>(null)
  const [s, setS] = useState<number | null>(25)
  const [by, setBy] = useState<string[]>([])
  return (
    <Card label="Your week">
      <span className="v2-card-label">{t('timeHours')}</span>
      <Hours value={h} onChange={setH} />
      <span className="v2-card-label">{t('timeSession')}</span>
      <Seg label={t('timeSession')} items={SITTING} value={s} onChange={setS} show={(n) => `${n} min`} />
      <span className="v2-card-label">{t('timeLearn')}</span>
      <div className="v2-opts">
        {LEARN_BY.map((l, n) => (
          <Pick key={l.id} n={n} on={by.includes(l.id)} onClick={() => setBy((b) => (b.includes(l.id) ? b.filter((x) => x !== l.id) : [...b, l.id]))}>{l.name}</Pick>
        ))}
      </div>
      <Go off={!h || !s} onClick={() => h && s && onDone(h, s, by)}>{t('timeGo')}</Go>
    </Card>
  )
}

/** Picking a voice plays it: Plux says the same win both ways, so the choice is heard, not described. */
export function Voice({ onDone, onHear }: { onDone: (v: string) => void; onHear: (v: string) => void }) {
  const [v, setV] = useState<string | null>(null)
  return (
    <Card label="Voice">
      <div className="v2-voices">
        {VOICES.map((x, n) => (
          <button key={x.id} type="button" className={cx('v2-voice', { picked: v === x.id })} style={i(n)} aria-pressed={v === x.id} onClick={() => (setV(x.id), onHear(x.id))}>
            <span className="v2-voice-name">{x.name}</span>
            <span className="v2-voice-say">{x.sample}</span>
          </button>
        ))}
      </div>
      <Go off={!v} onClick={() => v && onDone(v)}>{t('voiceGo')}</Go>
    </Card>
  )
}

/** The reveal (ONB-10): the first plan the backend made at finish. Only what it returned: this semester's courses,
    the first step and the week's minutes. */
export function PlanCard({ reveal, onDone }: { reveal: ApiReveal; onDone: () => void }) {
  const { plan } = reveal
  return (
    <Card label="Your first plan">
      {plan.first_step && (
        <>
          <span className="v2-card-label">{t('planFirst')}</span>
          <div className="v2-row">
            <span className="pill small">{plan.first_step.topic} · {t('planMins', { minutes: plan.first_step.minutes })}</span>
          </div>
        </>
      )}
      {!!plan.week_minutes && (
        <>
          <span className="v2-card-label">{t('planWeek')}</span>
          <div className="v2-row">
            <span className="pill small">{t('planMins', { minutes: plan.week_minutes })}</span>
          </div>
        </>
      )}
      {plan.this_semester.length > 0 && (
        <>
          <span className="v2-card-label">{t('planThisSem')}</span>
          <div className="v2-opts">
            {plan.this_semester.map((c, n) => (
              <span key={c.code} className="pill small" style={i(Math.min(n, 8))}>{c.name}</span>
            ))}
          </div>
        </>
      )}
      <Go onClick={onDone}>{t('planGo')}</Go>
    </Card>
  )
}

export function One({ label, onClick }: { label: string; onClick: () => void }) {
  return (
    <Card label={label}>
      <Go onClick={onClick}>{label}</Go>
    </Card>
  )
}

export function Skip({ label, onClick }: { label: string; onClick: () => void }) {
  return (
    <div className="v2-row">
      <Quiet onClick={onClick}>{label}</Quiet>
    </div>
  )
}
