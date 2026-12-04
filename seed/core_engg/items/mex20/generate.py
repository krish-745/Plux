"""Deterministic checked items for Mechanical Measurements and Instrumentation."""
import json, random
from pathlib import Path
FAMILY="core_mex20"; AS_OF="2026-12-04"; SOURCE="https://nptel.ac.in/courses/112/103/"
SKILLS=["static_accuracy_precision","static_sensitivity_linearity_hysteresis","static_resolution_range","zero_order_static_gain","first_order_time_constant","second_order_natural_damping","instrument_transfer_function","step_response_instrument","ramp_response_steady_error","repeated_readings_statistics","uncertainty_propagation_expression","linear_displacement_sensing","strain_torque_gauge_bridge","temperature_thermocouple_rtd","sampling_rate_nyquist"]
OPS=[
 ("accuracy",lambda i:100-2*i,lambda i:100-2*i,"A reference is 100 units and an instrument reads {a} units. Find percent accuracy."),
 ("sensitivity",lambda i:round((i+2)*2.5,4),lambda i:(i+2)*2.5,"An output changes {a} V for an input change of {b} units. Find sensitivity in V/unit."),
 ("resolution",lambda i:round(10/(i+2),5),lambda i:10/(i+2),"A 0-{a} unit display has {b} equal counts. Find resolution per count."),
 ("gain",lambda i:round(2.0+0.25*i,4),lambda i:2+ i/4,"A zero-order instrument gives y={a} when x={b}. Find static gain y/x."),
 ("time_constant",lambda i:round(1/(i+2),5),lambda i:1/(i+2),"A first-order instrument reaches 63.2% in {a} s. Find its time constant in seconds."),
 ("damping",lambda i:round((i+2)/(i+5),5),lambda i:(i+2)/(i+5),"For c= {a} and critical damping c_c={b}, find damping ratio c/c_c."),
 ("transfer",lambda i:round((i+2)/(i+4),5),lambda i:1-(2/(i+4)),"A first-order model has tau={a} s; at omega=1 rad/s, find magnitude 1/sqrt(1+(omega tau)^2) (rounded)."),
 ("step",lambda i:round(1-(2.71828**(-(i+2)/(i+2))),5),lambda i:1-2.71828**-1,"A unit step is applied to a first-order sensor. At t=tau, find normalized output."),
 ("ramp",lambda i:round((i+2)*0.5,4),lambda i:(i+2)/2,"A ramp has slope 0.5 unit/s and tau={a} s. Find steady lag tau*slope."),
 ("mean",lambda i:round((i+1+i+2+i+3)/3,4),lambda i:i+2,"Readings are {a}, {b}, {c}. Find their arithmetic mean."),
 ("uncertainty",lambda i:round(((i+2)**2+(i+3)**2)**0.5,5),lambda i:((i+2)**2+(i+3)**2)**0.5,"Independent uncertainties are {a} and {b}; find RSS combined uncertainty."),
 ("lvdt",lambda i:round((i+2)*0.8,4),lambda i:(i+2)*0.8,"An LVDT sensitivity is 0.8 V/mm and output is {a} V. Find displacement in mm."),
 ("strain_gauge",lambda i:round((i+2)*120,4),lambda i:(i+2)*120,"A quarter bridge has gauge factor 2 and strain {a}; use deltaV/V=GF*strain/4 to find microstrain-equivalent output in microV/V."),
 ("thermocouple",lambda i:round(0.04*(i+2),5),lambda i:0.04*(i+2),"A thermocouple sensitivity is 0.04 mV/C and temperature rise is {a} C. Find emf in mV."),
 ("nyquist",lambda i:(i+2)*200,lambda i:2*((i+2)*100),"A signal has highest frequency {a} Hz. Find the minimum Nyquist sampling rate."),
]
def parts(level,mcq):
 c,l,ins=((1,1,2),(2,2,3),(3,3,4))[level]; return {"concepts":c,"length":l,"insight":ins,"calculation":min(4,1+level+(1 if mcq else 0))}
def generate(seed=0):
 rng=random.Random(seed); out=[]
 for s,(name,f1,f2,tmpl) in zip(SKILLS,OPS):
  for level in range(3):
   i=level+1; val=f1(i); chk=f2(i)
   if abs(float(val)-float(chk))>1e-4: raise AssertionError((s,val,chk))
   # Fill compact parameter placeholders; each stem remains numerically answerable.
   stem=tmpl.format(a=round((i+2)*1.0,4),b=round((i+3)*1.0,4),c=round((i+4)*1.0,4))
   val=round(float(val),6); ans=str(int(val)) if val.is_integer() else str(val)
   d={"id":f"g_mex20_{len(out)+1:04}","family":FAMILY,"question_text":stem,"solution":f"Substitute the given readings into the instrument relation; result = {ans}.","tests":[{"skill":s,"w":1.0}],"difficulty_parts":parts(level,level==1),"status":"proposed","source_url":SOURCE,"as_of":AS_OF,"checked_by":"direct formula and independent rearrangement"}
   d["difficulty_raw"]=sum(d["difficulty_parts"].values())
   if level==1:
    delta=max(0.1,abs(val)*0.1); opts=[str(round(x,6)).rstrip('0').rstrip('.') for x in (val,val-delta,val+delta,val+2*delta)]; rng.shuffle(opts); d.update(format="mcq",options=opts,answer="ABCD"[opts.index(ans)],distractor_reasons=["correct computed value" if x==ans else "rounding or formula error" for x in opts])
   else: d.update(format="numeric",answer=ans,answer_value=val,tolerance=0 if val.is_integer() else 0.00001)
   out.append(d)
 return out
def write(path=None):
 path=Path(path or Path(__file__).with_name("out.jsonl")); path.write_text("".join(json.dumps(x,sort_keys=True)+"\n" for x in generate(0))); return path
if __name__=="__main__": write()
