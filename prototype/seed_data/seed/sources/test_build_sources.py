import csv,json,glob, re, subprocess, pathlib
ROOT=pathlib.Path(__file__).parents[2]
OUT=ROOT/'seed'/'sources'
def rows(p):
 with open(p,newline='',encoding='utf8') as f:return list(csv.DictReader(f))
def test_sha_coverage():
 expected=set()
 for p in glob.glob(str(ROOT/'seed_data'/'kg'/'*'/'documents.json'))+glob.glob(str(ROOT/'seed_data'/'kg'/'*'/'kg_resources.json'))+glob.glob(str(ROOT/'seed_data'/'kg'/'*'/'kg_question_sources.json')):
  for x in json.load(open(p)):
   if x.get('sha256'): expected.add(x['sha256'])
 got=[r['sha256'] for r in rows(OUT/'file_sources.csv')]
 assert expected <= set(got)
 assert len(got)==len(set(got))
def test_integrity():
 c=rows(OUT/'collections.csv'); f=rows(OUT/'file_sources.csv'); d=rows(ROOT/'data'/'sources.csv'); ids={r['source_id'] for r in c}
 assert all(r['source_id'] in ids for r in f)
 for rs in (c,f,d):
  assert all(all(v!='' for v in r.values()) for r in rs)
  for r in rs:
   date=r.get('as_of',r.get('retrieved')); assert date == 'unknown' or re.fullmatch(r'\d{4}-\d\d-\d\d',date)
   if 'as_of_basis' in r: assert r['as_of_basis'] in {'retrieved','packaged','unknown'}
   text=' '.join(r.values()); assert not re.search(r'\b[A-Z]{2}\d{4}\b',text)
 for r in d:
  if r['source_id'] not in {x['source_id'] for x in c if x['publisher']=='external'}: assert '<institute-host>' in r['locator'] or r['source_id'].startswith('SRC-RULES-')
def test_check():
 assert subprocess.run(['python3',str(OUT/'build_sources.py'),'--check'],cwd=ROOT).returncode==0
