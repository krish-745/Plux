/**
 * The day deals itself (the moment, after agentiquette.dev's opening): today's cards arrive as one pile, fan into an
 * arc, and Plux rises into the bowl of the arc, thinking, then settles. The arc is also the
 * deck's picker: the raised tile is the card the column below is playing.
 */
import type { CSSProperties } from 'react'
import Icon from '@/base/Icon'
import Face from '@/base/Face'
import type { MoodId } from '@/base/moods'
import { cx } from '@/base/cx'

export type Phase = 'pile' | 'fan' | 'plux' | 'ready'
export interface ArcItem { id: string; word: string; icon: string; tint: string; done: boolean; optional?: boolean }

const R = 540
const TILE = 68
/** Plux in the bowl of the arc: big enough to be the character, not an icon. Its name pill lives in the agent sidebar. */
const PLUX = 132

/** Where tile i of n sits on the arc: an angle, and its offset from the apex. Pure, for the test. */
export function arcAt(i: number, n: number, apex = (n - 1) / 2) {
  const step = n > 1 ? Math.min(13, 96 / (n - 1)) : 0
  const deg = (i - apex) * step
  const rad = (deg * Math.PI) / 180
  return { deg, x: R * Math.sin(rad), y: R * (1 - Math.cos(rad)) }
}

/** The step sits at the apex, over Plux; the deck spreads out to either side in its own order. */
export function apexOrder<T>(step: T, rest: T[]): T[] {
  const left: T[] = []
  const right: T[] = []
  rest.forEach((c, i) => (i % 2 === 0 ? right : left).push(c))
  return [...left.reverse(), step, ...right]
}

const FLECKS = [
  [-92, -40, 30], [-60, -88, -20], [-20, -110, 45], [28, -104, -35], [70, -78, 20], [104, -30, -50], [-120, 8, 15], [124, 14, 40],
]

export default function Arc({ items, sel, onPick, phase, mood, burst }: {
  items: ArcItem[]
  sel: string
  onPick: (id: string) => void
  phase: Phase
  mood: MoodId
  /** Changes whenever a proof lands, so the flecks play again. */
  burst: number
}) {
  const n = items.length
  /* The apex is the step (or the warm-up on a comeback): the card Plux hands over sits right over it. */
  const warm = items.findIndex((it) => it.id.startsWith('w-'))
  const mid = Math.max(0, warm >= 0 ? warm : items.findIndex((it) => it.id === 'step'))
  return (
    <div className={cx('td-arc', `is-${phase}`)} style={{ '--tile': `${TILE}px`, '--r': `${R}px`, '--plux': `${PLUX}px` } as CSSProperties}>
      <div className="td-arc-ring" role="tablist" aria-label="Today’s deck">
        {items.map((it, i) => {
          const at = arcAt(i, n, mid)
          /* The pile: a loose stack at the apex, a few degrees each way, the step on top. */
          const jitter = ((i * 37) % 11) - 5
          const fanned = phase !== 'pile'
          const style = {
            '--x': `${fanned ? at.x : jitter * 0.8}px`,
            '--y': `${fanned ? at.y : 26 - (n - Math.abs(i - mid)) * 1.5}px`,
            '--rot': `${fanned ? at.deg : jitter * 1.6}deg`,
            '--d': `${Math.abs(i - mid) * 46}ms`,
            '--tint': it.tint,
            zIndex: n - Math.round(Math.abs(i - mid) * 2),
          } as CSSProperties
          const on = it.id === sel
          return (
            <button key={it.id} role="tab" aria-selected={on} aria-label={`${it.word}${it.done ? ', done' : ''}`}
              className={cx('td-tile', on && 'on', it.done && 'done', it.optional && 'opt')} style={style} onClick={() => onPick(it.id)}>
              <span className="td-tile-face">
                <Icon name={it.icon} size={26} />
                {it.done && <span className="td-tile-tick"><Icon name="check" size={12} /></span>}
              </span>
              <span className="td-tile-word">{it.word}</span>
            </button>
          )
        })}
      </div>
      <div className="td-arc-plux" aria-hidden={phase === 'pile' || phase === 'fan'}>
        <Face size={PLUX} mood={mood} tone="Paper" />
      </div>
      {phase !== 'pile' && phase !== 'fan' && (
        <div key={burst} className="td-flecks" aria-hidden="true">
          {FLECKS.map(([dx, dy, r], i) => (
            <i key={i} style={{ '--dx': `${dx}px`, '--dy': `${dy}px`, '--fr': `${r}deg`, '--fd': `${i * 28}ms`, '--fc': i % 3 === 0 ? 'var(--c-blue)' : i % 3 === 1 ? 'var(--primary)' : 'var(--c-pis)' } as CSSProperties} />
          ))}
        </div>
      )}
    </div>
  )
}
