"""Build reproducible flawed and repaired flow exercises."""
import json
from copy import deepcopy
from pathlib import Path

PRODUCTS = [
    ('Lantern', 'saved recipes'), ('Pebble', 'garden plans'), ('Kite', 'practice sessions'),
    ('Moss', 'reading lists'), ('Orbit', 'travel plans'), ('Thimble', 'sewing projects'),
    ('Ripple', 'water reminders'), ('Acorn', 'seed collections'), ('Cedar', 'shared chores'),
    ('Tide', 'walking routes'), ('Flint', 'study cards'), ('Nectar', 'meal plans'),
    ('Dune', 'packing lists'), ('Sprout', 'plant logs'), ('Harbor', 'repair requests'),
]
PLANS = [
    ['dead_end', 'missing_empty_state'], ['missing_error_state', 'unreachable'],
    ['destructive_without_confirm', 'missing_empty_state'], ['no_back_path', 'missing_error_state'],
    ['dead_end', 'unreachable'], ['missing_error_state', 'missing_empty_state', 'unreachable'],
    ['no_back_path', 'missing_empty_state', 'destructive_without_confirm'],
    ['dead_end', 'missing_error_state', 'destructive_without_confirm'],
    ['unreachable', 'missing_empty_state', 'destructive_without_confirm'],
    ['no_back_path', 'missing_error_state', 'unreachable'],
    ['dead_end', 'missing_error_state', 'missing_empty_state', 'unreachable'],
    ['no_back_path', 'missing_error_state', 'missing_empty_state', 'destructive_without_confirm'],
    ['dead_end', 'missing_empty_state', 'unreachable', 'destructive_without_confirm'],
    ['no_back_path', 'missing_error_state', 'unreachable', 'destructive_without_confirm'],
    ['dead_end', 'missing_error_state', 'missing_empty_state', 'destructive_without_confirm'],
]


def make():
    flawed, fixed = [], []
    for i, ((product, subject), plan) in enumerate(zip(PRODUCTS, PLANS), 1):
        screens = [
            {'id': 'list', 'title': f'{product}: {subject}', 'kind': 'list'},
            {'id': 'detail', 'title': f'{product}: item details', 'kind': 'detail'},
            {'id': 'form', 'title': f'{product}: edit item', 'kind': 'form'},
            {'id': 'confirm', 'title': f'{product}: confirm removal', 'kind': 'confirm'},
            {'id': 'error', 'title': f'{product}: unable to save', 'kind': 'error'},
            {'id': 'empty', 'title': f'{product}: no items yet', 'kind': 'empty'},
            {'id': 'help', 'title': f'{product}: help', 'kind': 'detail'},
            {'id': 'success', 'title': f'{product}: done', 'kind': 'success'},
        ]
        edges = [('list','detail','open'), ('list','empty','no_items'), ('list','help','help'),
                 ('detail','list','back'), ('detail','form','edit'), ('detail','confirm','delete'),
                 ('form','detail','back'), ('form','success','submit'), ('form','error','invalid'),
                 ('confirm','detail','back'), ('confirm','success','confirm'), ('error','form','retry'),
                 ('empty','list','back'), ('help','list','back')]
        skill_ids = ['des_user_flows', 'des_prototyping_transitions', 'des_interactive_prototypes']
        flow = {'id': f'flow_{i:02}', 'product': product, 'level': ('easy' if i <= 5 else 'medium' if i <= 10 else 'hard'),
                'skills': skill_ids, 'skill_ids': skill_ids.copy(),
                'start': 'list', 'screens': screens,
                'transitions': [{'from': a, 'to': b, 'trigger': c} for a, b, c in edges]}
        fixed.append(deepcopy(flow))
        planted = []
        for defect in plan:
            screen = {'dead_end': 'help', 'no_back_path': 'help', 'missing_error_state': 'form',
                      'missing_empty_state': 'list', 'unreachable': 'orphan', 'destructive_without_confirm': 'detail'}[defect]
            planted.append({'kind': defect, 'screen': screen})
            if defect in {'dead_end', 'no_back_path'}:
                flow['transitions'] = [t for t in flow['transitions'] if t['from'] != 'help']
                if defect == 'no_back_path':
                    flow['transitions'].append({'from': 'help', 'to': 'success', 'trigger': 'finish'})
            elif defect in {'missing_error_state', 'missing_empty_state'}:
                removed = 'error' if defect == 'missing_error_state' else 'empty'
                flow['screens'] = [s for s in flow['screens'] if s['id'] != removed]
                flow['transitions'] = [t for t in flow['transitions'] if removed not in (t['from'], t['to'])]
            elif defect == 'unreachable':
                flow['screens'].append({'id': 'orphan', 'title': f'{product}: hidden settings', 'kind': 'detail'})
            else:
                next(t for t in flow['transitions'] if t['trigger'] == 'delete')['to'] = 'success'
                flow['screens'] = [s for s in flow['screens'] if s['id'] != 'confirm']
                flow['transitions'] = [t for t in flow['transitions'] if t['from'] != 'confirm']
        flow['planted'] = planted
        flawed.append(flow)
    return flawed, fixed


def main():
    for name, data in zip(('flows.json', 'flows_fixed.json'), make()):
        with Path(__file__).with_name(name).open('w', encoding='utf-8', newline='\n') as stream:
            stream.write(json.dumps(data, indent=2) + '\n')


if __name__ == '__main__':
    main()
