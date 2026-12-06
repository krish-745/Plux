/**
 * Settings (LANG-01/02, R-046, D3, T227, T202, T209): how Plux talks (language, tone) with a sample line that
 * changes as you pick, how long it thinks (Quick by default), a model menu only when there's more than one, your
 * study habits, the lighter week's state (Plux offers it in chat, once), and help: verified contacts and how-tos.
 */
import { useEffect } from 'react'
import { Popover, PopoverContent, PopoverTrigger } from '@ui-sdk/react/popover'
import { SegmentedControl, SegmentedControlIndicator, SegmentedControlItem } from '@ui-sdk/react/segmented-control'
import { GlassSelect, GlassSwitch } from '@/base/glass'
import Icon from '@/base/Icon'
import { useTrack } from '@/base/store'
import { CONTACTS, EFFORTS, HABITS, HOWTOS, LANGS, LANG_SAMPLE, TONES, TONE_SAMPLE, listedModels, type Effort, type Lang, type Tone } from '../data'
import { record } from '../record'
import { errorAt, prefs, refused, resetHabitsK, savePref } from '../api-prefs'
import { loadHabits, loadHowtos, loadModels, more, setHabitsOptIn, underTest } from '../api-more'

function Seg<T extends string>({ label, value, options, onChange }: { label: string; value: T; options: readonly T[]; onChange: (v: T) => void }) {
  return (
    <SegmentedControl className="ui-seg" aria-label={label} value={value} onValueChange={(v) => v && onChange(v as T)}>
      <SegmentedControlIndicator className="ui-seg-ind" />
      {options.map((x) => <SegmentedControlItem key={x} value={x} className="ui-seg-item">{x}</SegmentedControlItem>)}
    </SegmentedControl>
  )
}

/** live: opted_in from GET /habits; a switch sends POST /habits/opt-in and goes back if the server refuses */
async function switchHabits(on: boolean) {
  record.habits = on
  if (more.habits.live && !(await setHabitsOptIn(on))) { record.habits = !on; refused(on ? 'Couldn’t turn habit learning on.' : 'Couldn’t turn habit learning off.', null, 'settings') }
  else if (on && more.habits.live && !underTest()) void loadHabits()
}

export default function Settings() {
  useTrack(record, more, prefs)
  useEffect(() => {
    if (underTest()) return
    void loadHabits().then((h) => { if (h) record.habits = h.optedIn })
    void loadModels().then((m) => { if (m && !m.list.includes(record.model)) record.model = m.list[0]! })
    void loadHowtos()
  }, [])
  // live: /api/models ids, with the picker only when the server says show_picker. Empty list = sample.
  const models = more.models.list ?? listedModels()
  const picker = more.models.live ? more.models.showPicker : models.length > 1
  const howtos = more.howtos.list ?? HOWTOS
  const habitLine = more.habits.live ? more.habits.line : HABITS.line
  const habitWeeks = more.habits.live ? more.habits.weeks : HABITS.weeks
  const effort = EFFORTS.find((e) => e.id === record.effort)!
  return (
    <div className="yr-settings">
      {errorAt('settings') && <p className="yr-receipt" role="alert">{errorAt('settings')}</p>}
      <section className="yr-prefs" aria-labelledby="yr-voice">
        <h3 id="yr-voice" className="yr-h">How Plux talks</h3>
        <div className="yr-pref">
          <span className="yr-pref-t"><b>Language</b><span>Lessons, cards and checks stay in English.</span></span>
          <Seg label="Language" value={record.lang} options={LANGS} onChange={(v: Lang) => void savePref('lang', v, () => (record.lang = v))} />
        </div>
        <div className="yr-pref">
          <span className="yr-pref-t"><b>Tone</b><span className="yr-sample-line">“{record.lang === 'English' ? TONE_SAMPLE[record.tone] : LANG_SAMPLE[record.lang]}”</span></span>
          <Seg label="Tone" value={record.tone} options={TONES} onChange={(v: Tone) => void savePref('tone', v, () => (record.tone = v))} />
        </div>
        <div className="yr-pref">
          <span className="yr-pref-t"><b>How long it thinks</b><span className="num">Replies take {effort.hint} on {record.effort}.</span></span>
          <Seg label="Effort" value={record.effort} options={EFFORTS.map((e) => e.id)} onChange={(v: Effort) => void savePref('effort', v, () => (record.effort = v))} />
        </div>
        {picker && (
          <div className="yr-pref">
            <span className="yr-pref-t"><b>Model</b><span>Only listed when there’s more than one.</span></span>
            <GlassSelect className="yr-model" label="Model" options={models.map((m) => ({ value: m, label: m }))} value={record.model} onValueChange={(m) => { if (m) void savePref('model', m, () => (record.model = m)) }} />
          </div>
        )}
      </section>

      <section className="yr-prefs" aria-labelledby="yr-habits">
        <h3 id="yr-habits" className="yr-h">Your study habits</h3>
        <div className="yr-pref">
          <span className="yr-pref-t">
            <b>Let Plux learn your habits</b>
            <span>{!record.habits ? 'Off. Plux plans from your hours only.' : record.habitsReset ? 'Reset. Plux starts learning again this week.' : habitLine ? <>{habitLine} <span className="num">From {habitWeeks} weeks.</span></> : 'On. Plux needs a few more weeks to see a pattern.'}</span>
          </span>
          <GlassSwitch size="sm" label="" checked={record.habits} onChange={(on) => void switchHabits(on)} />
        </div>
        <span className="yr-acts"><button type="button" className="yr-link" disabled={!record.habits || record.habitsReset} onClick={() => void resetHabitsK()}>Start learning over</button></span>
      </section>

      {/* GAP: the lighter week's state and the verified contacts (support_data national.json) have no student GET route; both stay sample. */}
      <section className="yr-prefs" aria-labelledby="yr-help">
        <h3 id="yr-help" className="yr-h">When it’s a hard week</h3>
        <p className="yr-hard">{record.lighter ? <>Lighter week on, until <b>{record.lighter.until}</b>. About half the minutes, reviews only. Your streak and points are frozen.</> : <>Tell Plux in chat and it makes the next 7 days lighter: about half the minutes, reviews only, your streak frozen.</>}</p>
        <ul className="yr-contacts">
          {CONTACTS.map((c) => (
            <li key={c.t}><b>{c.t}</b><span>{c.how}</span><span className="yr-faint">{c.when} · {c.source}</span></li>
          ))}
        </ul>
        {!more.howtos.list && <p className="yr-faint">Examples. Your institute’s own steps aren’t loaded yet.</p>}
        <span className="yr-acts">
          {howtos.map((h) => (
            <Popover key={h.id}>
              <PopoverTrigger className="yr-link">{h.t}</PopoverTrigger>
              <PopoverContent className="ui-pop yr-howpop" side="top" align="start" sideOffset={8}>
                <b>{h.t}</b>
                <ol>{h.steps.map((s) => <li key={s}>{s}</li>)}</ol>
                <p className="yr-faint">Keep handy: {h.docs}</p>
              </PopoverContent>
            </Popover>
          ))}
        </span>
      </section>
      <p className="yr-faint yr-set-foot"><Icon name="lock" size={14} /> Changes here apply from your next reply.</p>
    </div>
  )
}
