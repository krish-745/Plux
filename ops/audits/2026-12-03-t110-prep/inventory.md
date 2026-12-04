# T110 ref inventory

Integration base origin/wbs/6.4-unified-backend at a25d2c3f53f5b73e2b8be684c9fd482cf0d7a693. Branch map at origin/main b1ddc927c2c13072b6216a0a02d8c7608b936125.

| Ref | Ref SHA | Peeled commit SHA | Commits outside base | Patch equivalents | Map |
| --- | --- | --- | ---: | ---: | --- |
| refs/remotes/origin/codex/prd-v2-cross-programme-practice | da17aaff803d127b72676c4cbec216e860785af4 | — | 0 | 0 | Matches (0) |
| refs/remotes/origin/codex/prd-v2-data-reconcile | e3ba1c691d094a1e12b33d14f48f80dde65948a4 | — | 0 | 0 | Matches (0) |
| refs/remotes/origin/codex/prd-v2-delivery-tracker | 021837e78e7d8c62e3a84b6e24611637a0cc8558 | — | 31 | 0 | Matches (31) |
| refs/remotes/origin/codex/prd-v2-eval-stack | 5df5de7a055b9f06e009fb7a1fae4482e738ecb0 | — | 0 | 0 | Matches (0) |
| refs/remotes/origin/codex/prd-v2-learning-loop | 1d3e1a6f6973fd7585f2dc210e58dbb4ef986caa | — | 41 | 0 | Matches (41) |
| refs/remotes/origin/codex/prd-v2-programme-goal-matrix | d8a92a00f03c2201a147e06706da9eedbe974b75 | — | 0 | 0 | Matches (0) |
| refs/remotes/origin/codex/prd-v2-source-intake | 7eed9fa86b723d336620cb0e01ec14f7d33027e5 | — | 7 | 0 | Matches (7) |
| refs/remotes/origin/codex/prd-v2-verified-runtime | 1fb97d765f4fe4f1e4f9370ceebd87d9a9cfaed9 | — | 0 | 0 | Matches (0) |
| refs/remotes/origin/codex/team-ops-branch-discovery | 264177a2aa1d02a28fb506d4e3777b9a53c4bdac | — | 26 | 0 | Matches (26) |

Measured with `git for-each-ref`, `git rev-list --count origin/wbs/6.4-unified-backend..<ref>` and the minus rows of `git cherry origin/wbs/6.4-unified-backend <ref>`. Cherry compares non-merge patches. Zero equivalents does not rule out files carried over by a different patch.

**Product-lead local refs.** The wildcard returned 0 archive tags in this clone. The map and T110 describe separate product-lead refs, including a local source-intake tip distinct from its remote tip. The reported counts below are leads for verification.

| Local-only name | Reported commits | Reported SHA | Proposed home or decision |
| --- | ---: | --- | --- |
| prd-v2-data-quality | 6 | 3cf6e9c0 (object unavailable here) | T104 / T123, wbs/4.2-bank-v38-release |
| prd-v2-source-intake | 6 | Unverified | T124, wbs/3.7-source-intake-reconcile |
| adobe-case-1-restart-test | 1 | Unverified | Product lead supplies tip and tech lead decides port or drop |
| gate-candidate | 1 | Unverified | Product lead supplies tip and tech lead decides port or drop |
| quant-runtime | 1 | Unverified | Product lead supplies tip and tech lead decides port or drop |
| return-checks | 1 | Unverified | Product lead supplies tip and tech lead decides port or drop |
| study-hours | 1 | Unverified | Product lead supplies tip and tech lead decides port or drop |

The branch-map Codex table omits the separate local source-intake row listed in T110. Its old `codex/` names identify historical branches. The five one-commit names are grouped in the map. Do not infer their contents or disposition from the names.
