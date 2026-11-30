/** Dev-only "Demo data / Worst case" switch for break-ui (`?dev` only). It swaps the fixture at the data boundary by
 *  setting `?data=` and reloading, since the stores seed once. Plain chrome, not part of the design under test. */
import { devData, type DevData } from './worst'

const OPTS: [DevData, string][] = [['demo', 'Demo'], ['worst', 'Worst case'], ['empty', 'Empty'], ['one', 'One']]

export default function DataToggle() {
  if (typeof location === 'undefined' || !new URLSearchParams(location.search).has('dev')) return null
  const now = devData()
  function pick(d: DevData) {
    const u = new URL(location.href)
    if (d === 'demo') u.searchParams.delete('data')
    else u.searchParams.set('data', d)
    location.href = u.toString()
    location.reload()
  }
  return (
    <nav className="fa-data-toggle" aria-label="Test data">
      {OPTS.map(([d, l]) => (
        <button key={d} type="button" aria-pressed={now === d} onClick={() => pick(d)}>
          {l}
        </button>
      ))}
    </nav>
  )
}
