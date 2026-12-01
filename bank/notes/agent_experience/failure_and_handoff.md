---
id: note_agent_experience_failure_and_handoff
title: Failure and Hand-off to a Person
graph: design
covers:
  - skill: des_failure_and_hand_off
    w: 0.7
  - skill: des_error_identification
    w: 0.3
sources:
  - title: Google People + AI Guidebook — Errors and Graceful Failure
    url: https://pair.withgoogle.com/guidebook/
    licence: "Google PAIR Guidebook: cited, not quoted"
  - title: Microsoft Guidelines for Human-AI Interaction — Graceful Failure and Intervention
    url: https://www.microsoft.com/en-us/haxtoolkit/ai-guidelines/
    licence: "Microsoft HAX Guidelines: cited, not quoted"
---

Even well-tuned agents encounter missing permissions, ambiguous rules, tool timeouts, and requests that require human judgement. Good agent design treats failure and human escalation as first-class flows rather than dead ends.

## 1. Fail honestly and preserve the user's work

Never mask a partial tool failure behind generic prose or silently drop what the user already provided:

- **State what failed and what succeeded.** Instead of *"Something went wrong"*, report *"Could not reach the shipping tracker (timed out); your order draft is still saved."*
- **Separate system errors from user input issues.** If a failure came from a missing permission or expired token, give a direct path to fix it rather than blaming the prompt.
- **Allow interruption mid-run.** If a multi-step agent task is heading down the wrong path, provide a clear **Stop** control so users do not have to wait for ten wrong tool calls to finish.

## 2. Know when to hand off to a person

Certain triggers should route straight to human support or expert review rather than looping in automated chat:

- **Repeated failure:** After two failed attempts or circular clarifications on the same problem, offer escalation automatically.
- **High-stakes exceptions:** Policy overrides, safety concerns, billing disputes, or distressed users need human accountability.
- **Explicit user request:** Never hide the *"Talk to a person"* option behind three mandatory rounds of automated troubleshooting.

## 3. Hand off full context—never make users repeat themselves

The most frustrating hand-off drops a user into a blank support queue where an agent asks *"How can I help you today?"*

- **Pass a structured summary.** Transfer the user's original goal, key identifiers, steps already tried, and exact error state—with the user's consent or clear visibility of what is shared.
- **Set realistic expectations.** Show queue availability, expected reply time, or an alternative channel (such as email callback) if live staff are offline.

## Worked example

**Scenario:** A banking assistant tries twice to dispute a duplicate card charge, hits a missing fraud-flag check that requires staff review, and needs to escalate.

**Poor hand-off:** *"I cannot help with that. Please call customer support."* (No context saved, no phone hours, forces the user to re-explain everything.)

**Strong hand-off:**
1. **Honest status:** *"I verified that charge #8821 ($64.00) appears twice, but duplicate-charge disputes require a specialist review."*
2. **Pre-filled context package:** *"Ready to transfer with: account ending 4419, transaction #8821, and your two check steps."*
3. **Clear path and timing:** *"Connect to live specialist (estimated wait: 3 min)"* or *"Request callback tomorrow morning"* if outside support hours.

## Check yourself

1. What are three signals that an agent should escalate to a human instead of trying another automated reply?
2. Why should a hand-off include a structured summary of steps already attempted?
3. What should an agent display if a human specialist is unavailable at the moment of escalation?

### Answers

1. **Repeated failed attempts, high-stakes or policy-exception requests (safety, billing disputes, distress), or an explicit user request to speak to a person.**
2. **So the user does not have to repeat their problem**, and the human specialist can pick up immediately from known facts and prior diagnostics.
3. **Honest availability and an asynchronous fallback** (such as expected wait/hours, ticket creation, or callback scheduling) while preserving the context summary.
