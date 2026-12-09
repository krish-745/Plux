#!/usr/bin/env bash
# Usage: bash figtest.sh <lane> <macro-file-without-.tex> <macro> [<macro> ...]   (run from report-src)
# Builds a private PDF build/<lane>/figtest_<lane>.pdf showing each macro at column width (86mm) then full width, so lanes never clash.
set -e; lane="$1"; file="$2"; shift 2; mkdir -p "build/$lane"
{ sed -n '1,/^\input{figs-core.tex}/p' companion.tex | grep -v '^\input{companion'; 
  echo '\IfFileExists{figs-data.tex}{\input{figs-data.tex}}{}'
  echo '\input{companion/ret-figs}\input{companion/more-figs}\input{companion/fix-figs}\input{companion/data1-figs}\input{companion/data2-figs}\input{companion/arch-figs}\input{companion/blue-figs}'
  echo "\IfFileExists{$file.tex}{\input{$file}}{}"
  echo '\begin{document}'
  for m in "$@"; do echo "\clearpage\section*{$m}\noindent\resizebox{\textwidth}{!}{\$m}\par\bigskip\noindent\resizebox{0.49\textwidth}{!}{\$m}"; done
  echo '\end{document}'; } > "figtest_$lane.tex"
tectonic --outdir "build/$lane" "figtest_$lane.tex" 2>&1 | grep -E "^error|^!|l\.[0-9]+" | head -5 || true
ls -la "build/$lane/figtest_$lane.pdf"; rm -f "figtest_$lane.tex" | cut -c1-80
