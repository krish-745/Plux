"""Append 10 synthetic edge-case profiles (C145-C154) to data/student_profiles.json.
Deterministic: clones existing synthetic profiles and changes only the edge-case fields.
Does not touch existing records. Run once: python -I data/tools/add_edge_cases.py data/student_profiles.json"""
import json,sys,copy
f=sys.argv[1];raw=open(f,encoding='utf8').read();P=json.loads(raw)
if any(p['id']=='C145' for p in P):sys.exit('already added')
by={p['id']:p for p in P}
def ev(v,src='self_declared',s='weak'):return {'value':v,'source':src,'strength':s,'as_of':'2026-12-04'}
def hist(t,j,until):return {'type':t,'journey':j,'until':until,'source':'self_declared','strength':'weak','as_of':until}
def mk(i,base,tags,**ch):
    p=copy.deepcopy(by[base]);p['id']=i;p['edge_tags']=tags
    if 'cgpa' in ch:p['cgpa']=ev(ch['cgpa'],'transcript','strong')
    if 'goal' in ch:p['goal'].update(ch['goal'])
    if 'backlogs' in ch:
        p['backlogs']=ch['backlogs']
        for c in p['courses_completed']:
            if c['code'] in ch['backlogs']:c['grade_point']=0
    if 'elig' in ch:p['constraints']['eligibility']=[{'what':ch['elig'][0],'min_cgpa':ch['elig'][1],'source':'assumed','strength':'medium','as_of':'2026-12-04','replace_with':'stream 3 rules'}]
    if 'hours' in ch:p['constraints']['hours_per_week']=ev(ch['hours'])
    if 'interest' in ch:p['interests']=[ev(ch['interest'])]
    if 'claims' in ch:p['skill_claims']=[{'card':c,'level':l,'source':'self_declared','strength':'weak','as_of':'2026-12-04'} for c,l in ch['claims']]
    return p
def codes(b,n):return [c['code'] for c in by[b]['courses_completed']][:n]
new=[
 mk('C145','C002',['backlog'],cgpa=6.1,backlogs=codes('C002',2)[1:2]+codes('C002',3)[2:3]),
 mk('C146','C001',['backlog','near_cutoff'],cgpa=6.6,backlogs=codes('C001',3)[2:3],elig=('computing minor',6.5),hours=6),
 mk('C147','C006',['backlog','goal_change'],cgpa=6.3,backlogs=codes('C006',2)[1:2],goal={'history':[hist('quant','quant','2026-05-01')],'held_since_months':3}),
 mk('C148','C004',['near_cutoff'],cgpa=7.49,elig=('computing minor',7.5)),
 mk('C149','C005',['near_cutoff'],cgpa=7.5,elig=('computing minor',7.5)),
 mk('C150','C004',['near_cutoff','goal_change'],cgpa=7.52,elig=('computing minor',7.5),goal={'history':[hist('sde','sde','2026-03-01'),hist('designer','designer','2026-09-01')],'held_since_months':3}),
 mk('C151','C003',['goal_change','undecided'],cgpa=6.9,goal={'certainty':'undecided','history':[hist('startup','startup','2026-01-15'),hist('civil_services','upsc','2026-06-01'),hist('quant','quant','2026-10-01')],'held_since_months':1}),
 mk('C152','C002',['interest_evidence_conflict'],cgpa=6.4,interest='Machine learning research',claims=[('recursion','advanced'),('databases','advanced')]),
 mk('C153','C006',['interest_evidence_conflict','backlog'],cgpa=6.2,backlogs=codes('C006',2)[0:1],interest='Competitive programming',claims=[('search_trees','advanced')]),
 mk('C154','C003',['goal_change','near_cutoff'],cgpa=7.51,elig=('computing minor',7.5),goal={'history':[hist('ai_engineer','ai','2026-08-01')],'held_since_months':3}),
]
P+=new
open(f,'w',encoding='utf8',newline='').write(json.dumps(P,indent=2,ensure_ascii=False)+('\n' if raw.endswith('\n') else ''))
print('added',len(new))
