import json,csv,re,sys,subprocess,collections
sys.path.insert(0,'ops/audits/2026-12-04-contract-audit/raw/spec')
R='ops/audits/2026-12-04-contract-audit/raw/'
rd=lambda p:list(csv.DictReader(open(R+'spec/'+p,encoding='utf8'),delimiter='\t'))
mp=rd('map.tsv'); sc=rd('screens.tsv')
sp=lambda s:[x.strip() for x in s.split(';') if x.strip()]
def rk(s):
    m,p=s.split(None,1); return m.upper()+' '+p.split('?')[0].rstrip('/')
ops=[l.split('\t') for l in open(R+'routes.tsv',encoding='utf8').read().splitlines()[1:]]
opkeys={m+' '+p:(t,i) for m,p,t,i in ops}
# 2 spec-join
rid={};route2rid=collections.defaultdict(list);screen2={s['screen']:{'files':[s['mvp_file']],'title':s['title'],'rids':set(sp(s['rids'])),'routes':set()} for s in sc}
for r in mp:
    rs=[rk(x) for x in sp(r['routes'])]
    rid[r['rid']]={'area':r['area'],'status':r['status'],'owner':r['owner'],'routes':rs,'screens':sp(r['screens']),'route_none':not rs}
    for x in rs: route2rid[x].append(r['rid'])
    for s in sp(r['screens']):
        if s in screen2:
            screen2[s]['rids'].add(r['rid']); screen2[s]['routes'].update(rs)
        else: screen2.setdefault(s,{'files':[],'title':'(not in screens.tsv)','rids':set([r['rid']]),'routes':set(rs)})
for s in sc:
    for x in screen2[s['screen']]['rids']:
        screen2[s['screen']]['routes'].update(rid.get(x,{}).get('routes',[]))
route2screen=collections.defaultdict(set)
for s,v in screen2.items():
    for x in v['routes']: route2screen[x].add(s)
j={'rids':rid,'screens':{k:{**v,'rids':sorted(v['rids']),'routes':sorted(v['routes'])} for k,v in screen2.items()}}
json.dump(j,open(R+'spec-join.json','w',encoding='utf8'),indent=1)
# 3 crosswalk
st=json.load(open('frontend/src/studio/status.json',encoding='utf8'))
def rids_of(t):
    out=set()
    for a,b in re.findall(r'R-(\d{3})(?:[^\w\s,;.]{1,2}(\d{3}))?',t or ''):
        out.add('R-'+a)
        if b and int(b)>int(a) and int(b)-int(a)<30: out.update('R-%03d'%n for n in range(int(a),int(b)+1))
    return out
umb={'studio','todo'}
scr_ids={s['screen'] for s in sc}
cw={'places':[],'features':[]};used=set();fm=0;ft=0
for p in st['places']:
    ps=p['screen']; hit=ps in scr_ids
    cand=[x for x in scr_ids if x==p['id'] or x.startswith(p['id']+'-')]
    cw['places'].append({'id':p['id'],'label':p['label'],'status_screen':ps,'t161_match':ps if hit else None,'same_id_screens':sorted(cand),'n_features':len(p['features'])})
    if hit: used.add(ps)
    used.update(cand if p['id']=='dock' else [])
    for f in p['features']:
        ft+=1
        rs=rids_of(f['src']+' '+f['name'])
        ov=collections.Counter()
        for s,v in screen2.items():
            if s in umb or s==ps: continue
            n=len(rs&v['rids'])
            if n: ov[s]=n
        op=(f['open'] or '')
        hashscr=[s for s in scr_ids if s!='map' and re.search(r'#'+p['id']+'/'+s.split('-')[-1]+r'\b',op)]
        primary=ps if hit else None
        rule='place.screen id' if hit else None
        if primary: fm+=1
        cw['features'].append({'place':p['id'],'feature':f['id'],'name':f['name'],'src':f['src'],'wiring':f['wiring'],'primary_screen':primary,'rule':rule,'rids_in_src':sorted(rs),'extra_screens_by_rid':[s for s,_ in ov.most_common(3)],'screens_by_open_hash':hashscr,'rids_with_no_t161_row':sorted(r for r in rs if r not in rid)})
        used.update(x for x in cw['features'][-1]['extra_screens_by_rid']+hashscr)
# fine-grained: features with any extra screen
cw['summary']={'places':len(st['places']),'places_matched':sum(1 for x in cw['places'] if x['t161_match']),'features':ft,'features_matched_via_place_screen':fm,
 'features_with_extra_rid_screen':sum(1 for f in cw['features'] if f['extra_screens_by_rid']),
 'features_no_rid_at_all':sum(1 for f in cw['features'] if not f['rids_in_src']),
 't161_screens':len(scr_ids),'t161_screens_reached':sorted(used&scr_ids),'t161_screens_unmatched':sorted(scr_ids-used),
 'places_screen_conflicts':[x['id']+': status.json says '+x['status_screen']+', T161 has same-id screen '+','.join(x['same_id_screens']) for x in cw['places'] if x['same_id_screens'] and x['status_screen'] not in x['same_id_screens']]}
json.dump(cw,open(R+'crosswalk.json','w',encoding='utf8'),indent=1,ensure_ascii=False)
print(json.dumps(cw['summary'],indent=1))
# 4 buckets
import os
test_text={}
for root in ['prototype/api/tests','tests','prototype','evals','scripts','frontend/src']:
    for dp,dn,fn in os.walk(root):
        dn[:]=[d for d in dn if d not in('node_modules','.git','__pycache__','dist')]
        for f in fn:
            if f.endswith(('.py','.ts','.tsx','.js','.sh','.md')):
                test_text[os.path.join(dp,f).replace('\\','/')]=open(os.path.join(dp,f),encoding='utf8',errors='ignore').read()
def pat(path):
    # literal prefix before first {param}, plus regex for full path
    rx=re.escape(path); rx=re.sub(r'\\\{[^}]+\\\}',r'[^/\\s"\']+',rx); return re.compile(rx), path.split('{')[0].rstrip('/')
res={}
for m,p,t,i in ops:
    k=m+' '+p; tags=t.split(',') if t else []
    rule=None;ev=None
    isadm=p.startswith('/api/admin') or any('admin' in x.lower() for x in tags) or '/admin/' in p
    if isadm: rule='admin-only: /admin path or admin tag'; ev=route2rid.get(k) or []
    if rule is None and k in route2rid:
        rule='user: has R-ID';ev=route2rid.get(k) or []
    if rule is None and k in route2screen: rule='user: mapped screen';ev=sorted(route2screen[k])
    isadm=p.startswith('/api/admin') or any('admin' in x.lower() for x in tags) or '/admin/' in p
    isint=bool(re.search(r'^/(health|healthz|debug|docs|openapi|redoc|metrics|ops|proxy)|/(health|debug|proxy|ops)(/|$)|/api/(health|debug|ops|proxy)',p)) or any(x.lower() in('health','debug','ops','proxy','internal') for x in tags)
    if rule is None and isint: rule='internal: health/debug/proxy/ops path or tag'
    if rule is None:
        rx,pre=pat(p); hits=[]
        for f,txt in test_text.items():
            if f.startswith('prototype/api/tests') or f.startswith('tests') or f.startswith('evals') or f.startswith('frontend/src') or f.startswith('scripts'):
                if rx.search(txt): hits.append(f)
        if hits: rule='user: no R-ID, referenced by '+('frontend (unmapped-live)' if any(h.startswith('frontend') for h in hits) else 'tests/scripts only');ev=hits[:6]
        else: rule='dead: no R-ID, no screen, no reference'
    b=rule.split(':')[0]
    # admin routes w/ R-ID stay user per rule order? record both
    res[k]={'bucket':b,'rule':rule,'evidence':ev,'tags':tags,'opId':i,'is_admin_path':isadm,'rids':route2rid.get(k,[])}
json.dump(res,open(R+'route-buckets.json','w',encoding='utf8'),indent=1)
print(len(res),collections.Counter(v['bucket'] for v in res.values()))
print(collections.Counter(v['rule'] for v in res.values()))
print('built/shadow with no route:',[r for r,v in rid.items() if v['route_none'] and v['status'] in('built','shadow')])
print('route none by status',collections.Counter(v['status'] for v in rid.values() if v['route_none']))
