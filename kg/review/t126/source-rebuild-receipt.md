# T126 source rebuild verification

At `507a376e`, all six graphs (`common`, `cs`, `me`, `econ`, `founder`, `design`) built and loaded in that order into a new disposable database. The deep-goal suite `python -m unittest kg.test_deep_goal_coverage` passed all six tests against that source build. A separate database loaded the packaged seed and rebuilt ME; a query against `kg_edges` found all 30 reviewed prerequisite pairs, with zero missing.

The same deep-goal suite against the unmodified packaged seed failed four of six checks, including missing MS and UPSC goal data and held Founder resources. The source build used a worktree without the extracted text inputs: it is a graph and loader verification, not a complete release or a suitable seed export. A release build must preserve the extracted content and run the release gates.

Further rehearsal used copies of the available graph-specific CS, ME and Economics text inputs and the external resource text inputs. The original chunk directories reconstructed 2,301 note parts; the content-loss check then reported no missing note-part fields. The export still refused 190 missing common answer fields and 64 missing CS answer fields. Comparing the packaged and rebuilt rows showed 94 option fields whose question and answer match exactly; the remaining 160 fields involve changed question or answer content and need reconciliation. No seed was exported.

The content-loss check also initially rejected 209 intentionally suppressed resource summaries. The rights-aware export check now allows only resource removals and reference-only projections validated by the existing rights policy, and rejects held rows or restricted payloads that remain in the database. Unreviewed omissions still fail the loss check.

On an empty database `build.py --load-seed --reset` initially failed with `load the common graph first`. The seed loader now skips clearing graphs that are not loaded. The command passed on a fresh database and again on the populated database; `test_seed_reset_loads_empty_database` also passed against a disposable Postgres database.
