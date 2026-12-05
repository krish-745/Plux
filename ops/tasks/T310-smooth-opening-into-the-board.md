---
id: T310
type: task
owner: product-lead
status: open
stream: 1
approver: product-lead
links: []
assigned_by: tech-3
updated: 2026-12-06
---
# T310: Smooth opening into the Board

**Seen:** Start on Today or Plan cuts hard to `/mvp#board/<topic>`.

**Cause (v2-final c60151c8):** the Board is still the old `/mvp` page. The kept-places list (`frontend/scripts/gen-kept.mjs`) covers only the five places, so the Board mounts fresh each time and gets no smooth change of place.

**Done when:**
- Going to the Board uses the same change of place as the other places, with no blank frame.
- Coming back from the Board doesn't reload the place you left.
