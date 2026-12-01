---
id: note_agent_experience_showing_uncertainty
title: Showing Uncertainty Without Breaking Trust
graph: design
covers:
  - skill: des_showing_uncertainty
    w: 0.7
  - skill: des_tool_and_capability_descriptions
    w: 0.3
sources:
  - title: Google People + AI Guidebook — Explainability and Trust
    url: https://pair.withgoogle.com/guidebook/
    licence: "Google PAIR Guidebook: cited, not quoted"
  - title: Microsoft Guidelines for Human-AI Interaction — Make Clear Why the System Did What It Did
    url: https://www.microsoft.com/en-us/haxtoolkit/ai-guidelines/
    licence: "Microsoft HAX Guidelines: cited, not quoted"
---

Generative models naturally produce fluent, confident-sounding prose even when evidence is thin, outdated, or missing. Designing for **calibrated trust** means helping users tell at a glance what is verified from tools or sources versus what is an estimate or gap.

## 1. Avoid raw percentages when users need actionable cues

Dumping *"Confidence: 0.63"* on a screen rarely helps someone decide whether to act—people do not know whether `0.63` is good enough for a medical or tax decision.

- **Use meaningful bands or plain explanations.** Pair a clear status (*"Possible match — check dates"*, *"Verified from 2026 policy doc"*) with the reason confidence is lower (*"Only partial invoice lines were legible"*).
- **Separate verified tool outputs from model inference.** Clearly distinguish facts retrieved from a database or document from suggestions the model generated.

## 2. Ground claims in inspectable sources

Trust grows when users can verify an answer quickly without reading an entire manual:

- **Link directly to the supporting snippet, row, or page.** Let users check the exact clause behind a summary.
- **Flag missing or stale data explicitly.** If a tool returned no records or yesterday's snapshot, state *"No matching records found in 2025–2026 logs"* rather than guessing an answer to fill the silence.

## 3. Match uncertainty display to the stakes of the task

- **Low stakes** (brainstorming subject lines, drafting tags): present 2–3 lightweight options so the user picks quickly without clutter.
- **High stakes** (compliance checks, legal summaries, code security fixes): surface caveats prominently, mark unverified claims, and require human verification before export or execution.
- **Avoid false precision:** Never print three decimal places on an estimate built from rough assumptions.

## Worked example

**Scenario:** An internal HR assistant answers a parental-leave question when the user's country policy PDF is from 2024 and two regional exceptions are missing from the index.

**Overconfident answer:** *"You are entitled to exactly 18 weeks of paid leave starting immediately."*

**Calibrated answer:**
- **Direct scope note:** *"Based on the 2024 Global Handbook (two regional addenda are not indexed yet), full-time staff generally qualify for up to 18 weeks."*
- **Inspectable source:** Links directly to *"Global Handbook §4.2 (updated 2024)"*.
- **Actionable next step:** *"Confirm local statutory rules with HR Operations before submitting your leave dates."*

## Check yourself

1. Why is a raw score like *"71% confident"* usually unhelpful on its own?
2. How should an agent treat retrieved tool facts differently from generated guesses?
3. What should an agent do when a search tool returns zero matching records for a factual question?

### Answers

1. **Users lack a benchmark for what 71% means in context**; plain explanations of *why* certainty is limited and what to verify next are far more actionable.
2. **Visibly separate verified source facts (with inspectable citations) from inferred or generated suggestions** so users know what is grounded.
3. **Report the gap honestly** (*"No matching records found"*) and suggest how to broaden the query or verify externally rather than fabricating an answer.
