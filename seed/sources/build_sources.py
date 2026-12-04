#!/usr/bin/env python3
import csv,json,glob,os,re,sys,hashlib,subprocess
from urllib.parse import urlparse
from collections import defaultdict,Counter
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT=os.path.join(ROOT,'seed','sources'); DATA=os.path.join(ROOT,'data')

def read(p):
 try:
  with open(p,encoding='utf-8') as f:return json.load(f)
 except:return []
_GITCACHE={}
def gitdate(p):
 if p in _GITCACHE:return _GITCACHE[p]
 try:
  v=subprocess.check_output(['git','log','-1','--format=%cs','--',os.path.relpath(p,ROOT)],cwd=ROOT,text=True).strip() or 'unknown'
  _GITCACHE[p]=v.strip() or 'unknown'; return _GITCACHE[p]
 except:
  _GITCACHE[p]='unknown'; return 'unknown'
# tech-3, 2026-12-05: past papers were reachable only on the institute network, or on a student-made portal
# that needs an institute email login. Neither is public without a login (PS 2.1); the product lead decides use.
PAPER_ACCESS='institute network or institute-email login'
PAPER_TYPES={'exam_paper','exam','exam_solution'}
OPEN=('cc-','cc0','mit','apache','bsd','gpl','public domain','unlicense','ogl','mpl','isc','psf','matplotlib','zlib')
def access(lic,url=''):
 l=(lic or '').lower()
 if re.search(r'(^|[-_ ])nc([-_ ]|$)',l):return 'non-commercial'
 if any(x in l for x in OPEN): return 'public'
 if url.startswith('http') and (not lic or l in ('unknown','proprietary')):return 'link only'
 return 'unknown'
def slug(s): return re.sub(r'[^a-z0-9]+','-',s.lower()).strip('-')[:42] or 'source'
def hostgroup(url):
 u=urlparse(url); host=u.netloc.lower(); parts=[x for x in u.path.split('/') if x]
 if host in {'github.com','gitlab.com','bitbucket.org'} and parts:return host+'/'+parts[0]
 if 'youtube' in host and parts:return host+'/'+parts[0]
 return host

def main(check=False,OUT=OUT,DATA=DATA):
 graphs=[]; docs=[]; resources=[]; qs=[]; courses=[]
 for p in sorted(glob.glob(os.path.join(ROOT,'seed_data','kg','*'))):
  if not os.path.isdir(p):continue
  g=os.path.basename(p); graphs.append(g)
  docs += [(g,x,gitdate(os.path.join(p,'documents.json'))) for x in read(os.path.join(p,'documents.json'))]
  resources += [(g,x) for x in read(os.path.join(p,'kg_resources.json'))]
  qs += [(g,x) for x in read(os.path.join(p,'kg_question_sources.json'))]
  courses += [(g,x) for x in read(os.path.join(p,'kg_courses.json'))]
 res_by_sha={x.get('sha256'):(g,x) for g,x in resources if x.get('sha256')}
 doc_by_sha={x.get('sha256'):(g,x,d) for g,x,d in docs if x.get('sha256')}
 collections={}; files={}
 def add(cid,title,kind,pub,lic,loc,asof,basis,rows):
  if cid not in collections: collections[cid]=dict(source_id=cid,title=title,kind=kind,publisher=pub,licence=lic or 'unknown',locator=loc or '<institute-host>/…',as_of=asof or 'unknown',as_of_basis=basis or 'unknown',access=access(lic,loc),rows=rows)
 def ext(g,x):
  u=x.get('url'); key=hostgroup(u); sid='SRC-'+slug(key); kind='repo' if any(z in u for z in ['github','gitlab','bitbucket']) else ('video' if 'youtube' in u else 'site')
  add(sid,key,kind,'external',x.get('licence'),'https://'+key if '/' in key else 'https://'+key,gitdate(os.path.join(ROOT,'seed_data','kg',g,'kg_resources.json')),'packaged',0); return sid
 for g,x in resources:
  if x.get('url'): ext(g,x)
 for g,x in courses:
  if x.get('url'):
   # course URLs are represented as collections when not already present
   ext(g,{'url':x['url'],'licence':x.get('licence')})
 # institute docs grouped by doc_type
 for g,x,d in docs:
  sh=x.get('sha256'); r=res_by_sha.get(sh)
  if r: sid=ext(r[0],r[1]); loc=r[1].get('url') or '<institute-host>/…'; lic=r[1].get('licence') or 'unknown'; aso=gitdate(os.path.join(ROOT,'seed_data','kg',r[0],'kg_resources.json')); basis='packaged'
  else:
   typ=x.get('doc_type') or 'unknown'; sid='SRC-INSTITUTE-'+slug(typ); add(sid,'Institute '+typ,'site','institute','unknown','<institute-host>/…',d,'packaged',0); loc='<institute-host>/…';lic='unknown';aso=d;basis='packaged'
  acc=PAPER_ACCESS if (not r and x.get('doc_type') in PAPER_TYPES) else access(lic,loc)
  files[sh]=dict(sha256=sh,source_id=sid,graph=g,title=x.get('title') or 'unknown',doc_type=x.get('doc_type') or 'unknown',licence=lic,locator=loc,as_of=aso,as_of_basis=basis,access=acc)
 # question-only hashes
 for g,q in qs:
  sh=q.get('sha256');
  if sh and sh not in files:
   dg=doc_by_sha.get(sh); x=dg[1] if dg else {}; d=dg[2] if dg else 'unknown'; files[sh]=dict(sha256=sh,source_id='SRC-INSTITUTE-'+slug(x.get('doc_type') or 'unknown'),graph=g,title=x.get('title') or 'unknown',doc_type=x.get('doc_type') or 'unknown',licence='unknown',locator='<institute-host>/…',as_of=d,as_of_basis='packaged',access='unknown')
 # rows counts; licence and access are the most common among the collection's files
 counts=Counter(f['source_id'] for f in files.values())
 for sid,n in counts.items():
  if sid in collections:
   c=collections[sid]; mine=[f for f in files.values() if f['source_id']==sid]
   c['rows']=n
   c['licence']=Counter(f['licence'] for f in mine).most_common(1)[0][0]
   c['access']=Counter(f['access'] for f in mine).most_common(1)[0][0]
 # rules
 reg=subprocess.check_output(['git','show','origin/wbs/3.6-rules-on-base:seed/rules/sources.csv'],cwd=ROOT,text=True)
 for row in csv.DictReader(reg.splitlines()):
  k=row['source_key']; sid='SRC-RULES-'+k; loc=row.get('locator') or '<institute-host>/…'; add(sid,row.get('title') or k,'site','institute','unknown',loc,row.get('retrieved') or 'unknown','retrieved' if row.get('retrieved') else 'unknown',1)
  collections[sid]['access']='unknown'; files.setdefault(row.get('sha256'),dict(sha256=row.get('sha256') or 'unknown',source_id=sid,graph='rules',title=row.get('title') or k,doc_type='rule',licence='unknown',locator=loc,as_of=row.get('retrieved') or 'unknown',as_of_basis='retrieved' if row.get('retrieved') else 'unknown',access='unknown'))
 def write(path,fields,rows):
  with open(path,'w',newline='',encoding='utf-8') as f:
   w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(sorted(rows,key=lambda r:tuple(r[k] for k in fields)))
 cf=['source_id','title','kind','publisher','licence','locator','as_of','as_of_basis','access','rows']; write(os.path.join(OUT,'collections.csv'),cf,collections.values())
 ff=['sha256','source_id','graph','title','doc_type','licence','locator','as_of','as_of_basis','access']; write(os.path.join(OUT,'file_sources.csv'),ff,files.values())
 ds=['source_id','title','section_or_page','retrieved','sha256','locator','licence','access']; drows=[]
 for c in collections.values():
  if c['source_id'].startswith('SRC-RULES-'):continue
  drows.append(dict(source_id=c['source_id'],title=c['title'],section_or_page=f"{c['rows']} files; per-file list in seed/sources/file_sources.csv",retrieved=c['as_of'],sha256='unknown',locator=c['locator'],licence=c['licence'],access=c['access']))
 for row in csv.DictReader(reg.splitlines()): drows.append(dict(source_id='SRC-RULES-'+row['source_key'],title=row['title'],section_or_page=row['section_or_pages'],retrieved=row['retrieved'] or 'unknown',sha256=row['sha256'] or 'unknown',locator=row['locator'],licence='unknown',access='unknown'))
 write(os.path.join(DATA,'sources.csv'),ds,drows)
 pp=[]
 for g,x,d in docs:
  if x.get('doc_type') in {'exam_paper','exam','exam_solution'} or x.get('sha256') in {q.get('sha256') for _,q in qs}: pp.append({'sha256':x.get('sha256') or 'unknown','graph':g,'title':x.get('title') or 'unknown','course_code':x.get('course_code') or 'unknown','exam_kind':x.get('exam_kind') or 'unknown','exam_year':x.get('exam_year') or 'unknown','public_without_login':'no','how_reached':PAPER_ACCESS})
 write(os.path.join(OUT,'past_papers.csv'),list(pp[0]) if pp else ['sha256','graph','title','course_code','exam_kind','exam_year','public_without_login','how_reached'],pp)
 unk=Counter()
 for c in collections.values():
  for k,v in c.items():
   if v=='unknown':unk[f'collections.{k}']+=1
 for f in files.values():
  for k,v in f.items():
   if v=='unknown':unk[f'file_sources.{k}']+=1
 with open(os.path.join(OUT,'unknowns.md'),'w') as h:
  h.write('# Unknown values\n\n');
  for k,v in sorted(unk.items()):h.write(f'- {k}: {v}\n')
 return 0

def check():
 import tempfile,filecmp
 with tempfile.TemporaryDirectory() as t:
  main(OUT=t,DATA=t)
  pairs=[(os.path.join(t,n),os.path.join(OUT,n)) for n in ('collections.csv','file_sources.csv','past_papers.csv','unknowns.md')]
  pairs.append((os.path.join(t,'sources.csv'),os.path.join(DATA,'sources.csv')))
  stale=[b for a,b in pairs if not (os.path.exists(b) and filecmp.cmp(a,b,shallow=False))]
 for b in stale:print('stale:',os.path.relpath(b,ROOT))
 return 1 if stale else 0
if __name__=='__main__': sys.exit(check() if '--check' in sys.argv else main())
