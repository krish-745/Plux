import json, csv
from pathlib import Path
from . import generate
def test_shape_and_determinism():
 a=generate.generate(0); b=generate.generate(0); assert a==b and len(a)==45
 skills={r['skill_id'] for r in csv.DictReader(open('/Users/nihar/.claude/plans/core-engg-lanes/refs/skills_me_common_cs.csv')) if r['course_id']=='MEX14'}
 assert {t['skill'] for x in a for t in x['tests']} <= skills
 for x in a:
  assert x['status']=='proposed' and x['source_url'] and x['as_of']=='2026-12-04' and x['checked_by']
  if x['format']=='mcq': assert len(x['options'])==4 and len(set(x['options']))==4 and x['options']['ABCD'.index(x['answer'])]==x['options'][[r=='correct computed value' for r in x['distractor_reasons']].index(True)]
def test_written_jsonl():
 rows=[json.loads(x) for x in Path(__file__).with_name('out.jsonl').read_text().splitlines()]; assert rows==generate.generate(0)
