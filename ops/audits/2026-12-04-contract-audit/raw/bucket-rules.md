# Route bucket rules (first rule that fires wins; applied to all 174 operations in raw/routes.tsv)
Inputs: map.tsv routes (R-ID -> routes), screens.tsv + map.tsv screens column (screen -> R-IDs -> routes), openapi tags.
1. admin-only: path starts /api/admin, or contains /admin/, or any openapi tag contains "admin". Wins over R-ID/screen; the R-IDs are kept in `rids`.
2. user-facing (has R-ID): the route appears in map.tsv `routes` for any R-ID.
3. user-facing (screen): the route is reachable from a screen through that screen's R-IDs (screens.tsv rids or map.tsv screens).
4. internal: path matches health|healthz|debug|docs|openapi|redoc|metrics|ops|proxy (as first segment or /api/<seg>), or tag is health/debug/ops/proxy/internal.
5. unmapped-live (still bucket "user", rule text says so): no R-ID, no screen, but the path (with {params} as wildcards) appears in prototype/api/tests, tests, evals, scripts or frontend/src. Rule text separates "referenced by frontend" from "tests/scripts only" (the latter is weaker evidence of user use).
6. dead: none of the above (no R-ID, no screen, no test/frontend/script reference).
Caveat: reference grep is a text match on the full path; routes built by string concatenation or tested through a prefix would show as dead falsely, so treat "dead" as candidates to confirm.
