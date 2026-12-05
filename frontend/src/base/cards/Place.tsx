'use client'
/**
 * An Arena room is a place, not a card: its own scene, drawn as a small room you'd walk into. The skills it tests show only as
 * their coins, so a room never borrows a skill's art and a skill never stands for a room.
 */
import type { CSSProperties } from 'react'
import { SkillCoin } from './SkillCard'
import type { SetCard } from './set'
import './cards.css'

export type Room = { id: string; title: string; who: string; mins: number; timed?: boolean; counts?: string }
export const roomArt = (id: string) => `/assets/cards/rooms/${id}.webp`

export function Place({ room, skills = [], w, onOpen }: { room: Room; skills?: SetCard[]; w: number; onOpen?: () => void }) {
  return (
    <button type="button" className="ka-place" style={{ '--w': `${w}px` } as CSSProperties} onClick={onOpen} aria-label={`${room.title}, ${room.mins} minutes`}>
      <span className="ka-scene"><img src={roomArt(room.id)} alt="" draggable={false} /></span>
      <span className="ka-text">
        <b>{room.title}</b>
        <span className="ka-who">{room.who}</span>
        <span className="ka-foot">
          <span className="ka-coins">{skills.slice(0, 4).map((c) => <SkillCoin key={c.id} c={c} s={Math.round(w * 0.14)} title />)}</span>
          <span className="ka-mins">{room.mins} min{room.timed ? ' · timed' : ''}</span>
        </span>
      </span>
    </button>
  )
}
