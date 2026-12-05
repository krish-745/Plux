'use client'
/**
 * Cards v2: the whole card system on one page, built from the design system's parts (src/base/cards).
 * One collectible (the skill card), the things to do (task cards, paper, a frame per kind), the reward (a sealed Plux pack that
 * tears open) and the Arena's rooms (places with their own scene). Each has art of its own, so no icon means two things.
 * Sample data; nothing here talks to a backend.
 */
import { useState } from 'react'
import Sky from '@/base/Sky'
import { Pack, PackLayers, Place, PROOFS, PROOF_WORD, SkillCard, TaskCard, skill, type Proof, type Room, type Task, type Tier } from '@/base/cards'
import '@/base/base.css'
import '@/base/ui.css'
import '@/base/look-ascii.css'
import './cards.css'

const DECK: Task[] = [
  { kind: 'mistake', title: 'Recursion', line: 'You missed the base case on Monday. Try that one again first.', skill: skill('recursion'), mins: 2 },
  { kind: 'recall', title: 'Graphs, for CS 210', line: 'One quick question. Only a right answer holds the review.', skill: skill('graphs'), mins: 1 },
  { kind: 'recap', title: 'CS 201, this morning', line: 'Heaps, from today’s class. Two quick questions.', skill: skill('search_trees'), mins: 3 },
  { kind: 'teach', title: 'Hashing', line: 'Two lines, as if to a junior.', skill: skill('arrays'), mins: 4 },
  { kind: 'insider', title: 'Round one is mostly arrays and trees', line: 'From three seniors’ write-ups of last year’s placement tests.', skill: skill('arrays'), note: 'Senior notes' },
  { kind: 'quest', title: 'One mock round before mid-sems', line: 'Finish it by Friday for 120 points.', skill: skill('mock_rounds'), note: 'By Fri' },
  { kind: 'checkin', title: 'MIT 6.006, lecture 5', line: 'You planned to watch it by Tuesday. Did you?', skill: skill('graphs'), note: 'Since Tue' },
  { kind: 'chocolate', title: 'A hard one, if you fancy it', line: 'Longest path in a tree, in one pass.', skill: skill('search_trees'), mins: 15, optional: true },
  { kind: 'step', title: 'Five timed array questions', line: 'Monday’s CS 201 quiz is timed.', skill: skill('arrays'), mins: 5 },
  { kind: 'warm', title: 'Arrays', line: 'One you know, to get going.', skill: skill('arrays'), mins: 1 },
]

const PACKS: { tier: Tier; done: number; need: number; card: string; proof: Proof }[] = [
  { tier: 'bronze', done: 2, need: 2, card: 'graphs', proof: 'proven' },
  { tier: 'silver', done: 2, need: 4, card: 'probability', proof: 'progress' },
  { tier: 'gold', done: 12, need: 12, card: 'recursion', proof: 'advanced' },
]

const ROOMS: { room: Room; skills: string[] }[] = [
  { room: { id: 'oa', title: 'Online assessment mock', who: 'Marked by code', mins: 20, timed: true }, skills: ['arrays', 'graphs', 'timed_sets'] },
  { room: { id: 'osmid', title: 'OS mid-sem paper', who: 'A past paper, its format', mins: 25, timed: true }, skills: ['scheduling'] },
  { room: { id: 'tech', title: 'Technical round', who: 'A backend interviewer', mins: 15 }, skills: ['databases', 'networks'] },
  { room: { id: 'trees', title: 'Practice: trees', who: 'From past papers', mins: 8 }, skills: ['search_trees', 'recursion'] },
  { room: { id: 'viva', title: 'Project viva', who: 'Asks about your chat app', mins: 10 }, skills: ['deployed_project', 'code_review'] },
  { room: { id: 'pitch', title: 'Seed pitch', who: 'An angel, 40 pitches this month', mins: 15 }, skills: ['pitching', 'unit_economics'] },
  { room: { id: 'prof', title: 'Meet a professor', who: 'Runs a systems lab', mins: 10 }, skills: ['h_research_and_sop'] },
  { room: { id: 'quantpath', title: 'Dice and expectation', who: 'Learn, practise, then the mock', mins: 30 }, skills: ['q_combinatorics_ev', 'probability'] },
  { room: { id: 'sprint', title: 'Mental maths sprint', who: 'Your ghost: your own best', mins: 8, timed: true }, skills: ['q_mental_arithmetic'] },
  { room: { id: 'market', title: 'Market-making', who: 'Order flow, a hidden value', mins: 6 }, skills: ['q_market_making'] },
  { room: { id: 'customer', title: 'Customer interview', who: 'A canteen owner, 5 hidden facts', mins: 12 }, skills: ['customer_interviews'] },
]

export default function Cards() {
  const [proof, setProof] = useState<Proof>('proven')
  const c = skill('recursion')
  return (
    <div className="cards-v2">
      <div className="app-stage" aria-hidden="true"><Sky /></div>
      <section className="c2-top">
        <div className="c2-hero">
          <SkillCard key={proof} c={c} proof={proof} w={320} />
          <p className="c2-cap">Click the card to turn it over</p>
        </div>
        <div>
          <h2>The skill card <span>the one thing you collect</span></h2>
          <div className="c2-row">
            {PROOFS.map((p) => (
              <button key={p} type="button" className="c2-pick" aria-pressed={proof === p} onClick={() => setProof(p)}>
                <SkillCard c={c} proof={p} size="deck" w={104} still={p !== proof} />
                <span>{PROOF_WORD[p]}</span>
              </button>
            ))}
          </div>
          <p className="c2-note">Proof is the rarity. Colour is the family. Its creature belongs to this skill alone.</p>
        </div>
      </section>

      <section className="c2-sec">
        <h2>Task cards <span>what Today asks of you: an energy card per kind, never foil</span></h2>
        <div className="c2-deck">
          {DECK.map((t) => <TaskCard key={t.kind} t={t} w={200} />)}
        </div>
        <h3>On the wheel and the week</h3>
        <div className="c2-row tight">
          {DECK.map((t) => <TaskCard key={t.kind} t={t} size="deck" w={104} />)}
        </div>
      </section>

      <section className="c2-sec">
        <h2>Packs <span>charge on proof-days, say what’s inside; drag across the top to tear one open</span></h2>
        <div className="c2-packs">
          {PACKS.map((p) => <Pack key={p.tier} tier={p.tier} done={p.done} need={p.need} card={skill(p.card)} proof={p.proof} h={220} />)}
        </div>
      </section>

      <PackLayers />
      <section className="c2-sec">
        <h2>Arena rooms <span>places you walk into, on the Board; the skills they test stand under them</span></h2>
        <div className="c2-rooms">
          {ROOMS.map(({ room, skills }) => <Place key={room.id} room={room} skills={skills.map(skill)} w={196} />)}
        </div>
      </section>
    </div>
  )
}
