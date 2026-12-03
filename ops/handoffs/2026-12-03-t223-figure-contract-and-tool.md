# T223 figure contract and Plux tool

The implementation commit is on `wbs/4.16-cited-figures`, based on `52cce564cf7af2d1cdc3fac03bc00fabe5a2f949` from `wbs/4.14-ext-combined`. The lane started at `93bc2e7c6eee42ecd4e39cffdaee56197a570553` and fast-forwarded before committing.

`kb/contracts/figure.schema.json` defines the crop metadata. The T212 carrier holds it, and `PLUX_FIGURES=1` enables the separate, graph-scoped attachment lookup. The five S5 sample rows are unreviewed test fixtures. The scripted Plux turn attaches one after the test marks it reviewed in memory. The model receives only the attachment status.

Five focused tests passed, including the two T212 regressions covering visible graphs and external text citations. The staged diff touched no seed, bank, or release rows. All six question files matched the repaired engine integration reference `c96b348a`.

T203 still owes the shared image store, its seeded image field and release integration. Human crop review and the product lead’s external OCR batch are pending. The fixture proves attachment of cited metadata. Live PostgreSQL migration and retrieval, asset resolution, and the external case are unverified.
