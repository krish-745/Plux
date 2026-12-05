/**
 * What Plux keeps (KNW-33..35): every fact it holds about the student, grouped, each with where it came from and
 * when, and Edit and Forget in a fixed slot. Facts Plux heard but hasn't kept wait at the top for a yes (a personal
 * one always does). One "Still true?" at a time. Memory and Pick-ups are the system's segmented controls; Forget
 * everything asks first and only says it's done once it is. Off the record is a dock control, said here once.
 */
import { useEffect, useState } from 'react'
import { SegmentedControl, SegmentedControlIndicator, SegmentedControlItem } from '@ui-sdk/react/segmented-control'
import { GlassSwitch, GlassDialog, GlassDialogClose, GlassDialogContent, GlassDialogDescription, GlassDialogFooter, GlassDialogTitle, GlassSlideToConfirm } from '@/base/glass'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { feel } from '@/base/theme'
import { useTrack } from '@/base/store'
import { KEEP_GROUPS, STILL_TRUE, type Kept } from '../data'
import { explain } from '../explain'
import { EmptyState } from '@/base/motion/EmptyState'
import { answerStillTrue, record } from '../record'
import { live } from '../state'
import { errorAt, prefs, savePref } from '../api-prefs'
import { declineK, downloadK, editK, forgetAllK, forgetK, keepK, loadYou, pauseK, pinK } from '../api'

const ICON: Record<string, string> = { Goals: 'flag', 'About you': 'user', 'How you like to learn': 'bulb', 'Coming up': 'calendar', 'This semester': 'book', Changed: 'cycle' }

/** one fact, as one of Today's rows. A tap asks Plux where it heard it (the sidebar answers); Edit and Forget wait at
 *  the row's end and come up with it. */
function Fact({ k, on, onPick }: { k: Kept; on: boolean; onPick: () => void }) {
  useTrack(live)
  /* a live memory (m16...) can be pinned; a rejected or expired one (Changed) can't be edited on the backend */
  const liveId = live.memIds[k.id] != null
  const pinned = !!live.pinned[k.id]
  const [editing, setEditing] = useState(false)
  const [v, setV] = useState(k.fact)
  const [saving, setSaving] = useState(false)
  /* the editor stays open with what was typed until the server took it; a refusal shows at the top of Keeps */
  const save = async () => { setSaving(true); const ok = await editK(k.id, v); setSaving(false); if (ok) setEditing(false) }
  const where = () => {
    onPick()
    explain(`Where did you hear “${k.fact.length > 48 ? `${k.fact.slice(0, 47).trimEnd()}…` : k.fact}”?`,
      `${k.from}, ${k.day}.${k.replaces ? ` It replaced “${k.replaces}”.` : ''} I use it when I plan your week. Change it or tell me to forget it, and the plan follows.`,
      [`${k.from}, ${k.day}`])
  }
  if (editing) return (
    <li className="yr-t on editing">
      <form className="yr-fact-edit" onSubmit={(e) => { e.preventDefault(); void save() }}>
        <input className="yr-input" value={v} onChange={(e) => setV(e.target.value)} aria-label="Edit what Plux keeps" autoFocus />
        <button type="submit" className="pill small matte accent" disabled={saving}>Save</button>
        <button type="button" className="yr-link" onClick={() => (setV(k.fact), setEditing(false))}>Cancel</button>
      </form>
    </li>
  )
  return (
    <li className={cx('yr-t has-quick', on && 'on')}>
      <button type="button" className="yr-t-main" aria-pressed={on} onClick={where}>
        <span className="yr-t-ic"><Icon name={ICON[k.group] ?? 'quotes'} size={18} /></span>
        <span className="yr-t-text">
          <span className="yr-t-title wrap">{k.replaces ? <><s className="yr-faint">{k.replaces}</s> <Icon name="arrow" size={13} /> {k.fact}</> : k.fact}</span>
          <span className="yr-t-meta">{k.from} · <span className="num">{k.day}</span></span>
        </span>
      </button>
      <span className="yr-t-quick">
        {liveId && k.status === 'active' && <button type="button" className="yr-link" aria-pressed={pinned} onClick={() => void pinK(k.id, !pinned)}>{pinned ? 'Unpin' : 'Pin'}</button>}
        {!(liveId && k.status === 'older') && <button type="button" className="yr-link" onClick={() => setEditing(true)}>Edit</button>}
        <button type="button" className="yr-link" onPointerEnter={() => feel('forgetting')} onClick={() => void forgetK(k.id)}>Forget</button>
      </span>
    </li>
  )
}

/** heard, not kept: waits for a yes, one at a time (the next comes up when you answer). Paused memory keeps nothing new. */
function Proposed() {
  useTrack(record, live)
  /* a would-replace proposal has no Don't keep (no discard route), so it waits behind the ones that can be declined */
  const rows = record.kept.filter((k) => k.status === 'proposed').sort((a, b) => Number(!!live.replacing[a.id]) - Number(!!live.replacing[b.id]))
  const k = rows[0]
  if (!k) return null
  return (
    <div className="yr-ask-box" aria-label="Waiting for your yes">
      <span className="yo-advice-who">Keep this?{rows.length > 1 && <span className="num"> · 1 of {rows.length}</span>}</span>
      <div className="yr-prop" key={k.id}>
        <p className="yr-ask-t">{k.fact}</p>
        <p className="yr-fact-from"><span>{k.from}</span><span className="num">{k.day}</span></p>
        <span className="yr-acts">
          <button type="button" className="pill small matte accent" disabled={record.paused} onClick={() => void keepK(k.id)}>Keep this</button>
          {/* GAP: no discard route for a would-replace proposal (needs one on the backend); Don't keep is hidden there */}
          {!live.replacing[k.id] && <button type="button" className="yr-link" onClick={() => void declineK(k.id)}>Don’t keep</button>}
        </span>
        {record.paused && <span className="yr-faint">Memory is paused, so nothing new is kept.</span>}
      </div>
    </div>
  )
}

// GAP: no "still true?" route; the ask is sample and only shows while sample fact k3 is on screen
function StillTrue() {
  useTrack(record)
  const [fixing, setFixing] = useState(false)
  const [v, setV] = useState('After dinner, about 35 minutes at a time')
  if (!record.kept.some((k) => k.id === STILL_TRUE.id)) return null
  if (record.stillTrue !== 'open') return <p className="yr-still done"><span className="tick" aria-hidden><Icon name="check" size={12} /></span>{record.stillTrue === 'true' ? 'Kept as it is.' : 'Changed. Your plan uses the new times.'}</p>
  return (
    <div className="yr-still">
      <span className="yo-advice-who">Still true?</span>
      <p className="yr-ask-t">{STILL_TRUE.ask}</p>
      <p className="yr-faint">{STILL_TRUE.why}</p>
      {fixing ? (
        <form className="yr-fact-edit" onSubmit={(e) => { e.preventDefault(); answerStillTrue(false, v) }}>
          <input className="yr-input" value={v} onChange={(e) => setV(e.target.value)} aria-label="What's true now" autoFocus />
          <button type="submit" className="pill small matte accent">Save</button>
        </form>
      ) : (
        <span className="yr-acts">
          <button type="button" className="yr-link" onClick={() => answerStillTrue(true)}>Still true</button>
          <button type="button" className="yr-link" onClick={() => setFixing(true)}>Correct it</button>
          <button type="button" className="yr-link" onClick={() => void forgetK(STILL_TRUE.id)}>Forget</button>
        </span>
      )}
    </div>
  )
}

function ForgetAll() {
  useTrack(record)
  const [open, setOpen] = useState(false)
  return (
    <>
      <button type="button" className="yr-link" disabled={!record.kept.length} onClick={() => setOpen(true)}>Forget everything</button>
      <GlassDialog alert open={open} onOpenChange={setOpen}>
        <GlassDialogContent className="yr-forget-all">
          <GlassDialogTitle>Forget all {record.kept.length}?</GlassDialogTitle>
          <GlassDialogDescription>Out of every chat, summary and plan. This can’t be undone. Your proof and record stay.</GlassDialogDescription>
          <GlassSlideToConfirm size="sm" successLabel="Forgotten" onConfirm={() => forgetAllK().then(() => setOpen(false))}>
            Slide to forget all
          </GlassSlideToConfirm>
          <GlassDialogFooter><GlassDialogClose>Keep them</GlassDialogClose></GlassDialogFooter>
        </GlassDialogContent>
      </GlassDialog>
    </>
  )
}

/** how Plux remembers, in plain words: each control says what it does */
function HowIRemember() {
  useTrack(record, prefs)
  return (
    <section className="yr-prefs" aria-labelledby="yr-how">
      <h3 id="yr-how" className="yr-h">How I remember</h3>
      {errorAt('keeps') && <p className="yr-receipt" role="alert">{errorAt('keeps')}</p>}
      <div className="yr-pref">
        <span className="yr-pref-t"><b>Remember new things</b><span>{record.paused ? 'Paused. I keep nothing new; what I keep stays.' : 'I keep what you tell me, once you say yes to anything personal.'}</span></span>
        <GlassSwitch size="sm" label="" checked={!record.paused} onChange={(on) => void pauseK(!on)} />
      </div>
      <div className="yr-pref">
        <span className="yr-pref-t"><b>Bring things back up</b><span>I check in on what you mentioned, like an exam you were worried about.</span></span>
        <SegmentedControl className="ui-seg" aria-label="Bring things back up" value={record.pickUps} onValueChange={(v) => { if (v) void savePref('pick_ups', v, () => (record.pickUps = v as 'On' | 'Fewer' | 'Off')) }}>
          <SegmentedControlIndicator className="ui-seg-ind" />
          {['On', 'Fewer', 'Off'].map((x) => <SegmentedControlItem key={x} value={x} className="ui-seg-item">{x}</SegmentedControlItem>)}
        </SegmentedControl>
      </div>
      <p className="yr-offrec"><Icon name="lock" size={15} /><span><b>Off the record</b> is in the dock, for one chat at a time. Nothing from it is kept. Checks still count.</span></p>
      <span className="yr-acts">
        <button type="button" className="yr-link" onClick={() => void downloadK()}><Icon name="tray-down" size={14} />Download all of it</button>
        <ForgetAll />
      </span>
    </section>
  )
}

export default function Keeps() {
  useTrack(record, prefs)
  useEffect(loadYou, [])
  const active = record.kept.filter((k) => k.status !== 'proposed')
  const waiting = record.kept.length - active.length
  const [on, setOn] = useState<string | null>(null)
  const groups = KEEP_GROUPS.map((g) => ({ g, rows: active.filter((k) => k.group === g) })).filter((x) => x.rows.length)
  return (
    <div className="yr-keeps">
      <p className="yr-sum"><span className="yr-sum-part"><b className="num">{active.length}</b> things I keep about you</span>{waiting > 0 && <span className="yr-sum-part" data-tone="mid"><i aria-hidden /><b className="num">{waiting}</b> waiting for your yes</span>}</p>
      {record.receipt && <p className="yr-receipt" aria-live="polite">{record.receipt}</p>}
      {errorAt('memory') && <p className="yr-receipt" role="alert">{errorAt('memory')}</p>}
      <Proposed />
      <StillTrue />
      <div className="yr-groups">
        {groups.length ? groups.map(({ g, rows }) => (
          <section key={g} className="yr-group" aria-labelledby={`yr-g-${g}`}>
            <h3 id={`yr-g-${g}`} className="yr-h">{g}</h3>
            <ul className="yr-list">{rows.map((k) => <Fact key={k.id + k.fact} k={k} on={on === k.id} onPick={() => setOn(k.id)} />)}</ul>
          </section>
        )) : <EmptyState scene="tray" title="Nothing kept about you">I start again from your next chat{record.paused ? ', once memory is on' : ''}.</EmptyState>}
      </div>
      <HowIRemember />
    </div>
  )
}
