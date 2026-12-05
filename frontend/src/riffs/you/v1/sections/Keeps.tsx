/**
 * What Plux keeps (KNW-33..35): every fact it holds about the student, grouped, each with where it came from and
 * when, and Edit and Forget in a fixed slot. Facts Plux heard but hasn't kept wait at the top for a yes (a personal
 * one always does). One "Still true?" at a time. Memory and Pick-ups are the system's segmented controls; Forget
 * everything asks first and only says it's done once it is. Off the record is a dock control, said here once.
 */
import { useEffect, useState } from 'react'
import { SegmentedControl, SegmentedControlIndicator, SegmentedControlItem } from '@ui-sdk/react/segmented-control'
import { GlassDialog, GlassDialogClose, GlassDialogContent, GlassDialogDescription, GlassDialogFooter, GlassDialogTitle, GlassSlideToConfirm } from '@/base/glass'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { KEEP_GROUPS, STILL_TRUE, type Kept } from '../data'
import { answerStillTrue, record } from '../record'
import { live } from '../state'
import { declineK, downloadK, editK, forgetAllK, forgetK, keepK, loadYou, pauseK, pinK } from '../api'

function Fact({ k }: { k: Kept }) {
  useTrack(live)
  /* a live memory (m16...) can be pinned; a rejected or expired one (Changed) can't be edited on the backend */
  const liveId = live.memIds[k.id] != null
  const pinned = !!live.pinned[k.id]
  const [editing, setEditing] = useState(false)
  const [v, setV] = useState(k.fact)
  return (
    <li className={cx('yr-fact', editing && 'editing')}>
      {editing ? (
        <form className="yr-fact-edit" onSubmit={(e) => { e.preventDefault(); void editK(k.id, v); setEditing(false) }}>
          <input className="yr-input" value={v} onChange={(e) => setV(e.target.value)} aria-label="Edit what Plux keeps" autoFocus />
          <button type="submit" className="pill small matte accent">Save</button>
          <button type="button" className="pill small ghosted" onClick={() => (setV(k.fact), setEditing(false))}>Cancel</button>
        </form>
      ) : (
        <>
          <p className="yr-fact-t">{k.replaces ? <><s className="yr-faint">{k.replaces}</s> <Icon name="arrow" size={13} /> {k.fact}</> : k.fact}</p>
          <p className="yr-fact-from"><span>{k.from}</span><span className="num">{k.day}</span></p>
          <span className="yr-fact-acts">
            {liveId && k.status === 'active' && <button type="button" className="pill small ghosted" aria-pressed={pinned} onClick={() => void pinK(k.id, !pinned)}>{pinned ? 'Unpin' : 'Pin'}</button>}
            {!(liveId && k.status === 'older') && <button type="button" className="pill small ghosted" onClick={() => setEditing(true)}>Edit</button>}
            <button type="button" className="pill small ghosted" onClick={() => void forgetK(k.id)}>Forget</button>
          </span>
        </>
      )}
    </li>
  )
}

/** heard, not kept: waits for a yes. Paused memory keeps nothing new. */
function Proposed() {
  useTrack(record, live)
  const rows = record.kept.filter((k) => k.status === 'proposed')
  if (!rows.length) return null
  return (
    <div className="yr-proposed" aria-label="Waiting for your yes">
      {rows.map((k) => (
        <div key={k.id} className="yr-prop">
          <p className="yr-fact-t">{k.fact}</p>
          <p className="yr-fact-from"><span>{k.from}</span><span className="num">{k.day}</span></p>
          <span className="yr-prop-acts">
            <button type="button" className="pill small matte accent" disabled={record.paused} onClick={() => void keepK(k.id)}>Keep this</button>
            {/* GAP: no discard route for a would-replace proposal (needs one on the backend); Don't keep is hidden there */}
            {!live.replacing[k.id] && <button type="button" className="pill small ghosted" onClick={() => void declineK(k.id)}>Don’t keep</button>}
          </span>
          {record.paused && <span className="yr-faint">Memory is paused, so nothing new is kept.</span>}
        </div>
      ))}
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
      <b>Still true?</b>
      <p>{STILL_TRUE.ask}</p>
      <p className="yr-faint">{STILL_TRUE.why}</p>
      {fixing ? (
        <form className="yr-fact-edit" onSubmit={(e) => { e.preventDefault(); answerStillTrue(false, v) }}>
          <input className="yr-input" value={v} onChange={(e) => setV(e.target.value)} aria-label="What's true now" autoFocus />
          <button type="submit" className="pill small matte accent">Save</button>
        </form>
      ) : (
        <span className="yr-prop-acts">
          <button type="button" className="pill small matte" onClick={() => answerStillTrue(true)}>Still true</button>
          <button type="button" className="pill small ghosted" onClick={() => setFixing(true)}>Correct it</button>
          <button type="button" className="pill small ghosted" onClick={() => void forgetK(STILL_TRUE.id)}>Forget</button>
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
      <button type="button" className="pill small ghosted" disabled={!record.kept.length} onClick={() => setOpen(true)}>Forget everything</button>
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

export default function Keeps() {
  useTrack(record)
  useEffect(loadYou, [])
  const active = record.kept.filter((k) => k.status !== 'proposed')
  const groups = KEEP_GROUPS.map((g) => ({ g, rows: active.filter((k) => k.group === g) })).filter((x) => x.rows.length)
  return (
    <div className="yr-keeps">
      <div className="yr-keeps-bar">
        <label className="yr-ctl"><span>Memory</span>
          <SegmentedControl className="ui-seg" aria-label="Memory" value={record.paused ? 'Paused' : 'On'} onValueChange={(v) => { if (v) void pauseK(v === 'Paused') }}>
            <SegmentedControlIndicator className="ui-seg-ind" />
            {['On', 'Paused'].map((x) => <SegmentedControlItem key={x} value={x} className="ui-seg-item">{x}</SegmentedControlItem>)}
          </SegmentedControl>
        </label>
        {/* GAP: Pick-ups has no route; it stays a local setting */}
        <label className="yr-ctl"><span>Pick-ups</span>
          <SegmentedControl className="ui-seg" aria-label="Pick-ups" value={record.pickUps} onValueChange={(v) => v && (record.pickUps = v as 'On' | 'Fewer' | 'Off')}>
            <SegmentedControlIndicator className="ui-seg-ind" />
            {['On', 'Fewer', 'Off'].map((x) => <SegmentedControlItem key={x} value={x} className="ui-seg-item">{x}</SegmentedControlItem>)}
          </SegmentedControl>
        </label>
        <span className="yr-keeps-bar-end">
          <button type="button" className="pill small ghosted" onClick={() => void downloadK()}><Icon name="tray-down" size={14} />Download</button>
          <ForgetAll />
        </span>
      </div>
      <p className="yr-receipt" aria-live="polite">{record.receipt ?? (record.paused ? 'Paused: Plux keeps nothing new until you turn it back on.' : '')}</p>
      <div className="yr-keeps-main">
        <div className="yr-groups">
          {groups.length ? groups.map(({ g, rows }) => (
            <section key={g} className="yr-group" aria-labelledby={`yr-g-${g}`}>
              <h3 id={`yr-g-${g}`}>{g}</h3>
              <ul>{rows.map((k) => <Fact key={k.id + k.fact} k={k} />)}</ul>
            </section>
          )) : <p className="yr-empty">Plux keeps nothing about you right now. It starts again from your next chat{record.paused ? ', once memory is on' : ''}.</p>}
        </div>
        <div className="yr-keeps-side">
          <Proposed />
          <StillTrue />
          <p className="yr-offrec"><Icon name="lock" size={15} /><span><b>Off the record</b> is in the dock, for one chat at a time. Nothing from it is kept. Checks still count.</span></p>
        </div>
      </div>
    </div>
  )
}
