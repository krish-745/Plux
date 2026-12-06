#!/usr/bin/env bash
# Render every report figure macro to its own SVG for the diagram studio.
# Usage: report-src/lab/build-figs.sh   (needs tectonic, pdftocairo)
set -uo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"; root="$(dirname "$here")"
tmp="$here/build/lab"; out="$root/report/lab-figs"; mkdir -p "$tmp" "$out"
pre='\documentclass[border=6pt,varwidth=19cm]{standalone}
\usepackage[T1]{fontenc}\usepackage{fontspec}
\setmainfont[Path='"$here"'/fonts/,Extension=.ttf,UprightFont=Allo-Text-14-420-40,BoldFont=Allo-Label-14-640-60,ItalicFont=Allo-Text-14-420-40,ItalicFeatures={FakeSlant=0.2},BoldItalicFont=Allo-Label-14-640-60,BoldItalicFeatures={FakeSlant=0.2}]{Allo-Text-14-420-40}
\setsansfont[Path='"$here"'/fonts/,Extension=.ttf,UprightFont=Allo-Text-14-420-40,BoldFont=Allo-Label-14-640-60]{Allo-Text-14-420-40}
\renewcommand{\familydefault}{\sfdefault}
\usepackage{amsmath,amssymb,xcolor,graphicx,booktabs,array,tikz}
\let\small\normalsize \let\footnotesize\normalsize \let\scriptsize\normalsize \let\tiny\normalsize
\usetikzlibrary{arrows.meta}
\definecolor{lnAcc}{HTML}{254B84}\definecolor{lnSec}{HTML}{457958}\definecolor{lnInk}{HTML}{1E1E1E}\definecolor{lnPaper}{HTML}{F4F1EC}
\graphicspath{{'"$here"'/}}\setlength{\parindent}{0pt}\hyphenpenalty=10000\exhyphenpenalty=10000'
one(){ # src macro id
  f="$tmp/$3.tex"
  printf '%s\n\\input{%s}\n\\begin{document}\\color{lnInk}\\%s\\end{document}\n' "$pre" "$here/$1" "$2" > "$f"
  if (cd "$here" && tectonic --outdir "$tmp" "$f" >"$tmp/$3.log" 2>&1); then
    pdftocairo -svg "$tmp/$3.pdf" "$out/$3.svg" && echo "ok   $3"
  else echo "FAIL $3 ($(grep -m1 '^error\|^!' "$tmp/$3.log"))"; fi
}
for m in crArch crPlanner crMastery crUX crReview crEvidence figReviewPage figReviewScreen figFsrsEval figFsrsNightly figIrtEval; do one figs-creative-report $m cr-$m; done
for m in crArch crPlanner crMastery crUX crReview crEvidence; do one figs-cr-eng $m eng-$m; done
for m in figJourney figFlow figMatrix figSemester figWaffles figGoals; do one figs-creative-survey $m cs-$m; done
for m in figPersona figLandscape figMarket; do one figs-product2 $m pd-$m; done
# system figures: figs-system.tex is not in the repo, so use the committed PDF pages
n=$(pdfinfo "$root/report/system_figs_v2.pdf" 2>/dev/null | awk '/^Pages/{print $2}'); n=${n:-3}
for i in $(seq 1 "$n"); do pdftocairo -svg -f $i -l $i "$root/report/system_figs_v2.pdf" "$out/sys-p$i.svg" && echo "ok   sys-p$i"; done
