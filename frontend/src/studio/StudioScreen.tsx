'use client'
/**
 * The Studio: where design gets reviewed and tried, apart from the product's own screens.
 * #studio is the index, #studio/system the design system, #studio/lab the experiments, #studio/cards the card art,
 * #studio/plan the views PRD v2 still needs. The avatar lab stays its own route (/lab).
 */
import { useEffect, useState } from 'react'
import Face from '@/base/Face'
import Logo from '@/base/Logo'
import { MOODS, type MoodId } from '@/base/moods'
import { LOGO_VARIANTS, type LogoVariant } from '@/base/logoStore'
import { cx } from '@/base/cx'
import CardsReview from '@/mvp/CardsReview'
import SkillCard from '@/base/SkillCard'
import { persona, type Proof, type Skill } from '@/base/journey'
import HoloCard from '@/mvp/holo/HoloCard'
import { holoOf, openSkill } from '@/mvp/holo/skill'
import { openPack } from '@/mvp/holo/Pack'
import { PLACES, STATUS_UPDATED } from './plan'
import { STUDIO_SUBS } from './subs'
import SystemLab from './SystemLab'
import DirectionLab from './DirectionLab'
import AssetsLab from './AssetsLab'

const LABS = [
  { href: '#studio/system', title: 'Design system', note: 'Tokens and ui-sdk parts in our look, with live tweaks' },
  { href: '#studio/plan', title: 'Frontend checklist', note: 'Every page and feature: drawn yet, and wired yet' },
  { href: '#studio/lab', title: 'Experiments', note: 'The holo card and pack, logo variants, avatar moods' },
  { href: '#studio/cards', title: 'Cards', note: 'Every card face and back, all 29 drawings' },
  { href: '/lab', title: 'Avatar lab', note: 'The engine: shapes, faces, tones, frozen frames' },
  { href: '#lessons', title: 'Lessons', note: 'The Board’s stock scenes and the player' },
  { href: '?dev#today', title: 'Dials', note: 'DialKit on any screen: add ?dev to the URL' }
]


export default function StudioScreen() {
  const sub = location.hash.split('/')[1] ?? ''
  return (
    <main className={cx('studio', { wide: sub === 'cards' || sub === 'system' || sub === 'direction' || sub === 'assets' })}>
      <header className="st-head">
        <Logo variant="full" height={30} />
        <nav className="st-tabs" aria-label="Studio">
          {STUDIO_SUBS.map((s) => (
            <a key={s.id} href={`#studio${s.id ? `/${s.id}` : ''}`} className={cx({ on: sub === s.id })} aria-current={sub === s.id ? 'page' : undefined}>
              {s.label}
            </a>
          ))}
        </nav>
      </header>
      {sub === '' && <Labs />}
      {sub === 'plan' && <Plan />}
      {sub === 'system' && <SystemLab />}
      {sub === 'direction' && <DirectionLab />}
      {sub === 'lab' && <Experiments />}
      {sub === 'cards' && <CardsReview />}
      {sub === 'assets' && <AssetsLab />}
    </main>
  )
}

function Labs() {
  return (
    <>
      <h1>Studio</h1>
      <p className="st-lede">Labs for trying things before they reach a screen.</p>
      <div className="st-labs">
        {LABS.map((l) => (
          <a key={l.title} className="st-lab" href={l.href}>
            <b>{l.title}</b>
            <small>{l.note}</small>
          </a>
        ))}
      </div>
    </>
  )
}

function Plan() {
  const all = PLACES.flatMap((p) => p.views)
  const n = (f: (v: (typeof all)[number]) => boolean) => all.filter(f).length
  return (
    <>
      <h1>Frontend checklist</h1>
      <p className="st-lede">
        {all.length} features across {PLACES.length} places. Drawn: {n((v) => v.design === 'done')}, partly: {n((v) => v.design === 'partial')}, not yet:{' '}
        {n((v) => v.design === 'todo')}. Wired to a real backend: {n((v) => v.wiring === 'wired')}. Updated {STATUS_UPDATED}; open a feature for its brief.
      </p>
      <div className="st-plan">
        {PLACES.map((p) => (
          <section key={p.id} className="st-place">
            <h2>
              {p.label} {p.isNew && <span className="st-chip new">New</span>} <small>checked {p.checked}</small>
            </h2>
            <ul>
              {p.views.map((v) => (
                <li key={v.id}>
                  <a href={`#todo/${v.id}`}>
                    <i className={`rs-dot ${({ Exists: 'ok', Partial: 'part', Missing: 'miss' } as Record<string, string>)[v.status.split(' ')[0]!] ?? 'else'}`} aria-hidden="true" />
                    <span>{v.name}</span>
                    <small>{v.wiring === 'unchecked' ? '' : v.wiring}</small>
                  </a>
                </li>
              ))}
            </ul>
          </section>
        ))}
      </div>
    </>
  )
}

const VARIANTS = LOGO_VARIANTS.filter((v) => v !== 'auto') as Exclude<LogoVariant, 'auto'>[]
const NAMES: Record<string, string> = { word: 'Word', braced: 'Braced word', lockup: 'Mascot and word', full: 'Mascot and braced word', mascot: 'Mascot' }

function Experiments() {
  const [live, setLive] = useState(0)
  const [play, setPlay] = useState(false)
  useEffect(() => {
    if (!play) return
    const id = setInterval(() => setLive((i) => (i + 1) % VARIANTS.length), 1400)
    return () => clearInterval(id)
  }, [play])
  return (
    <>
      <h1>Experiments</h1>
      <Holo />

      <section className="st-exp">
        <h2>Logo variants</h2>
        <p className="st-note">On a screen the logo picks itself: the braced word while an avatar is visible, mascot and word otherwise. Force one from DialKit (Surfaces → Logo).</p>
        <div className="st-live">
          <Logo variant={VARIANTS[live]} height={44} />
          <div className="st-live-ctl">
            {VARIANTS.map((v, i) => (
              <button key={v} className={cx('pill small', { accent: live === i })} onClick={() => (setPlay(false), setLive(i))}>
                {NAMES[v]}
              </button>
            ))}
            <button className="pill small" onClick={() => setPlay((p) => !p)}>
              {play ? 'Stop' : 'Cycle'}
            </button>
          </div>
        </div>
        <div className="st-grid">
          {VARIANTS.map((v) => (
            <figure key={v}>
              <Logo variant={v} height={30} />
              <figcaption>{NAMES[v]}</figcaption>
            </figure>
          ))}
        </div>
      </section>

      <section className="st-exp">
        <h2>Avatar moods</h2>
        <p className="st-note">Every mood the screens can ask for, at 72px. Engine detail lives in the avatar lab.</p>
        <div className="st-grid moods">
          {(Object.keys(MOODS) as MoodId[]).map((m) => (
            <figure key={m}>
              <Face mood={m} size={72} />
              <figcaption>{m}</figcaption>
            </figure>
          ))}
        </div>
      </section>

    </>
  )
}

const PROOFS: Proof[] = ['proven', 'practising', 'fading', 'new']
const PROOF_NAME: Record<Proof, string> = { proven: 'Proven', practising: 'Practising', fading: 'Fading', new: 'New', claimed: 'Claimed' }

/** one real card per proof state, so every foil can be judged side by side */
function cardsByProof() {
  const all = persona().branches.flatMap((b) => b.skills)
  return PROOFS.map((p) => all.find((s) => s.proof === p)).filter((s): s is Skill => !!s)
}

function Holo() {
  const cards = cardsByProof()
  const proven = cards.find((c) => c.proof === 'proven') ?? cards[0]
  return (
    <section className="st-exp">
      <h2>Holo card and pack</h2>
      <p className="st-note">Move the pointer over a card to turn it in the light. Open one to see it fly out and turn over; the pack is the moment a card turns Proven.</p>
      <div className="st-holo">
        {cards.map((s) => (
          <figure key={s.id}>
            <HoloCard className="st-holo-card" active {...holoOf(s)}>
              <SkillCard skill={s} />
            </HoloCard>
            <figcaption>
              {PROOF_NAME[s.proof]} · {s.t}
            </figcaption>
            <button className="pill small" onClick={(e) => openSkill(e.currentTarget.closest('figure')!.querySelector('.st-holo-card')!, s)}>
              Open
            </button>
          </figure>
        ))}
      </div>
      {proven && (
        <div className="st-live-ctl st-holo-ctl">
          <button className="pill accent" onClick={(e) => openPack(proven, { home: e.currentTarget })}>
            Prove {proven.t}: open a pack
          </button>
          <a className="pill small" href="#dev/holo">
            Bare holo page
          </a>
        </div>
      )}
    </section>
  )
}
