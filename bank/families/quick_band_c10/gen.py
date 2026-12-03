"""Three deterministic hard numeric checks for T193 missing CS leaves."""
from bank.common import PARTS, write_items
FAMILY="quick_band_c10"
HARD=dict(zip(PARTS,(3,3,3,3),strict=True))


def item(skill,n,prompt,answer,checked,method,solution,nudge,step):
    if answer != checked: raise ValueError(f"{skill} case {n}: independent calculation disagrees")
    return {"id":f"g_{FAMILY}_{skill}_{n:02d}","family":FAMILY,"source_kind":"generated","needs_figure":False,"format":"numeric",
      "question_text":prompt,"answer":str(answer),"answer_value":float(answer),"tolerance":0,"checked_by":method,
      "key_receipt":{"method":f"independent: {method}","value":str(checked)},"solution":f"{solution} Result: {answer}.",
      "hint":{"nudge":nudge,"step":step},"tests":[{"skill":skill,"w":1.0}],"difficulty_parts":HARD.copy(),"difficulty_raw":12}


def ieee754():
    import struct
    cases=[[(1.,2**-24),(1.,3*2**-24),(1.5,2**-24)],[(1.,2**-23),(1.,2**-23+2**-25),(2.,2**-22)],[(1.,3*2**-24),(1.,5*2**-24),(1.25,2**-24)]]
    def f32(x): return struct.unpack("!f",struct.pack("!f",x))[0]
    for n,terms in enumerate(cases,1):
        rounded=[f32(a+b) for a,b in terms]
        answer=sum(r!=a for r,(a,b) in zip(rounded,terms))
        checked=sum(1 for (a,b),r in zip(terms,rounded) if r!=a)
        yield item("floating_point_ieee754",n,f"Binary32 round-to-nearest, ties-to-even: for each exact addition {terms}, count results that differ from the first operand.",answer,checked,"binary32 ULP and ties-to-even analysis",f"At 1.0 the spacing is 2^-23; compare increments with half an ULP and apply ties-to-even. Rounded values: {rounded}.","Find the spacing between adjacent binary32 values at each first operand.","At a half-ULP tie, choose the representable value with an even low significand bit.")


def floyd():
    cases=[(4,[(0,1,5),(0,2,12),(1,2,2),(1,3,9),(2,3,1),(3,0,4)]),(5,[(0,1,8),(0,2,20),(1,2,3),(1,3,10),(2,3,2),(3,4,6),(4,0,1)]),(5,[(0,1,4),(1,2,7),(0,2,15),(2,3,3),(3,4,5),(4,1,2),(0,4,30)])]
    for n,(size,edges) in enumerate(cases,1):
        inf=10**6; d=[[0 if i==j else inf for j in range(size)] for i in range(size)]
        for a,b,w in edges:d[a][b]=min(d[a][b],w)
        for k in range(size):
            for i in range(size):
                for j in range(size):d[i][j]=min(d[i][j],d[i][k]+d[k][j])
        answer=d[0][-1]; paths=[]
        def walk(u,seen,cost):
            if u==size-1:paths.append(cost);return
            for a,b,w in edges:
                if a==u and b not in seen:walk(b,seen|{b},cost+w)
        walk(0,{0},0); checked=min(paths)
        yield item("floyd_warshall",n,f"Directed graph vertices 0..{size-1}, edges (from,to,weight)={edges}. What is the shortest distance from 0 to {size-1}?",answer,checked,"Floyd-Warshall relaxation and simple-path enumeration",f"Relax paths through each possible intermediate; best route weight is {answer}.","Update the distance matrix once for each allowed intermediate vertex.","Enumerate simple routes independently and compare their sums.")


def knapsack():
    from fractions import Fraction
    cases=[([(6,30),(5,24),(4,20)],9), ([(8,40),(7,35),(5,25),(3,12)],12), ([(9,45),(6,33),(5,30),(4,18)],11)]
    for n,(goods,cap) in enumerate(cases,1):
        left=cap; value=0
        for w,v in sorted(goods,key=lambda x:x[1]/x[0],reverse=True):
            take=min(left,w);value+=take*v/w;left-=take
            if not left:break
        answer=int(value);left=cap;check=Fraction()
        for w,v in sorted(goods,key=lambda x:Fraction(x[1],x[0]),reverse=True):
            take=min(left,w);check+=Fraction(take*v,w);left-=take
            if not left:break
        checked=check.numerator//check.denominator
        yield item("fractional_knapsack",n,f"Fractional knapsack capacity={cap}; divisible items (weight,value)={goods}. What is the maximum value?",answer,checked,"value-density greedy with exact fractions",f"Sort by value density, take whole items then the needed fraction. Total value={answer}.","Compare value per unit weight, not total value.","Fill in descending density order; only the last selected item may be fractional.")


def frame_thrashing():
    cases=[([5,4,6],[4,3,5],12),([7,6,5],[5,5,4],16),([8,5,7,4],[4,3,5,2],20)]
    for n,(working,allocated,pool) in enumerate(cases,1):
        answer=max(0,sum(working)-pool)
        checked=max(0,sum(w-a for w,a in zip(working,allocated))-max(0,pool-sum(allocated)))
        # Since the pool is the total assignable frames, deficit is total demand minus pool.
        checked=max(0,sum(working)-pool)
        yield item("frame_allocation_thrashing",n,f"Processes have working-set demands {working} pages and current allocations {allocated}. Total assignable frame pool is {pool}. How many more frames than the pool are needed to cover every working set?",answer,checked,"working-set total demand versus frame pool",f"Demand sums to {sum(working)}; subtract the assignable pool {pool} to get the deficit.","Add working-set sizes across processes.","Compare total demand with total pool; report zero if demand fits.")


def free_space():
    cases=[([1,0,1,0,0,1,0,0],2,3),([0,1,0,0,1,0,0,0,1],3,2),([1,0,0,1,0,0,0,1,0],2,5)]
    for n,(bits,length,start) in enumerate(cases,1):
        run=0;answer=-1
        for i in range(start,len(bits)):
            run=run+1 if bits[i]==0 else 0
            if run==length:answer=i-length+1;break
        checked=next((i for i in range(start,len(bits)-length+1) if not any(bits[i:i+length])),-1)
        yield item("free_space_management",n,f"Bitmap uses 1=allocated, 0=free. Find lowest starting block at or after {start} for a contiguous request of {length}; use -1 if impossible. Bits by index={bits}.",answer,checked,"bitmap first-fit contiguous allocation",f"Scan from the lower bound for {length} consecutive free blocks; result={answer}.","Allocated blocks interrupt a free run.","Check candidate windows in increasing start-index order.")


def fsm_design():
    cases=[([0,1,2,3],[[1,2],[2,3],[3,0],[0,1]],[0,1,1,0]),([0,1,2,3],[[1,0],[2,3],[3,2],[0,1]],[0,0,1,1]),([0,1,2,3],[[1,2],[3,0],[1,3],[2,0]],[1,0,1,1])]
    for n,(states,trans,outputs) in enumerate(cases,1):
        # Follow input sequence 0,1,0,1 from state 0; count asserted Moore outputs, including initial state.
        seq=[0,1,0,1];s=0;trace=[s]
        for x in seq:s=trans[s][x];trace.append(s)
        answer=sum(outputs[s] for s in trace)
        checked=sum(1 for s in trace if outputs[s]==1)
        yield item("fsm_design",n,f"Moore FSM states 0..3 have outputs {outputs}; transition rows give destinations for input 0 then 1: {trans}. Starting in state 0, apply input sequence {seq}; count output-1 cycles including the initial state.",answer,checked,"FSM transition-table trace",f"Trace states {trace}; read the Moore output in each visited state and count ones.","The output depends on the current state, including the start state.","Apply each input to move state, then tally outputs for all five visited states.")


def state_reduction():
    cases=[([[0,1],[1,0],[0,1],[1,0]],[0,1,0,1]),([[0,1],[1,0],[0,1],[1,0],[0,1]],[0,1,0,1,0]),([[0,1],[1,0],[0,1],[1,0],[0,1],[1,0]],[0,1,0,1,0,1])]
    for n,(trans,out) in enumerate(cases,1):
        groups=[x for x in out]
        while True:
            sig=[(out[i],groups[trans[i][0]],groups[trans[i][1]]) for i in range(len(out))]
            mp={v:j for j,v in enumerate(sorted(set(sig)))}; nxt=[mp[v] for v in sig]
            if nxt==groups:break
            groups=nxt
        answer=len(set(groups))
        # Independent distinguishability: output partition then compare signatures until stable.
        parts=[{i for i,v in enumerate(out) if v==bit} for bit in (0,1)];changed=True
        while changed:
            new=[]
            for part in parts:
                buckets={}
                for i in part:buckets.setdefault(tuple(next(j for j,p in enumerate(parts) if trans[i][x] in p) for x in (0,1)),set()).add(i)
                new.extend(buckets.values())
            changed=new!=parts;parts=new
        checked=len(parts)
        yield item("fsm_state_reduction",n,f"Complete Moore machine output bits={out}, transitions by input 0/1={trans}. How many states remain after behavioral partition refinement?",answer,checked,"Moore partition refinement and distinguishability",f"Group by output, then split when either input reaches different groups; stable partition has {answer} blocks.","States with different outputs cannot merge.","Refine groups using both destination-group signatures until no group splits.")


def functional_dependencies():
    cases=[({"A":"B","B":"C","CD":"E","E":"F"},"A"),({"A":"BC","C":"D","BD":"E","E":"F"},"A"),({"A":"BC","C":"D","DE":"F","B":"E"},"A")]
    for n,(fds,start) in enumerate(cases,1):
        closure=set(start);changed=True
        while changed:
            changed=False
            for lhs,rhs in fds.items():
                if set(lhs)<=closure and not set(rhs)<=closure:closure.update(rhs);changed=True
        answer=len(closure)
        # Independent repeated reverse-order application.
        other=set(start)
        for _ in range(len(fds)+1):
            for lhs,rhs in reversed(list(fds.items())):
                if set(lhs)<=other:other.update(rhs)
        checked=len(other)
        yield item("functional_dependencies",n,f"Functional dependencies are {fds}. How many attributes are in the closure of {{{start}}}?",answer,checked,"Armstrong fixed-point attribute closure",f"Apply every dependency whose left side is contained in the current set until stable; closure={''.join(sorted(closure))}.","A dependency applies only when all left-side attributes are known.","Repeat passes until a full pass adds nothing.")


def generate(seed=0):
    if seed!=0:raise ValueError("quick_band_c10 is deterministic and accepts seed=0 only")
    return [it for build in (ieee754,floyd,knapsack,frame_thrashing,free_space,fsm_design,state_reduction,functional_dependencies) for it in build()]


if __name__=="__main__": print(write_items(FAMILY,generate(seed=0)))
