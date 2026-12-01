"""Build a reproducible audit sheet from the JSON seed."""
import csv
import json
import random
from collections import defaultdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
FIELDS = 'item_id kind graph stratum src_id src_name dst_id dst_name weight context label labeller note label_b labeller_b'.split()


def populations():
    groups = defaultdict(list)
    for folder in sorted((ROOT / 'seed_data/kg').iterdir()):
        if not folder.is_dir():
            continue
        def read(name):
            return json.loads((folder / f'kg_{name}.json').read_text(encoding='utf-8'))
        nodes = {x['id']: x for x in read('nodes')}
        names = {x['id']: x['name'] for name in ('skills', 'topics', 'courses', 'goals') for x in read(name)}
        edges = read('edges')
        parents = defaultdict(list)
        for edge in edges:
            if edge['type'] == 'part_of':
                parents[edge['src']].append(edge['dst'])
        topics = {s: sorted(t for t in parents[s] if nodes.get(t, {}).get('kind') == 'topic') for s in nodes if nodes[s]['kind'] == 'skill'}
        for skill, ts in sorted(topics.items()):
            for topic in ts:
                for course in sorted(parents[topic]):
                    node = nodes.get(course, {})
                    if node.get('kind') not in ('course', 'area'):
                        continue
                    stratum = f"course_skill|{folder.name}|{node['origin']}"
                    groups[stratum].append(dict(kind='course_skill', graph=folder.name, stratum=stratum, src_id=course, src_name=names.get(course, course), dst_id=skill, dst_name=names.get(skill, skill), weight='', context=names.get(topic, topic)))
        for edge in edges:
            if edge['type'] != 'needs':
                continue
            goal, skill, weight = edge['src'], edge['dst'], edge['w']
            stratum = f'goal_skill|{folder.name}|{goal}|{float(weight):.1f}'
            groups[stratum].append(dict(kind='goal_skill', graph=folder.name, stratum=stratum, src_id=goal, src_name=names.get(goal, goal), dst_id=skill, dst_name=names.get(skill, skill), weight=weight, context='; '.join(names.get(t, t) for t in topics.get(skill, []))))
    return groups


def allocate(groups, target=150):
    sizes = {k: len(v) for k, v in groups.items()}
    result = {k: min(3, n) for k, n in sizes.items()}
    target = min(sum(sizes.values()), max(target, sum(result.values())))
    # Add the next slot to the stratum furthest below its proportional ideal.
    while sum(result.values()) < target:
        k = max((k for k in sorted(sizes) if result[k] < sizes[k]), key=lambda k: target * sizes[k] / sum(sizes.values()) - result[k])
        result[k] += 1
    return result


def journey_candidates():
    cards_path = ROOT / 'evals/students/cards.yaml'
    catalogue = yaml.safe_load(cards_path.read_text(encoding='utf-8'))
    for card_id, card in catalogue['cards'].items():
        journeys = ', '.join(f"{catalogue['journeys'][key]['name']} ({weight})"
                             for key, weight in card['journeys'].items())
        yield dict(
            item_id=f'journey-{card_id}', kind='journey_skill_candidate', dst_id=card_id, dst_name=card['name'],
            src_id='docs/product/journeys.md#appendix-a-journeys-and-cards', src_name='PRD Appendix A',
            context=f"{card['domain']} | {journeys}",
        )


def build():
    sheet = HERE / 'sheet.csv'
    if sheet.exists():
        with sheet.open(encoding='utf-8-sig', newline='') as f:
            if any(row['label'] or row['label_b'] for row in csv.DictReader(f)):
                raise ValueError('Refusing to overwrite a labelled sheet')
    groups = populations()
    counts = allocate(groups)
    rng = random.Random(41)
    rows = []
    for key in sorted(groups):
        for row in rng.sample(groups[key], counts[key]):
            row = row.copy()
            row['item_id'] = f'audit-{len(rows)+1:04d}'
            rows.append(row)
    # These use journey card IDs. The product lead's final selection is still pending.
    rows.extend(journey_candidates())
    with (HERE / 'sheet.csv').open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, FIELDS, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    metadata = {k: {'population': len(groups[k]), 'sample': counts[k]} for k in sorted(groups)}
    (HERE / 'strata.json').write_text(json.dumps(metadata, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    build()
