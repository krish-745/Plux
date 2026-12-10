"""v3 Lane D (opn): the cover and the thesis, the two hero slides of the Then era.
Cover: the report cover's wall, made of the product's real cards. Every skill is chalk until it is proven; one card, Mock
rounds, has been proven and has lifted out of its slot, in full colour. Its slot is left empty. Real captures only.
Thesis: a real grade sheet on the slate. The grade column is printed and filled; next to it, in chalk, the column nobody
fills: does the student know it? Each course's skill is still a chalk creature with a question mark."""

import os


# ── cover: a 9 × 4 wall of the product's real unproven cards (Lane E captures, deck size, trimmed to their own pixels:
#    assets/v3/opn-wall/<skill>.png). The slot at row 1, column 6 is empty: Mock rounds rose out of it. ──
import random as _r
_ALL = sorted(f[:-4] for f in os.listdir(os.path.join(os.path.dirname(__file__), '..', '..', 'assets', 'v3', 'opn-wall')) if f.endswith('.png'))
WALL = [c for c in _ALL if c not in ('mock_rounds', 'regression_classification')]
_r.Random(11).shuffle(WALL)
SLOT = 15
WALL.insert(SLOT, 'mock_rounds')


def _tile(i, cid):
    if i == SLOT:
        return '<div class="wt slot"></div>'
    return f'<div class="wt"><img src="assets/v3/opn-wall/{cid}.png" alt=""></div>'


# The real card, captured from the running product (Lane E: assets/ui/cards/mock_rounds-advanced@2x.png and -new@2x.png),
# trimmed to their own pixels (assets/v3/opn-card-*.png). Advanced = the report cover's card. No remake.
CARD = ('<div class="kc-real"><img class="kc-shot" src="assets/v3/opn-card-advanced@2x.png" alt="Mock rounds, proven, advanced">'
        '<img class="kc-shot kc-chalk" src="assets/v3/opn-card-new@2x.png" alt=""></div>')

COVER = (f'<div class="cv">'
         f'<div class="cv-wall" data-cascade="rise">{"".join(_tile(i, c) for i, c in enumerate(WALL))}</div>'
         f'<div class="cv-lift" data-m="lift" data-d="980">{CARD}</div>'
         f'<img class="cv-event" data-m="rise" data-d="1900" src="assets/brand/interiit-techmeet.png" alt="Inter IIT Tech Meet 15.0">'
         f'<div class="cv-lock" data-m="rise" data-d="1800"><img class="cv-mascot" src="assets/brand/mascot-tight.svg" alt="">'
         f'<img class="cv-word" src="assets/brand/wordmark-tight.svg" alt="plux"></div>'
         f'<div class="cv-team" data-m="rise" data-d="1950"><span>Team code</span><b>5709</b></div>'
         f'</div>')


# ── thesis: the grade sheet (studied) beside the chalk column nobody fills (knows) ──
ROWS = [('Data Structures', 4, 'AA', 'search_trees', 'Search trees'),
        ('Probability and Statistics', 4, 'BB', 'probability', 'Markov chains'),
        ('Operating Systems', 4, 'AB', 'scheduling', 'Scheduling'),
        ('Database Systems', 3, 'AB', 'databases', 'SQL joins'),
        ('Linear Algebra', 3, 'BC', 'linear_algebra', 'Eigenvalues')]

SHEET = ('<div class="gs">'   # rides the seam in with the headline: the cut carries the heroes
         '<div class="gs-head"><b>Grade sheet</b><span>Semester 4</span></div>'
         '<div class="gs-row gs-th"><span>Course</span><span>Credits</span><span>Grade</span></div>'
         + ''.join(f'<div class="gs-row"><span>{c}</span><span>{cr}</span><span class="gs-g">{g}</span></div>' for c, cr, g, _, _ in ROWS)
         + '</div>')

KNOWS = ('<div class="kn" data-step="1" data-cascade="rise">'
         '<div class="kn-h hand">knows it?</div>'
         + ''.join(f'<div class="kn-row"><span class="kn-t"><img src="assets/cards/chalk/{cid}.webp" alt=""></span>'
                   f'<span class="kn-s hand">{sk}</span><span class="kn-q hand">?</span></div>' for _, _, _, cid, sk in ROWS)
         + '</div>')

THESIS = ('<div class="th">'
          '<h2 class="th-h"><span class="th-a">Marksheets show what students studied,</span>'
          '<span class="th-b" data-step="1" data-m="words" data-d="420">but nobody checks what they know.</span></h2>'
          f'<div class="th-stage"><div class="th-pair">{SHEET}{KNOWS}</div></div></div>')

BODIES = {'@cover': COVER, '@thesis': THESIS}
CLS = {'@cover': 'opn opn-cover', '@thesis': 'opn opn-thesis'}


# ── appendix opener: the cover again, one beat later. The proven card has gone home to its slot, in colour;
#    the title sits on the quiet left of the wall. Same frame: event top-right, Plux bottom-left, team code bottom-right.
def _tile_home(i, cid):
    if i == SLOT:
        return '<div class="wt home"><img src="assets/ui/cards/mock_rounds-proven@2x.png" alt="Mock rounds, proven"></div>'
    return f'<div class="wt"><img src="assets/v3/opn-wall/{cid}.png" alt=""></div>'


APPX = (f'<div class="cv">'
        f'<div class="cv-wall" data-cascade="rise">{"".join(_tile_home(i, c) for i, c in enumerate(WALL))}</div>'
        f'<div class="cv-title" data-m="rise" data-d="500"><p class="cv-k">Appendix</p>'
        f'<p class="cv-h">The details behind every slide.</p></div>'
        f'<img class="cv-event" data-m="rise" data-d="900" src="assets/brand/interiit-techmeet.png" alt="Inter IIT Tech Meet 15.0">'
        f'<div class="cv-lock" data-m="rise" data-d="800"><img class="cv-mascot" src="assets/brand/mascot-tight.svg" alt="">'
        f'<img class="cv-word" src="assets/brand/wordmark-tight.svg" alt="plux"></div>'
        f'<div class="cv-team" data-m="rise" data-d="950"><span>Team code</span><b>5709</b></div>'
        f'</div>')
BODIES['@appendix'] = APPX
CLS['@appendix'] = 'opn opn-cover opn-appx'


# ── thank you: the cover's wall at the end of the story. Every skill the product has a colour card for is proven now,
#    back in its slot in full colour; the rest are still chalk. Same frame as the cover: event, Plux, team code. ──
_CAPT = os.path.join(os.path.dirname(__file__), '..', '..', 'assets', 'ui', 'cards')
_COLOUR = sorted(f.split('-')[0] for f in os.listdir(_CAPT) if f.endswith('-proven@2x.png') and not f.startswith('mock_rounds'))
_LIT = dict(zip([4, 6, 13, 17, 22, 24, 26], _COLOUR))   # tile index -> skill, all in the wall's bright right half


def _tile_thx(i, cid):
    if i == SLOT:
        return '<div class="wt home"><img src="assets/ui/cards/mock_rounds-advanced@2x.png" alt=""></div>'
    if i in _LIT:
        k = _LIT[i]
        return f'<div class="wt home"><img src="assets/ui/cards/{k}-{"advanced" if i % 2 else "proven"}@2x.png" alt=""></div>'
    return f'<div class="wt"><img src="assets/v3/opn-wall/{cid}.png" alt=""></div>'


THANKS = (f'<div class="cv">'
          f'<div class="cv-wall" data-cascade="rise">{"".join(_tile_thx(i, c) for i, c in enumerate(WALL))}</div>'
          f'<div class="cv-title">'   # only the words move: the shade behind them (::before) is there from the first frame
          f'<p class="cv-h" data-m="rise" data-d="500">Thank you.</p><p class="cv-s" data-m="rise" data-d="560">We’d love to answer your questions.</p></div>'
          f'<img class="cv-event" data-m="rise" data-d="900" src="assets/brand/interiit-techmeet.png" alt="Inter IIT Tech Meet 15.0">'
          f'<div class="cv-lock" data-m="rise" data-d="800"><img class="cv-mascot" src="assets/brand/mascot-tight.svg" alt="">'
          f'<img class="cv-word" src="assets/brand/wordmark-tight.svg" alt="plux"></div>'
          f'<div class="cv-team" data-m="rise" data-d="950"><span>Team code</span><b>5709</b></div>'
          f'</div>')
BODIES['@thanks'] = THANKS
CLS['@thanks'] = 'opn opn-cover opn-appx opn-thx'
