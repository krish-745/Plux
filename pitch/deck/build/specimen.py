"""Component specimen for the deck design system v2. Run from deck/: python3 build/specimen.py -> specimen.html"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from components import *
S = []
def sl(body, title):
    S.append(f'<section class="slide"><header class="head"><h1>{title}</h1></header><div class="body">{body}</div>'
             f'<footer class="foot"><span></span><span class="pg"><span class="mark">{{<b>plux</b>}}</span></span></footer></section>')
sl(oldnew('A plan you set once, then drop.', 'One plan that moves when you prove something.', 'Before', 'With Plux',
          note='Changes only on proof, and you see why.'), 'oldnew(): the Develop move')
sl(f'''<div class="row grow" style="gap:var(--gap);align-items:center">{cardflip('recursion', 360, 'not yet proven', 'proven')}
  <div class="col" style="gap:20px;flex:1"><div class="note" style="font-size:30px">Review schedule {swap('0.645', '0.551')}</div>
  <div class="row" style="gap:12px;flex-wrap:wrap">{chip('Finished the module', 'old')}{chip('Proof gate', 'ok')}{chip('Now', 'on')}{chip('Week 3')}</div>
  {cardpair('probability', 300)}</div></div>''', 'cardflip(), swap(), chip(), cardpair()')
sl(statrow([('4,577', 'skills across 7 graphs'), ('88,578', 'typed links', 'amber-t'), ('17,147', 'questions')]), 'statrow()')
sl(f'''<div class="row grow" style="gap:var(--gap)">{shot('assets/shots/none.png', 'Today view', 'Real product, 2x.', style='flex:1.4')}
  <div class="tile board" style="flex:1">{ck_svg(600, 500, ck_node(40, 60, 200, 70, 'Upload') + ck_line(240, 95, 340, 95) + ck_node(350, 60, 210, 70, 'Plux reads', 'ck-mark')
   + ck_line(455, 130, 455, 230, 'ck-mark') + ck_node(330, 240, 250, 80, 'Code checks', 'ck', 'every row') + ck_line(330, 280, 250, 280) + ck_node(40, 245, 200, 70, 'You confirm', 'ck-lit')
   + ck_label(300, 440, 'chalk = mechanism'))}</div>
  {mascot(240, 'host')}</div>''', 'shot(), chalk kit, mascot()')
open('specimen.html', 'w').write('<!doctype html><html><head><meta charset="utf-8"><link rel="stylesheet" href="assets/deck.css"></head><body>'
    + ''.join(S) + '<script src="assets/charts.js"></script></body></html>')
print('specimen.html')
