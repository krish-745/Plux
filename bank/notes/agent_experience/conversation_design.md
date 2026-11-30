---
id: note_agent_experience_conversation_design
title: Conversation Design — Choosing Chat vs. Structured Controls
graph: design
covers:
  - skill: des_conversation_design
    w: 0.7
  - skill: des_tool_and_capability_descriptions
    w: 0.3
sources:
  - title: Google People + AI Guidebook — User Needs and Defining Success
    url: https://pair.withgoogle.com/guidebook/
    licence: "Google PAIR Guidebook: cited, not quoted"
  - title: Microsoft Guidelines for Human-AI Interaction — Contextually Relevant Information
    url: https://www.microsoft.com/en-us/haxtoolkit/ai-guidelines/
    licence: "Microsoft HAX Guidelines: cited, not quoted"
---

Natural language is great for open-ended goals, messy constraints, and follow-up questions—but typing everything as a multi-turn chat is slow when a simple button, date picker, or table would finish the job in two clicks. Strong conversation design blends prose with structured UI controls.

## 1. Know when chat helps—and when structured controls win

- **Use free-text chat** when intent is nuanced or exploratory (*"Help me narrow down three elective courses that avoid morning labs"*).
- **Use structured controls inside or alongside chat** when choices are finite or exact formatting matters: date pickers, dropdowns, toggle chips, multi-select checkboxes, and editable parameter cards.
- **Avoid "20 questions" interviews in prose.** Asking five sequential text questions for name, date, currency, priority, and file attachment wastes turns; a compact inline form captures all five at once.

## 2. Keep turns crisp, scannable, and cooperative

Long walls of conversational prose slow down decision-making:

- **Lead with the answer or proposed next step**, then offer optional detail or follow-up chips.
- **Ask one focused clarification when needed**, offering concrete clickable options (*"Did you mean Q3 2025 or Q3 2026?"*) instead of vague open questions.
- **Reflect context without repeating everything.** Acknowledge changes briefly (*"Updated currency to EUR — here is the revised quote"*) rather than re-explaining the whole workflow every turn.

## 3. Support non-linear edits without restarting

Real users change their minds mid-conversation:

- **Let people edit earlier constraints directly** (for example, clicking a summary chip to change *"3 guests"* to *"4 guests"*) without retyping the whole prompt.
- **Preserve state across turns** so correcting one detail updates only the affected result.

## Worked example

**Scenario:** A booking assistant helps a team reserve a workshop room with capacity, projector requirement, date, and start/end time.

**Pure-chat anti-pattern:** Six back-and-forth text turns: *"What date?" → "Tuesday" → "Which Tuesday?" → "What time?" → "How many people?" → "Do you need a projector?"*

**Hybrid conversation design:**
1. User types freely: *"Find a room for ~12 people next Tuesday afternoon with a projector."*
2. Agent extracts the constraints into a compact **editable filter bar** (`Date: Tue 8 Dec`, `Time: 13:00–17:00`, `Capacity: 12+`, `Projector: On`) and shows **3 matching room cards** with direct **Reserve** buttons.
3. If the user clicks `13:00–17:00` to change it to `14:00–16:00`, the room list updates immediately without another prose round-trip.

## Check yourself

1. When should an agent render an inline form or chips instead of asking sequential text questions?
2. Why are clickable disambiguation chips better than *"Could you clarify what you meant?"*?
3. What frustrates users most when they change one constraint (such as date or quantity) mid-conversation?

### Answers

1. **Whenever inputs are finite, structured, or exact** (dates, counts, filters, file selection), where structured controls prevent typos and multi-turn tedium.
2. **They lower typing effort and show valid options directly**, helping users resolve ambiguity in a single tap.
3. **Being forced to restart or retype the whole prompt** instead of editing that single constraint directly while preserving the rest of the state.
