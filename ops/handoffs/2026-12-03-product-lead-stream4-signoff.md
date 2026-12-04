# Stream 4 sign-off, 3 Dec (product lead, standing in for tech-1 under D007)

- **Signed: bank v51 is the stream-4 release on the base.** It is `wbs/4.5-bank-v51` @ `ed284d0d` (bank_sha `1a7c2c38`), a fast-forward of base `9deb8a30`. Every gate is green, and trust is 11,787 with 0 lost. The 158 IDs that clash with tech-1's v34 line take v51's version; the pairs are in DATA's T104 keyed diff. The merge itself still waits for the tech lead's yes at a window, because `prototype/api/db.py`, the bank startup, is stream 6.
- **Signed: the graph semantics the eval sets use (T197).** The card/unit projection and topic membership come from the pinned seed. A null edge status stays null. A `proposed` edge must be hedged.
- **Conditional: the T190 learning-loop drafts.** Only drafts that pass the code checks may ship, and only as practice, never as proof, and only after people review them. The 40 drafts flagged "fix" and the pending locator audits stay out.
- **Not signed:** T199's rule and minor rows, because none has `verified_by`. G-EDGE and G-TAG are human labels, not sign-offs.
