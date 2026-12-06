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
\newcommand\fsFontPath{'"$here"'/fonts/}\makeatletter\def\input@path{{'"$here"'/}}\makeatother\graphicspath{{'"$here"'/}}\setlength{\parindent}{0pt}\hyphenpenalty=10000\exhyphenpenalty=10000'
one(){ # src macro id   (ONLY=cs- builds just the ids starting with cs-)
  case "$3" in "${ONLY:-}"*) ;; *) return ;; esac
  f="$tmp/$3.tex"
  ins=""; IFS=, read -ra srcs <<< "$1"; for x in "${srcs[@]}"; do ins="$ins\\input{$here/$x}"; done
  printf '%s\n\\input{%s/figstyle}\n%s\n\\begin{document}\\color{fsInk}\\%s\\end{document}\n' "$pre" "$here" "$ins" "$2" > "$f"
  if (cd "$here" && tectonic --outdir "$tmp" "$f" >"$tmp/$3.log" 2>&1); then
    pdftocairo -svg "$tmp/$3.pdf" "$out/$3.svg" && echo "ok   $3"
  else echo "FAIL $3 ($(grep -m1 '^error\|^!' "$tmp/$3.log"))"; fi
}
for m in stArch stState stForget stAgree stLogloss; do one figs-studio $m st-$m; done
for m in crArch crPlanner crMastery crUX crReview crEvidence figReviewPage figReviewScreen figFsrsEval figFsrsNightly figIrtEval; do one figs-cards,figs-studio,figs-creative-report $m cr-$m; done
for m in crArch crPlanner crMastery crUX crReview crEvidence; do one figs-cards,figs-studio,figs-cr-eng $m eng-$m; done
for m in figJourney figFlow figMatrix figSemester figWaffles figGoals; do one figs-creative-survey $m cs-$m; done
for m in figPersona figLandscape figMarket; do one figs-product2 $m pd-$m; done
for m in alCases alCasesStrip alHoursSlope alHoursDumbbell alWhoDecides alHackathon alGoalBars alGoalWaffle alGoalBridge alProveIt alRetrieval alOcr; do one figs-alpha $m al-$m; done
for m in cdAnatomy cdKinds cdLadder cdLadderLoop cdGlyphs cdIconSet; do one figs-cards $m cd-$m; done
for m in figSysVone figSysVtwo figSysVthree; do one figs-system,figs-system2 $m sys-$m; done
