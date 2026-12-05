---
id: T311
type: task
owner: product-lead
status: open
stream: 1
approver: product-lead
links: []
assigned_by: tech-3
updated: 2026-12-06
---
# T311: Notifications close on their own

**Seen:** toasts stay on screen until closed by hand.

**Cause (v2-final c60151c8):** toasts come from `@ui-sdk/react/toast`, re-exported in `frontend/src/base/glass/glass-toast.tsx`. No close timer was found in our code or that package.

**Done when:**
- A toast closes after about 4 seconds; one with an action (Undo) stays longer.
- Hovering pauses the timer, and reduced motion is respected.
- A test covers it.
