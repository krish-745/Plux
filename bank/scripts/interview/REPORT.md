# Interview scripts report

Indexes are zero-based. Duplicate flags are counted once; recall and precision use 0.0 for an empty denominator.

| Script | Level | Planted kinds |
| --- | --- | --- |
| iscript_01 | easy | leading, hypothetical, pitching, compound, closed |
| iscript_02 | easy | leading, hypothetical, pitching, compound, closed |
| iscript_03 | easy | leading, hypothetical, pitching, compound, closed |
| iscript_04 | easy | leading, hypothetical, pitching, compound, closed |
| iscript_05 | easy | leading, hypothetical, pitching, compound, closed |
| iscript_06 | medium | leading, hypothetical, pitching, compound, closed |
| iscript_07 | medium | leading, hypothetical, pitching, compound, closed |
| iscript_08 | medium | leading, hypothetical, pitching, compound, closed |
| iscript_09 | medium | leading, hypothetical, pitching, compound, closed |
| iscript_10 | medium | leading, hypothetical, pitching, compound, closed |
| iscript_11 | hard | leading, hypothetical, pitching, compound, closed |
| iscript_12 | hard | leading, hypothetical, pitching, compound, closed |
| iscript_13 | hard | leading, hypothetical, pitching, compound, closed |
| iscript_14 | hard | leading, hypothetical, pitching, compound, closed |
| iscript_15 | hard | leading, hypothetical, pitching, compound, closed |

Verification: `kb\.venv\Scripts\python.exe -m pytest -q bank/scripts/interview bank/test_common.py -p no:cacheprovider`

```
.......                                                                  [100%]
7 passed in 0.05s
```

Commits: round 1 `2bd20132`; round 2 `b308303a`; round 3 is the commit containing this report.
