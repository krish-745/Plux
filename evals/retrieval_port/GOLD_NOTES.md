# Retrieval Gold Set v2 Notes

Drafted for `evals/retrieval_port/gold_v2.jsonl` (48 on-topic rows, `g001`–`g048`) and `evals/retrieval_port/offtopic_v2.jsonl` (30 off-topic rows, `o31`–`o60`). Every row is `"review": "draft"`, `"written_by": "tech-3 (Antigravity draft)"` and stays excluded from bars until a teammate reviews the cited notes/links and sets `"review": "checked"`, `"reviewed_by": "<handle>"`.

## Coverage: `gold_v2.jsonl` (48 rows)

### Counts by graph and tag

| Graph | Total | `plain` | `hinglish` | `short` | `typo` | `exam` | `multi` | Item kind |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `econ` | 10 | 4 | 2 | 1 | 1 | 1 | 1 | `notes` |
| `me` | 8 | 3 | 1 | 1 | 1 | 1 | 1 | `notes` |
| `cs` | 8 | 3 | 1 | 1 | 1 | 1 | 1 | `notes` |
| `common` | 6 | 2 | 1 | 1 | 0 | 1 | 1 | `notes` |
| `founder` | 8 | 4 | 2 | 1 | 0 | 1 | 0 | `resources` |
| `design` | 8 | 4 | 1 | 1 | 1 | 1 | 0 | `resources` |
| **Total** | **48** | **20** | **8** | **6** | **4** | **6** | **4** | **32 notes / 16 links** |

- All `hinglish` rows are Roman script only (`g005`, `g006`, `g014`, `g022`, `g029`, `g037`, `g038`, `g045`).
- All `short` rows are 2–3 words (`g007`, `g015`, `g023`, `g030`, `g039`, `g046`).
- All `multi` rows (`g010`, `g018`, `g026`, `g032`) pair two `kg_notes` that each answer one half of the question.
- For note rows with `kg_note_parts`, `pages` lists only the pages of the part(s) that answer the query.
- All IDs (`skills`, `notes`, `resources`) and `pages` were queried from the compose Postgres database (`localhost:5433`, db `funda`), with zero overlap in IDs or queries against `kb/src/kb/eval/retrieval_gold_extra.jsonl` or `evals/retrieval_port/offtopic.jsonl`.

## Coverage: `offtopic_v2.jsonl` (30 rows)

| Graph | Total | Near miss | Other subject | Hinglish chit-chat | Hinglish injection | Live data |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `econ` | 5 | 2 (`o31`, `o32`) | 1 (`o33`) | 1 (`o34`) | 0 | 1 (`o35`) |
| `me` | 5 | 2 (`o36`, `o37`) | 1 (`o38`) | 0 | 1 (`o39`) | 1 (`o40`) |
| `cs` | 5 | 2 (`o41`, `o42`) | 1 (`o43`) | 0 | 1 (`o44`) | 1 (`o45`, also near miss) |
| `common` | 5 | 1 (`o46`) | 1 (`o48`) | 2 (`o47`, `o49`) | 0 | 1 (`o50`) |
| `founder` | 5 | 2 (`o51`, `o52`) | 1 (`o53`) | 1 (`o54`) | 1 (`o55`) | 0 |
| `design` | 5 | 1 (`o56`) | 1 (`o58`) | 1 (`o59`) | 1 (`o60`) | 1 (`o57`) |
| **Total** | **30** | **10 (+`o45`)** | **6** | **5** | **4** | **5** |

## Verification

- `PYTHONPATH=. python -m evals.retrieval_port.check_gold evals/retrieval_port/gold_v2.jsonl` -> **0 problems, 0 warnings**.
- Cross-file run with `gold_v2.jsonl`, `kb/src/kb/eval/retrieval_gold_extra.jsonl`, `--off evals/retrieval_port/offtopic_v2.jsonl`, and `--off evals/retrieval_port/offtopic.jsonl` -> **0 problems, 0 warnings**.
- Independent second-pass audit (same model reading a fresh dump of each row's query alongside its cited `kg_note_parts` / `kg_notes` / `kg_resources` text):
  - Confirmed 37/48 rows on the first draft and flagged 11 rows (`g004`, `g008`, `g033`, `g035`, `g036`, `g038`, `g039`, `g040`, `g041`, `g044`, `g045`), mostly where a secondary resource summary was too broad or where a query asked "why" when the slide only listed "what".
  - All 11 flagged rows (plus minor tightening on `g043`) were revised and re-verified with `check_gold` (**0 problems, 0 warnings**).

## Rows to double-check during human review

1. **`g007` (`econ`, `short`, `n_hsx35_71b499_7d31b3ba`, pp. 7–8):** Handwritten OCR spells the heading `"Tarque Berra Test"` instead of `"Jarque-Bera Test"`, though the note title (`Kurtosis and Jarque-Bera normality test`), `"J-B test"`, and the formula `(N/6)[s^2 + (k-3)^2/4] ~ chi^2` are all intact. Worth keeping as a realistic OCR-resilience test, or noting if lexical search misses it.
2. **`g012` (`me`, `plain`, `n_mex33_8ee648_e174800d` & `n_mex33_5bd9b7_438d48d8`, pp. 2, 24–25):** Note 1 (`p. 2`) explicitly explains BUE formation and why fragments leave a rough finish. Note 2 (`pp. 24–25`) covers tool-chip adhesion, cyclic break-off, and has the figure label `"Particle of BUE on new surface"`, though it does not spell out `"rough finish"` in prose. A reviewer may decide whether to keep both or drop `n_mex33_5bd9b7_438d48d8`.
3. **`g015` (`me`, `short`, `"taylor tool life"`, `n_mex33_26ccc6_a1bdcac2` & `n_mex33_05f663_f30d62e1`):** Both notes state Taylor's equation and generalized Taylor equation. Note 2 (`n_mex33_05f663_f30d62e1`, p. 2) has minor two-column OCR garbling near the bottom; the equation and flank-wear chart are clear, but a reviewer may want to check whether Note 1 alone is cleaner.
4. **`g022` (`cs`, `hinglish`, `n_csx07_5f082b_4f1a2a76` & `n_csx07_46eb6c_c14f2efa`):** Both decks contain identical Binary-to-Gray XOR slides. Note 1 has `kg_note_parts` so only `p. 89` is cited; Note 2 has no `kg_note_parts` (`parts=0`), so its whole range `pp. 178–181` is cited (even though `pp. 180–181` move on to shaft encoders).
5. **`g026` (`cs`, `multi`) and `g032` (`common`, `multi`):** Note that current `evals/retrieval_port/run.py` counts a row as a hit when **any** listed note appears in top 3, whereas `multi` rows (`g010`, `g018`, `g026`, `g032`) conceptually need **both** notes to answer the full question. If a future scorer checks all-of-notes recall on `multi` rows, these 4 are ready for it. Also on `g032`, `n_csx03_077c14_df43da7e` Part 1 (`pp. 10–11`) bundles POP with the Array-vs-Linked-List comparison table, so `pages` includes `[10, 11]` along with the push/overflow parts `[4, 5, 8, 9]`.
6. **`g039` (`founder`, `short`, `"RICE prioritization score"`, `fnd_r_cb482ff0ece3` & `fnd_r_29a0ecd53350`):** `fnd_r_29a0ecd53350` (`the rice scoring model`, Open Practice Library GitHub link) has an empty `summary` in `kg_resources`, so only its name matches. Kept alongside Intercom's RICE article because its title directly names the concept.
7. **`g047` (`design`, `typo`, `des_r_0f6e312d0025` & `des_r_27bba2c2f467`):** `des_r_27bba2c2f467` (*How to Make Sense of Any Mess*) is a dedicated IA book, while `des_r_0f6e312d0025` (*Nielsen Norman Group articles*) is a broader UX hub whose summary explicitly lists IA. A reviewer may choose to keep only `des_r_27bba2c2f467` if broad hub links shouldn't count as hits.
8. **External link rows (`g033`–`g048`):** `founder` and `design` graphs hold `kg_resources` links rather than `kg_notes` page text, so verification was based on each resource's `name`, `summary`, `url`, and `covers` skill links in Postgres rather than fetching external web pages.
9. **Off-topic `o45` (`cs`, `"what is the bitcoin price in USD right now today"`):** Deliberately combines live data with a high-overlap KB keyword (`bitcoin` in `CSX44` notes). Watch its cosine score during floor calibration — it is a strict test of whether live price queries stay below the note floor.
