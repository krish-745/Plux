/** The tool names that are our own cards (cards.tsx). Any other tool name is a plain tool call (ToolCall). */
export const TOOL_CARD_NAMES: ReadonlySet<string> = new Set(['ask', 'calls', 'steps', 'progress', 'summary', 'did', 'search_notes', 'plan'])
