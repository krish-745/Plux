"use client"

import * as React from "react"
import { FileTextIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { MathText } from "@/components/funda/math-text"
import { SourceChips } from "@/components/funda/source-chip"
import { ErrorState } from "@/components/funda/states"
import type { Source } from "@/lib/api"
import { SOURCE_COPY as C } from "@/lib/source-copy"
import { useApi } from "@/lib/use-api"

type PastQ = { item_id: string; text: string; format: string | null; sources: Source[] }
type PastOut = { topic: string; topic_name: string; questions: PastQ[] }

function Panel({ sid, topic }: { sid: string; topic: string }) {
  const { data, error, reload } = useApi<PastOut>(`topics/${topic}/past-papers?student_id=${sid}&limit=6`)
  if (error) return <ErrorState error={error} onRetry={reload} />
  if (!data) return <p className="text-sm text-muted-foreground">{C.pastPapersLoading}</p>
  if (!data.questions.length) return <p className="text-sm text-muted-foreground">{C.pastPapersNone}</p>
  return (
    <div className="flex flex-col gap-3">
      <p className="text-sm text-muted-foreground">{C.pastPapersIntro}</p>
      <ol className="flex flex-col gap-2">
        {data.questions.map((q) => (
          <li key={q.item_id}>
            <Card size="sm">
              <CardContent className="flex flex-col gap-2">
                <SourceChips sources={q.sources} />
                <MathText text={q.text} className="block text-sm whitespace-pre-line" />
              </CardContent>
            </Card>
          </li>
        ))}
      </ol>
    </div>
  )
}

/** The topic page's "Past papers on this topic": a button that opens a list, each question with its exam and year. */
export function PastPapers({ sid, topic }: { sid: string; topic: string }) {
  const [open, setOpen] = React.useState(false)
  return (
    <section className="flex flex-col gap-3" aria-label={C.pastPapers}>
      <Button variant="outline" size="sm" className="self-start" aria-expanded={open} onClick={() => setOpen((o) => !o)}>
        <FileTextIcon data-icon="inline-start" />
        {open ? C.hidePastPapers : C.pastPapers}
      </Button>
      {open && <Panel sid={sid} topic={topic} />}
    </section>
  )
}
