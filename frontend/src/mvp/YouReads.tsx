/**
 * You → Your proof: two small reads (R-033, R-127), each drawn as one dot per time it happened.
 * Before there is enough, the read says how much more it needs, and offers the way to get it.
 */
import { useMemo, type CSSProperties } from 'react'
import { cx } from '@/base/cx'
import { SHOW_AFTER, sampleReads, soloRate, sureAndRight } from './reads'
import './you-more.css'

export default function YouReads() {
  const { judgments, attempts } = useMemo(() => sampleReads(), [])
  const sr = sureAndRight(judgments)
  const solo = soloRate(attempts)
  return (
    <div className="ym-reads" data-req="R-033 R-127">
      <figure className="ym-read" aria-label={sr.shown ? `Sure and right: ${sr.right} of ${sr.of}` : `Sure and right: ${sr.toGo} more taps to go`}>
        <figcaption>Sure and right</figcaption>
        {sr.shown ? (
          <b className="ym-num">
            {sr.right}
            <span> of {sr.of}</span>
          </b>
        ) : (
          <b className="ym-num is-wait">
            {sr.of}
            <span> of {SHOW_AFTER} taps</span>
          </b>
        )}
        <Dots
          cells={Array.from({ length: Math.max(sr.of, SHOW_AFTER) }, (_, i) => {
            const j = judgments[i]
            return !j ? 'slot' : !sr.shown ? 'seen' : j.right ? 'yes' : 'miss'
          })}
        />
        <p>{sr.shown ? 'Times you tapped “got it” and the check agreed.' : `${sr.toGo} more “got it” taps and this shows.`}</p>
      </figure>

      <figure className="ym-read" aria-label={solo.shown ? `Solved alone: ${solo.alone} of ${solo.of}` : 'Solved alone: shows after a practice with hints'}>
        <figcaption>Solved alone</figcaption>
        {solo.shown ? (
          <>
            <b className="ym-num">
              {solo.alone}
              <span> of {solo.of}</span>
            </b>
            <Dots cells={attempts.map((a) => (a.hinted ? 'hint' : a.right ? 'yes' : 'miss'))} />
            <p>From your last practice. Hints are free; this counts the ones you skipped.</p>
          </>
        ) : (
          <>
            <b className="ym-num is-wait">
              0<span> yet</span>
            </b>
            <Dots cells={Array.from({ length: 10 }, () => 'slot')} />
            <p>
              Shows after a practice with hints. <a href="#arena/practice/trees">Practise trees</a>
            </p>
          </>
        )}
      </figure>
    </div>
  )
}

type Cell = 'yes' | 'miss' | 'hint' | 'seen' | 'slot'
/** One dot per event, filled in once on arrival like a scan (after the storage card in the lead's Marked library). */
function Dots({ cells }: { cells: Cell[] }) {
  return (
    <span className="ym-dots" aria-hidden="true" style={{ '--cols': Math.min(15, Math.ceil(cells.length / 2)) } as CSSProperties}>
      {cells.map((c, i) => (
        <i key={i} className={cx('ym-dot', c)} style={{ '--i': i } as CSSProperties} />
      ))}
    </span>
  )
}
