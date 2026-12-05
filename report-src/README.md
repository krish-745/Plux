# End-term report source

Build: `TEAM_CODE=<code> bash report-src/build.sh` (needs `tectonic`). Output: `report/<code>_endterm_report.pdf`.

- `main.tex`: two-column layout; title page and contents are front matter and don't count toward the limit.
- `sections/NN-*.tex`: one file per section. The first line gives its page budget; `\reserve{n}` holds n columns (2 columns = 1 page).
- The build fails if main content goes over 20 pages, or if a team member's name or a private term appears in the sources.
- When a section gets real prose, delete its `\reserve` line and the gray `\slot` notes.
