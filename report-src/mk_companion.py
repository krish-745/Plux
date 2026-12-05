# Rebuilds companion.tex: selected figures first, then report figures (style A), then everything else.
# Source of truth: companion/head.tex (preamble + title + shortlist) and the pages-*.tex / inline blocks below.
import re,os
B=chr(92)
orig=open('build/ft/companion.orig.tex',encoding='utf-8').read().split('\n') if not os.path.exists('companion/inline.tex') else None
if orig is not None:
    head='\n'.join(orig[:29])             # preamble, title, shortlist (lines 1-29)
    open('companion/head.tex','w',encoding='utf-8').write(head+'\n')
    inline='\n'.join(orig[31:46])+'\n'+'\n'.join(orig[56:76])   # figs 1a-6, 7a-7b, 11a-c
    inline=inline.replace(B+'fighead{In the model',B+'clearpage'+B+'fighead{In the model',1)
    open('companion/inline.tex','w',encoding='utf-8').write(inline+'\n')
head=open('companion/head.tex',encoding='utf-8').read()
txt=open('companion/inline.tex',encoding='utf-8').read()
for n in ("fw","arch","data1","data2","dash","cons","blue","learn","metric","flow"):
    f='companion/pages-%s.tex'%n
    if os.path.exists(f): txt+='\n'+open(f,encoding='utf-8-sig').read()
txt=re.sub(chr(0xfeff)+'?'+re.escape(B)+r'input\{companion/[^}]*\}','',txt)
blocks=[b for b in re.split(r'(?='+re.escape(B)+r'clearpage'+re.escape(B)+r'fighead)',txt) if 'fighead' in b]
def fid(b):
    m=re.search(r'Fig\.~?\s*(\d+[a-c]?)\.',b); return m.group(1) if m else '?'
byid={}
for b in blocks: byid.setdefault(fid(b),b)
SEL=["1a","11c","26","32","23","44","62","50","35","58"]
REP=[("Teaser","figTeaser","Report Fig. 1, title page and Section 1 Introduction"),
("Knowledge graph","figKG","Report Fig. 2, Section 3 Data and knowledge base"),
("Schema","figSchema","Report Fig. 3, Section 3 Data and knowledge base"),
("Evidence update","figUpdate","Report Fig. 4, Section 4 Personalisation"),
("Plan check","figValidate","Report Fig. 5, Section 4 Personalisation"),
("Mastery loop","figMastery","Report Fig. 6, Section 6 Mastery evaluation"),
("Core loop","figCoreLoop","Report Fig. 7, Section 6 Mastery evaluation"),
("Request","figRequest","Report Fig. 9, Section 7 Learning experience and conversation"),
("Architecture","figArch","Report Fig. 10, Section 8 System architecture")]
out=[head,B+"input{companion/ret-figs}"+B+"input{companion/more-figs}"+B+"input{companion/compare}"+B+"input{companion/fix-figs}"+B+"input{companion/loop-figs}"+B+"input{companion/results-figs}"]
for n in ("fw","arch","data1","data2","dash","cons","blue","learn","metric","flow"):
    if os.path.exists("companion/%s-figs.tex"%n): out[0]+=B+"input{companion/%s-figs}"%n
out.append(B+"clearpage"+B+"section*{"+B+"large Part 1. Selected figures (best first)}These ten pages are the figures I recommend for the report. Tick them on the shortlist and tell me which to cut."+B+"par")
for k,i in enumerate(SEL):
    if i in byid: out.append(byid[i].replace(B+"clearpage","",1) if k==0 else byid[i])
out.append(B+"clearpage"+B+"section*{"+B+"large Part 2. The report's own figures, in the style you chose (A)}These are the figures already in the report, shown larger. Text is scaled to the page here only."+B+"par")
for name,mac,pl in REP:
    out.append((B+"clearpage" if name!="Teaser" else "")+B+"fighead{%s}{Placement: %s.}"%(name,pl)+B+"noindent"+B+"resizebox{"+B+"linewidth}{!}{"+B+mac+"}"+B+"par")
out.append(B+"clearpage"+B+"section*{"+B+"large Part 3. More figures and variations}Everything else, in figure order."+B+"par")
rest=[b for i,b in byid.items() if i not in SEL]
def key(i):
    m=re.match(r'(\d+)([a-c]?)',i); return (int(m.group(1)),m.group(2)) if m else (999,'')
first=True
for i in sorted([i for i in byid if i not in SEL],key=key):
    out.append(byid[i].replace(B+"clearpage","",1) if first else byid[i]); first=False
out.append(B+"end{document}")
open('companion.tex','w',encoding='utf-8').write('\n'.join(out)+'\n')
print(len(blocks),'blocks',sorted(byid,key=key))
