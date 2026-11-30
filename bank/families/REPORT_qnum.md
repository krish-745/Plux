# qnum fix round — incomplete

| Family | Items | MCQ / numeric | Easy / medium / hard |
| --- | ---: | ---: | ---: |
| sequences | 60 | 45 / 15 | 20 / 30 / 10 |
| mental_maths | 120 | 96 / 24 | 40 / 40 / 40 |
| options_kelly | 75 | 36 / 39 | 21 / 35 / 19 |
| estimation | 40 | 0 / 40 | 14 / 13 / 13 |

Mental maths now renders terminating results as decimals and replaces the
implausible negative distractors. Fibonacci-like sequences are medium, while
the hard sequence questions interleave two rules. The options family adds
covered calls, protective puts, collars, call butterflies, bull and bear put
spreads, strangles, risk reversals, three-outcome Kelly and half- and twice-Kelly
growth. Single spread payoffs are now medium. Tests independently evaluate the
new positions and check the three-outcome optimum against a numerical grid.

**Still required:**

- The estimation items are unchanged. They still ask for a single female
  population figure, use no MCQs, and do not meet the requested Fermi, indicator
  diversity or hard-difficulty requirements. The only indicator is
  SP.POP.TOTL.FE.IN, used in all 40 items. No additional World Bank fetch was
  made. A suitable one-fetch way to collect both data and metadata for the
  required indicators has not been established; their licensing must be
  checked before adding them.
- Options has approximately 24 distinct shapes, not the requested 40.
  Explicit breakeven, maximum profit/loss and interest-rate parity questions,
  as well as an explicit comparison of full versus half Kelly growth, remain.
- Some sprint distractors describe a carry or borrow error by its resulting
  difference rather than demonstrating the particular mistaken calculation.
  Their diagnostic quality needs review.

Do not treat these families as satisfying the fix-round task until these gaps
are resolved. The saved estimation output in particular remains the earlier
draft and should not be used as the requested Fermi set.

Verification:

```text
kb\.venv\Scripts\python.exe -m pytest -q bank -p no:cacheprovider
............                                                             [100%]
12 passed in 0.27s
```

The Brain brief was unavailable because its plugin is not installed. The
commit containing this report records the work; a commit cannot contain its
own hash.
