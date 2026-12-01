import json,glob,collections,math,os
S=os.path.dirname(os.path.abspath(__file__))
meta={}
for f in sorted(glob.glob(S+'/batches/b??.jsonl')):
    for l in open(f): x=json.loads(l); meta[x['id']]=(x['dept'],x['type'],x['source'])
strata=json.load(open(S+'/strata.json'))  # "d|t|s":[N,n]
hk={}
for f in sorted(glob.glob(S+'/results/b??.jsonl')):
    for l in open(f):
        if l.strip(): r=json.loads(l); hk[r['id']]=r['verdict']
sn={}
for f in sorted(glob.glob(S+'/adj_results/a?.jsonl')):
    for l in open(f):
        if l.strip(): r=json.loads(l); sn[r['id']]=r
sel=json.load(open(S+'/adj/selection.json'))
CAT={'CORRECT':'ok','WRONG_KEY':'key','KEY_PARTLY_WRONG':'key','AMBIGUOUS':'amb','NEEDS_MISSING_CONTEXT':'ctx','BROKEN_QUESTION':'ctx'}
cats=['ok','key','amb','ctx']
aud=[i for i in sel['audit'] if i in sn]
audc=collections.Counter(CAT[sn[i]['verdict']] for i in aud)
na=len(aud); m={c:audc[c]/na for c in cats}
print('audit n',na,dict(audc))
fl=[i for i in sel['flagged']+sel.get('flagged_late',[]) if i in sn]
print('flagged adjudicated',len(fl),collections.Counter(sn[i]['verdict'] for i in fl))
print('haiku->sonnet on flagged', collections.Counter((hk[i],sn[i]['verdict']) for i in fl).most_common(12))
# per-item probabilities
P={}
for i,v in hk.items():
    if i in sn: P[i]={c:float(CAT[sn[i]['verdict']]==c) for c in cats}
    elif v=='CORRECT': P[i]=dict(m)
    else: P[i]={c:float(CAT[v]==c) for c in cats}  # unadjudicated flagged: fall back to haiku
def est(keyf):
    G=collections.defaultdict(lambda:[0.0,0.0,{c:0.0 for c in cats},0])
    for i,p in P.items():
        d,t,s=meta[i]; N,n=strata['|'.join((d,t,s))]; w=N/n
        g=G[keyf(d,t,s)]; g[0]+=w; g[3]+=1
        for c in cats: g[2][c]+=w*p[c]
    out={}
    for k,g in G.items():
        r={c:g[2][c]/g[0] for c in cats}; out[k]=(g[3],round(g[0]),r)
    return out
def wilson(p,n,z=1.96):
    den=1+z*z/n; c=(p+z*z/(2*n))/den; h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den; return max(0,c-h),min(1,c+h)
def show(name,f):
    print('\n##',name)
    for k,(n,N,r) in sorted(est(f).items(),key=lambda x:-x[1][1]):
        bad=1-r['ok']; lo,hi=wilson(bad,n); klo,khi=wilson(r['key'],n)
        print(f"{str(k):28s} sample {n:4d} pop {N:5d} | not usable {bad:5.1%} [{lo:.0%}-{hi:.0%}] | key wrong {r['key']:5.1%} [{klo:.0%}-{khi:.0%}] | ambiguous {r['amb']:5.1%} | missing context/broken {r['ctx']:5.1%}")
show('overall',lambda d,t,s:'all')
show('department',lambda d,t,s:d)
show('type',lambda d,t,s:t)
show('source',lambda d,t,s:s)
show('source x type',lambda d,t,s:(s,t))
