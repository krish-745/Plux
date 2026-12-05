"""Write data/profile_edge_tags.csv from data/student_profiles.json (one row per profile).
Rules (all derived from the profile, no manual labels):
 backlog: backlogs list not empty | goal_change: goal.history not empty
 near_cutoff: CGPA within 0.3 of an eligibility min_cgpa | out_of_programme: programme.in_mvp is false
 claim_exceeds_test (a visible-data proxy for interest vs evidence; the repo's own IVE case needs hidden keys we do not ship): a self-declared skill at intermediate/advanced whose diagnostic score is under 40%
 undecided_goal: goal.certainty is undecided | no_cgpa: CGPA not shared
source_set: evaluated_144 = the profiles the evals/students checks ran on; supplement = C145 onward, added for the export only, never run through those evals.
usage: python -I data/tools/make_edge_tags.py data/student_profiles.json data/profile_edge_tags.csv"""
import json,sys,csv
DERIVED={'C145':'C002','C146':'C001','C147':'C006','C148':'C004','C149':'C005','C150':'C004','C151':'C003','C152':'C002','C153':'C006','C154':'C003','C155':'C001','C156':'C007','C157':'C009','C158':'C010','C159':'C011','C160':'C013','C161':'C014','C162':'C017','C163':'C018','C164':'C022','C165':'C023','C166':'C001','C167':'C013','C168':'C018','C169':'C023'}
P=json.load(open(sys.argv[1],encoding='utf8'))
def tags(p):
    t=[];c=(p.get('cgpa') or {}).get('value')
    if p['backlogs']:t.append('backlog')
    if p['goal']['history']:t.append('goal_change')
    if c is not None and any(e.get('min_cgpa') and abs(e['min_cgpa']-c)<=0.3 for e in p['constraints'].get('eligibility',[])):t.append('near_cutoff')
    d={x['card']:x['score_pct'] for x in p['diagnostic']}
    if any(s['level'] in('intermediate','advanced') and d.get(s['card'],100)<40 for s in p['skill_claims']):t.append('claim_exceeds_test')
    if not p['programme']['in_mvp']:t.append('out_of_programme')
    if p['goal']['certainty']=='undecided':t.append('undecided_goal')
    if c is None:t.append('no_cgpa')
    return t
with open(sys.argv[2],'w',newline='',encoding='utf8') as f:
    w=csv.writer(f,lineterminator='\n');w.writerow(['id','source_set','derived_from','edge_tags'])
    for p in P:w.writerow([p['id'],'supplement' if p['id'][0]=='C' and int(p['id'][1:])>=145 else 'evaluated_144',DERIVED.get(p['id'],''),';'.join(tags(p))])
