/**
 * The cards Plux puts in the chat, one per step. Each is an object the student acts on, not a paragraph (design
 * skill: objects, not chat). A card is live until answered; then the answer stays as the student's message.
 *
 * Built from the design system's own parts, never restyled: the CTA ladder in look-ascii.css (one key per card,
 * `.pill.accent`; picks are `.pill.small`, `.picked` when on; quiet is `.pill.ghost`), and ui-sdk's segmented
 * control, checkbox and meter styled in ui.css. In-page things are flat: the card is stock with a hairline.
 */
import { useState, type CSSProperties, type KeyboardEvent, type ReactNode } from 'react'
import { Checkbox, CheckboxIndicator } from '@ui-sdk/react/checkbox'
import { Progress, ProgressIndicator, ProgressLabel, ProgressTrack } from '@ui-sdk/react/progress'
import { SegmentedControl, SegmentedControlIndicator, SegmentedControlItem } from '@ui-sdk/react/segmented-control'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { GlassSlider } from '@/base/glass'
import { RollingNumber } from '@/base/motion/RollingNumber'
import { t } from './copy'
import { ACCEPT, LETTERS, problem, ready, type EditRow } from './transcript'
import { HOUR_LABELS, HOURS_MAX, HOURS_MIN, fracHour, hourFrac, snapHour, GOALS, LEARN_BY, NOT_SURE, PROGRAMMES, TEACHABLE, VOICES, isOddTerm, pastCores, resultWords, type Goal, type Programme, type SubjectResult } from './script'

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

/** `programmes`: the live list (api.ts livePrograms); the samples when the backend is down. */
export function Background({ programmes = PROGRAMMES, onDone }: { programmes?: Programme[]; onDone: (programme: string, semester: number) => void }) {
  const [prog, setProg] = useState<string | null>(null)
  const [sem, setSem] = useState<number | null>(null)
  const odd = isOddTerm()
  return (
    <Card label="Programme and semester">
      <span className="v2-card-label">{t('progLabel')}</span>
      <div className="v2-opts">
        {programmes.map((p, n) => (
          <Pick key={p.id} n={n} on={prog === p.id} onClick={() => setProg(p.id)}>{p.short}</Pick>
        ))}
      </div>
      <span className="v2-card-label">{t('semLabel')}</span>
      <Seg label={t('semLabel')} items={[1, 2, 3, 4, 5, 6, 7, 8]} value={sem} onChange={setSem} show={String} now={(n) => (n % 2 === 1) === odd} />
      <Go off={!prog || !sem} onClick={() => prog && sem && onDone(prog, sem)}>{t('progGo')}</Go>
    </Card>
  )
}

/** `cores`: the live past_cores (code and name). Given, onDone returns the unticked CODES; otherwise sample names. */
export function Cores({ programme, semester, cores, onDone }: { programme: string; semester: number; cores?: { code: string; name: string }[]; onDone: (notPassed: string[]) => void }) {
  const all = cores ?? pastCores(programme, semester).map((name) => ({ code: name, name }))
  const [off, setOff] = useState<string[]>([])
  return (
    <Card label="Earlier core courses">
      <div className="v2-opts">
        {all.map(({ code: c, name }, n) => (
          <Pick key={c} n={Math.min(n, 8)} className="v2-tick" on={!off.includes(c)} onClick={() => setOff((o) => (o.includes(c) ? o.filter((x) => x !== c) : [...o, c]))}>
            <Icon name={off.includes(c) ? 'close' : 'check'} size={14} />
            {name}
          </Pick>
        ))}
      </div>
      <Go onClick={() => onDone(off)}>{t('coresGo')}</Go>
    </Card>
  )
}

export function Grades({ onPick }: { onPick: (way: 'upload' | 'type' | 'skip', file?: File) => void }) {
  return (
    <Card label="Grades">
      <span className="v2-card-label">{t('gradesConsent')}</span>
      <div className="v2-row">
        <label className="pill matte v2-file">
          <Icon name="snap" size={18} />
          {t('gradesUpload')}
          <input type="file" accept={ACCEPT} onChange={(e) => e.target.files?.[0] && onPick('upload', e.target.files[0])} />
        </label>
        <button type="button" className="pill matte" onClick={() => onPick('type')}>{t('gradesType')}</button>
        <Quiet onClick={() => onPick('skip')}>{t('gradesSkip')}</Quiet>
      </div>
    </Card>
  )
}

/** T205's review: the rows the read proposed, editable, and nothing is saved until Confirm. `sample` rows are shown
 *  only when the backend is down (the riff reads nothing then). Low-confidence rows carry the reason. */
export function Review({ rows: first, sample, onDone, onType }: { rows: EditRow[]; sample?: boolean; onDone: (rows: EditRow[]) => void; onType?: () => void }) {
  const [rows, setRows] = useState(first)
  const set = (id: number, patch: Partial<EditRow>) => setRows((all) => all.map((r) => (r.id === id ? { ...r, ...patch } : r)))
  const num = (v: string) => (v === '' || Number.isNaN(Number(v)) ? null : Number(v))
  const blocked = rows.find((r) => problem(r))
  return (
    <Card label="Transcript rows">
      {sample && <span className="v2-card-label">{t('readSample')}</span>}
      <table className="v2-rows">
        <tbody>
          {rows.map((r, n) => (
            <tr key={r.id} style={i(n)} data-low={r.low || undefined}>
              <td>
                {sample ? `Sem ${r.term}` : (
                  <select aria-label="Semester" value={r.term ?? ''} onChange={(e) => set(r.id, { term: num(e.target.value) })}>
                    <option value="">Sem ?</option>
                    {[1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map((s) => <option key={s} value={s}>Sem {s}</option>)}
                  </select>
                )}
              </td>
              <td>
                {sample ? r.name || r.code : (
                  <>
                    <input aria-label="Course code" value={r.code} onChange={(e) => set(r.id, { code: e.target.value })} size={9} />
                    {r.name && <span className="v2-card-label"> {r.name}</span>}
                  </>
                )}
                {!sample && (r.notes.length ? r.notes : [problem(r)].filter(Boolean) as string[]).map((n2) => <div key={n2} className="v2-card-label">{n2}</div>)}
              </td>
              <td className="v2-num">
                {!sample && <input aria-label="Credits" type="number" min={0} step={0.5} value={r.credits ?? ''} onChange={(e) => set(r.id, { credits: num(e.target.value) })} style={{ width: 52 }} />}
              </td>
              <td className="v2-num">
                {r.noGrade ? 'Pass' : sample ? r.grade : (
                  <select aria-label="Grade" value={r.grade} onChange={(e) => set(r.id, { grade: e.target.value as EditRow['grade'] })}>
                    <option value="">{r.raw ? `Read ${r.raw}` : 'Grade'}</option>
                    {LETTERS.map((l) => <option key={l} value={l}>{l}</option>)}
                  </select>
                )}
              </td>
              {!sample && <td><button type="button" className="pill ghosted matte" aria-label={`Drop ${r.code}`} onClick={() => setRows((all) => all.filter((x) => x.id !== r.id))}>Drop</button></td>}
            </tr>
          ))}
        </tbody>
      </table>
      {blocked && !sample && <span className="v2-card-label">{t('readFix')}</span>}
      <div className="v2-row">
        <Go onClick={() => onDone(rows)} off={!sample && !ready(rows)}>{t('readGo')}</Go>
        {onType && <Quiet onClick={onType}>{t('readType')}</Quiet>}
      </div>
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

/** `goals`: the live list (api.ts liveGoals); the samples when the backend is down. */
export function Goals({ goals = GOALS, onDone }: { goals?: Goal[]; onDone: (lead: string, others: string[]) => void }) {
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
        {goals.map((g, n) => {
          const at = picks.indexOf(g.id)
          return (
            <Pick key={g.id} n={n} on={at >= 0} onClick={() => tap(g.id)}>
              {g.name}
              {at >= 0 && <small className="v2-rank">{at === 0 ? t('goalMain') : t('goalAlso')}</small>}
            </Pick>
          )
        })}
        <Pick n={goals.length} className="v2-unsure" on={picks[0] === NOT_SURE} onClick={() => tap(NOT_SURE)}>{t('goalNotSure')}</Pick>
      </div>
      <Go off={!picks.length} onClick={() => onDone(picks[0]!, picks.slice(1))}>{t('goalGo')}</Go>
    </Card>
  )
}

/** The goals the server can plan (not 'guidance'). `keep`: the lead can't be planned week by week, and keeping it as
 *  guidance is a real answer (the contract's `{choice: 'keep'}`), sent as SHARPEN_KEEP. */
export const SHARPEN_KEEP = 'keep'
export function Sharpen({ goals = GOALS, keep, onDone }: { goals?: Goal[]; keep?: boolean; onDone: (goal: string) => void }) {
  return (
    <Card label="First plan">
      <div className="v2-opts">
        {goals.filter((g) => g.planMode ? g.planMode !== 'guidance' : g.mapped).map((g, n) => (
          <Pick key={g.id} n={n} on={false} onClick={() => onDone(g.id)}>{g.name}</Pick>
        ))}
      </div>
      {keep && <div className="v2-row"><Quiet onClick={() => onDone(SHARPEN_KEEP)}>{t('sharpenKeep')}</Quiet></div>}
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
 * Hours a week, on the design system's glass slider: the lens springs to each hour, stretches while it's dragged and
 * swells when held. Its value is the place along the scale (hourFrac: 1 to 30 hours, each label at the centre of its
 * fifth), snapped to whole hours and onto a label within 0.75 h; the labels sit under the track at those places.
 * Arrow keys step an hour, Page keys a label. No default: the student sets it, and the lens rests at the start.
 */
function Hours({ value, onChange }: { value: number | null; onChange: (h: number) => void }) {
  const key = (e: KeyboardEvent) => {
    const h = value ?? 8
    const next = { ArrowRight: h + 1, ArrowUp: h + 1, ArrowLeft: h - 1, ArrowDown: h - 1, Home: HOURS_MIN, End: HOURS_MAX,
      PageUp: HOUR_LABELS.find((l) => l > h) ?? HOURS_MAX, PageDown: [...HOUR_LABELS].reverse().find((l) => l < h) ?? HOURS_MIN }[e.key]
    if (next == null) return
    e.preventDefault()
    e.stopPropagation()
    onChange(value == null ? h : Math.min(HOURS_MAX, Math.max(HOURS_MIN, next)))
  }
  return (
    <div className="v2-hours" data-set={value != null || undefined} onKeyDownCapture={key}>
      <GlassSlider
        size="md"
        min={0}
        max={1000}
        step={1}
        value={value == null ? 0 : Math.round(hourFrac(value) * 1000)}
        onChange={(f) => onChange(snapHour(fracHour(f / 1000)))}
        color="#d8a25e"
        label=""
        showValue={false}
        startIcon="none"
        endIcon="none"
      />
      <div className="v2-hours-labels" aria-hidden="true">
        {HOUR_LABELS.map((h) => (
          <span key={h} className="v2-hours-label" style={{ left: `${hourFrac(h) * 100}%` }} data-on={value === h || undefined}>{h} h</span>
        ))}
      </div>
    </div>
  )
}

/** The value beside its label, rolling as it changes. */
function HoursSaid({ value }: { value: number | null }) {
  return <span className="v2-hours-said" data-set={value != null || undefined}>{value == null ? 'Not set' : <><RollingNumber value={value} /> h</>}</span>
}

const SITTING = [15, 25, 45, 60]
export function Time({ onDone }: { onDone: (hours: number, session: number, learnBy: string[]) => void }) {
  const [h, setH] = useState<number | null>(null)
  const [s, setS] = useState<number | null>(25)
  const [by, setBy] = useState<string[]>([])
  return (
    <Card label="Your week">
      <span className="v2-card-label v2-card-label-row">{t('timeHours')}<HoursSaid value={h} /></span>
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
