"""v2 slides. Paths are relative to pitch/deck/ (where deck_v2.html is written).
Numbers only from pitch/deck/research/facts.md and the figure fact sheets."""
F = '../figures/new/'
A = '../deck_v2/arch/'

def fig(path, alt=''):
    return f'<div class="figbox"><img class="figimg" src="{path}" alt="{alt}"></div>'

def paper(title, path):
    return dict(title=title, cls='paper2', body=fig(F + path, title))

def ceo(line, sub='', num=''):
    n = f'<div class="ceo-num">{num}</div>' if num else ''
    s = f'<div class="ceo-sub">{sub}</div>' if sub else ''
    return dict(title='', cls='ceo', body=f'{n}<div class="ceo-line">{line}</div>{s}')

def dark(title, path):
    return dict(title=title, cls='bento', body=fig(F + path, title))

SLIDES = {
    # CEO style: one line, almost nothing else
    'ceo_problem': ceo('Students know what they want to become.<br>Their branch doesn’t teach it.'),
    'ceo_promise': ceo('One plan that keeps up with you,<br>built from your own notes.', 'Plux'),
    'ceo_proof':   ceo('fewer skills marked proven that later fail.', 'Plux’s proof rule against “completed the module”, reported on a public dataset.', '7.1% → 3.3%'),
    'ceo_close':   ceo('Learn anywhere.<br>Prove it here.', '{plux}'),

    # Paper: light graph-paper figures as pattern interrupts
    'paper_survey':      paper('What 92 students told us', 'survey/l2.svg'),
    'paper_competition': paper('Nobody else re-plans after a miss, inside the institute’s rules', 'competition/table-checks-v2.svg'),
    'paper_kg':          paper('Every link carries a weight, and the weights pick the next skill', 'knowledge-graph/l3-v2.svg'),
    'paper_plan':        paper('Keep a day free, and the plan moves around it', 'plan-field/l3.svg'),
    'paper_grounded':    paper('Answers come from your notes, or say they don’t', 'groundedness/lens-tech-v2.svg'),
    'paper_guard':       paper('Your notes stay on your laptop. One door out.', 'guardrails-privacy/l3-v2.svg'),

    # Dense: for judges who want depth
    'dense_dq': dict(title='Six checks before a question reaches a student', cls='paper2 dense',
                     body=fig(F + 'data-quality/lens-tech-v2.svg')),

    # Bento keynote
    'bento_hero':  dark('', 'bento/dark-hero-v2.svg'),
    'bento_proof': dark('', 'bento/dark-proof-v2.svg'),

    # Architecture (the tech lead's diagrams)
    'arch_overview': dict(title='How Plux is built', cls='paper2', body=fig(A + 'overview.svg', 'Plux architecture')),
    'arch_zoom1':    dict(title='One message, start to finish', cls='paper2', body=fig(A + 'turn-flow.svg')),
    'arch_zoom2':    dict(title='Every model call goes through one door', cls='paper2', body=fig(A + 'model-door.svg')),

    # New appendix: the dense versions
    'ap_01_competition': paper('Competitors, capability by capability', 'competition/l5-v2.svg'),
    'ap_02_radar':       paper('Each competitor’s shape', 'competition/table-radar-v2.svg'),
    'ap_03_journeys':    paper('Three synthetic students, three journeys', 'journeys/l5-v2.svg'),
    'ap_04_survey':      paper('Survey: the whole picture', 'survey/l4.svg'),
    'ap_05_coreloop':    paper('The core loop, step by step', 'core-loop/l5-v2.svg'),
    'ap_06_science':     paper('The three models behind the loop', 'core-loop/lens-science-v2.svg'),
    'ap_07_memory':      paper('What Plux remembers, and how it changes', 'student-memory/l5-v2.svg'),
    'ap_08_memweek':     paper('One week in one student’s memory', 'student-memory/lens-example-v2.svg'),
    'ap_09_kg':          paper('The whole course graph, and the next pick', 'knowledge-graph/l5-v2.svg'),
    'ap_10_eng':         paper('The stack, call by call', 'engineering-flow/lens-tech-v2.svg'),
    'ap_11_dq':          paper('Every data check', 'data-quality/l4-v2.svg'),
    'ap_12_bento':       dark('', 'bento/lens-product-v2.svg'),
    'ap_13_rival_day':   paper('A student’s day, with other apps and with Plux', 'competition/lens-product-v2.svg'),
    'ap_14_context':     dict(title='What the model sees', cls='paper2', body=fig(A + 'context.svg')),
    'ap_15_retrieval':   dict(title='How notes are found', cls='paper2', body=fig(A + 'retrieval.svg')),
}
