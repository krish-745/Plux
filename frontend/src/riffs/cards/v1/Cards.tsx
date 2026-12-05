'use client'
/**
 * Cards v1: the skill card for the cards rethink (5 Dec).
 * The moment: a proven skill's creature climbs out over the top of its card as you tilt it.
 * Front: Pokémon anatomy on Funda's stock (big art window with shard foil, the creature on its own layer, the name on a plate in
 * front of it, level as three bars, the checks where the attacks sit, three fixed slots). Back: the Board's chalkboard, the same
 * creature in chalk and the card's record in chalk hand. Proof is the rarity, and each rung changes the build, not just the shine.
 * Sample data; nothing here talks to a backend.
 */
import { useState, type CSSProperties } from 'react'
import FoilCard from './FoilCard'
import Sky from '@/base/Sky'
import { FAMILIES, SET, type SetCard } from './set'
import '@/base/base.css'
import '@/base/ui.css'
import '@/base/look-ascii.css'
import './cards.css'

type Proof = 'new' | 'progress' | 'shaky' | 'proven' | 'advanced'
type Size = 'full' | 'deck'

const WORD: Record<Proof, string> = { new: 'Not started', progress: 'In progress', shaky: 'Shaky', proven: 'Proven', advanced: 'Proven · Advanced' }
const LEVEL: Record<Proof, number> = { new: 0, progress: 1, shaky: 1, proven: 2, advanced: 3 }
const LEVEL_WORD = ['Not started', 'Beginner', 'Intermediate', 'Advanced']

/** Sample detail. Recursion has its own micro-skills; the rest show the three ways a skill gets proven. */
type Detail = { moves: string[]; done: number; foot: [string, string][]; course: string; record: string[]; next: string }
function detailOf(c: SetCard, proof: Proof): Detail {
  const done = proof === 'new' ? 0 : proof === 'progress' || proof === 'shaky' ? 1 : proof === 'proven' ? 2 : 3
  const kin = SET.filter((k) => k.family === c.family)
  const before = kin[Math.max(0, kin.indexOf(c) - 1)]
  if (c.id === 'recursion')
    return {
      moves: ['Find the base case', 'Trace the call stack', 'Turn a loop into recursion'],
      done,
      foot: [['Stands on', 'Arrays'], ['Shaky on', 'Deep stacks'], ['Counts for', '2 goals']],
      course: 'CS 201',
      record: ['Quick check · 9 of 11 · 5 Dec', 'Timed set · 6 of 8 · 3 Dec', 'Board · traced fib(4) · 1 Dec'],
      next: 'Turn a loop into recursion · 12 min',
    }
  return {
    moves: ['Quick check', 'Timed set', c.deep ? 'Mock round' : 'Board check'],
    done,
    foot: [['Stands on', before && before.id !== c.id ? before.name : 'Nothing'], ['Shaky on', done >= 2 ? 'Speed' : 'Not yet'], ['Counts for', c.deep ? 'Deep goal' : '1 goal']],
    course: FAMILIES.find((f) => f.key === c.family)?.name ?? '',
    record: done ? ['Quick check · 7 of 9 · 4 Dec', 'Timed set · 5 of 8 · 2 Dec'] : [],
    next: done >= 3 ? 'Keep it fresh · recall in 9 days' : `${c.deep ? 'Mock round' : 'Board check'} · 10 min`,
  }
}

const art = (c: SetCard) => `/assets/cards/skills/${c.id}.webp`
const chalk = (c: SetCard) => `/assets/cards/chalk/${c.id}.webp`
const bg = (c: SetCard) => `/assets/cards/bg/${c.family}.webp`

const Mark = ({ proof }: { proof: Proof }) => <i className={`kc-mark m-${proof}`} role="img" aria-label={WORD[proof]} />

/** The name plate. It rides in front of the art, so the art can never cover the name. */
function Plate({ c, proof, size }: { c: SetCard; proof: Proof; size: Size }) {
  return (
    <div className={`kc-plate s-${size}`}>
      <b>{c.name}</b>
      {size === 'full' ? (
        <span className="kc-pips" data-tip={LEVEL_WORD[LEVEL[proof]]} aria-label={LEVEL_WORD[LEVEL[proof]]}>
          {[1, 2, 3].map((n) => <i key={n} className={n <= LEVEL[proof] ? 'on' : ''} />)}
        </span>
      ) : (
        <Mark proof={proof} />
      )}
    </div>
  )
}

/** The lower half flows top to bottom, so no part can sit on another. */
function Lower({ d, proof }: { d: Detail; proof: Proof }) {
  return (
    <div className="kc-low">
      <ul className="kc-moves">
        {d.moves.map((m, i) => <li key={m} className={i < d.done ? 'done' : ''}><span className="kc-got" />{m}</li>)}
      </ul>
      <dl className="kc-foot">
        {d.foot.map(([k, v]) => <div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}
      </dl>
      <div className="kc-line"><span>{d.course}</span><span className="kc-set"><Mark proof={proof} /></span></div>
    </div>
  )
}

/** The back: the Board's chalkboard. The same creature in chalk, the record in chalk hand, the next step last. */
function Back({ c, d, proof }: { c: SetCard; d: Detail; proof: Proof }) {
  return (
    <div className={`kc-back p-${proof}`}>
      <img className="kc-back-art" src={chalk(c)} alt="" draggable={false} />
      <b className="kc-back-name">{c.name}</b>
      <span className="kc-back-word">{WORD[proof]}</span>
      <ul className="kc-back-record">
        {d.record.length ? d.record.map((r) => <li key={r}>{r}</li>) : <li className="none">Nothing proven yet</li>}
      </ul>
      <p className="kc-back-next">Next: {d.next}</p>
    </div>
  )
}

type Box = { top: string; left: string; right: string; height: string }
type Look = { win: Box; pop: Box; lift: number }
const b = (top: number, side: number, height: number): Box => ({ top: `${top}%`, left: `${side}%`, right: `${side}%`, height: `${height}%` })

/** Each rung of the ladder has its own build, so the five read apart at a glance, not only by the foil. */
const LOOK: Record<Size, Record<Proof, Look>> = {
  full: {
    new: { win: b(4.5, 4.5, 52), pop: b(6, 6, 48), lift: 2 },
    progress: { win: b(4.5, 4.5, 52), pop: b(8, 9, 44), lift: 14 },
    shaky: { win: b(4.5, 4.5, 52), pop: b(8, 9, 44), lift: 14 },
    proven: { win: b(4.5, 4.5, 52), pop: b(-9, -2, 64), lift: 22 },
    advanced: { win: b(0, 0, 100), pop: b(-13, -7, 72), lift: 30 },
  },
  deck: {
    new: { win: b(5, 5, 74), pop: b(8, 4, 66), lift: 1 },
    progress: { win: b(5, 5, 74), pop: b(10, 9, 60), lift: 6 },
    shaky: { win: b(5, 5, 74), pop: b(10, 9, 60), lift: 6 },
    proven: { win: b(5, 5, 74), pop: b(-8, 0, 86), lift: 10 },
    advanced: { win: b(0, 0, 100), pop: b(-12, -6, 92), lift: 14 },
  },
}

function SkillCard({ c, proof, size, w, still }: { c: SetCard; proof: Proof; size: Size; w: number; still?: boolean }) {
  const foil = !still && (proof === 'proven' || proof === 'advanced')
  const look = LOOK[size][proof]
  const d = detailOf(c, proof)
  return (
    <div className={`kc-hold fam-${c.family} p-${proof} s-${size}`} style={{ '--w': `${w}px` } as CSSProperties}>
      <FoilCard
        image={bg(c)}
        pop={c.art ? (proof === 'new' ? chalk(c) : art(c)) : undefined}
        preset={proof === 'advanced' ? 'gold' : 'shards'}
        foil={foil}
        intensity={proof === 'advanced' ? 0.7 : 0.8}
        edgeSparkle={foil ? 0.6 : 0}
        glare={0.35}
        width={w}
        radius={size === 'full' ? 16 : 10}
        tiltMax={size === 'full' ? 14 : 10}
        idle={size === 'full'}
        popLift={look.lift}
        window={look.win}
        popBox={look.pop}
        over={<Plate c={c} proof={proof} size={size} />}
        back={size === 'full' ? <Back c={c} d={d} proof={proof} /> : undefined}
        alt={`${c.name}, ${WORD[proof]}${size === 'full' ? '. Click to turn over' : ''}`}
      >
        {size === 'full' ? <Lower d={d} proof={proof} /> : null}
      </FoilCard>
    </div>
  )
}

/** The chip: the art alone in a family-rimmed coin, for 24 to 44px places (a trail fan, a row). */
const Chip = ({ c, s }: { c: SetCard; s: number }) => (
  <span className={`kc-chip fam-${c.family}`} style={{ width: s, height: s }}><img src={art(c)} alt="" /></span>
)

/** A believable spread of proof across the set, so the grid shows every rung. */
const spread = (i: number): Proof => (['proven', 'progress', 'new', 'advanced', 'proven', 'shaky', 'new', 'progress'] as Proof[])[i % 8]!

export default function Cards() {
  const ladder: Proof[] = ['new', 'progress', 'shaky', 'proven', 'advanced']
  const [id, setId] = useState('recursion')
  const [proof, setProof] = useState<Proof>('proven')
  const c = (SET.find((k) => k.id === id) ?? SET[0])!
  const pick = (k: SetCard, p: Proof) => { setId(k.id); setProof(p); window.scrollTo({ top: 0, behavior: 'smooth' }) }
  return (
    <div className="cards-v1">
      <div className="app-stage" aria-hidden="true"><Sky /></div>
      <main className="cv-main">
        <section className="cv-hero">
          <SkillCard key={`${c.id}-${proof}`} c={c} proof={proof} size="full" w={340} />
          <p className="cv-cap">Click the card to turn it over</p>
        </section>
        <section className="cv-side">
          <h2>Proof is the rarity</h2>
          <div className="cv-row">
            {ladder.map((p) => (
              <button key={p} type="button" className="cv-pick" aria-pressed={proof === p} onClick={() => setProof(p)}>
                <SkillCard c={c} proof={p} size="deck" w={116} />
                <span>{WORD[p]}</span>
              </button>
            ))}
          </div>
          <h2>One card, every size</h2>
          <div className="cv-row">
            <figure><SkillCard c={c} proof="proven" size="deck" w={116} /><figcaption>Deck</figcaption></figure>
            <figure><SkillCard c={c} proof="proven" size="deck" w={72} /><figcaption>Trail</figcaption></figure>
            <figure><Chip c={c} s={44} /><figcaption>Chip</figcaption></figure>
            <figure><Chip c={c} s={24} /><figcaption>Fan</figcaption></figure>
          </div>
        </section>
      </main>
      <section className="cv-set">
        {FAMILIES.map((f) => {
          const cards = SET.filter((k) => k.family === f.key)
          if (!cards.length) return null
          return (
            <div key={f.key} className={`cv-fam fam-${f.key}`}>
              <h2><i />{f.name}<span>{cards.length}</span></h2>
              <div className="cv-grid">
                {cards.map((k) => {
                  const p = k.art ? spread(SET.indexOf(k)) : 'new'
                  return (
                    <button key={k.id} type="button" className="cv-pick" aria-pressed={k.id === id} onClick={() => k.art && pick(k, p)} disabled={!k.art}>
                      {k.art ? <SkillCard c={k} proof={p} size="deck" w={116} still /> : <span className="cv-wait" aria-label="Art on its way" />}
                      <span>{k.name}</span>
                    </button>
                  )
                })}
              </div>
            </div>
          )
        })}
      </section>
    </div>
  )
}
