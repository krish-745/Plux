'use client'
/**
 * The Studio: where design gets reviewed and tried, apart from the product's own screens.
 * #studio is the index, #studio/plan the views PRD v2 still needs, #studio/lab the experiments,
 * #studio/cards the card art. The avatar lab stays its own route (/lab).
 */
import { useEffect, useState } from 'react'
import Face from '@/base/Face'
import Logo from '@/base/Logo'
import { MOODS, type MoodId } from '@/base/moods'
import { LOGO_VARIANTS, type LogoVariant } from '@/base/logoStore'
import { cx } from '@/base/cx'
import CardsReview from '@/mvp/CardsReview'
import { PLACES } from './plan'

const LABS = [
  { href: '#studio/plan', title: 'Design plan', note: 'Every view PRD v2 needs, with what each is missing' },
  { href: '#studio/lab', title: 'Experiments', note: 'Logo variants, avatar moods, the holo card' },
  { href: '#studio/cards', title: 'Cards', note: 'Every card face and back, all 29 drawings' },
  { href: '/lab', title: 'Avatar lab', note: 'The engine: shapes, faces, tones, frozen frames' },
  { href: '#lessons', title: 'Lessons', note: 'The Board’s stock scenes and the player' },
  { href: '?dev#today', title: 'Dials', note: 'DialKit on any screen: add ?dev to the URL' }
]

const SUBS = [
  { id: '', label: 'Labs' },
  { id: 'plan', label: 'Design plan' },
  { id: 'lab', label: 'Experiments' },
  { id: 'cards', label: 'Cards' }
]

export default function StudioScreen() {
  const sub = location.hash.split('/')[1] ?? ''
  return (
    <main className={cx('studio', { wide: sub === 'cards' })}>
      <header className="st-head">
        <Logo variant="full" height={30} />
        <nav className="st-tabs" aria-label="Studio">
          {SUBS.map((s) => (
            <a key={s.id} href={`#studio${s.id ? `/${s.id}` : ''}`} className={cx({ on: sub === s.id })} aria-current={sub === s.id ? 'page' : undefined}>
              {s.label}
            </a>
          ))}
        </nav>
      </header>
      {sub === '' && <Labs />}
      {sub === 'plan' && <Plan />}
      {sub === 'lab' && <Experiments />}
      {sub === 'cards' && <CardsReview />}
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
  const total = PLACES.reduce((n, p) => n + p.views.length, 0)
  const missing = PLACES.reduce((n, p) => n + p.views.filter((v) => v.status.startsWith('Missing')).length, 0)
  return (
    <>
      <h1>Design plan</h1>
      <p className="st-lede">
        {total} views across {PLACES.length} places, {missing} not started. Open one for its brief.
      </p>
      <div className="st-plan">
        {PLACES.map((p) => (
          <section key={p.id} className="st-place">
            <h2>
              {p.label} {p.isNew && <span className="st-chip new">New</span>}
            </h2>
            <ul>
              {p.views.map((v) => (
                <li key={v.id}>
                  <a href={`#todo/${v.id}`}>
                    <i className={`rs-dot ${({ Exists: 'ok', Partial: 'part', Missing: 'miss' } as Record<string, string>)[v.status.split(' ')[0]!] ?? 'else'}`} aria-hidden="true" />
                    <span>{v.name}</span>
                    <small>{v.pri}</small>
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

      <section className="st-exp">
        <h2>Holo card and pack</h2>
        <p className="st-note">
          Built on <code>wbs/1.3-holo-card</code> (foil, depth on hover, the pack you tear open), not merged into this prototype yet. It lands here once it is.
        </p>
      </section>
    </>
  )
}
