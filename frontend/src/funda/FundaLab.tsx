'use client'
import { useState } from 'react'
import { EXPRESSIONS, type ExpressionId } from '@/bot/expressions'
import { POSES, SEQUENCE, type StateId } from '@/bot/states'
import { t } from '@/i18n'
import FundaAvatar from './FundaAvatar'
import { TONES } from './ink'
import { CUT } from './register'

const KEPT = SEQUENCE.filter((id) => !CUT.has(id))

const SURFACES: Record<string, string> = {
  Paper: 'var(--color-off-white)',
  Dark: 'var(--color-black)',
  Iris: 'var(--gradient-iris)',
  Abyss: 'var(--gradient-abyss)'
}

const on = (yes: boolean) => (yes ? 'on' : undefined)

export default function FundaLab() {
  const [state, setState] = useState<StateId>('idle')
  const [playing, setPlaying] = useState(false)
  const [expression, setExpression] = useState<ExpressionId>('neutre')
  const [tone, setTone] = useState('Ink')
  const [follow, setFollow] = useState(true)
  const [surface, setSurface] = useState('Paper')
  /** Thumbnails sit on paper tiles, so paper-toned avatars show there in ink. */
  const thumb = tone === 'Paper' ? 'Ink' : tone

  function pickSurface(id: string) {
    setSurface(id)
    if (id === 'Dark') setTone('Paper')
    else if (tone === 'Paper') setTone('Ink')
  }

  const [reduced] = useState(() => window.matchMedia('(prefers-reduced-motion: reduce)').matches)
  const frozenAt = reduced ? POSES.idle : undefined

  function pickState(id: StateId) {
    setPlaying(false)
    setState(id)
  }

  function pickExpression(id: ExpressionId) {
    setPlaying(false)
    setState('idle')
    setExpression(id)
  }

  return (
    <main className="lab">
      <section className="stage">
        <div className="surface" style={{ background: SURFACES[surface] }}>
          <FundaAvatar state={state} onStateChange={setState} size={340} expression={expression} tone={tone} playing={playing} follow={follow} frozenAt={frozenAt} />
        </div>
        <p className="now">{t(`states.${state}`)}</p>
        <div className="actions">
          <button className={on(playing)} onClick={() => setPlaying(!playing)}>
            Play all
          </button>
          <button className={on(follow)} onClick={() => setFollow(!follow)}>
            Follow pointer
          </button>
        </div>
        <div className="actions">
          {Object.keys(TONES).map((id) => (
            <button key={id} className={on(tone === id)} onClick={() => setTone(id)}>
              {id}
            </button>
          ))}
        </div>
        <div className="actions">
          {Object.keys(SURFACES).map((id) => (
            <button key={id} className={on(surface === id)} onClick={() => pickSurface(id)}>
              {id}
            </button>
          ))}
        </div>
      </section>

      <section className="boards">
        <h2>States</h2>
        <div className="grid">
          {KEPT.map((id) => (
            <button key={id} className={['tile', on(!playing && state === id)].filter(Boolean).join(' ')} onClick={() => pickState(id)}>
              <FundaAvatar state={id} size={92} frozenAt={POSES[id]} tone={thumb} />
              <span>{t(`states.${id}`)}</span>
            </button>
          ))}
        </div>

        <h2>Expressions</h2>
        <div className="grid">
          {EXPRESSIONS.map((e) => (
            <button key={e.id} className={['tile', on(!playing && state === 'idle' && expression === e.id)].filter(Boolean).join(' ')} onClick={() => pickExpression(e.id)}>
              <FundaAvatar state="idle" size={92} frozenAt={POSES.idle} expression={e.id} tone={thumb} />
              <span>{t(`expressions.${e.id}`)}</span>
            </button>
          ))}
        </div>
      </section>
    </main>
  )
}
