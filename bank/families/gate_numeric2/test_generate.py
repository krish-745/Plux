import ast
import re
from fractions import Fraction
from pathlib import Path

from bank.common import check_item, check_spread, write_items
from bank.families.gate_numeric2.generate import FAMILY, SKILLS, generate


def key(item):
    return Fraction(item['answer'] if item['format']=='numeric' else item['options']['ABCD'.index(item['answer'])])


def test_items_and_spread():
    items=generate()
    assert {t['skill'] for item in items for t in item['tests']} == set(SKILLS)
    assert not check_spread(items)
    assert all(not check_item(item) for item in items)
    assert len({item['question_text'] for item in items}) == len(items)
    assert {'mcq','numeric'} == {item['format'] for item in items}
    assert all(2 <= len(item['solution'].splitlines()) <= 5 for item in items)
    assert all('round to 3 decimal places' in item['question_text'] and 'Give your answer in ' in item['question_text'] for item in items if item['format']=='numeric')


def test_rerun_writes_same_bytes():
    path=Path('bank/out/gate_numeric2.jsonl')
    original=path.read_bytes()
    assert write_items(FAMILY,generate(0)).read_bytes() == original
    write_items(FAMILY,generate(0))
    assert path.read_bytes()==original


def test_twenty_independent_solutions():
    items=generate()
    for item in items[:6]:
        s=item['question_text']
        sets,block,address=map(int,re.search(r'has (\d+) sets, blocks of (\d+) bytes.*address (\d+)',s).groups())
        quotient=address//block
        expected = quotient if 'block number' in s else quotient%sets if 'set index' in s else quotient//sets
        assert key(item)==expected
    for item in items[6:12]:
        s=item['question_text']; refs=ast.literal_eval(re.search(r'references (\[[^]]+\])',s).group(1))
        lru='LRU' in s; loaded={}; last={}; hits=0
        for i,page in enumerate(refs):
            if page in loaded:
                hits+=1
            else:
                if len(loaded)==3:
                    victim=min(loaded,key=lambda p: last[p] if lru else loaded[p])
                    del loaded[victim]; del last[victim]
                loaded[page]=i
            last[page]=i
        assert key(item)==hits
    for item in items[12:18]:
        s=item['question_text']; req=ast.literal_eval(re.search(r'requests are (\[[^]]+\])',s).group(1))
        policy=re.search(r'Use (FCFS|SSTF|SCAN|C-SCAN|LOOK),',s).group(1)
        if policy=='FCFS': route=[50]+req
        elif policy=='SSTF':
            pending=req[:]; route=[50]
            while pending:
                distances=sorted((abs(x-route[-1]),x) for x in pending)
                x=distances[0][1]; pending.remove(x); route.append(x)
        else:
            high=sorted(x for x in req if x>=50); low=sorted(x for x in req if x<50)
            if policy=='LOOK': route=[50]+high+low[::-1]
            elif policy=='SCAN': route=[50]+high+[99]+low[::-1]
            else: route=[50]+high+[99,0]+low
        assert key(item)==sum(abs(x-y) for x,y in zip(route,route[1:]))
    for item in items[18:20]:
        s=item['question_text']
        seek,rpm,transfer=map(int,re.search(r'seek takes (\d+) ms, rotates at (\d+) rpm, and transfers a block in (\d+) ms',s).groups())
        assert key(item)==seek+transfer+Fraction(60*1000,2*rpm)


def test_remaining_independent_solutions():
    import math
    import statistics
    items=generate()
    def ints(pattern, text):
        m=re.search(pattern,text)
        assert m, text
        return tuple(map(int,m.groups()))
    def array(text):
        return ast.literal_eval(re.search(r'\[[^\[\]]+\]',text).group())
    for item in items[20:]:
        s=item['question_text']; skill=item['tests'][0]['skill']
        if skill=='disk_structure':
            if 'transfers at' in s:
                seek,rpm,size,rate=ints(r'seek takes (\d+) ms and it rotates at (\d+) rpm. A (\d+)-byte block transfers at (\d+)',s)
                answer=seek+Fraction(60000,2*rpm)+Fraction(size*1000,rate)
            else:
                nums=ints(r'has (\d+) cylinders, (\d+) tracks per cylinder, (\d+) sectors per track and (\d+) bytes',s)
                answer=math.prod(nums)
        elif skill=='cache_replacement':
            refs=array(s); lru='LRU' in s; loaded={}; last={}; answer=0
            for i,page in enumerate(refs):
                if page not in loaded:
                    answer+=1
                    if len(loaded)==3:
                        victim=min(loaded,key=lambda p:last[p] if lru else loaded[p])
                        del loaded[victim]; del last[victim]
                    loaded[page]=i
                last[page]=i
        elif skill=='demand_paging' and 'probability' in s:
            hit,fault_time=ints(r'takes (\d+) ns without a page fault and (\d+) ns',s)
            probability=Fraction(re.search(r'probability is (\d+/\d+)',s).group(1))
            answer=hit+probability*(fault_time-hit)
        elif skill=='demand_paging':
            capacity=int(re.search(r'has (\d+) page frames',s).group(1)); refs=array(s)
            fifo='FIFO' in s; lru='LRU' in s
            occupied={}; last={}; faults=0
            for t,p in enumerate(refs):
                if p not in occupied:
                    faults+=1
                    if len(occupied)==capacity:
                        if fifo: victim=min(occupied,key=occupied.get)
                        elif lru: victim=min(occupied,key=last.get)
                        else:
                            future=refs[t+1:]
                            victim=max(occupied,key=lambda x: future.index(x) if x in future else len(future))
                        del occupied[victim]; del last[victim]
                    occupied[p]=t
                last[p]=t
            answer=faults
        elif skill=='contiguous_allocation':
            holes=array(s); req=int(re.search(r'request of (\d+)',s).group(1)); possible=[h-req for h in holes if h>=req]
            answer=possible[0] if 'first fit' in s else min(possible) if 'best fit' in s else max(possible)
        elif skill=='data_hazards_forwarding':
            if 'LW R1' in s:
                answer = 8 if 'MEM-to-EX forwarding is available' in s else 9
            else:
                count=len(ast.literal_eval(re.search(r'For (\[[^]]+\])',s).group(1)))
                # Schedule each dependent instruction's ID, then its WB.
                ids=[2]
                for _ in range(count-1): ids.append(ids[-1]+(1 if 'Full EX-to-EX' in s else 3))
                answer=ids[-1]+3
        elif skill=='bubble_sort':
            values=array(s); passes=2 if 'two ' in s else int(re.search(r'Apply (\d+)',s).group(1))
            swaps=0
            for p in range(passes):
                for j in range(len(values)-p-1):
                    if values[j]>values[j+1]: values[j:j+2]=values[j:j+2][::-1]; swaps+=1
            if item['format']=='mcq':
                assert ast.literal_eval(item['options']['ABCD'.index(item['answer'])]) == values
                continue
            answer=values[1] if 'value at index 1' in s else swaps
        elif skill=='c_pointer_arithmetic':
            vals=list(map(int,re.search(r'int a\[\] = \{([^}]+)\}',s).group(1).split(',')))
            if 'p[-2]' in s:
                pos=int(re.search(r'int \*p = a \+ (\d+)',s).group(1))
                answer=vals[pos-1]+vals[4]-vals[pos-2]
            else:
                pos,step=ints(r'int \*p = a \+ (\d+); printf\("%d", \*\(p \+ (\d+)\)',s)
                answer=vals[pos+step]-vals[pos-1]
        elif skill=='c_operator_precedence':
            a,b,c=ints(r'int a=(\d+), b=(\d+), c=(\d+)',s)
            answer=int(((a & b)+(c << 1)==a) or (b%c==0)) if '<<' in s else int((a+b*c>a*c) and (b<c+3))
        elif skill=='c_switch':
            x=int(re.search(r'int x=(\d+)',s).group(1)); additions=list(map(int,re.findall(r'y \+= (\d+)',s)))
            if 'y = 2*y' in s:
                b=int(re.search(r'y = 2\*y \+ (\d+)',s).group(1))
                answer=(2*additions[0] if x==1 else 0)+b+additions[1]
            else:
                answer=sum(additions[x-1:2])
        elif skill=='circular_queue':
            size=int(re.search(r'has (\d+) slots',s).group(1)); a,d,b=ints(r'Perform (\d+) enqueues, (\d+) dequeues, then (\d+) enqueues',s)
            answer=d%size if 'final front index' in s else (a+b-1)%size
        elif skill=='dfa_minimization':
            transitions=dict(ast.literal_eval(re.search(r'moves as follows: (\[.*?\])',s).group(1)))
            accepting=ast.literal_eval(re.search(r'accepting states (\[[^]]+\])',s).group(1)) if 'accepting states' in s else [int(re.search(r'only accepting state (\d+)',s).group(1))]
            # Refine accepting/nonaccepting partitions using both outgoing symbols.
            partition={x:int(x in accepting) for x in transitions}
            while True:
                keys={x:(partition[x],partition[transitions[x]]) for x in transitions}
                distinct={k:i for i,k in enumerate(sorted(set(keys.values())))}
                new={x:distinct[k] for x,k in keys.items()}
                if len(set(new.values()))==len(set(partition.values())): break
                partition=new
            answer=len(set(new.values()))
        elif skill=='cayley_hamilton':
            matrix=ast.literal_eval(re.search(r'A = (\[\[.*?\]\])',s).group(1)); (a,b),(c,d)=matrix
            answer=Fraction(d,a*d-b*c) if 'inverse' in s else a*a+b*c
        elif skill=='central_tendency_variability':
            values=array(s)
            if 'mode' in s: answer=statistics.mode(values)
            elif 'standard deviation' in s: answer=math.isqrt(int(statistics.pvariance(values)))
            elif 'variance' in s: answer=statistics.pvariance(list(map(Fraction,values)))
            elif 'median' in s: answer=statistics.median(values)
            else: answer=statistics.mean(values)
        elif skill=='delay_throughput':
            if 'store-and-forward' in s:
                bits,hops,rate,prop=ints(r'A (\d+)-bit packet travels over (\d+) identical store-and-forward links, each (\d+) bits/s with (\d+) ms',s)
                answer=hops*(Fraction(bits*1000,rate)+prop)
            elif 'stop-and-wait' in s:
                bits,tx,prop=ints(r'transmits a (\d+)-bit data frame in (\d+) ms.*delay (\d+) ms',s)
                answer=Fraction(bits*1000,tx+2*prop)
            elif 'transmission delay' in s:
                bits,rate=ints(r'A (\d+)-bit packet is sent on a link of (\d+)',s); answer=Fraction(bits*1000,rate)
            else:
                distance,speed=ints(r'travels (\d+) km at (\d+)',s); answer=Fraction(distance*1000,speed)
        elif skill=='distance_vector_routing':
            direct,p,q,dp,dq=ints(r'of cost (\d+).*P and Q cost (\d+) and (\d+).*P advertises cost (\d+) to T and Q advertises cost (\d+)',s)
            answer=min(direct,p+dp,q+dq)
        elif skill=='cache_mapping':
            ways=1 if 'direct mapped' in s else 16 if 'fully associative' in s else 4
            answer=16-(16).bit_length()+1-(16//ways).bit_length()+1
        else:
            raise AssertionError((skill,s))
        assert key(item)==answer, (item['id'],key(item),answer)
