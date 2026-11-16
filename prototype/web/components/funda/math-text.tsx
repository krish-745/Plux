"use client"

import * as React from "react"
import katex from "katex"
import "katex/dist/katex.min.css"

// Questions in the graph write maths between dollar signs ($T(n) = 2T(n/2) + n$), but a dollar sign is also money
// ("A (5 kg, $30), B (20 kg, $100)"). A segment is drawn as maths only when it looks like maths: it has a TeX
// command, a sub- or superscript, a brace or an equals sign, or it is a short variable name. Everything else stays
// text, exactly as written. KaTeX is bundled with the app (no CDN, PS section 5) and runs with trust off.

const SEGMENT = /\$\$([^$]+)\$\$|\$([^$\n]+)\$/g
const MATHY = /[\\^_{}=<>]|^\s*[A-Za-z][A-Za-z0-9']{0,2}\s*$/

function looksLikeMath(s: string) {
  return MATHY.test(s) && !/^\d+(\.\d+)?[),.;\s]/.test(s)
}

function render(tex: string, display: boolean) {
  try {
    return katex.renderToString(tex, { throwOnError: false, displayMode: display, trust: false, strict: "ignore" })
  } catch {
    return null
  }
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
      if (!looksLikeMath(tex)) continue
      const html = render(tex, display)
      if (html === null) continue
      if (m.index! > last) out.push(s.slice(last, m.index))
      out.push(<span key={k++} className={display ? "my-2 block overflow-x-auto" : undefined} dangerouslySetInnerHTML={{ __html: html }} />)
      last = m.index! + m[0].length
    }
    if (last < s.length) out.push(s.slice(last))
    return out
  }, [text])
  return <span className={className}>{parts}</span>
}
