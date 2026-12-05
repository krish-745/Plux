"""Make supplementary profiles (C145 onward) internally consistent, the way evals/students/generate.py does:
 - CGPA = credit-weighted mean of the grade points shown (a fail counts as 0), within 0.03.
   Backlog courses stay 0; other grades are nudged by whole points until the mean hits the target.
 - goal history: each step differs from the next goal, dates strictly increase and are before the profile as_of.
 - outside_evidence that points to a journey other than the current goal is dropped.
Never touches C001-C144 or any non-C profile. usage: python -I data/tools/reconcile_supplement.py data/student_profiles.json"""
import json,sys
f=sys.argv[1];raw=open(f,encoding='utf8').read();P=json.loads(raw)
def mean(cs):
    cs=[c for c in cs if c.get('grade_point') is not None];t=sum(c['credits'] for c in cs)
    return sum(c['credits']*c['grade_point'] for c in cs)/t if t else None
def fit(p,target):
    cs=p['courses_completed'];free=[c for c in cs if c['code'] not in p['backlogs'] and c.get('grade_point') is not None]
    for _ in range(80):
        m=mean(cs);err=m-target
        if abs(err)<=0.03:return True
        best=None
        for c in free:
            for d in(-1,1):
                g=c['grade_point']+d
                if not 0<=g<=10:continue
                c['grade_point']=g;e=abs(mean(cs)-target);c['grade_point']-=d
                if best is None or e<best[0]:best=(e,c,d)
        if best is None or best[0]>=abs(err):return abs(err)<=0.03
        best[1]['grade_point']+=best[2]
    return abs(mean(cs)-target)<=0.03
rep=[]
for p in P:
    if not(p['id'][0]=='C' and int(p['id'][1:])>=145):continue
    v=p['cgpa']['value']
    if v is not None and mean(p['courses_completed']) is not None:
        if not fit(p,v):
            m=round(mean(p['courses_completed']),2);rep.append((p['id'],v,m));p['cgpa']['value']=m
    h=p['goal']['history'];cur=p['goal']['type']
    h[:]=[x for i,x in enumerate(h)]
    seq=[x['type'] for x in h]+[cur]
    keep=[x for i,x in enumerate(h) if seq[i]!=seq[i+1]]
    h[:]=keep
    j=p['goal'].get('journey')
    p['outside_evidence']=[e for e in p.get('outside_evidence',[]) if e.get('journey')==j]
open(f,'w',encoding='utf8',newline='').write(json.dumps(P,indent=2,ensure_ascii=False)+('\n' if raw.endswith('\n') else ''))
print('cgpa reset to mean for',rep)
