# qnum family report

| Family | Items | MCQ / numeric | Easy / medium / hard | MCQ A / B / C / D |
| --- | ---: | ---: | ---: | ---: |
| sequences | 60 | 45 / 15 | 20 / 20 / 20 | 11 / 11 / 11 / 12 |
| mental_maths | 120 | 96 / 24 | 40 / 40 / 40 | 24 / 24 / 24 / 24 |
| options_kelly | 64 | 36 / 28 | 21 / 22 / 21 | 9 / 9 / 9 / 9 |
| estimation | 40 | 0 / 40 | 14 / 13 / 13 | n/a |

Skills: x_number_sequence_patterns, x_speed_arithmetic,
x_fractions_and_percentages, x_option_payoffs_and_profit, x_put_call_parity,
x_kelly_sizing, x_fermi_estimation and x_estimation_sanity_checks.
Difficulty rules are stated in each generator and remain provisional until
calibrated against student results.

The estimation snapshot contains 40 country values for female population in
2023, WDI indicator SP.POP.TOTL.FE.IN. Its API metadata names the UN Population
Division and World Bank staff estimates. The WDI dataset licence and attribution
follow the terms checked by tech-1 on 2026-11-30; the API itself does not return a
licence field. Total population was skipped because its metadata also names
Eurostat and national statistical offices; GDP was skipped because its metadata
names OECD and national providers; urban population was not used. No additional
figures were fetched. The stored snapshot and tests work offline.

Sequences are checked against the documented finite catalogue, not all possible
mathematical rules. Expected log growth uses a rounded six-decimal numeric key.
Estimation covers one indicator, so it does not provide the range of quantities
originally contemplated. Options with coinciding mistake values use numeric
answers rather than inventing additional distractors.

Verification:

```text
kb\.venv\Scripts\python.exe -m pytest -q bank -p no:cacheprovider
............                                                             [100%]
12 passed in 0.25s
```

The initial test attempt encountered a sandbox permission error in pytest's
default temporary directory. The byte checks now compare rerun serialization
with the written JSONL directly, without temporary files.

Commit: see the commit containing this report (a commit cannot contain its own
hash). The repository Brain brief was unavailable because its plugin is not
installed.
