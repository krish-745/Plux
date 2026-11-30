# qnum family report

| Family | Items | MCQ / numeric | Easy / medium / hard |
| --- | ---: | ---: | ---: |
| sequences | 60 | 45 / 15 | 21 / 29 / 10 |
| mental_maths | 120 | 96 / 24 | 43 / 37 / 40 |
| options_kelly | 104 | 37 / 67 | 21 / 48 / 35 |
| estimation | 40 | 15 / 25 | 15 / 15 / 10 |

The estimation set uses two reference figures per item. Each of the following
indicators appears in exactly eight items:

| WDI indicator | Items |
| --- | ---: |
| SP.POP.TOTL — total population | 8 |
| SP.DYN.CBRT.IN — crude birth rate | 8 |
| NY.GDP.PCAP.CD — GDP per capita | 8 |
| SP.DYN.LE00.IN — life expectancy | 8 |
| EG.ELC.ACCS.ZS — electricity access | 8 |
| IT.NET.USER.ZS — internet use | 8 |
| IT.CEL.SETS.P2 — mobile subscriptions | 8 |
| SP.POP.0014.TO.ZS — population aged 0–14 | 8 |
| SP.URB.TOTL.IN.ZS — urban population share | 8 |
| SP.POP.TOTL.FE.IN — female population | 8 |

The snapshot stores the full API metadata, including source notes and source
organisations, alongside country/year values and source URLs. The WDI terms
were checked by tech-1 on 2026-11-30; the API metadata contains no explicit
third-party licence terms for these indicators. Some source organisations are
third parties, including ITU and OECD, and are named in the snapshot. No
indicator was skipped. No network access is used by the generator or tests.
The urban female estimate explicitly assumes the same urban share as the whole
population; the lifetime GDP question explicitly assumes constant GDP per
person and does not claim it is personal income.

Numeric estimates are displayed to three significant figures; MCQ options use
two significant figures and grouped thousands. Five estimation MCQs are hard.
Sprint distractors use factor-of-ten slips only with decimals or percentages;
sequence distractors exclude all displayed terms.

The options set includes at least 44 structurally distinct shapes: 24 maximum
profit, maximum loss and lowest-breakeven questions across eight different
positions; four interest and parity trade questions; eight expiry-position
questions; and at least eight distinct basic payoff and Kelly questions.
Positions include covered calls, protective puts, collars, butterflies, bull
and bear call and put spreads, iron condors, strangles and risk reversals.
Kelly includes non-even odds, three outcomes, and full-, half- and twice-Kelly
growth. Numeric tests independently evaluate position payoffs and extrema,
discounted parity, and a grid search for the three-outcome optimum.

Sequences use a finite rule catalogue, not all possible mathematical rules.
Difficulty ratings remain provisional. Sprint distractors with a carry or
borrow slip state its resulting difference rather than the full mistaken work.

Raw difficulty distributions (score: item count):

- Sequences: 4: 6, 5: 4, 6: 1, 7: 10, 8: 10, 9: 10, 10: 9, 12: 1, 13: 4, 14: 5.
- Mental maths: 4: 5, 5: 21, 6: 10, 7: 7, 8: 14, 9: 17, 10: 6, 12: 10, 13: 19, 14: 11.
- Options and Kelly: 4: 3, 5: 15, 6: 3, 8: 11, 9: 20, 10: 7, 11: 10, 12: 25, 13: 9, 14: 1.
- Estimation: 5: 7, 6: 5, 7: 3, 8: 3, 9: 9, 10: 3, 12: 2, 13: 6, 14: 2.

Each family has at least three distinct raw values in each band, no single
value accounts for more than 40% of its items, and every tested skill retains
at least two items per band. The four parts are now calculated from item
features, as documented in each generator.

Verification:

```text
kb\.venv\Scripts\python.exe -m pytest -q bank -p no:cacheprovider
..................                                                       [100%]
18 passed in 0.35s
```

The commit containing this report records the work; a commit cannot contain
its own hash. The repository Brain brief was unavailable because its plugin
is not installed.
