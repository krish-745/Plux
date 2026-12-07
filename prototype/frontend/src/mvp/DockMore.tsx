/**
 * The dock's guard, side question and Keep chip (PRD v2 `03b` §5, `03f` KNW-32, KNW-35):
 *   Guard     PLX-02 a fixed line for harassment, the turn ended on a repeat; PLX-06 distress goes to people, with a
 *             steady face and nothing kept. Written by code, never a model.
 *   SideAnswer NAV-02 `/btw`: the question, Plux's answer and its citations, kept out of the main thread; Keep as a note.
 *   KeepChip  KNW-32: a sensitive thing is kept only on a tap, for KEEP_DAYS days, and never off the record.
 *   OffRecord KNW-35: the dock's switch for one chat.
 */
import { useState } from 'react'
import { MascotIcon } from '@/base/Icon'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { HELP, KEEP_DAYS, dock, type Sensitive, type Turn } from './dock'
import { isStored, isUnsent, notebook, saveTurn } from './notebook'
import { memory } from './you'
import './dock-more.css'

export function Guard({ t }: { t: Extract<Turn, { kind: 'guard' }> }) {
  return (
    <div className={cx('dk-guard', `is-${t.why}`)} data-req={t.why === 'distress' ? 'PLX-06' : 'PLX-02'}>
      <p>{t.text}</p>
      {t.why === 'distress' && (
        <>
          <ul className="dk-help">
            {HELP.map((h) => (
              <li key={h.t}>
                <b>{h.t}</b>
                <small>{h.line}</small>
              </li>
            ))}
          </ul>
          <p className="dk-note">Nothing from this is kept. Your plan will wait; there’s no rush back.</p>
        </>
      )}
    </div>
  )
}

/** NB-10: a side answer is saved like a main-lane one: kind citation, word for word, source the turn id, citations kept. */
export function SideAnswer({ t, turnId }: { t: Extract<Turn, { kind: 'btw' }>; turnId?: string }) {
  useTrack(dock, notebook)
  const src = turnId ?? `btw-dock-${t.q}`
  const kept = isStored(src)
  const unsent = isUnsent(src)
  return (
    <div className="dk-side" data-req="NAV-02">
      <small className="dk-side-tag">Side question · not added to this chat</small>
      <p>{t.r.text}</p>
      {t.r.cites.length > 0 && <small className="dk-cites">From: {t.r.cites.join(' · ')}</small>}
      <button type="button" className="pill small ghosted" disabled={kept || unsent} onClick={() => saveTurn({ id: src, text: `${t.q}: ${t.r.text}`, cites: t.r.cites, side: true })}>
        {kept ? 'Saved' : unsent ? 'Not saved yet' : 'Save to notebook'}
      </button>
    </div>
  )
}

const SECTION: Record<Sensitive['category'], 'Coming up' | 'About you'> = { family: 'Coming up', health: 'Coming up', money: 'About you', relationships: 'About you' }

export function KeepChip({ k }: { k: Sensitive }) {
  const [state, setState] = useState<'ask' | 'kept' | 'not'>('ask')
  if (state === 'not') return null
  return (
    <div className="dk-keep" data-req="KNW-32">
      {state === 'kept' ? (
        <p>Kept for {KEEP_DAYS} days. It’s on You, under What I keep, with Forget next to it.</p>
      ) : (
        <>
          <p>Keep this for {KEEP_DAYS} days? I’ll plan around it. Forget it anytime.</p>
          <div className="row">
            <button
              type="button"
              className="pill small accent"
              onClick={() => {
                memory.rows.push({ id: `dk-${memory.rows.length}-${k.category}`, section: SECTION[k.category], fact: k.fact, from: `You said it in the dock today · kept ${KEEP_DAYS} days`, state: 'kept' })
                setState('kept')
              }}
            >
              Keep this
            </button>
            <button type="button" className="pill small ghosted" onClick={() => setState('not')}>
              Not now
            </button>
          </div>
        </>
      )}
    </div>
  )
}

/** KNW-35: one switch for this chat. Going back on the record drops what was said off it. */
export function OffRecord({ onBack }: { onBack: () => void }) {
  useTrack(dock)
  if (!dock.offRecord) return null
  return (
    <p className="dk-off" role="status" data-req="KNW-35">
      <MascotIcon size={16} /> Off the record · this chat isn’t kept
      <button type="button" className="b-quiet" onClick={() => ((dock.offRecord = false), onBack())}>
        Back on the record
      </button>
    </p>
  )
}
