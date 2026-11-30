'use client'
/**
 * #studio/direction: the A/B for the visual direction and the icons, side by side, so the product lead can pick.
 * Left: the Night desk direction, its two materials and its signature move (Develop) with a replay.
 * Right: every icon concept in the three sets, with the metaphor each new set chose and why.
 * The same switches live in the dev switcher (A/B), so the choice can also be judged on the real screens.
 */
import { useState } from 'react'
import Develop from '@/base/Develop'
import Icon from '@/base/Icon'
import { ICON_SETS, LOOKS, look } from '@/base/look'
import { useTrack } from '@/base/store'
import { cx } from '@/base/cx'

/** Concept, the UI word, and the picture each new set uses for it when it differs from the old one. */
const CONCEPTS: [string, string, string?][] = [
  ['home', 'Today', 'a sunrise: the day, not a house'],
  ['map', 'Plan', 'a route with a start and an end, not a folded map'],
  ['board', 'Board', 'Plux teaches on it'],
  ['user', 'You'],
  ['flame', 'Streak'],
  ['bolt', 'XP'],
  ['spark', 'Ask Plux', "Plux's own face (ours); sparkles (Kubai)"],
  ['snap', 'Snap your notes', 'a scan frame over lines, not a gallery picture'],
  ['book', 'Lesson'],
  ['notes', 'Notes'],
  ['mic', 'Talk'],
  ['keyboard', 'Type'],
  ['send', 'Send'],
  ['clock', 'Minutes'],
  ['lock', 'Locked'],
  ['flag', 'Report'],
  ['quotes', 'You said', 'was missing: it drew nothing before'],
  ['undo', 'Undo'],
  ['trash', 'Remove'],
  ['bell', 'Reminder'],
  ['pen', 'Edit'],
  ['list', 'Steps'],
  ['play', 'Play'],
  ['pause', 'Pause'],
  ['sound', 'Sound'],
  ['mute', 'Muted'],
  ['camera', 'Photo'],
  ['panel', 'Side panel'],
  ['exit', 'Leave'],
  ['bus', 'Bus ride'],
  ['plus', 'Add'],
  ['check', 'Done'],
  ['close', 'Close'],
  ['arrow', 'Next'],
  ['chev', 'Open']
]

export default function DirectionLab() {
  useTrack(look)
  const [replay, setReplay] = useState(0)
  const [size, setSize] = useState(20)
  return (
    <section className="dl">
      <header className="dl-head">
        <h1>Direction</h1>
        <p className="ds-hint">Pick a look and an icon set here, or flip them on any screen from the switcher (A/B). Both are saved for your next visit.</p>
        <div className="dl-picks">
          {LOOKS.map((l) => (
            <button key={l.id} type="button" className={cx('pill small', { paper: look.look === l.id })} aria-pressed={look.look === l.id} onClick={() => (look.look = l.id)}>
              {l.label}
            </button>
          ))}
          <span className="dl-sep" aria-hidden="true" />
          {ICON_SETS.map((l) => (
            <button key={l.id} type="button" className={cx('pill small', { paper: look.icons === l.id })} aria-pressed={look.icons === l.id} onClick={() => (look.icons = l.id)}>
              {l.label}
            </button>
          ))}
        </div>
      </header>

      <div className="dl-cols">
        <article className="ds-sec dl-world">
          <h2>Night desk</h2>
          <p className="dl-thesis">A walnut drawer of index cards, photocopied in ink. Paper for what you act on, a flat desk for everything else, amber for the one thing that is now.</p>
          <ul className="dl-rules">
            <li><b>Two materials.</b> Paper (cream, ink type, a short real shadow) and desk (walnut-black, hairlines). No decorative glass; blur only on the dock over a scrolling page.</li>
            <li><b>One accent.</b> Amber from the tassel and the braces: focus, the current tab, now.</li>
            <li><b>Toner, not wallpaper.</b> The ground is ASCII grain set in Allo, drifting a tile every four minutes. No shader, no photo.</li>
            <li><b>One signature move.</b> Develop: when something becomes true it develops out of dither into ink. Once per moment, never on every card.</li>
          </ul>
          <div className="dl-swatches">
            <i style={{ background: '#15110d' }}><small>desk</small></i>
            <i style={{ background: '#1e1813' }}><small>desk up</small></i>
            <i style={{ background: 'var(--paper)', color: '#21180f' }}><small>paper</small></i>
            <i style={{ background: '#21180f' }}><small>ink</small></i>
            <i style={{ background: 'var(--brand-amber)', color: '#21180f' }}><small>amber</small></i>
          </div>
          <div className="dl-demo">
            <Develop key={replay} id={`lab-${replay}`} force>
              <div className="dl-card">
                <small>Proven</small>
                <b>Recursion</b>
                <span>You showed it on the board: base case first, then the call that shrinks.</span>
              </div>
            </Develop>
            <button type="button" className="pill small" onClick={() => setReplay((n) => n + 1)}>
              <Icon name="undo" size={16} /> Replay develop
            </button>
          </div>
        </article>

        <article className="ds-sec dl-icons">
          <div className="dl-icons-head">
            <h2>Icons, three sets</h2>
            <div className="dl-sizes" role="group" aria-label="Icon size">
              {[16, 20, 26].map((s) => (
                <button key={s} type="button" className={cx('pill small', { paper: size === s })} aria-pressed={size === s} onClick={() => setSize(s)}>
                  {s}px
                </button>
              ))}
            </div>
          </div>
          <p className="ds-hint">Hover a Kubai icon to see its motion. Ours is drawn at Allo's label weight (stroke 2.5) with Allo-sized dots.</p>
          <table className="dl-grid">
            <thead>
              <tr>
                <th scope="col">Concept</th>
                {ICON_SETS.map((s) => (
                  <th key={s.id} scope="col" className={cx({ on: look.icons === s.id })}>{s.label}</th>
                ))}
                <th scope="col">What changed</th>
              </tr>
            </thead>
            <tbody>
              {CONCEPTS.map(([name, word, why]) => (
                <tr key={name}>
                  <th scope="row">{word}</th>
                  {ICON_SETS.map((s) => (
                    <td key={s.id} data-kubai-trigger={s.id === 'kubai' || undefined}>
                      <Icon set={s.id} name={name} size={size} />
                    </td>
                  ))}
                  <td className="dl-why">{why ?? ''}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </article>
      </div>
    </section>
  )
}
