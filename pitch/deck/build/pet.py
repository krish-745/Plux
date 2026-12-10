"""The mascot's mood on each main slide (assets/v3/pet.js reads data-mood). Matched on the slide title, first hit wins;
slides that match nothing are attentive. Expression names are the product's (prototype/frontend/src/bot/expressions.ts)."""
MOODS = [
    ('Each of these students wants', 'curieux'),
    ('dropped a study plan', 'triste'),
    ('don’t know the institute', 'confus'),
    ('nobody checks what they know', 'mefiant'),
    ('ten rivals', 'mefiant'),
    ('one next step that fits', 'heureux'),
    ('can get stronger', 'attentif'),
    ('every link is weighted', 'curieux'),
    ('only after a fresh', 'fier'),
    ('predicts a later test', 'fier'),
    ('Arena tests the goal', 'excite'),
    ('replaced all three', 'confus'),
    ('One lapse', 'confus'),
    ('6 refused', 'fier'),
    ('Only one call ever leaves', 'curieux'),
    ('still gets wrong', 'timide'),
    ('Every student knows their next', 'fier'),
    ('Plux plans the week', 'heureux'),
    ('Thank you', 'hilare'),
    ('The details behind', 'heureux'),
]
COVER = 'excite'

def mood(html, n):
    import re
    if n == 1: return COVER
    h1 = re.search(r'<h1>(.*?)</h1>', html, re.S)
    for text in ([h1.group(1)] if h1 else [html]):   # titled slides match on the title; the rest on their words
        for key, m in MOODS:
            if key in text: return m
    return 'attentif'
