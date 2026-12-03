# B-1.10 packet | Source intake

Ref `origin/codex/prd-v2-source-intake`, tip `7eed9fa86b723d336620cb0e01ec14f7d33027e5`. Base `a25d2c3f`. 7 commits outside base, 0 patch equivalents.

## What is in it

The branch changes `docs/sources/deep-goals/source-map.yaml` and adds `coverage.md`, four short notes under `docs/sources/deep-goals/learn/`, and `scripts/archive-intake.py`. The script inventories a local archive and samples PDF text with `pdftotext` while looking up Git-pinned catalogs. The seven paths include no committed PDF.

## What is on the base

The source map, `check_map.py` and related seed references already exist. The coverage report, four notes and intake script are absent. The unified SHA-256, licence and date registry remains T124 work.

## What to keep

After a B-1.10 decision, have tech-3 reconcile map and coverage on `wbs/3.7-source-intake-reconcile`. Keep the notes only after rights and provenance review. Consider the script as an offline inventory helper after checking its pinned inputs and restricting it to approved local samples. The separate local source-intake tip is unverified here. Compare it before settling the port.

## Risk and decision

The sampler uses old catalog assumptions, including a reference to quarantined T041 history. Its samples and checksums are insufficient for rights and privacy clearance. Keep raw material outside Git and UPSC, GATE and NIOS exams link-only under PRD v2 10b. Ask the tech lead to record the selective T124 port in DECISIONS §6 after B-1.7. Tech-3 hands tech-1 only the approved manifest.

Evidence: `scripts/archive-intake.py:29`, `:47`, `:133`, `:155`, `scan.md`, PLAN B-1.10, T124, PRD v2 10b D7/P11.
