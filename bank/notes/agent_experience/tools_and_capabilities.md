---
id: note_agent_experience_tools_and_capabilities
title: Describing an Agent's Tools and Capabilities
graph: design
covers:
  - skill: des_tool_and_capability_descriptions
    w: 0.7
  - skill: des_showing_uncertainty
    w: 0.3
sources:
  - title: Google People + AI Guidebook — Mental Models
    url: https://pair.withgoogle.com/guidebook/
    licence: "Google PAIR Guidebook: cited, not quoted"
  - title: Microsoft Guidelines for Human-AI Interaction
    url: https://www.microsoft.com/en-us/haxtoolkit/ai-guidelines/
    licence: "Microsoft HAX Guidelines: cited, not quoted"
---

When someone opens an AI assistant or agent for the first time, they quickly form a mental model of what it can and cannot do. Vague slogans like *"Ask me anything"* invite failed prompts and eroded trust. Good capability descriptions set accurate boundaries right at the point of use.

## 1. Make capabilities concrete and task-anchored

Users do not care which internal APIs an agent calls; they care what tasks they can safely delegate.

- **Show real scope, not marketing.** State what data the agent can read, what actions it can take, and what stays outside its reach (*"Can search your saved invoices and draft replies; cannot issue refunds or read bank statements"*).
- **Use starter examples that mirror actual breadth.** Offering three or four starter prompts teaches both what is supported and how specific a request should be.
- **Keep permissions visible.** If a tool works only inside one folder, workspace, or date range, surface that boundary near the prompt box rather than burying it in settings.

## 2. Distinguish read-only tools from state-changing actions

Users calibrate trust differently when an agent only inspects information versus when it writes, sends, or deletes.

- **Label side effects plainly.** Describe *"Drafts an email for your review"* differently from *"Sends an email to the client"*.
- **State data freshness and limits.** If a search tool reads a weekly snapshot rather than live stock levels, say so in the tool summary so users do not mistake stale results for real-time truth.

## 3. Avoid over-claiming intelligence or certainty

Overstated capability descriptions create brittle expectations: one surprising failure can push users to abandon the tool altogether.

- **Explain failure modes upfront in plain words.** Note when results depend on source coverage or OCR quality.
- **Pair capability limits with next steps.** When a request falls outside the agent's tools, tell the user what they can do instead (*"I cannot edit PDF signatures directly; I can summarise the terms or export a checklist"*).

## Worked example

**Scenario:** A student support assistant can search university course handbooks, check seat availability from a nightly feed (updated at 02:00), and save draft timetable plans, but it cannot submit official course registration or waive prerequisites.

**Weak onboarding copy:** *"Hi! I am your smart academic agent—ask me anything about enrolment and I will take care of it!"*
Why it fails: students assume the agent can register them directly and trust stale seat numbers during live registration rush.

**Strong onboarding copy:**
- *"What I can do: search course handbooks, compare timetable options, and save draft schedules."*
- *"What I cannot do: submit official registration or override prerequisites (use the student portal for final enrolment)."*
- *"Data note: seat counts refresh nightly at 02:00 and may lag during add/drop week."*

## Check yourself

1. Why is *"Ask me anything"* harmful in an agent's empty state?
2. An agent can both read calendar events and send meeting invites. What distinction should its capability summary emphasise?
3. What should an agent show alongside a tool limitation when a user asks for an unsupported action?

### Answers

1. **It creates an over-broad mental model**, causing users to attempt unsupported tasks, hit unexpected failures, and lose trust in supported ones.
2. **Read-only inspection versus external side effects**—users need to know which actions merely read data and which modify or notify others.
3. **A concrete alternative or next step**, explaining what the user can do instead or which partial help the agent *can* provide.
