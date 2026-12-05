/**
 * The saved scenes, drawn again from their own id (R-179): the same drawing the student saved, not a stock one.
 * Ported from /wires round 3; styled by the system's `.an-scene svg` rules, so only the timeline's bars are local.
 * `play` restarts the drawing (each line draws itself in, node by node).
 */
import type { CSSProperties } from 'react'
import type { SceneId } from './data'

const k = (n: number) => ({ '--k': n }) as CSSProperties

function Node({ x, y, v, n = 0, hot }: { x: number; y: number; v: string; n?: number; hot?: boolean }) {
  return (
    <g className="nbr-node" style={k(n)}>
      <circle cx={x} cy={y} r={14} className={hot ? 'is-hot' : undefined} />
      <text x={x} y={y}>{v}</text>
    </g>
  )
}
const Edge = ({ d, n = 0 }: { d: string; n?: number }) => <path className="nbr-edge" d={d} pathLength={1} style={k(n)} />

export function SceneArt({ id, play }: { id: SceneId; play: number }) {
  if (id === 'rr-q4') {
    const runs: [string, number, number][] = [['A', 0, 4], ['B', 4, 7], ['C', 7, 11], ['A', 11, 12], ['C', 12, 16]]
    return (
      <svg key={play} viewBox="0 0 340 120" role="img" aria-label="Round robin timeline, quantum 4" style={{ width: 340, height: 120 }}>
        {['A', 'B', 'C'].map((j, r) => <text key={j} x={12} y={26 + r * 30}>{j}</text>)}
        {runs.map(([j, s, e], i) => (
          <rect key={i} className="nbr-run" style={k(i)} x={30 + s * 18} y={16 + 'ABC'.indexOf(j) * 30} width={(e - s) * 18 - 2} height={20} rx={5} />
        ))}
        {[0, 4, 8, 12, 16].map((t) => <text key={t} x={30 + t * 18} y={110} className="nbr-tick">{t}</text>)}
      </svg>
    )
  }
  if (id === 'avl-ll') {
    return (
      <svg key={play} viewBox="0 0 300 140" role="img" aria-label="Left-left chain 8, 5, 3, balance +2 at 8">
        <Edge d="M150 24 L104 70" /><Edge d="M104 70 L64 114" n={1} />
        <Node x={150} y={24} v="8" hot /><Node x={104} y={70} v="5" n={1} /><Node x={64} y={114} v="3" n={2} />
        <text x={210} y={28} className="nbr-tick">balance +2</text>
      </svg>
    )
  }
  return (
    <svg key={play} viewBox="0 0 300 140" role="img" aria-label="Search tree with 8 at the root">
      <Edge d="M150 22 L96 66" /><Edge d="M150 22 L208 66" /><Edge d="M96 66 L62 112" n={1} /><Edge d="M96 66 L130 112" n={1} />
      <Node x={150} y={22} v="8" /><Node x={96} y={66} v="5" n={1} /><Node x={208} y={66} v="10" n={1} /><Node x={62} y={112} v="3" n={2} /><Node x={130} y={112} v="7" n={2} />
    </svg>
  )
}
