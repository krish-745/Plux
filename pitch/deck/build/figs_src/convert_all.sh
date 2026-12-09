#!/bin/bash
# PDF (team figure) -> recoloured SVG in deck/assets/figs/
cd ~/MID_ADOBE_5709/deck/build/figs_src
mkdir -p svg ../../assets/figs
for f in out/*.pdf; do m=$(basename $f .pdf)
  pdftocairo -svg $f svg/$m.raw.svg 2>/dev/null && python3 remap.py svg/$m.raw.svg ../../assets/figs/$m.svg
done
ls ../../assets/figs | wc -l
