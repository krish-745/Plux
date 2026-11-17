"use client"

import * as React from "react"
import katex from "katex"
import "katex/dist/katex.min.css"

// Questions in the graph write maths between dollar signs ($T(n) = 2T(n/2) + n$), and a dollar sign is also money
// ("A (5 kg, $30), B (20 kg, $100)"). Pandoc's rule tells them apart: an opening $ has no space after it, a closing
// $ has no space before it and no digit after it. Checked on all 15,380 question, option, answer and solution texts
// (16 Nov): 15,266 segments, every currency text left alone, 3 bad TeX segments, which stay as written. KaTeX is
// bundled with the app (no CDN, PS section 5) and runs with trust off.

const SEGMENT = /\$\$([^$]+)\$\$|\$(?![\s$])([^$\n]*?[^\s$\\])\$(?!\d)/g

function render(tex: string, display: boolean) {
  try {
    return katex.renderToString(tex, { throwOnError: true, displayMode: display, trust: false, strict: "ignore" })
  } catch {
    return null
  }
}

// Graph text is light markdown: **bold** shows as bold, never as stray asterisks (R5's past-paper screenshot).
function bold(s: string, key: number): React.ReactNode[] {
  const out: React.ReactNode[] = []
  let last = 0
  let i = 0
  for (const m of s.matchAll(/\*\*([^*\n]+?)\*\*/g)) {
    if (m.index! > last) out.push(s.slice(last, m.index))
    out.push(<strong key={`${key}b${i++}`}>{m[1]}</strong>)
    last = m.index! + m[0].length
  }
  if (last < s.length) out.push(s.slice(last))
  return out
}

export function MathText({ text, className }: { text: string | null | undefined; className?: string }) {
  const parts = React.useMemo(() => {
    const out: React.ReactNode[] = []
    const s = text ?? ""
    let last = 0
    let k = 0
    for (const m of s.matchAll(SEGMENT)) {
      const tex = m[1] ?? m[2]
      const display = m[1] !== undefined
      const html = render(tex, display)
      if (html === null) continue
      if (m.index! > last) out.push(...bold(s.slice(last, m.index), k++))
      out.push(<span key={k++} className={display ? "my-2 block overflow-x-auto" : undefined} dangerouslySetInnerHTML={{ __html: html }} />)
      last = m.index! + m[0].length
    }
    if (last < s.length) out.push(...bold(s.slice(last), k++))
    return out
  }, [text])
  return <span className={className}>{parts}</span>
}
