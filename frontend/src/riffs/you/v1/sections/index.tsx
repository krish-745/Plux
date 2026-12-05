/**
 * The back of the pass: the record's sections, in rail order. Each carries one live fact for the rail (as Plan's
 * off-trail rows do), its big heading and one-line subtitle (the shell renders those), and its body.
 */
import type { ComponentType, ReactNode } from 'react'
import { useTrack } from '@/base/store'
import { WEEKS } from '../data'
import { beliefs, heatTotal, live } from '../state'
import { record, type SectionId } from '../record'
import Beliefs from './Beliefs'
import Proof from './Proof'
import Keeps from './Keeps'
import Record from './Record'
import Rewards from './Rewards'
import Settings from './Settings'
import Shop from './Shop'
import './sections.css'

export interface Section {
  id: SectionId
  word: string
  icon: string
  fact?: () => ReactNode
  Body: ComponentType
  title: string
  sub: string
}

const proven = () => Object.values(record.beliefs).filter((b) => b.state === 'proven').length
const disputed = () => Object.values(record.beliefs).filter((b) => b.disputed).length

function BeliefsFact() {
  useTrack(record, live)
  const d = disputed()
  return d ? <span className="yr-railn amber">{d} disputed</span> : <span className="yr-railn">{proven()}/{beliefs().length}</span>
}
function ProofFact() {
  useTrack(live)
  return <span className="yr-railn">{heatTotal()}</span>
}
function KeepsFact() {
  useTrack(record)
  const p = record.kept.filter((k) => k.status === 'proposed').length
  return p ? <span className="yr-railn dot" aria-label={`${p} waiting for your yes`} /> : <span className="yr-railn">{record.kept.length}</span>
}
function RewardsFact() {
  useTrack(record)
  return <span className="yr-railn">{record.points}</span>
}

export const SECTIONS: Section[] = [
  { id: 'proof', word: 'Proof', icon: 'check', fact: () => <ProofFact />, Body: Proof, title: 'Your proof', sub: 'Every day you proved something, and what it was.' },
  { id: 'beliefs', word: 'What I think', icon: 'bulb', fact: () => <BeliefsFact />, Body: Beliefs, title: 'What I think you know', sub: 'Each one says how sure I am and why. Disagree, and we check.' },
  { id: 'keeps', word: 'What I keep', icon: 'quotes', fact: () => <KeepsFact />, Body: Keeps, title: 'What I keep about you', sub: 'Where each thing came from. Change it or make me forget it.' },
  { id: 'record', word: 'Record', icon: 'calculator', Body: Record, title: 'Your record', sub: 'Term by term, and where each grade came from.' },
  { id: 'rewards', word: 'Marks', icon: 'cup', fact: () => <RewardsFact />, Body: Rewards, title: 'Marks and chalk', sub: `${WEEKS.kept} weeks kept. What you earned, and what it buys.` },
  { id: 'shop', word: 'Shop', icon: 'tag', fact: () => <RewardsFact />, Body: Shop, title: 'Shop', sub: 'What your points buy, and where each shows.' },
  { id: 'settings', word: 'Settings', icon: 'pen', Body: Settings, title: 'Settings', sub: 'How Plux talks, how long it thinks, and help.' },
]

/** a few counts for the pass's back */
export function backFacts(): string[] {
  return [`${proven()} proven`, `${record.kept.filter((k) => k.status !== 'proposed').length} kept`, `${WEEKS.kept} weeks`]
}
