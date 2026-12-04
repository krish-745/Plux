# T126 source rebuild verification

At `507a376e`, all six graphs (`common`, `cs`, `me`, `econ`, `founder`, `design`) built and loaded in that order into a new disposable database. The deep-goal suite `python -m unittest kg.test_deep_goal_coverage` passed all six tests against that source build. A separate database loaded the packaged seed and rebuilt ME; a query against `kg_edges` found all 30 reviewed prerequisite pairs, with zero missing.

The same deep-goal suite against the unmodified packaged seed failed four of six checks, including missing MS and UPSC goal data and held Founder resources. The source build used a worktree without the extracted text inputs: it is a graph and loader verification, not a complete release or a suitable seed export. A release build must preserve the extracted content and run the release gates.

On an empty database `build.py --load-seed --reset` failed with `load the common graph first`; loading the seed without `--reset` succeeded. This observation is separate from the release gates and should be investigated before relying on reset for fresh installations.
