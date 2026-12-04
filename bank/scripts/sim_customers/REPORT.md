# Simulated customers report

| Customer | Level | Role | Follow-up chain |
| --- | --- | --- | --- |
| customer_01 | easy | a bakery manager | behavior → workaround → cost → decision → dropped |
| customer_02 | easy | a volunteer coordinator | behavior → workaround → cost → decision → dropped |
| customer_03 | easy | a bicycle mechanic | behavior → workaround → cost → decision → dropped |
| customer_04 | easy | a library assistant | behavior → workaround → cost → decision → dropped |
| customer_05 | medium | a market stallholder | behavior → workaround → cost → decision → dropped |
| customer_06 | medium | a music teacher | behavior → workaround → cost → decision → dropped |
| customer_07 | medium | a community cook | behavior → workaround → cost → decision → dropped |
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
