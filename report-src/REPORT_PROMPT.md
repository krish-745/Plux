# Prompt: build a research-paper-style product report in LaTeX

Copy everything below the line into Claude Code (or any coding agent) inside a git repo. Replace the `<ANGLE BRACKETS>`.

---

You are building the end-term report for **<PRODUCT NAME>**, a <ONE-LINE PRODUCT DESCRIPTION> for <USERS>. The reader is a judge who scores against a rubric (<LIST RUBRIC AREAS AND WEIGHTS>). The report must be anonymous: no member names, institute name, roll numbers or personal emails anywhere in the sources or the PDF.

## 1. Deliverable and build

- One PDF, `report/<TEAM_CODE>_endterm_report.pdf`, built from LaTeX sources in `report-src/` by one script, `build.sh` (Tectonic: `tectonic main.tex`). Never build by hand.
- `build.sh` must fail if: main content exceeds **<N> pages** (count pages whose label is a digit; title page and contents use roman numerals), a coverage list of required terms is missing from the PDF text (`check_pdf.py`, normalise Unicode hyphens), or a private term appears in the sources (names from `team.yaml`, institute terms from a git-ignored `.anonymity-local`).
- Add `\todo{what is missing}`: a red bold marker that also writes `REPORT-TODO: ...` to the log, so `build.sh` can count open TODOs. Never invent a fact to fill a gap; leave a TODO.
- Facts come from one branch of the repo (fetch first). Every number must be copied from a file, with its path.

## 2. Page format

- `\documentclass[10pt,a4paper,twocolumn]{article}`, margins 18 mm, column sep 7 mm.
- Font: one sans-serif family for everything (brand font via `fontspec`, regular + a heavier weight for bold). **Minimum 10 pt**: map `\small`, `\footnotesize`, `\scriptsize`, `\tiny` to `\normalsize`.
- Packages: fontspec, microtype, amsmath, xcolor, titlesec, graphicx, booktabs, array, tikz, algorithm + algpseudocode, caption (normal size, bold label), hyperref (hidelinks).
- Title page and abstract in one column (not counted), then a title-page teaser figure spanning both columns, then the body in two columns.
- Sections numbered; `\large\bfseries` sections, `\normalsize\bfseries` subsections. Tables with booktabs (no vertical rules). Wide figures and tables use `figure*`/`table*`; narrow ones stay in one column.
- Budget pages by rubric weight (a 15% area gets about 15% of pages). Put the heavier areas first.

## 3. Section skeleton (adapt to the rubric)

1. Introduction: problem, users, survey/interview findings, requirements and acceptance criteria, success metrics.
2. Research methods and product frameworks (see section 5).
3. Data and knowledge base. 4. Personalisation. 5. Adaptation. 6. Mastery/evaluation. 7. Experience and conversation. 8. Architecture and engineering (decisions, trade-offs, scalability, cost, safety). 9. Evaluation (only results that have a dated file; list what is not measured). 10. Limitations (state sample bias and known gaps plainly).

Each subsection: one claim, then the mechanism, then the evidence, then the limit.

## 4. Writing rules

- Short sentences, everyday words, active voice. Lead with what the system does, then why.
- No marketing language, no "novel", "seamless", "robust" without a number. Not-X-but-Y contrasts, forced triplets and one-line closers are banned.
- Product name only; never the repo's internal code names.
- Run a humanizer pass on all judge-facing prose before the last build.

## 5. Product thinking to include

- **Mixed-methods research design**: interviews (discover) -> thematic coding into numbered pain patterns with counts (not quotes) -> survey (size it, keep counts, suppress counts below 5) -> usefulness check on the build (task success and 1-5 ratings, batch totals only). Draw it as a Double Diamond with a return arrow.
- A table mapping each framework to the decision it informed: jobs to be done, ideal customer profile, personas and journeys, self-determination theory, a behaviour-change model, spaced retrieval, Nielsen heuristics, a north-star metric. State they are lenses, not proof.
- Three fictional personas with a goal, a constraint and what the product must do.
- A north-star metric plus input metrics (HEART-style goals, signals, metrics), marked as hypotheses until measured.
- Storyline discipline: situation, complication, question, answer (SCQA) for the abstract; answer first (pyramid) in every section opening.

## 6. Data visualisation rules

- One message per figure. The caption or slide headline states the finding with its number ("70% dropped a plan last semester"), not the topic ("Survey results").
- Show differences: sort bars, highlight the largest gap in colour, annotate the gap with an arrow and its size. Do not plot "100%" or "k of k" rows; list those in a table.
- Direct labels instead of legends. Source line under every chart. Mark simulated or illustrative data on the figure itself. Never put different units on one axis.
- Chart choice: comparison -> sorted bars or dot plots; change over time -> line or step; composition and size together -> Mekko or stacked bar; bridge between two totals -> waterfall; schedule -> Gantt; flow -> Sankey; structure -> tree or layered stack; journey -> metro map. Show a model's curves from its real formula, not hand-drawn.
- A figure answers a question a reader would ask at that point in the text; reference it in the text by `\ref`.
- House style for diagrams in TikZ: blue = deterministic code, orange = model call, green = stored state, grey = neutral; thin coloured outline, pale fill, soft shadow cards; arrows with a dot at the tail; dashed zones; all text at least normal size.
- Build a second PDF, a **visual companion** (`companion.tex`, same fonts and styles, no page limit): every figure on its own page with an action title, a "How to read it" paragraph, a source and a "Placement: report section" line, plus a one-page shortlist for review. Give each figure 2-3 structurally different variants (change chart type, layout and layering, not just colour).

## 7. Workflow

1. Read the rubric and the brief; write the coverage list.
2. Fetch the facts branch; write `facts/` scripts that generate any data tables, so no number is typed by hand.
3. Draft sections; build; fix overflow; check page count.
4. Delegate reading and figure drafting to cheaper helper agents in parallel (one file each, never the same file); review every figure yourself by rendering it to PNG.
5. Run the gates, commit with a plain message (no AI attribution lines), push only the report branch.
6. Report: what changed, what the user must do, what is open.
