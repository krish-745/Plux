'use client'
/**
 * Cards v2: the whole card system on one page, built from the design system's parts (src/base/cards).
 * One collectible (the skill card), the things to do (task cards, paper, a frame per kind), the reward (a sealed Plux pack that
 * tears open). Each has art of its own, so no icon means two things.
 * Sample data, except in strict live mode (the demo build): there the page shows the student's own cards from
 * GET /model and their packs from GET /packs (LiveCards below), in the same layout.
 */
import { useEffect, useState } from 'react'
import Sky from '@/base/Sky'
import { Pack, PackLayers, PROOFS, PROOF_WORD, SkillCard, TaskCard, skill, topicFamily, type Course, type Proof, type Task, type Tier } from '@/base/cards'
import { get, liveOr, sid, strictLive } from '@/api/client'
import LoadError from '@/api/LoadError'
import { GROUP_WORD, leadCard, setCards, stateWord, type OwnCard, type RawModelTopic, type RawPack, type SetGroup } from './live'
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

export default function Cards() {
  return strictLive() ? <LiveCards /> : <SampleCards />
}

/** The student's own cards: the lead one large, the next few to pick from, then every card by group, then their packs. */
function LiveCards() {
  const [data, setData] = useState<{ cards: SetGroup[]; loose: OwnCard[]; packs: RawPack[] } | null>(null)
  const [pick, setPick] = useState<string | null>(null)
  const [courses, setCourses] = useState<Course[] | null>(null)
  useEffect(() => {
    const base = `/api/students/${sid()}`
    void Promise.all([
      liveOr(() => get<{ topics?: RawModelTopic[] }>(`${base}/model`), { topics: [] }, 'model'),
      liveOr(() => get<{ packs?: RawPack[] }>(`${base}/packs`), { packs: [] }, 'packs'),
    ]).then(([m, p]) => setData({ ...setCards(m.data.topics), packs: p.data.packs ?? [] }))
    /* the week's sessions name their courses: a card-less topic's subject field; a failure keeps the class-card look.
       Fetched on its own: /plan/days can take 13 s after an API restart, and the cards must not wait for it. */
    void get<{ days?: { sessions?: { t: string; card?: string; course?: string | null; course_code?: string | null }[] }[] }>(`${base}/plan/days`)
      .catch(() => null)
      .then((wk) => setCourses((wk?.days ?? []).flatMap((d) => (d.sessions ?? []).filter((x) => x.course || x.course_code).map((x) => ({ code: x.course_code, name: x.course, feeds: [x.t, ...(x.card ? [x.card] : [])] })))))
  }, [])
  const cards = data?.cards ?? []
  const hero = cards.find((c) => c.id === pick) ?? (leadCard(cards) as SetGroup | undefined)
  const loose = data?.loose ?? []
  const row = cards.filter((c) => c.group !== 'other').slice(0, 7)
  const proven = cards.filter((c) => c.proof === 'proven' || c.proof === 'advanced').length
  const groups = (['goal', 'outside', 'other'] as const).map((g) => ({ g, list: cards.filter((c) => c.group === g) })).filter((x) => x.list.length)
  return (
    <div className="cards-v2">
      <LoadError what="your cards" />
      <div className="app-stage" aria-hidden="true"><Sky /></div>
      {!data && <p className="c2-cap" role="status">Loading your cards</p>}
      {data && <>
        <section className="c2-top">
          <div className="c2-hero">
            {hero ? <>
              <SkillCard key={hero.id} c={hero.card} proof={hero.proof} w={320} detail={hero.detail} />
              <p className="c2-cap">{hero.group === 'outside' ? 'Outside your courses. ' : ''}Click the card to turn it over</p>
            </> : <p className="c2-cap">No cards yet. They come with your first plan.</p>}
          </div>
          <div>
            <h2>Your skill cards <span>{proven} of {cards.length} proven{row.length < cards.length ? ` · ${row.length} for your goal here, every card below` : ''}</span></h2>
            {row.length > 0 && <div className="c2-row">
              {row.map((c, i) => (
                <button key={`${c.id}-${i}`} type="button" className="c2-pick" aria-pressed={hero?.id === c.id} onClick={() => setPick(c.id)}>
                  <SkillCard c={c.card} proof={c.proof} size="deck" w={104} still={hero?.id !== c.id} detail={c.detail} />
                  <span>{stateWord(c, PROOF_WORD[c.proof])}</span>
                </button>
              ))}
            </div>}
            <p className="c2-note">A card is proven by a check, never by saying so. Its creature belongs to this skill alone.</p>
          </div>
        </section>

        {groups.map(({ g, list }) => (
          <section key={g} className="c2-sec">
            <h2>{GROUP_WORD[g]} <span>{list.length} {list.length === 1 ? 'card' : 'cards'}</span></h2>
            <div className="c2-deck">
              {list.map((c, i) => (
                <div key={`${c.id}-${i}`} className="c2-own">
                  <SkillCard c={c.card} proof={c.proof} size="deck" w={200} still detail={c.detail} />
                  <span><b>{c.topics.length === 1 && c.topics[0]!.t !== c.t ? c.topics[0]!.t : c.t}</b>{stateWord(c, PROOF_WORD[c.proof])}{c.topics.length > 1 ? ` · ${c.topics.length} topics` : ''}{g === 'outside' ? ' · outside your courses' : ''}</span>
                </div>
              ))}
            </div>
          </section>
        ))}

        {loose.length > 0 && (
          <section className="c2-sec">
            <h2>{cards.length ? 'Not on a card yet' : 'Your topics'} <span>{loose.length} {loose.length === 1 ? 'topic' : 'topics'} from your courses that no skill card covers yet, as class cards. Each still counts toward your plan.</span></h2>
            <div className="c2-deck c2-tasks">
              {loose.map((c, i) => (
                <div key={`${c.id}-${i}`} className="c2-own">
                  <TaskCard t={{ kind: 'recap', title: c.t, family: topicFamily({ topic: c.id, name: c.t }, courses) }} size="deck" w={160} still />
                  <span>{stateWord(c, PROOF_WORD[c.proof])}{c.group === 'goal' ? ' · for your goal' : ''}</span>
                </div>
              ))}
            </div>
          </section>
        )}

        {hero && data.packs.length > 0 && (
          <section className="c2-sec">
            <h2>Packs <span>charge on proof-days; drag across the top to tear a ready one open</span></h2>
            <div className="c2-packs">
              {data.packs.map((p) => <Pack key={p.tier} tier={p.tier} done={p.have ?? 0} need={p.need ?? 1} card={hero.card} proof={hero.proof} h={220} />)}
            </div>
          </section>
        )}
      </>}
      <PackLayers />
    </div>
  )
}

function SampleCards() {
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
    </div>
  )
}
