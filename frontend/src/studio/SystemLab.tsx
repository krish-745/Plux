'use client'
/**
 * #studio/system: Plux's design system as it stands, on ui-sdk. The tweaks on the left write CSS variables on this
 * page only, so a radius, a press, a curve or a speed can be judged on every part at once before it becomes a token.
 */
import { useEffect, useState, type CSSProperties, type ReactNode } from 'react'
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
import { Tabs, TabsIndicator, TabsList, TabsPanel, TabsTab } from '@ui-sdk/react/tabs'
import { Toast, ToastDescription, ToastRegion, ToastTitle, toast } from '@ui-sdk/react/toast'
import { Toggle } from '@ui-sdk/react/toggle'
import { Tooltip, TooltipContent, TooltipTrigger } from '@ui-sdk/react/tooltip'
import { HandWrite } from '../base/HandWrite'
import Count from '@/base/Count'
import Icon from '@/base/Icon'
import ArenaNotebookLab from './ArenaNotebookLab'
import LustreLab from './LustreLab'

const EASES = {
  out: 'var(--m-out)',
  spring: 'var(--m-spring)',
  'spring-soft': 'var(--m-spring-soft)',
  snap: 'var(--m-snap)',
  settle: 'var(--ease-settle)',
  pop: 'var(--ease-pop)'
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
  ['--sky-3', 'Glow (sky)']
] as const

const VOICES = [
  { name: 'Wordmark', css: { fontSize: 40, fontWeight: 760, fontVariationSettings: "'ROND' 75" }, spec: '760 · ROND 75' },
  { name: 'Title', css: { fontSize: 30, fontWeight: 700, fontVariationSettings: 'var(--rond-title)' }, spec: '700 · title roundness' },
  { name: 'Label', css: { fontSize: 15, fontWeight: 640, fontVariationSettings: 'var(--rond-label)' }, spec: '640 · ROND 60' },
  { name: 'Text', css: { fontSize: 17, fontWeight: 420, fontVariationSettings: 'var(--rond-text)' }, spec: '420 · ROND 40' }
]

/** The type ramp and space scale in ui.css. Measured 2026-11-30: Today had 11 sizes and 20 spacing values. */
const RAMP = [
  ['--t-display', 40, 'Page titles'],
  ['--t-h1', 30, 'Screen headings'],
  ['--t-h2', 24, 'Big numbers, card titles'],
  ['--t-title', 20, 'Section and dialog titles'],
  ['--t-lead', 17, 'A lede, a big field'],
  ['--t-body', 15, 'Body, inputs, tabs'],
  ['--t-small', 14, 'Labels, menus, controls'],
  ['--t-caption', 12.5, 'Hints, errors, meta'],
  ['--t-micro', 11, 'Badges, kbd, uppercase labels']
] as const
const SPACE = [2, 4, 6, 8, 12, 16, 20, 24, 32, 40, 56]

/** every hand-rolled control in the app, the ui-sdk part it moved to, or why it stayed */
const PORT = [
  { where: 'Tabs.tsx', now: 'Moved', to: 'SegmentedControl', note: 'Not Tabs: no panel belongs to each choice. Arrow keys, one tab stop, the pill placed by the indicator' },
  { where: 'TimeChips, VoicePick, ForkScreen, YouScreen', now: 'Moved', to: 'RadioGroup / Radio', note: 'Four copies of the same keyboard code gone. Other stays a button that opens the minutes field' },
  { where: 'OnboardingScreen goal, voice, time', now: 'Moved', to: 'RadioGroup / Radio', note: 'Single choices that were aria-pressed buttons. The multi-pick journeys and claims stay toggles' },
  { where: 'OnboardingScreen, OutsideStep', now: 'Moved', to: 'Switch, Checkbox', note: 'Space and click both work, form-ready' },
  { where: 'CheckSheet', now: 'Moved', to: 'Dialog', note: 'Focus trap, Escape, scroll lock, focus return, exit fade' },
  { where: 'LearnBoard side question', now: 'Moved', to: 'Dialog, non-modal', note: 'Inline and beside the lesson; focus stays in the composer and the board’s Escape order closes it' },
  { where: 'holo OpenCard, Pack', now: 'Moved', to: 'Dialog, inline', note: 'The flight and tear stay ours; focus, trap and scroll lock moved. Inline so the confetti stays above the card' },
  { where: '.pill buttons', now: 'Stay', to: 'Button', note: 'Button adds a pending state for slow actions, and no pill runs one. A native button is enough' },
  { where: 'data-tip tooltips', now: 'Stay', to: 'Tooltip', note: 'Next pass: Escape to dismiss and no delay between neighbours, but the buttons already carry the name, and the dock’s tools slide' },
  { where: 'Flag toast, plan change', now: 'Stay', to: 'Toast', note: 'Already role=status and announced; one fixed message each, so a queue adds nothing yet' },
  { where: 'Dev strip, Studio', now: 'Moved', to: 'Menu (switcher)', note: 'Studio tabs stay links: they navigate' }
]

function Tick() {
  return <Icon name="check" size={14} />
}

function Arrow() {
  return <Icon name="arrow" size={18} />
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

function Seg({ label, items, value, disabled }: { label: string; items: string[]; value: string; disabled?: string }) {
  return (
    <SegmentedControl className="ui-seg" aria-label={label} defaultValue={value}>
      <SegmentedControlIndicator className="ui-seg-ind" />
      {items.map((m) => (
        <SegmentedControlItem key={m} value={m} className="ui-seg-item" disabled={m === disabled}>
          {m}
        </SegmentedControlItem>
      ))}
    </SegmentedControl>
  )
}

/** A labelled cell in a state matrix. */
function HandDemo() {
  const [n, setN] = useState(1)
  return (
    <button type="button" className="ds-hand" onClick={() => setN(n + 1)}>
      <HandWrite text={'Recursion: a function that calls itself on a smaller case → until the base case.'} size={30} width={560} seed={n} />
      <span style={{ fontFamily: 'var(--hand)', fontSize: 22 }}>Architects Daughter, static: 7 days left · 82% ready</span>
    </button>
  )
}

function Cell({ name, children }: { name: string; children: ReactNode }) {
  return (
    <figure className="ds-cell">
      <div>{children}</div>
      <figcaption>{name}</figcaption>
    </figure>
  )
}

export default function SystemLab() {
  const [radius, setRadius] = useState(24)
  const [press, setPress] = useState(0.97)
  const [speed, setSpeed] = useState(1)
  const [ease, setEase] = useState<Ease>('out')
  const [run, setRun] = useState(0)
  const [notify, setNotify] = useState(true)
  const [streak, setStreak] = useState(12)
  const [made, setMade] = useState(62)
  const [slash, setSlash] = useState(false)

  /* The `/` keycap goes down while the key is held. */
  useEffect(() => {
    const down = (e: KeyboardEvent) => e.key === '/' && setSlash(true)
    const up = (e: KeyboardEvent) => e.key === '/' && setSlash(false)
    window.addEventListener('keydown', down)
    window.addEventListener('keyup', up)
    return () => {
      window.removeEventListener('keydown', down)
      window.removeEventListener('keyup', up)
    }
  }, [])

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
                  {e === 'settle' || e === 'pop' ? `--ease-${e}` : `--m-${e}`}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
          <button className="pill small" onClick={() => (setRadius(24), setPress(0.97), setSpeed(1), setEase('out'))}>
            Reset
          </button>
          <p className="ds-hint">Speed scales every --m-* duration on this page, so a part can be watched slowly. Values that feel right go into the tokens.</p>
        </aside>

        <div className="ds-main">
          <section className="ds-sec">
            <h2>Light</h2>
            <p className="ds-note">One light, from below: the sky&rsquo;s glow catches the lower lip of anything raised. Hover turns the rim up; press tucks the part in and the lip goes dark. Left is the old top-lit rim, right is now.</p>
            <div className="ds-ab">
              <div className="ds-mat ds-mat-top">
                <small>A · top-lit (before)</small>
                <button className="pill">Something else</button>
                <button className="pill accent">
                  Start · 10 min <Arrow />
                </button>
              </div>
              <div className="ds-mat">
                <small>B · lit from below (now)</small>
                <button className="pill">Something else</button>
                <button className="pill accent">
                  Start · 10 min <Arrow />
                </button>
              </div>
            </div>
          </section>

          <section className="ds-sec">
            <h2>Motion</h2>
            <p className="st-note">Each curve over the same distance. Press Play, then change the curve or speed. Toggles and indicators use <code>--m-spring</code>: one overshoot, settled inside 300 ms.</p>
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

          <LustreLab />

          <section className="ds-sec">
            <h2>Buttons</h2>
            <p className="ds-note">A ladder of four. The key is spent once per view; everything else steps down. Hover, press and Tab to see the live states; pending and disabled are fixed here.</p>
            <div className="ds-matrix">
              <span />
              {['Rest', 'Small', 'Press me', 'Pending', 'Disabled'].map((h) => (
                <span key={h} className="ds-head">
                  {h}
                </span>
              ))}
              {(
                [
                  ['Key', 'pill accent', 'Start · 10 min'],
                  ['Secondary', 'pill', 'Something else'],
                  ['Quiet', 'pill ghosted', 'Not now'],
                  ['Danger', 'pill danger', 'Drop this goal']
                ] as const
              ).map(([rung, cls, label]) => (
                <div className="ds-matrix-row" key={rung}>
                  <span className="ds-rung">{rung}</span>
                  <Button className={cls}>
                    {label}
                    {rung === 'Key' && <Arrow />}
                  </Button>
                  <Button className={`${cls} small`}>Small</Button>
                  <Button className={cls} onClick={() => new Promise((r) => setTimeout(r, 1600 * speed))}>
                    Save
                  </Button>
                  <button className={cls} data-pending="" aria-busy="true">
                    Saving
                  </button>
                  <Button className={cls} disabled>
                    Disabled
                  </Button>
                </div>
              ))}
            </div>
            <div className="ds-row">
              <span className="ds-rung">Toggle</span>
              <Toggle className="pill small" defaultPressed>
                On
              </Toggle>
              <Toggle className="pill small">Off</Toggle>
            </div>
          </section>

          <section className="ds-sec">
            <h2>Controls</h2>
            <p className="ds-note">Sunk slots, raised thumbs. The switch springs across and squashes toward where it&rsquo;s going while you hold it.</p>
            <div className="ds-cells">
              <Cell name="Switch">
                <Switch className="ui-switch" checked={notify} onCheckedChange={(v) => setNotify(v as boolean)} aria-label="Nudges">
                  <SwitchThumb className="ui-switch-thumb" />
                </Switch>
              </Cell>
              <Cell name="Off, disabled">
                <Switch className="ui-switch" disabled aria-label="Off, disabled">
                  <SwitchThumb className="ui-switch-thumb" />
                </Switch>
              </Cell>
              <Cell name="On, disabled">
                <Switch className="ui-switch" disabled defaultChecked aria-label="On, disabled">
                  <SwitchThumb className="ui-switch-thumb" />
                </Switch>
              </Cell>
              <Cell name="Checkbox">
                <Checkbox className="ui-check" defaultChecked aria-label="Done before">
                  <CheckboxIndicator className="ui-check-ind">
                    <Tick />
                  </CheckboxIndicator>
                </Checkbox>
              </Cell>
              <Cell name="Unchecked">
                <Checkbox className="ui-check" aria-label="Unchecked">
                  <CheckboxIndicator className="ui-check-ind">
                    <Tick />
                  </CheckboxIndicator>
                </Checkbox>
              </Cell>
              <Cell name="Disabled">
                <Checkbox className="ui-check" disabled aria-label="Disabled">
                  <CheckboxIndicator className="ui-check-ind">
                    <Tick />
                  </CheckboxIndicator>
                </Checkbox>
              </Cell>
              <Cell name="Error">
                <Checkbox className="ui-check" aria-invalid="true" aria-label="Error">
                  <CheckboxIndicator className="ui-check-ind">
                    <Tick />
                  </CheckboxIndicator>
                </Checkbox>
              </Cell>
            </div>
            <div className="ds-row">
              <Seg label="Session length" items={['5 min', '10 min', '30 min', 'Other']} value="10 min" />
              <Seg label="With a disabled item" items={['Day', 'Week', 'Term']} value="Week" disabled="Term" />
            </div>
            <Tabs defaultValue="today" className="ds-tabs">
              <TabsList aria-label="Example" className="ui-tabs-list">
                <TabsTab value="today" className="ui-tab">Today</TabsTab>
                <TabsTab value="week" className="ui-tab">This week</TabsTab>
                <TabsTab value="all" className="ui-tab">All cards</TabsTab>
                <TabsTab value="later" className="ui-tab" disabled>
                  Later
                </TabsTab>
                <TabsIndicator className="ui-tabs-ind" />
              </TabsList>
              <TabsPanel value="today" className="ui-tabs-panel">One card is about to fade.</TabsPanel>
              <TabsPanel value="week" className="ui-tabs-panel">Four sessions, 2 h 10 min.</TabsPanel>
              <TabsPanel value="all" className="ui-tabs-panel">29 cards, 2 proven.</TabsPanel>
            </Tabs>
            <div className="ds-grid2">
              <Dial label="Daily goal" value={made} min={0} max={100} step={1} unit=" min" onChange={setMade} />
              <Slider className="ui-slider" defaultValue={30} disabled>
                <span className="ui-slider-label">Disabled</span>
                <SliderValue className="ui-slider-value" />
                <SliderControl className="ui-slider-control">
                  <SliderTrack className="ui-slider-track">
                    <SliderIndicator className="ui-slider-ind" />
                    <SliderThumb className="ui-slider-thumb" aria-label="Disabled" />
                  </SliderTrack>
                </SliderControl>
              </Slider>
            </div>
          </section>

          <section className="ds-sec">
            <h2>Fields</h2>
            <p className="ds-note">Wells are sunk into the stock like the time chips. Focus opens a soft ring; an error nudges the well once and says how to fix it.</p>
            <div className="ds-grid2">
              <Field className="ui-field">
                <FieldLabel className="ui-label">Your answer</FieldLabel>
                <FieldControl className="ui-input" placeholder="Say it in your own words" />
                <FieldDescription className="ui-hint">Plux grades it against the rubric, three times.</FieldDescription>
              </Field>
              <Field className="ui-field" invalid>
                <FieldLabel className="ui-label">Course code</FieldLabel>
                <FieldControl className="ui-input" defaultValue="CS 21O" aria-invalid="true" />
                <FieldError className="ui-error" match>
                  That has a letter O. Codes are like CS 210.
                </FieldError>
              </Field>
              <Field className="ui-field" disabled>
                <FieldLabel className="ui-label">Institute</FieldLabel>
                <FieldControl className="ui-input" defaultValue="Set by your admin" disabled />
              </Field>
              <Field className="ui-field">
                <FieldLabel className="ui-label">Note</FieldLabel>
                <FieldControl className="ui-textarea" render={<textarea />} placeholder="Write what you want to remember" />
              </Field>
            </div>
          </section>

          <section className="ds-sec">
            <h2>Progress, loading, status</h2>
            <p className="ds-note">A paper fill revealed by clip-path. Loading is a band of the sky&rsquo;s light crossing a sunk shape. Counts pop digit by digit.</p>
            <div className="ds-grid2">
              <Progress className="ui-progress" value={made}>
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
            <div className="ds-skel" aria-label="Loading a card" role="status">
              <i className="ui-skeleton" style={{ width: 44, height: 44, borderRadius: 12 }} />
              <div>
                <i className="ui-skeleton" data-glyphs="" style={{ width: '60%', height: 14 }} />
                <i className="ui-skeleton" style={{ width: '38%', height: 12 }} />
              </div>
            </div>
            <div className="ds-row">
              <span className="ui-status" data-state="idle">Not started</span>
              <span className="ui-status" data-state="working">Grading</span>
              <span className="ui-status" data-state="needs">Needs you</span>
              <span className="ui-status" data-state="done">Proven</span>
              <span className="ui-status" data-state="failed">Didn’t save</span>
            </div>
            <div className="ds-row">
              <span className="ds-count" aria-label={`${streak} day streak`}>
                <Count value={streak} />
                <small>day streak</small>
              </span>
              <button className="pill small" onClick={() => setStreak((n) => n + 1)}>
                +1 day
              </button>
              <button className="pill small ghosted" onClick={() => setStreak(9)}>
                Reset
              </button>
              <span className="ds-kbds">
                Ask anything{' '}
                <kbd className="ui-kbd" data-down={slash ? '' : undefined}>
                  /
                </kbd>{' '}
                · places <kbd className="ui-kbd">1</kbd>–<kbd className="ui-kbd">6</kbd>
              </span>
            </div>
          </section>

          <section className="ds-sec">
            <h2>Overlays</h2>
            <p className="ds-note">Popups grow from their trigger and rise 4 px out of the side they open on. Tooltips wait 400 ms for the first; sweep along the row and the next ones open at once. Toasts stack; hover spreads them.</p>
            <div className="ds-row">
              <Menu>
                <MenuTrigger className="pill">Menu</MenuTrigger>
                <MenuContent className="ui-menu" sideOffset={6}>
                  <MenuItem className="ui-menu-item" value="swap">
                    Swap this card
                  </MenuItem>
                  <MenuItem className="ui-menu-item" value="later">
                    Later today
                  </MenuItem>
                  <MenuItem className="ui-menu-item" value="never" disabled>
                    Never (locked by your plan)
                  </MenuItem>
                  <MenuSeparator className="ui-menu-sep" />
                  <MenuItem className="ui-menu-item" value="skip">
                    Skip
                  </MenuItem>
                </MenuContent>
              </Menu>
              <Dialog>
                <DialogTrigger className="pill">Dialog</DialogTrigger>
                <DialogBackdrop className="ui-backdrop" />
                <DialogContent className="ui-dialog">
                  <DialogTitle render={<h2 />}>Move the OS sprint?</DialogTitle>
                  <DialogDescription render={<p />}>It shifts to Monday. Your mid-sem is in 19 days, so the plan still fits.</DialogDescription>
                  <div className="ui-dialog-foot">
                    <DialogClose className="pill small ghosted">Not this</DialogClose>
                    <DialogClose className="pill small accent">Approve</DialogClose>
                  </div>
                </DialogContent>
              </Dialog>
              <span className="ds-tips" role="toolbar" aria-label="Tooltip group">
                {(
                  [
                    ['notes', 'Your notebook'],
                    ['board', 'Open the board'],
                    ['flame', 'Streak: 12 days'],
                    ['bell', 'Nudges are on']
                  ] as const
                ).map(([ic, tip]) => (
                  <Tooltip key={ic} delay={400}>
                    <TooltipTrigger className="pill small ds-icon" aria-label={tip}>
                      <Icon name={ic} size={18} />
                    </TooltipTrigger>
                    <TooltipContent className="ui-tip" sideOffset={8}>
                      {tip}
                    </TooltipContent>
                  </Tooltip>
                ))}
              </span>
            </div>
            <div className="ds-row">
              <span className="ds-rung">Toasts</span>
              <button className="pill small" onClick={() => toast('Recursion kept fresh', { description: 'Next check in about a week' })}>
                Plain
              </button>
              <button className="pill small" onClick={() => toast.success('Card proven', { description: 'Backend engineer, now 33%' })}>
                Done
              </button>
              <button className="pill small" onClick={() => toast.warning('Mid-sem in 6 days', { description: 'Two cards are still fading' })}>
                Needs you
              </button>
              <button className="pill small" onClick={() => toast.error('Didn’t save', { description: 'Your note is kept here. Try again.' })}>
                Failed
              </button>
              <button className="pill small" onClick={() => toast.loading('Making your lesson', { description: 'step 2 of 4' })}>
                Working
              </button>
            </div>
          </section>

          <section className="ds-sec">
            <h2>Type and space</h2>
            <p className="st-note">One family, Allo. Nine sizes and eleven spaces, as tokens in ui.css. Today used 11 sizes (12 to 15.5 in half steps) and 20 spacing values before.</p>
            <div className="ds-ramp">
              {RAMP.map(([token, px, use]) => (
                <div key={token}>
                  <span style={{ fontSize: `var(${token})` }}>Keep your Recursion card</span>
                  <small>
                    <code>{token}</code> {px}px · {use}
                  </small>
                </div>
              ))}
            </div>
            <div className="ds-space">
              {SPACE.map((n) => (
                <div key={n}>
                  <i style={{ width: `var(--sp-${n})` }} />
                  <code>--sp-{n}</code>
                </div>
              ))}
            </div>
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
            <h2>Handwriting</h2>
            <p className="st-note">Plux's hand. The pen writes each stroke on (EMS Tech, one-line Architects Daughter). The same letters as a normal font are var(--hand), for text that is already there. Click to write it again.</p>
            <HandDemo />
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
            <h2>Surfaces</h2>
            <p className="ds-note">Three and nothing else: raised (things you use), sunk (things you put something into), paper (the one action).</p>
            <div className="ds-row">
              <div className="ds-shape ui-raised" style={{ borderRadius: 'var(--r-card)', boxShadow: 'var(--raised)' }}>
                Raised
                <small>--raised, the rim</small>
              </div>
              <div className="ds-shape sunk">
                Sunk
                <small>--sunk</small>
              </div>
              <div className="ds-shape paper">
                Paper
                <small>--primary, --key</small>
              </div>
            </div>
          </section>

          <section className="ds-sec">
            <h2>Moving the app onto ui-sdk</h2>
            <p className="st-note">Each hand-rolled control, the ui-sdk part it moved to, and the few that stay, with why. The look is unchanged; keyboard, focus and roles are ui-sdk’s.</p>
            <table className="ds-port">
              <thead>
                <tr>
                  <th>Where</th>
                  <th>Status</th>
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
