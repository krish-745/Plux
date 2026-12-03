"use client"

import Link from "next/link"
import { ArrowRightIcon } from "lucide-react"

import { Badge } from "@/components/ui/badge"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { COPY } from "@/lib/copy"
import type { ReadyNext } from "@/lib/api"
import { useApi } from "@/lib/use-api"

// S2: topics whose every prerequisite is proven or likely known. The engine decides; this only shows them.
export function ReadyNextGroup({ sid, limit = 6 }: { sid: string; limit?: number }) {
  const { data } = useApi<ReadyNext>(`students/${sid}/ready-next`)
  if (!data) return null
  const rows = data.topics.slice(0, limit)
  return (
    <Card size="sm" aria-labelledby="ready-h">
      <CardHeader>
        <CardTitle id="ready-h" className="text-base">
          {data.title}
        </CardTitle>
        <CardDescription>{rows.length ? data.note : data.empty}</CardDescription>
      </CardHeader>
      {rows.length > 0 && (
        <CardContent>
          <ul className="flex flex-wrap gap-2">
            {rows.map((t) => (
              <li key={t.topic}>
                <Badge variant={t.in_week ? "secondary" : "outline"} className="h-auto py-1 whitespace-normal">
                  {t.in_week ? (
                    <Link href={`/s/${sid}/practise/${t.topic}`} className="inline-flex items-center gap-1">
                      {t.name}
                      <ArrowRightIcon className="size-3" aria-label={COPY.ready.start} />
                    </Link>
                  ) : (
                    t.name
                  )}
                </Badge>
              </li>
            ))}
          </ul>
          {data.total > rows.length && (
            <p className="num mt-2 text-xs text-muted-foreground">and {data.total - rows.length} more</p>
          )}
        </CardContent>
      )}
    </Card>
  )
}
