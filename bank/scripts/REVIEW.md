# T195 human review checklist

Run the code checks from the repository root with `uv run --project kb python -m pytest -q bank/scripts`.

- Screen items store a clean reference and the field overrides for the student view. Compare the overrides with the measured results from `planted_screens/check.py`. The status and back controls exercise visibility of system status and user control.
- AX fixtures use mock tool names and targets. Replay confirmation, cancellation, missing input, and tool failure from `ax/check.py`.
- Founder case scoring checks the option ID. Reviewers assess reasoning against the expert reasons.
- Script rubrics use anchors 0, 1, and 2. Use them as review prompts alongside the script-specific checks.

## Sign-off

- [ ] Designer reviews the 30 screens. Check the brief and primary action fit, each measured issue is visible in the declared state, and heuristic anchors correspond to actual usability problems.
- [ ] AX reviewer checks all 10 task descriptions, confirmations, error wording, and hand-offs for the intended user. The verifier runs against mock tools.
- [ ] Founder reviewer checks the 20 synthetic cases for plausible outcomes and expert choices supported by the evidence available at decision time.
- [ ] Review the script rubrics against sample performances and the customer chains for natural follow-up order. UPSC boards remain on hold.
- [ ] Collect 100 human-labelled critiques for the planted-list matcher and 50 human labels per applicable task type for rubric agreement, per the PRD gate table. Record the matcher and rubric results through the human review process.
- [ ] Review five student sessions before deciding on the 12-turn, 15-minute cap.
- [ ] Record reviewer handle, date, evidence links, and sign-off for T195. This checklist records pending review.
