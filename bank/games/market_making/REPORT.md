# Market-making game report

Quotes and execution prices are integer ticks (tick size is one in the supplied scenarios). Each turn advances the hidden fair value, then informed or noise traders act against the quote. Each fill is capped by per-order size and remaining position capacity. The player receives fills without informed labels. Final P&L marks inventory to final fair value. Adverse selection sums unfavorable informed fills against the fair value at execution; update speed averages the first midpoint movement in the jump direction, with remaining turns as the no-movement penalty. Inventory measures use end-of-turn positions.

| Seed | Scenario | Naive P&L | Skew P&L | Naive mean inventory | Skew mean inventory | Naive max | Skew max |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 7100 | Calm flow 1 | 186 | 157 | 4.60 | 1.68 | 10 | 5 |
| 7101 | Calm flow 2 | 180 | 150 | 2.15 | 1.72 | 6 | 4 |
| 7102 | Calm flow 3 | 210 | 163 | 3.35 | 2.37 | 10 | 9 |
| 7103 | Calm flow 4 | 206 | 176 | 4.00 | 1.65 | 10 | 7 |
| 7104 | Calm flow 5 | 188 | 164 | 3.92 | 3.02 | 10 | 10 |
| 7105 | Steady drift 1 | -382 | -364 | 8.68 | 8.22 | 10 | 10 |
| 7106 | Steady drift 2 | -416 | -409 | 7.18 | 7.13 | 10 | 10 |
| 7107 | Steady drift 3 | -458 | -441 | 5.88 | 5.88 | 10 | 10 |
| 7108 | Steady drift 4 | -482 | -478 | 7.85 | 7.85 | 10 | 10 |
| 7109 | Steady drift 5 | -336 | -342 | 6.27 | 6.50 | 10 | 10 |
| 7110 | Abrupt price changes 1 | 219 | 176 | 5.65 | 3.07 | 10 | 8 |
| 7111 | Abrupt price changes 2 | 156 | 122 | 6.28 | 4.17 | 10 | 10 |
| 7112 | Abrupt price changes 3 | 233 | 161 | 4.12 | 2.47 | 8 | 6 |
| 7113 | Abrupt price changes 4 | 128 | 107 | 5.48 | 3.47 | 10 | 10 |
| 7114 | Abrupt price changes 5 | 204 | 142 | 5.60 | 3.42 | 10 | 10 |
| 7115 | Information-heavy flow 1 | 74 | 73 | 2.42 | 0.90 | 7 | 5 |
| 7116 | Information-heavy flow 2 | 76 | 98 | 4.15 | 0.88 | 10 | 3 |
| 7117 | Information-heavy flow 3 | 78 | 78 | 3.72 | 0.67 | 8 | 2 |
| 7118 | Information-heavy flow 4 | 64 | 74 | 2.62 | 0.72 | 5 | 3 |
| 7119 | Information-heavy flow 5 | 60 | 56 | 1.83 | 0.43 | 4 | 2 |

Full reference scores, including spread, discipline, update speed and adverse selection, are in scenarios.json.

Verification: `kb/.venv/Scripts/python.exe -m pytest -q bank/games/market_making bank/test_common.py -p no:cacheprovider` ? 9 passed in 0.50s.

Commit: `bank: add market-making game and notes (tech-1)`.
