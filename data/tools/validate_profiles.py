"""Validate student_profiles.json. usage: python -I data/tools/validate_profiles.py data/student_profiles.json data/tools"""
import json,sys,re,collections as C,os
P=json.load(open(sys.argv[1],encoding='utf8')); kb=sys.argv[2]
codes={l.strip() for l in open(os.path.join(kb,'kb_course_codes.txt'))}
err=[];warn=[]
def E(i,m):err.append(f"{i}: {m}")
ids=[p['id'] for p in P]
for i,n in C.Counter(ids).items():
    if n>1:E(i,'duplicate id')
v=lambda x:x.get('value') if isinstance(x,dict) else x
for p in P:
    i=p['id']
    if p.get('synthetic') is not True:E(i,'not marked synthetic')
    c=v(p.get('cgpa'))
    if c is not None and not 0<=c<=10:E(i,f'cgpa {c}')
    if not 1<=p['year']<=5:E(i,f"year {p['year']}")
    if not 1<=p['semester']<=10:E(i,f"semester {p['semester']}")
    if not isinstance(p.get('backlogs'),list):E(i,'backlogs not a list')
    h=v(p['constraints'].get('hours_per_week'))
    if h is None or not 0<=h<=60:E(i,f'hours {h}')
    if not p['goal'].get('type'):warn.append(f"{i}: no goal type")
    unk=[x['code'] for x in p['courses_completed'] if x['code'] not in codes]
    if unk:E(i,f'course codes not in KB: {sorted(set(unk))}')
    for x in p['courses_completed']:
        g=x.get('grade_point')
        if g is None:warn.append(f"{i}: {x['code']} no grade_point")
        elif not 0<=g<=10:E(i,f'grade_point {g}')
    cs=[x for x in p['courses_completed'] if x.get('grade_point') is not None]
    tc=sum(x['credits'] for x in cs)
    if c is not None and tc:
        m=sum(x['credits']*x['grade_point'] for x in cs)/tc
        if abs(c-m)>0.06:E(i,f'cgpa {c} != credit-weighted mean of grades {m:.2f}')
    h=p['goal'].get('history') or []
    seq=[x['type'] for x in h]+[p['goal'].get('type')]
    dates=[x['until'] for x in h]
    if dates!=sorted(set(dates)):E(i,'goal history dates not strictly increasing')
    if any(a==b for a,b in zip(seq,seq[1:])):E(i,'goal history step equals the next goal')
blob=json.dumps(P)
for pat,n in[(r'[\w.+-]+@[\w-]+\.[\w.]+','email'),(r'\b\d{2}[A-Za-z]{2,4}\d{3,5}\b','roll-like'),(r'[A-Za-z]:\|/Users/|/home/','path'),(r'(?i)\bIIT\b|indian institute','institute name')]:
    m=re.findall(pat,blob)
    if m:E('*',f'{n}: {sorted(set(m))[:5]}')
print(f"profiles={len(P)} kb_codes={len(codes)} errors={len(err)} warnings={len(warn)}")
for e in err[:40]:print('ERR',e)
for w in warn[:10]:print('WARN',w)
sys.exit(1 if err else 0)
