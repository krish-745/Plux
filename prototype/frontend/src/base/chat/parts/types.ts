// The shapes the chat parts draw from. Pure data: the frontend never calls a model or the network.

/** Where a passage came from, for a citation or a retrieved chunk. */
export type Source = { id: string; n: number; title: string; snippet: string; where: string; kind: DocKind }

export type DocKind = 'pdf' | 'note' | 'slides' | 'page' | 'web'

export type Chunk = { id: string; source: string; where: string; kind: DocKind; excerpt: string; match: 'close' | 'related' | 'loose' }

export type Doc = { id: string; name: string; kind: DocKind; where?: string; missing?: boolean }

export type Memory = { id: string; text: string; from: string; at: number }

export type TodoState = 'pending' | 'running' | 'done' | 'failed' | 'skipped'
export type Todo = { id: string; label: string; state: TodoState; note?: string }

export type Command = { id: string; label: string; icon: string; hint?: string; keys?: string[]; keywords?: string[] }
export type CommandGroup = { id: string; label: string; items: Command[] }

export type ContextItem = { id: string; label: string; kind: 'page' | 'card' | 'note' | 'selection' | 'file'; icon: string }

export type SavedPrompt = { id: string; title: string; text: string; tag?: string }

/** A chat (or a Board: each board is a thread). `group` files it under a heading when the list is grouped; `at` is
 * left out for things that were never talked in (a lesson not opened yet), so no time shows. */
export type ThreadInfo = { id: string; title: string; last: string; at?: number; archived?: boolean; group?: string }

export type FindMessage = { id: string; role: 'user' | 'assistant'; text: string }
