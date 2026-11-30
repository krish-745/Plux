'use client'
/**
 * #studio/system: Plux's design system as it stands, on ui-sdk. The tweaks on the left write CSS variables on this
 * page only, so a radius, a press, a curve or a speed can be judged on every part at once before it becomes a token.
 */
import { useState, type CSSProperties } from 'react'
import { Button } from '@ui-sdk/react/button'
import { Checkbox, CheckboxIndicator } from '@ui-sdk/react/checkbox'
import { Dialog, DialogBackdrop, DialogClose, DialogContent, DialogDescription, DialogTitle, DialogTrigger } from '@ui-sdk/react/dialog'
import { Field, FieldControl, FieldDescription, FieldError, FieldLabel } from '@ui-sdk/react/field'
import { Progress, ProgressIndicator, ProgressLabel, ProgressTrack, ProgressValue } from '@ui-sdk/react/progress'
import { Menu, MenuContent, MenuItem, MenuSeparator, MenuTrigger } from '@ui-sdk/react/menu'
import { SegmentedControl, SegmentedControlIndicator, SegmentedControlItem } from '@ui-sdk/react/segmented-control'
import { Select, SelectContent, SelectItem, SelectLabel, SelectTrigger, SelectValue } from '@ui-sdk/react/select'
import { Slider, SliderControl, SliderIndicator, SliderThumb, SliderTrack, SliderValue } from '@ui-sdk/react/slider'
import { Switch, SwitchThumb } from '@ui-sdk/react/switch'
import { Tabs, TabsList, TabsPanel, TabsTab } from '@ui-sdk/react/tabs'
import { Toast, ToastDescription, ToastRegion, ToastTitle, toast } from '@ui-sdk/react/toast'
import { Toggle } from '@ui-sdk/react/toggle'
import { Tooltip, TooltipContent, TooltipTrigger } from '@ui-sdk/react/tooltip'
import ArenaNotebookLab from './ArenaNotebookLab'

const EASES = {
  settle: 'var(--ease-settle)',
  pop: 'var(--ease-pop)',
  up: 'var(--ease-up)',
  bloom: 'var(--ease-bloom)',
  spring: 'var(--ease-spring)'
} as const
type Ease = keyof typeof EASES

const COLOURS = [
  ['--ground', 'Ground'],
  ['--paper', 'Paper'],
  ['--text', 'Text'],
  ['--soft', 'Soft'],
  ['--faint', 'Faint'],
  ['--brand-amber', 'Brand amber'],
  ['--c-pis', 'Pistachio'],
  ['--c-blue', 'Blue'],
  ['--c-lav', 'Lavender'],
  ['--c-mar', 'Marigold'],
  ['--primary', 'Primary'],
  ['--row', 'Row']
] as const

const VOICES = [
  { name: 'Wordmark', css: { fontSize: 40, fontWeight: 760, fontVariationSettings: "'ROND' 75" }, spec: '760 · ROND 75' },
  { name: 'Title', css: { fontSize: 30, fontWeight: 700, fontVariationSettings: 'var(--rond-title)' }, spec: '700 · title roundness' },
  { name: 'Label', css: { fontSize: 15, fontWeight: 640, fontVariationSettings: 'var(--rond-label)' }, spec: '640 · ROND 60' },
  { name: 'Text', css: { fontSize: 17, fontWeight: 420, fontVariationSettings: 'var(--rond-text)' }, spec: '420 · ROND 40' }
]

/** every hand-rolled control in the app, and the ui-sdk part it would move to */
const PORT = [
  { where: 'Tabs.tsx', now: 'Hand-rolled tablist', to: 'Tabs', note: 'Arrow keys, activation direction for the slide' },
  { where: 'TimeChips, VoicePick, ForkScreen, YouScreen', now: 'Hand-rolled radio groups', to: 'SegmentedControl / Radio', note: 'Four copies of the same keyboard code' },
  { where: 'OnboardingScreen', now: 'role=switch, role=checkbox divs', to: 'Switch, Checkbox', note: 'Form and fieldset support for free' },
  { where: 'CheckSheet, LearnBoard', now: 'role=dialog', to: 'Dialog', note: 'Focus trap, Escape, scroll lock, exit animation' },
  { where: 'holo OpenCard, Pack', now: 'role=dialog + own motion', to: 'Dialog behaviour, keep the motion', note: 'The flight and tear stay ours; focus and dismissal move' },
  { where: '.pill buttons', now: '<button className="pill">', to: 'Button', note: 'Pending state from a returned promise' },
  { where: 'Dev strip, Studio', now: 'Done', to: 'Menu (switcher)', note: 'Studio tabs stay links: they navigate' }
]

function Tick() {
  return (
    <svg viewBox="0 0 16 16" aria-hidden="true">
      <path d="M3.5 8.5l3 3 6-7" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  )
}

function Dial({ label, value, min, max, step, unit = '', onChange }: { label: string; value: number; min: number; max: number; step: number; unit?: string; onChange: (v: number) => void }) {
  return (
    <Slider className="ui-slider" value={value} min={min} max={max} step={step} onValueChange={(v) => onChange(v as number)}>
      <span className="ui-slider-label">{label}</span>
      <SliderValue className="ui-slider-value">{() => `${value}${unit}`}</SliderValue>
      <SliderControl className="ui-slider-control">
        <SliderTrack className="ui-slider-track">
          <SliderIndicator className="ui-slider-ind" />
          <SliderThumb className="ui-slider-thumb" aria-label={label} />
        </SliderTrack>
      </SliderControl>
    </Slider>
  )
}

export default function SystemLab() {
  const [radius, setRadius] = useState(24)
  const [press, setPress] = useState(0.97)
  const [speed, setSpeed] = useState(1)
  const [ease, setEase] = useState<Ease>('settle')
  const [run, setRun] = useState(0)
  const [notify, setNotify] = useState(true)

  const vars = {
    '--r-card': `${radius}px`,
    '--ds-press': press,
    '--ds-speed': speed,
    '--ds-ease': EASES[ease]
  } as CSSProperties

  return (
    <div className="ds" style={vars}>
      <h1>Design system</h1>
      <p className="st-lede">Plux&rsquo;s tokens and parts. The parts are ui-sdk (behaviour, keyboard, focus, ARIA) in our own look. Tweak on the left; it changes this page only.</p>

      <div className="ds-cols">
        <aside className="ds-tweaks" aria-label="Tweaks">
          <h2>Tweaks</h2>
          <Dial label="Card radius" value={radius} min={8} max={40} step={1} unit="px" onChange={setRadius} />
          <Dial label="Press scale" value={press} min={0.9} max={1} step={0.01} onChange={setPress} />
          <Dial label="Motion speed" value={speed} min={0.25} max={2} step={0.25} unit="×" onChange={setSpeed} />
          <Select value={ease} onValueChange={(v) => setEase(v as Ease)}>
            <SelectLabel className="ui-slider-label">Curve</SelectLabel>
            <SelectTrigger className="ds-select">
              <SelectValue />
            </SelectTrigger>
            <SelectContent className="ui-pop">
              {(Object.keys(EASES) as Ease[]).map((e) => (
                <SelectItem key={e} value={e} className="ui-menu-item">
                  --ease-{e}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
          <button className="pill small" onClick={() => (setRadius(24), setPress(0.97), setSpeed(1), setEase('settle'))}>
            Reset
          </button>
          <p className="ds-hint">Values that feel right go into base.css as tokens. DialKit (?dev) still tunes the screens themselves.</p>
        </aside>

        <div className="ds-main">
          <section className="ds-sec">
            <h2>Motion</h2>
            <p className="st-note">Each curve over the same distance. Press Play, then change the curve or speed.</p>
            <div className="ds-curves" data-run={run % 2}>
              {(Object.keys(EASES) as Ease[]).map((e) => (
                <div key={e} className={`ds-lane${e === ease ? ' on' : ''}`}>
                  <small>{e}</small>
                  <i style={{ transitionTimingFunction: EASES[e] }} />
                </div>
              ))}
            </div>
            <button className="pill small" onClick={() => setRun((r) => r + 1)}>
              Play
            </button>
          </section>

          <section className="ds-sec">
            <h2>Buttons</h2>
            <p className="ds-note">A ladder of four. The key is spent once per view; everything else steps down.</p>
            {(
              [
                ['Key', 'pill accent', 'Start · 10 min'],
                ['Secondary', 'pill', 'Something else'],
                ['Quiet', 'pill ghosted', 'Not now'],
                ['Danger', 'pill danger', 'Drop this goal'],
              ] as const
            ).map(([rung, cls, label]) => (
              <div className="ds-row" key={rung}>
                <span className="ds-rung">{rung}</span>
                <Button className={cls}>
                  {label}
                  {rung === 'Key' && (
                    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                      <path d="M5 12h14M13 6l6 6-6 6" />
                    </svg>
                  )}
                </Button>
                <Button className={`${cls} small`}>Small</Button>
                <Button className={cls} onClick={() => new Promise((r) => setTimeout(r, 1400 * speed))}>
                  Pending on press
                </Button>
                <Button className={cls} disabled>
                  Disabled
                </Button>
              </div>
            ))}
            <div className="ds-row">
              <span className="ds-rung">Toggle</span>
              <Toggle className="pill small" defaultPressed>
                Toggle
              </Toggle>
            </div>
          </section>

          <section className="ds-sec">
            <h2>Controls</h2>
            <div className="ds-row">
              <label className="ds-field">
                <Switch className="ui-switch" checked={notify} onCheckedChange={(v) => setNotify(v as boolean)}>
                  <SwitchThumb className="ui-switch-thumb" />
                </Switch>
                Nudges {notify ? 'on' : 'off'}
              </label>
              <label className="ds-field">
                <Checkbox className="ui-check" defaultChecked>
                  <CheckboxIndicator className="ui-check-ind">
                    <Tick />
                  </CheckboxIndicator>
                </Checkbox>
                I&rsquo;ve done this before
              </label>
              <SegmentedControl className="ui-seg" aria-label="Session length" defaultValue="10">
                <SegmentedControlIndicator className="ui-seg-ind" />
                {['5', '10', '30'].map((m) => (
                  <SegmentedControlItem key={m} value={m} className="ui-seg-item">
                    {m} min
                  </SegmentedControlItem>
                ))}
              </SegmentedControl>
            </div>
            <Tabs defaultValue="today" className="ds-tabs">
              <TabsList aria-label="Example" className="ui-tabs-list">
                <TabsTab value="today" className="ui-tab">Today</TabsTab>
                <TabsTab value="week" className="ui-tab">This week</TabsTab>
                <TabsTab value="all" className="ui-tab">All cards</TabsTab>
              </TabsList>
              <TabsPanel value="today" className="ui-tabs-panel">One card is about to fade.</TabsPanel>
              <TabsPanel value="week" className="ui-tabs-panel">Four sessions, 2 h 10 min.</TabsPanel>
              <TabsPanel value="all" className="ui-tabs-panel">29 cards, 2 proven.</TabsPanel>
            </Tabs>
          </section>

          <section className="ds-sec">
            <h2>Fields, progress, status</h2>
            <p className="ds-note">Wells are sunk into the stock like the time chips. Status is a shape and a word, never colour alone.</p>
            <div className="ds-grid2">
              <Field className="ui-field">
                <FieldLabel className="ui-label">Your answer</FieldLabel>
                <FieldControl className="ui-input" placeholder="Say it in your own words" />
                <FieldDescription className="ui-hint">Plux grades it against the rubric, three times.</FieldDescription>
              </Field>
              <Field className="ui-field" invalid>
                <FieldLabel className="ui-label">Course code</FieldLabel>
                <FieldControl className="ui-input" defaultValue="CS 21O" aria-invalid="true" />
                <FieldError className="ui-error" match>That has a letter O. Codes are like CS 210.</FieldError>
              </Field>
              <Field className="ui-field" style={{ gridColumn: '1 / -1' }}>
                <FieldLabel className="ui-label">Note</FieldLabel>
                <FieldControl className="ui-textarea" render={<textarea />} placeholder="Write what you want to remember" />
              </Field>
            </div>
            <div className="ds-grid2" style={{ marginTop: 18 }}>
              <Progress className="ui-progress" value={62}>
                <ProgressLabel className="ui-progress-label">Making your lesson</ProgressLabel>
                <ProgressValue className="ui-progress-value" />
                <ProgressTrack className="ui-progress-track">
                  <ProgressIndicator className="ui-progress-ind" />
                </ProgressTrack>
              </Progress>
              <Progress className="ui-progress" value={null}>
                <ProgressLabel className="ui-progress-label">Reading your syllabus</ProgressLabel>
                <span className="ui-progress-value">step 2 of 4</span>
                <ProgressTrack className="ui-progress-track">
                  <ProgressIndicator className="ui-progress-ind" />
                </ProgressTrack>
              </Progress>
            </div>
            <div className="ds-grid2" style={{ marginTop: 18 }}>
              <Progress className="ui-progress ui-meter" data-tone="good" value={80}>
                <ProgressLabel className="ui-progress-label">Explains the trade-off</ProgressLabel>
                <ProgressValue className="ui-progress-value" />
                <ProgressTrack className="ui-progress-track">
                  <ProgressIndicator className="ui-progress-ind" />
                </ProgressTrack>
              </Progress>
              <Progress className="ui-progress ui-meter" data-tone="warn" value={40}>
                <ProgressLabel className="ui-progress-label">Uses numbers from the case</ProgressLabel>
                <ProgressValue className="ui-progress-value" />
                <ProgressTrack className="ui-progress-track">
                  <ProgressIndicator className="ui-progress-ind" />
                </ProgressTrack>
              </Progress>
            </div>
            <div className="ds-row" style={{ marginTop: 18 }}>
              <span className="ui-status" data-state="idle">Not started</span>
              <span className="ui-status" data-state="working">Grading</span>
              <span className="ui-status" data-state="needs">Needs you</span>
              <span className="ui-status" data-state="done">Proven</span>
              <span className="ui-status" data-state="failed">Didn’t save</span>
              <span style={{ marginLeft: 'auto', color: 'var(--faint)', fontSize: 13 }}>
                Ask anything <kbd className="ui-kbd">/</kbd> · places <kbd className="ui-kbd">1</kbd>–<kbd className="ui-kbd">6</kbd>
              </span>
            </div>
          </section>

          <section className="ds-sec">
            <h2>Overlays</h2>
            <div className="ds-row">
              <Menu>
                <MenuTrigger className="pill">Menu</MenuTrigger>
                <MenuContent className="ui-menu" sideOffset={6}>
                  <MenuItem className="ui-menu-item" value="swap">Swap this card</MenuItem>
                  <MenuItem className="ui-menu-item" value="later">Later today</MenuItem>
                  <MenuSeparator className="ui-menu-sep" />
                  <MenuItem className="ui-menu-item" value="skip">Skip</MenuItem>
                </MenuContent>
              </Menu>
              <Tooltip>
                <TooltipTrigger className="pill">Tooltip</TooltipTrigger>
                <TooltipContent className="ui-tip" sideOffset={6}>
                  Plux picks this from your fading cards
                </TooltipContent>
              </Tooltip>
              <Dialog>
                <DialogTrigger className="pill">Dialog</DialogTrigger>
                <DialogBackdrop className="ui-backdrop" />
                <DialogContent className="ui-dialog">
                  <DialogTitle render={<h2 />}>Move the OS sprint?</DialogTitle>
                  <DialogDescription render={<p />}>It shifts to Monday. Your mid-sem is in 19 days, so the plan still fits.</DialogDescription>
                  <div className="ui-dialog-foot">
                    <DialogClose className="pill small">Not this</DialogClose>
                    <DialogClose className="pill small accent">Approve</DialogClose>
                  </div>
                </DialogContent>
              </Dialog>
              <button className="pill" onClick={() => toast('Recursion kept fresh', { description: 'Next check in about a week' })}>
                Toast
              </button>
            </div>
          </section>

          <section className="ds-sec">
            <h2>Colour</h2>
            <div className="ds-swatches">
              {COLOURS.map(([v, name]) => (
                <figure key={v}>
                  <i style={{ background: `var(${v})` }} />
                  <figcaption>
                    {name}
                    <code>{v}</code>
                  </figcaption>
                </figure>
              ))}
            </div>
          </section>

          <section className="ds-sec">
            <h2>Type</h2>
            <p className="st-note">One family, Allo, in four voices. Roundness (ROND) rises with weight.</p>
            <div className="ds-type">
              {VOICES.map((v) => (
                <div key={v.name}>
                  <span style={v.css as CSSProperties}>{v.name === 'Wordmark' ? 'plux' : 'Keep your Recursion card'}</span>
                  <small>
                    {v.name} · {v.spec}
                  </small>
                </div>
              ))}
            </div>
          </section>

          <section className="ds-sec">
            <h2>Shape and depth</h2>
            <div className="ds-row">
              <div className="ds-shape" style={{ borderRadius: 'var(--r-card)' }}>
                Card
                <small>--r-card</small>
              </div>
              <div className="ds-shape glass">
                Glass
                <small>--glass, --glass-near</small>
              </div>
              <div className="ds-shape row">
                Row
                <small>--row, --row-line</small>
              </div>
            </div>
          </section>

          <section className="ds-sec">
            <h2>Moving the app onto ui-sdk</h2>
            <p className="st-note">What the screens hand-roll today and the part each would use. Nothing here is moved yet except the dev switcher; this is the list to approve.</p>
            <table className="ds-port">
              <thead>
                <tr>
                  <th>Where</th>
                  <th>Today</th>
                  <th>ui-sdk</th>
                  <th>Why</th>
                </tr>
              </thead>
              <tbody>
                {PORT.map((p) => (
                  <tr key={p.where}>
                    <td>
                      <code>{p.where}</code>
                    </td>
                    <td>{p.now}</td>
                    <td>
                      <b>{p.to}</b>
                    </td>
                    <td>{p.note}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>

          <ArenaNotebookLab />
        </div>
      </div>

      <ToastRegion className="ui-toasts">
        {() => (
          <Toast className="ui-toast">
            <ToastTitle render={<b />} />
            <ToastDescription render={<small />} />
          </Toast>
        )}
      </ToastRegion>
    </div>
  )
}
