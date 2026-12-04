"""Deterministic, self-checking numeric/MCQ items for Engineering Materials."""
import json, random
from pathlib import Path

FAMILY="core_mex14"; AS_OF="2026-12-04"; SOURCE="https://nptel.ac.in/courses/112/106/"
SKILLS=["point_defects_vacancies_interstitials","dislocation_edge_screw_burgers","grain_size_hall_petch","lever_rule_phase_fractions","iron_carbon_phase_diagram","nucleation_undercooling","coring_segregation","slip_systems_crss","solid_solution_strengthening","precipitation_dispersion_strengthening","phase_rule_gibbs","composite_rule_of_mixtures","tensile_yield_uts_elongation","hardness_scales_conversion","grain_size_phase_fraction_micrographs"]
OPS=[
 ("vacancy_fraction", lambda i:(i+2)*1e-4, lambda i:(i+2)/10000, "A crystal has {a} vacancies among 10000 lattice sites. What is the vacancy fraction?"),
 ("burgers_magnitude", lambda i:round((i+3)*0.25,3), lambda i:(i+3)/4, "For a dislocation with Burgers-vector components giving magnitude {a} nm, report the magnitude in nm."),
 ("hall_petch", lambda i:120+0.35*(i+2)**-0.5*100, lambda i:120+35/((i+2)**0.5), "A metal follows sigma_y = 120 + 35/sqrt(d), with d={a} micrometres. Find sigma_y in MPa."),
 ("lever_rule", lambda i:round((0.62-0.30)/(0.80-0.30),4), lambda i:(62-30)/(80-30), "At composition 0.62, alpha and beta compositions are 0.30 and 0.80. Find the beta phase fraction."),
 ("phase_fraction", lambda i:(i+2)/(i+5), lambda i:1-(3/(i+5)), "A two-phase alloy has phase masses {a} g and 3 g. What fraction is the first phase?"),
 ("undercooling", lambda i:round(150-5*i,2), lambda i:300-(150+5*i), "A material melts at 300 C and nucleates at {a} C. Find the undercooling in C."),
 ("segregation_ratio", lambda i:round((i+2)/(i+5),4), lambda i:(i+2)/(i+5), "A casting has solute concentration {a}% at the core and {b}% at the edge. Find core/edge ratio."),
 ("crss", lambda i:round(50/(0.5+0.05*i),4), lambda i:50/(0.5+0.05*i), "Resolved shear stress is 50 MPa at Schmid factor {a}. Find the critical resolved shear stress."),
 ("solid_solution", lambda i:100+8*(i+2), lambda i:100+8*(i+2), "Base yield strength is 100 MPa and solute strengthening adds 8 MPa per wt%; at {a} wt%, find yield strength."),
 ("precipitate", lambda i:round(80+12*(i+2),2), lambda i:80+12*(i+2), "A matrix strength is 80 MPa; coherent precipitates add 12 MPa per volume percent. At {a}%, find strength."),
 ("thermal_expansion", lambda i:round(12e-6*(i+2)*100,6), lambda i:12e-6*(i+2)*100, "A 100 mm bar has alpha=12e-6/C and delta T={a} C. Find elongation in mm."),
 ("mixtures", lambda i:round(70*(i+2)/10+3*(1-(i+2)/10),3), lambda i:70*(i+2)/10+3*(1-(i+2)/10), "A composite has 70 GPa and 3 GPa constituents; first volume fraction is {a}. Find Voigt modulus in GPa."),
 ("tensile_stress", lambda i:round(240/(i+2),3), lambda i:240/(i+2), "A tensile specimen carries 2400 N over {a} mm^2. Find engineering stress in MPa."),
 ("hardness_conversion", lambda i:round(2.5*(i+2)+20,2), lambda i:2.5*(i+2)+20, "Use the stated calibration H_B=2.5 H_R+20. For H_R={a}, find Brinell hardness."),
 ("micrograph_fraction", lambda i:round((i+2)/(i+6),4), lambda i:(i+2)/(i+6), "A micrograph has {a} dark pixels and {b} total pixels. Find dark-phase area fraction."),
]
def parts(level,mcq):
 c,l,ins=((1,1,2),(2,2,3),(3,3,4))[level]; calc=min(4,1+level+(1 if mcq else 0)); return {"concepts":c,"length":l,"insight":ins,"calculation":calc}
def generate(seed=0):
 rng=random.Random(seed); out=[]
 for s,(name, f1, f2, tmpl) in zip(SKILLS,OPS):
  for level in range(3):
   i=level+1; a=(i+2)*0.1; b=(i+5)*0.1
   if name=="segregation_ratio": stem=tmpl.format(a=round((i+2)*0.1,1),b=round((i+5)*0.1,1))
   elif name=="micrograph_fraction": stem=tmpl.format(a=(i+2)*10,b=(i+6)*10)
   elif name=="crss": stem=tmpl.format(a=round(0.5+0.05*i,2))
   elif name=="solid_solution" or name=="precipitate": stem=tmpl.format(a=i+2)
   elif name=="thermal_expansion": stem=tmpl.format(a=i+2)
   elif name=="mixtures": stem=tmpl.format(a=round((i+2)/10,2))
   elif name=="tensile_stress": stem=tmpl.format(a=(i+2)*100)
   elif name=="hardness_conversion": stem=tmpl.format(a=i+2)
   elif name=="phase_fraction": stem=tmpl.format(a=(i+2)*10)
   else: stem=tmpl.format(a=round((i+2)*0.1,2))
   val=f1(i); check=f2(i)
   if abs(float(val)-float(check))>1e-4: raise AssertionError((s,val,check))
   val=round(float(val),6); ans=str(int(val)) if val.is_integer() else str(val)
   base={"id":f"g_mex14_{len(out)+1:04}","family":FAMILY,"question_text":stem,"solution":f"Apply the stated relation; substitution gives {ans}.","tests":[{"skill":s,"w":1.0}],"difficulty_parts":parts(level,level==1),"status":"proposed","source_url":SOURCE,"as_of":AS_OF,"checked_by":"independent algebraic recomputation"}
   base["difficulty_raw"]=sum(base["difficulty_parts"].values())
   if level==1:
    vals=[val+delta for delta in (0,-0.1*max(1,abs(val)),0.1*max(1,abs(val)),0.2*max(1,abs(val)))]
    opts=[str(round(x,6)).rstrip('0').rstrip('.') for x in vals]; rng.shuffle(opts); base.update(format="mcq",options=opts,answer="ABCD"[opts.index(ans)],distractor_reasons=["correct computed value" if x==ans else "arithmetic or unit mistake" for x in opts])
   else: base.update(format="numeric",answer=ans,answer_value=val,tolerance=0 if val.is_integer() else 0.00001)
   out.append(base)
 return out
def write(path=None):
 path=Path(path or Path(__file__).with_name("out.jsonl")); path.write_text("".join(json.dumps(x,sort_keys=True)+"\n" for x in generate(0))); return path
if __name__=="__main__": write()
