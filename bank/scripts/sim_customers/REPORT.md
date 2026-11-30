# Simulated customers report

| Customer | Level | Role | Follow-up chain |
| --- | --- | --- | --- |
| customer_01 | easy | a bakery manager | none |
| customer_02 | easy | a volunteer coordinator | none |
| customer_03 | easy | a bicycle mechanic | none |
| customer_04 | easy | a library assistant | none |
| customer_05 | medium | a market stallholder | none |
| customer_06 | medium | a music teacher | none |
| customer_07 | medium | a community cook | none |
| customer_08 | hard | a building caretaker | behavior ? workaround ? cost ? decision ? dropped |
| customer_09 | hard | a freelance illustrator | behavior ? workaround ? cost ? decision ? dropped |
| customer_10 | hard | a sports club organizer | behavior ? workaround ? cost ? decision ? dropped |

Fact IDs are local to each customer. Pass previously surfaced IDs back to `respond`; it returns only newly surfaced IDs. Exact phrase matching is case-insensitive and matches at word boundaries. Pitch, leading and hypothetical patterns take priority; unmatched or non-open questions return a fallback. This is a limited keyword simulator, not a general language parser.

Verification: `kb\.venv\Scripts\python.exe -m pytest -q bank/scripts/sim_customers bank/test_common.py -p no:cacheprovider`

```
.......                                                                  [100%]
7 passed in 0.07s
```

Commits: round 1 `acf3d1cd`; round 2 is the commit containing this report.
