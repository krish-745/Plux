"""Append 15 synthetic supplementary profiles (C155-C169) aimed at the survey gaps:
goal changes (survey: about half changed goal once or more), backlogs, low weekly hours, higher CGPA.
Clones non-CSE C-profiles and changes only history, backlogs, hours and CGPA. Existing records are not touched.
usage: python -I data/tools/add_survey_gap_cases.py data/student_profiles.json"""
import json,sys,copy
f=sys.argv[1];raw=open(f,encoding='utf8').read();P=json.loads(raw)
if any(p['id']=='C155' for p in P):sys.exit('already added')
by={p['id']:p for p in P}
J={'sde':'sde','designer':'designer','quant':'quant','startup':'startup','civil_services':'upsc','ai_engineer':'ai'}
def ev(v,src='self_declared',s='weak'):return {'value':v,'source':src,'strength':s,'as_of':'2026-12-05'}
def h(t,until):return {'type':t,'journey':J[t],'until':until,'source':'self_declared','strength':'weak','as_of':until}
def mk(i,base,cgpa,hist=(),backlog=False,hours=None,cert=None):
    p=copy.deepcopy(by[base]);p['id']=i
    p['cgpa']={'value':cgpa,'source':'transcript','strength':'strong','as_of':'2026-12-05'}
    p['goal']['history']=[h(t,u) for t,u in hist]
    if hist:p['goal']['held_since_months']=3
    if cert:p['goal']['certainty']=cert
    if backlog:
        code=p['courses_completed'][2]['code'];p['backlogs']=[code];p['courses_completed'][2]['grade_point']=0
    else:p['backlogs']=[]
    if hours is not None:p['constraints']['hours_per_week']=ev(hours)
    return p
R=[('C155','C001',7.0,[('designer','2026-02-01'),('quant','2026-08-01')],0,2),
('C156','C007',8.6,[('sde','2026-05-01')],0,4),
('C157','C009',8.2,[('civil_services','2026-04-01')],0,3),
('C158','C010',6.0,[('designer','2026-03-01'),('sde','2026-09-01')],1,2),
('C159','C011',8.8,[('startup','2026-06-01')],0,12),
('C160','C013',7.2,[('sde','2026-01-15'),('quant','2026-05-15'),('designer','2026-09-15')],0,2),
('C161','C014',7.9,[('quant','2026-07-01')],0,6),
('C162','C017',6.4,[('sde','2026-06-01')],1,5),
('C163','C018',8.4,[('startup','2026-02-01'),('ai_engineer','2026-08-01')],0,1),
('C164','C022',9.1,[('sde','2026-10-01')],0,8),
('C165','C023',6.6,[('quant','2026-09-01')],1,2),
('C166','C001',8.0,[('civil_services','2026-05-01')],0,10),
('C167','C013',8.5,[('designer','2026-03-01'),('startup','2026-10-01')],0,2),
('C168','C018',7.8,[('sde','2026-08-01')],0,5),
('C169','C023',7.4,[('civil_services','2026-01-01'),('sde','2026-05-01'),('ai_engineer','2026-10-01')],0,3,'undecided')]
new=[mk(r[0],r[1],r[2],r[3],bool(r[4]),r[5],r[6] if len(r)>6 else None) for r in R]
P+=new
open(f,'w',encoding='utf8',newline='').write(json.dumps(P,indent=2,ensure_ascii=False)+('\n' if raw.endswith('\n') else ''))
print('added',len(new))
