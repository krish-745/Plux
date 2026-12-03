"use client"

import * as React from "react"

import { MathText } from "@/components/funda/math-text"
import { cn } from "@/lib/utils"

// Question, stem, solution and past-paper text is light markdown from the graph: pipe tables, "- " lists, **bold**
// and $maths$. Render those as a table, a list and bold (no markdown library: three shapes cover what the graph
// holds). Anything else stays as written, line breaks kept. Every cell and line still goes through MathText.

type Block = { kind: "table"; rows: string[][] } | { kind: "list"; items: string[] } | { kind: "text"; text: string }

const SEP = /^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$/

function cells(line: string): string[] {
  return line.trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map((c) => c.trim())
}

export function blocks(text: string): Block[] {
  const lines = text.replace(/\r\n/g, "\n").split("\n")
  const out: Block[] = []
  let i = 0
  const pushText = (t: string) => {
    const last = out[out.length - 1]
    if (last?.kind === "text") last.text += "\n" + t
    else out.push({ kind: "text", text: t })
  }
  while (i < lines.length) {
    const l = lines[i]
    if (l.trim().startsWith("|") && i + 1 < lines.length && SEP.test(lines[i + 1])) {
      const rows = [cells(l)]
      i += 2
      while (i < lines.length && lines[i].trim().startsWith("|")) rows.push(cells(lines[i++]))
      out.push({ kind: "table", rows })
      continue
    }
    if (/^\s*[-*]\s+/.test(l) && !/^\s*\*\*/.test(l)) {
      const items: string[] = []
      while (i < lines.length && /^\s*[-*]\s+/.test(lines[i]) && !/^\s*\*\*/.test(lines[i])) items.push(lines[i++].replace(/^\s*[-*]\s+/, ""))
      out.push({ kind: "list", items })
      continue
    }
    pushText(l)
    i++
  }
  return out
}

export function RichText({ text, className }: { text: string | null | undefined; className?: string }) {
  const bs = React.useMemo(() => blocks(text ?? ""), [text])
  if (bs.length === 1 && bs[0].kind === "text") return <MathText text={bs[0].text} className={cn("whitespace-pre-line", className)} />
  return (
    <span className={cn("flex flex-col gap-2", className)}>
      {bs.map((b, k) =>
        b.kind === "table" ? (
          <span key={k} className="block max-w-full overflow-x-auto rounded-md border">
            <table className="w-full border-collapse text-sm">
              <thead className="bg-muted">
                <tr>{b.rows[0].map((c, j) => <th key={j} className="px-2 py-1 text-left font-medium"><MathText text={c} /></th>)}</tr>
              </thead>
              <tbody>
                {b.rows.slice(1).map((r, ri) => (
                  <tr key={ri} className="border-t">
                    {r.map((c, j) => <td key={j} className="px-2 py-1 align-top"><MathText text={c} /></td>)}
                  </tr>
                ))}
              </tbody>
            </table>
          </span>
        ) : b.kind === "list" ? (
          <ul key={k} className="list-disc pl-5">
            {b.items.map((it, j) => <li key={j}><MathText text={it} /></li>)}
          </ul>
        ) : (
          b.text.trim() && <MathText key={k} text={b.text.trim()} className="block whitespace-pre-line" />
        ),
      )}
    </span>
  )
}
