/**
 * Settings (LANG-01/02, R-046, D3, T227, T202, T209): how Plux talks (language, tone) with a sample line that
 * changes as you pick, how long it thinks (Quick by default), a model menu only when there's more than one, your
 * study habits, the lighter week's state (Plux offers it in chat, once), and help: verified contacts and how-tos.
 */
import { Popover, PopoverContent, PopoverTrigger } from '@ui-sdk/react/popover'
import { SegmentedControl, SegmentedControlIndicator, SegmentedControlItem } from '@ui-sdk/react/segmented-control'
import { GlassSelect, GlassSwitch } from '@/base/glass'
import Icon from '@/base/Icon'
import { useTrack } from '@/base/store'
import { CONTACTS, EFFORTS, HABITS, HOWTOS, LANGS, LANG_SAMPLE, TONES, TONE_SAMPLE, listedModels, type Effort, type Lang, type Tone } from '../data'
import { record, resetHabits } from '../record'

function Seg<T extends string>({ label, value, options, onChange }: { label: string; value: T; options: readonly T[]; onChange: (v: T) => void }) {
  return (
    <SegmentedControl className="ui-seg" aria-label={label} value={value} onValueChange={(v) => v && onChange(v as T)}>
      <SegmentedControlIndicator className="ui-seg-ind" />
      {options.map((x) => <SegmentedControlItem key={x} value={x} className="ui-seg-item">{x}</SegmentedControlItem>)}
    </SegmentedControl>
  )
}

export default function Settings() {
  useTrack(record)
  const models = listedModels()
  const effort = EFFORTS.find((e) => e.id === record.effort)!
  return (
    <div className="yr-settings">
      <section className="yr-set" aria-labelledby="yr-voice">
        <h3 id="yr-voice">How Plux talks</h3>
        <div className="yr-set-row"><span>Language</span><Seg label="Language" value={record.lang} options={LANGS} onChange={(v: Lang) => (record.lang = v)} /></div>
        <div className="yr-set-row"><span>Tone</span><Seg label="Tone" value={record.tone} options={TONES} onChange={(v: Tone) => (record.tone = v)} /></div>
        <blockquote className="yr-sample">{record.lang === 'English' ? TONE_SAMPLE[record.tone] : LANG_SAMPLE[record.lang]}</blockquote>
        <p className="yr-faint">Lessons, cards and checks stay in English.</p>
      </section>

      <section className="yr-set" aria-labelledby="yr-think">
        <h3 id="yr-think">How long it thinks</h3>
        <div className="yr-set-row"><span>Effort</span><Seg label="Effort" value={record.effort} options={EFFORTS.map((e) => e.id)} onChange={(v: Effort) => (record.effort = v)} /></div>
        <p className="yr-faint num">Replies take {effort.hint} on {record.effort}.</p>
        {models.length > 1 && <GlassSelect className="yr-model" label="Model" options={models.map((m) => ({ value: m, label: m }))} value={record.model} onValueChange={(m) => m && (record.model = m)} />}
      </section>

      <section className="yr-set" aria-labelledby="yr-habits">
        <h3 id="yr-habits">Your study habits</h3>
        <GlassSwitch size="sm" label="Let Plux learn your habits" description="Only from what you do here. Shown in your weekly look back." checked={record.habits} onChange={(on) => (record.habits = on)} />
        <p className="yr-habit-line">{!record.habits ? <span className="yr-faint">Off. Plux plans from your hours only.</span> : record.habitsReset ? <span className="yr-faint">Reset. Plux starts learning again this week.</span> : <><span>{HABITS.line}</span><span className="yr-faint num"> From {HABITS.weeks} weeks.</span></>}</p>
        <button type="button" className="pill small ghosted" disabled={!record.habits || record.habitsReset} onClick={resetHabits}>Start over</button>
      </section>

      <section className="yr-set" aria-labelledby="yr-help">
        <h3 id="yr-help">When it’s a hard week</h3>
        <p>{record.lighter ? <>Lighter week on, until <b>{record.lighter.until}</b>. About half the minutes, reviews only. Your streak and points are frozen.</> : <span className="yr-faint">Tell Plux in chat and it can make the next 7 days lighter: about half the minutes, reviews only, your streak frozen.</span>}</p>
        <ul className="yr-contacts">
          {CONTACTS.map((c) => (
            <li key={c.t}><b>{c.t}</b><span>{c.how}</span><span className="yr-faint">{c.when} · {c.source}</span></li>
          ))}
        </ul>
        <div className="yr-howtos">
          {HOWTOS.map((h) => (
            <Popover key={h.id}>
              <PopoverTrigger className="pill small ghosted">{h.t}</PopoverTrigger>
              <PopoverContent className="ui-pop yr-howpop" side="top" align="start" sideOffset={8}>
                <b>{h.t}</b>
                <ol>{h.steps.map((s) => <li key={s}>{s}</li>)}</ol>
                <p className="yr-faint">Keep handy: {h.docs}</p>
              </PopoverContent>
            </Popover>
          ))}
        </div>
      </section>
      <p className="yr-faint yr-set-foot"><Icon name="lock" size={14} /> Changes here apply from your next reply.</p>
    </div>
  )
}
