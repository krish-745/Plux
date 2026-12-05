import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GOAL_DIR = Path(__file__).resolve().parent
def graph_skill_ids():
    import glob
    root = Path(__file__).resolve().parents[3]
    ids = set()
    for f in glob.glob(str(root / "seed_data/kg/*/kg_skills.json")):
        ids |= {s["id"] for s in json.loads(Path(f).read_text())}
    return ids


def load_syllabus():
    return [json.loads(line) for line in (ROOT / 'collected/gate_me_syllabus.jsonl').read_text().splitlines()]


def test_skill_ids_exist_and_weights_are_unique():
    goal = json.loads((GOAL_DIR / 'goal_gate_me.json').read_text())
    valid = graph_skill_ids()
    ids = [entry['skill'] for entry in goal['skills']]
    assert set(ids) <= valid
    assert len(ids) == len(set(ids))
    assert all(entry['w'] in {1.0, 0.7, 0.4, 0.2} for entry in goal['skills'])


def test_every_syllabus_topic_is_mapped_or_unmapped():
    goal = json.loads((GOAL_DIR / 'goal_gate_me.json').read_text())
    unmapped = json.loads((GOAL_DIR / 'unmapped.json').read_text())
    mapped_topics = {entry['syllabus_topic'] for entry in goal['skills']}
    unmapped_topics = {entry['topic'] for entry in unmapped}
    syllabus_topics = {entry['topic'] for entry in load_syllabus()}
    assert mapped_topics | unmapped_topics == syllabus_topics
    assert not mapped_topics & unmapped_topics
    assert all(entry['reason'] for entry in unmapped)


def test_mock_section_counts_and_marks_add_up():
    mock = json.loads((GOAL_DIR / 'mock_gate_me.json').read_text())
    sections = mock['sections']['value']
    question_count = 0
    mark_count = 0
    for section in sections:
        slots = section['slots']['value']
        question_count += sum(slot['item_count'] for slot in slots)
        mark_count += sum(slot['item_count'] * slot['marks'] for slot in slots)
    assert question_count == 65
    assert mark_count == 100
    assert [section['name']['value'] for section in sections] == [
        'General Aptitude', 'Engineering Mathematics', 'ME Technical'
    ]
    assert sections[0]['slots']['value'] == [
        {'item_count': 5, 'marks': 1, 'formats': ['mcq', 'msq', 'numeric'],
         'negative_fraction_by_format': {'mcq': '1/3', 'msq': '0', 'numeric': '0'}},
        {'item_count': 5, 'marks': 2, 'formats': ['mcq', 'msq', 'numeric'],
         'negative_fraction_by_format': {'mcq': '1/3', 'msq': '0', 'numeric': '0'}},
    ]
