---
id: note_agent_experience_confirm_and_undo
title: Confirm and Undo in Agent Workflows
graph: design
covers:
  - skill: des_confirm_and_undo
    w: 0.7
  - skill: des_failure_and_hand_off
    w: 0.3
sources:
  - title: Microsoft Guidelines for Human-AI Interaction — Support Efficient Correction and Dismissal
    url: https://www.microsoft.com/en-us/haxtoolkit/ai-guidelines/
    licence: "Microsoft HAX Guidelines: cited, not quoted"
  - title: Google People + AI Guidebook — Errors and Graceful Failure
    url: https://pair.withgoogle.com/guidebook/
    licence: "Google PAIR Guidebook: cited, not quoted"
---

Agents often interpret ambiguous natural language and chain several tool calls together. Because intent inference is probabilistic, interfaces need safety controls matched to the **reversibility** and **blast radius** of each action.

## 1. Match the control to the cost of being wrong

Putting a modal dialog in front of every trivial step causes confirmation fatigue; users start clicking *Confirm* on autopilot. Reserve friction for real risk:

- **Low-risk, reversible actions** (archiving a note, tagging a task, sorting a view): act immediately and provide a prominent **Undo** control rather than blocking with a popup.
- **High-impact or irreversible actions** (sending an external email, charging a card, deleting shared records, running bulk edits): require explicit **pre-action confirmation** with clear parameters.
- **Ambiguous scope:** When a prompt like *"Clean up old drafts"* could match 4 or 400 items, preview the exact count and affected items before running.

## 2. Design confirmations people actually read

A confirmation that asks *"Are you sure you want to proceed?"* trains blind clicking. Make the review concrete:

- **Name the objects, count, and target:** *"Send invoice #408 ($1,250) to billing@velari.example?"*
- **Highlight side effects and irreversibility:** Note clearly if an action cannot be undone once sent.
- **Offer edit and cancel paths:** Let users tweak a single field (such as recipient or date) without retyping the entire request.

## 3. Keep undo discoverable across views

Undo fails when it disappears as soon as the page updates or scrolls:

- **Keep undo reachable where the user lands.** If an agent moves items to another folder or navigates to a summary view, persist the undo control there for the full recovery window.
- **Make partial undo honest.** When a multi-step action completed three changes and only two are reversible, state plainly which changes were rolled back and which still need manual action.

## Worked example

**Scenario:** A user tells a workspace agent: *"Cancel my duplicate client appointments this week and email everyone."*

**Weak design:** The agent immediately deletes three calendar events and sends three cancellation emails, then shows *"Done!"* with no detail.

**Strong design:**
1. **Pause before external side effects:** Show a preview card listing the three candidate events, attendee emails, and draft cancellation note.
2. **Specific confirmation:** *"Cancel 3 meetings and send emails to 4 attendees?"* with individual checkboxes so the user can uncheck one legitimate meeting.
3. **Reversible fallback for local edits:** If the user instead asks only to *"Hide tentative holds from my view"*, apply it immediately with a persistent *"Restored hidden holds — Undo"* banner.

## Check yourself

1. Why does asking *"Are you sure?"* before every minor agent action reduce safety instead of increasing it?
2. What three details should a high-stakes confirmation card display?
3. When should an interface prefer *act + Undo* over a pre-action modal confirmation?

### Answers

1. **Confirmation fatigue**—when trivial actions trigger popups, users click through reflexively without reading high-risk prompts.
2. **The specific affected objects/items, the count or scope, and any irreversible external side effects** (plus an easy way to edit or cancel).
3. **When the action is easily reversible and low-risk** (such as archiving, tagging, or hiding local items), where an immediate action with visible Undo preserves momentum safely.
