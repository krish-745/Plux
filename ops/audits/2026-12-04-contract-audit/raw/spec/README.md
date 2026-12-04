# Feature contract feed
`python docs/architecture/feature-feed/gen.py --base <sha>` regenerates `docs/architecture/feature-contract-feed.md`.
By default, routes come from `prototype.api.main` with `LLM_MODE=fake` set before import.
Use `--routes FILE.tsv` to skip the app import and supply route data directly.
The route TSV has `METHOD`, `PATH`, `tags`, and `opId` columns separated by tabs.
Inputs include the four ordered registers in `docs/prd_v2/05*.md`.
`map.tsv` holds each R-ID's area, status, routes, schema, screens, owner, and note.
`screens.tsv` holds screen ids, source files, titles, API use, and mapped R-IDs.
Pass `--check` to validate register coverage, route status, and screen mapping links.
`--register-dir`, `--map`, `--screens`, and `--output` support isolated fixtures; output order is stable and has no timestamp.
