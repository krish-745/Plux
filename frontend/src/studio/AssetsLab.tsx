'use client'
/**
 * #studio/assets: every devault drift asset the app ships (public/assets/ascii/index.json, written by
 * tools/ascii-assets), each on the material it sits on in the app, with where it is used, its weight and whether it is
 * drawn from the provisional icon set. The house wind is stated once at the top; the mark is shown at its real size.
 * Reads only our own index file; the app never calls devault.
 */
import { useEffect, useState } from 'react'
import Drift, { BackDrift } from '@/base/Drift'
import Logo from '@/base/Logo'
import { cx } from '@/base/cx'
import './assets-lab.css'

type Asset = { id: string; kind: 'still' | 'loop'; w: number; use: string; input: string; draft: boolean; sizes: Record<string, number>; over: string[] }

/** Where each asset is wired, by id. Anything missing here is built but not used yet. */
const WHERE: Record<string, string> = {
  'mark-word-drift': 'Top bar, top left (the braced word, nearly always)',
  'mark-drift': 'Top bar, top left (the lockup, before an avatar mounts)',
  'card-back-drift-loop': "Plan: the unlock slot's card back, on hover or focus",
  'pack-drift': 'The pack: the glow behind it',
  'today-drift-wordmark': 'Onboarding: behind the card',
  'empty-drift-route': 'Changes, when nothing has moved',
  'empty-drift-spark': 'You: What I’ve noticed, when empty',
  'empty-drift-clock': 'Today: nothing else fits the minutes'
}

const kb = (n: number) => `${(n / 1024).toFixed(n < 10240 ? 1 : 0)} KB`

export default function AssetsLab() {
  const [list, setList] = useState<Asset[] | null>(null)
  useEffect(() => {
    let live = true
    fetch('/assets/ascii/index.json')
      .then((r) => r.json())
      .then((j: { assets: Asset[] }) => live && setList(j.assets))
      .catch(() => live && setList([]))
    return () => {
      live = false
    }
  }, [])

  const used = list?.filter((a) => WHERE[a.id]) ?? []
  const spare = list?.filter((a) => !WHERE[a.id]) ?? []
  const total = used.reduce((s, a) => s + (a.sizes[`${a.id}.mp4`] ?? a.sizes[`${a.id}.webp`] ?? 0), 0)

  return (
    <section className="al">
      <p className="st-note">
        One wind: every asset drifts the same way at the same strength (devault Drift, detail 110, amount 40, distance 45,
        shimmer 40, trailing left at 180°). The top-left mark is the one exception and trails right, leading the page.
        Loops play only on screen in a visible tab and show a still under reduced motion. Rerun the set with{' '}
        <code>pnpm assets:ascii all</code>.
      </p>

      <h3 className="al-h">The mark, real size</h3>
      <div className="al-mark">
        <Logo live variant="braced" />
        <Logo live variant="lockup" />
      </div>

      <h3 className="al-h">
        In the app <small>{list ? `${used.length} assets, ${kb(total)} for the main files` : 'Loading'}</small>
      </h3>
      <div className="al-grid">
        {used.map((a) => (
          <Tile key={a.id} a={a} />
        ))}
      </div>

      {spare.length > 0 && (
        <>
          <h3 className="al-h">
            Built, not used yet <small>kept for the next surface that needs them</small>
          </h3>
          <div className="al-grid">
            {spare.map((a) => (
              <Tile key={a.id} a={a} />
            ))}
          </div>
        </>
      )}
    </section>
  )
}

function Tile({ a }: { a: Asset }) {
  const main = a.sizes[`${a.id}.mp4`] ?? a.sizes[`${a.id}.webp`] ?? 0
  const back = a.id === 'card-back-drift-loop'
  return (
    <figure className={cx('al-tile', { draft: a.draft, back })} tabIndex={back ? 0 : undefined}>
      <div className="al-well">
        {back ? <BackDrift className="al-back" /> : <Drift id={a.id} loop={a.kind === 'loop'} className="al-art" />}
        {a.draft && <span className="al-badge">Provisional icon</span>}
      </div>
      <figcaption>
        <b>{a.id}</b>
        <span>{WHERE[a.id] ?? a.use}</span>
        <small>
          {a.kind === 'loop' ? 'Loop' : 'Still'} · {kb(main)}
          {back && ' · hover to play'}
          {a.over.length > 0 && ' · over budget'}
        </small>
      </figcaption>
    </figure>
  )
}
