# Writes companion/retention-data.tex: curve coordinates from the engine's own formula (engine/review.py).
# R(t,S) = (1 + F t/S)^-0.5, F = 0.9^-2 - 1, so R(S,S) = 0.9. Ladder days from engine/review.py LADDER_DAYS.
import math
D=0.5; F=0.9**(-1/D)-1
LADDER=(1,3,7,14,30,60,120)
def pr(t,s): return (1+F*t/s)**-D
starts=[0]
for g in LADDER: starts.append(starts[-1]+g)
S0=1.0  # first card stability: 1 day (first rung)
def curve_review(t):
    k=max(i for i,s in enumerate(starts) if s<=t)
    gap=LADDER[min(k,len(LADDER)-1)]
    return pr(t-starts[k],gap)
T=240
out=[]
def coords(f,ts): return " ".join("(%.2f,%.4f)"%(t,f(t)) for t in ts)
ts=[x*0.25 for x in range(0,T*4+1)]
# no review: stability 1 day, same power law (model form), and exponential Ebbinghaus-style with 1-day time constant (illustrative)
out.append(r"\newcommand{\dataNoReview}{%s}"%coords(lambda t:pr(t,1.0),ts))
out.append(r"\newcommand{\dataEbb}{%s}"%coords(lambda t:math.exp(-t/1.0),[x*0.25 for x in range(0,41)]))
# sawtooth: emit each segment with a break by joining points; use one path with jumps handled by separate plots
segs=[]
for k,s in enumerate(starts[:-1]):
    e=starts[k+1]; gap=LADDER[k]
    pts=[s+i*(e-s)/40 for i in range(41)]
    segs.append(coords(lambda t,s=s,g=gap:pr(t-s,g),pts))
out.append(r"\newcommand{\dataSaw}{%s}"%"}{".join(segs).join(["{","}"]) if False else "")
for k,sg in enumerate(segs): out.append(r"\newcommand{\dataSaw%s}{%s}"%(chr(65+k),sg))
out.append(r"\newcommand{\sawStarts}{%s}"%",".join(map(str,starts)))
open("companion/retention-data.tex","w").write("\n".join(out)+"\n")
print(starts, "R at due", pr(1,1))
