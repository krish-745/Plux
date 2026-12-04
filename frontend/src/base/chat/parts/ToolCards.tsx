'use client'
/*
 * The chat parts that arrive as Plux's tool calls, by tool name, beside cards.tsx's own cards:
 *   search_notes  what Plux read to answer (RetrievalGroup): reading while there's no result, then the passages
 *   plan          Plux's plan for the answer (TodoList), its steps in the args
 * Each draws its own box, so ToolGroup leaves a run of them bare (tool-names.ts).
 */
import type { ToolCallMessagePartProps } from '@assistant-ui/react'
import { RetrievalGroup } from './Retrieval'
import { TodoList } from './Todo'
import type { Chunk, Todo } from './types'

type Card<A, R = unknown> = ToolCallMessagePartProps<A, R>

function SearchNotesCard({ result, isError, status }: Card<{ query?: string }, { chunks?: Chunk[] }> & { isError?: boolean }) {
  const failed = !!isError || status?.type === 'incomplete'
  return <RetrievalGroup chunks={result?.chunks ?? []} state={failed ? 'error' : result === undefined ? 'reading' : 'done'} />
}

function PlanCard({ args }: Card<{ title?: string; items?: Todo[] }>) {
  return <TodoList items={args.items ?? []} title={args.title} />
}

export const PART_CARDS = { search_notes: SearchNotesCard, plan: PlanCard }
