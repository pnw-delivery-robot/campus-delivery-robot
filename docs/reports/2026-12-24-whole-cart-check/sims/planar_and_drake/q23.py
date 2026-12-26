"""Q2: one imperfection at a time, grown until 10 % of runs fail. Q3: pairs. World kept mild and the same for every item: slope up to 1:12 any direction, grip 0.6-0.9, lip 6-13 mm, no gust, no nudge."""
import sys,csv,json; from imp import *
n=80; E=perfect(draw(n,41)); r=np.random.default_rng(3); E["slope"]=r.uniform(0,1/12,n); E["mu"]=r.uniform(.6,.9,n); E["lip"]=r.uniform(.006,.013,n); E["gust"][:]=0; E["nf"][:]=0
sgn=r.choice([-1.,1.],n)
def setit(P,nm,L):
    P={k:v.copy() for k,v in P.items()}
    if nm=="weaker motor on one side (fraction of torque lost)": P["kt"][:,0]=np.maximum(1-.10*L,.02); val=min(.10*L,.98)
    elif nm=="backlash (deg at the wheel)": P["lash"][:]=np.radians(3*L); val=3*L
    elif nm=="gearbox drag high (N.m per motor)": P["tf"][:]=.25+.55*L; val=.25+.55*L
    elif nm=="gearbox drag low (N.m per motor)": P["tf"][:]=.25*.2**L; val=.25*.2**L
    elif nm=="rolling resistance (fraction of weight)": P["crr"][:]=.025+.025*L; P["crrc"][:]=2.5*P["crr"]; val=.025+.025*L
    elif nm=="command delay (s)": P["dly"][:]=.02+.13*L; val=.02+.13*L
    elif nm=="command jitter (s)": P["jit"][:]=.05*L; val=.05*L
    elif nm=="dropped commands (fraction)": P["drop"][:]=min(.15*L,.95); val=min(.15*L,.95)
    elif nm=="battery low and cold (open-circuit V; pack ohm)": P["voc"][:]=max(12.8-2.3*L,6.5); P["rp"][:]=.04+.2*L; val=max(12.8-2.3*L,6.5)
    elif nm=="one tyre bigger (fraction)": P["rad"][:,0]=1+.01*L; val=.01*L
    elif nm=="toe error, both wheels same way (deg)": P["toe"][:]=np.radians(1*L)*sgn[:,None]; val=1.*L
    elif nm=="caster swivel friction (N.m)": P["sw"][:]=1.*L; val=1.*L
    elif nm=="caster trail short (m)": P["trail"][:]=max(.04-.02*L,.003); val=max(.04-.02*L,.003)
    elif nm=="mass +, centre of mass forward and up (kg; m)": P["merr"][:]=.1*L; P["cerr"][:]=(.03*L,.02*L,.04*L); val=.03*L
    elif nm=="cargo at the front-left rim (kg)": P["cm"][:]=5*L; P["cpos"][:]=(-.10,.10,.60); val=5*L
    elif nm=="encoder noise and missed counts (fraction)": P["encn"][:]=.02*L; P["miss"][:,0]=min(.03*L,.9); val=.03*L
    elif nm=="gyro bias (deg/s)": P["gb"][:]=np.radians(.5*L)*sgn; val=.5*L
    elif nm=="late and noisy position (s late)": P["fixlat"][:]=min(.1+.25*L,.64); P["fixn"][:]=.02+.13*L; val=min(.1+.25*L,.64)
    elif nm=="one drive wheel on a slippery patch (grip multiplier)": P["mumul"][:,0]=max(1-.3*L,.03); val=max(1-.3*L,.03)
    elif nm=="lip (m)": P["lip"][:]=.015*L; val=.015*L
    elif nm=="gust (m/s)": P["gust"][:]=12.5*np.sqrt(L); val=12.5*np.sqrt(L)
    elif nm=="nudge from a person (N for 0.3-1 s)": P["nf"][:]=30*L; val=30*L
    else: val=0
    return P,val
ITEMS=["weaker motor on one side (fraction of torque lost)","backlash (deg at the wheel)","gearbox drag high (N.m per motor)","gearbox drag low (N.m per motor)","rolling resistance (fraction of weight)","command delay (s)","command jitter (s)","dropped commands (fraction)",
 "battery low and cold (open-circuit V; pack ohm)","one tyre bigger (fraction)","toe error, both wheels same way (deg)","caster swivel friction (N.m)","caster trail short (m)","mass +, centre of mass forward and up (kg; m)","cargo at the front-left rim (kg)","encoder noise and missed counts (fraction)",
 "gyro bias (deg/s)","late and noisy position (s late)","one drive wheel on a slippery patch (grip multiplier)","lip (m)","gust (m/s)","nudge from a person (N for 0.3-1 s)"]
LV=[1,2,4,8]
if sys.argv[1]=="q2":
    part=int(sys.argv[2]); its=ITEMS[part::3]; Ps=[E]; meta=[("baseline",0,0)]
    for nm in its:
        for L in LV: p,v=setit(E,nm,L); Ps.append(p); meta.append((nm,L,v))
    R=run(cat(Ps),"fixed"); f=fails(R); out=[]
    for j,(nm,L,v) in enumerate(meta):
        sl=slice(j*n,(j+1)*n); out.append(dict(item=nm,level=L,value=v,any=float(f["any"][sl].mean()),**{k:float(f[k][sl].mean()) for k in f if k!="any"})); print(json.dumps(out[-1]))
    json.dump(out,open(f"q2_part{part}.json","w"))
else:
    PA=["weaker motor on one side (fraction of torque lost)","gearbox drag low (N.m per motor)","command delay (s)","dropped commands (fraction)","battery low and cold (open-circuit V; pack ohm)","caster swivel friction (N.m)","cargo at the front-left rim (kg)","late and noisy position (s late)","gearbox drag high (N.m per motor)"]
    L=float(sys.argv[2]); Ps=[E]; meta=[("baseline","")]
    for a in PA: Ps.append(setit(E,a,L)[0]); meta.append((a,""))
    for i,a in enumerate(PA):
        for b in PA[i+1:]:
            if {a,b}=={PA[1],PA[8]}: continue
            Ps.append(setit(setit(E,a,L)[0],b,L)[0]); meta.append((a,b))
    R=run(cat(Ps),"fixed"); f=fails(R)["any"]; rate={m:float(f[j*n:(j+1)*n].mean()) for j,m in enumerate(meta)}; b0=rate[("baseline","")]; out=[]
    for (a,b),p in rate.items():
        if b: pa,pb=rate[(a,"")],rate[(b,"")]; exp=1-(1-pa)*(1-pb)/(1-b0) if b0<1 else 1; out.append((p-exp,a,b,pa,pb,p,exp))
    out.sort(reverse=True); print("baseline",b0); print("singles",{k[0][:25]:v for k,v in rate.items() if not k[1]})
    for o in out: print("%+.2f | %s + %s | alone %.2f, %.2f | together %.2f | expected if independent %.2f"%o)
    csv.writer(open("q3_pairs.csv","w",newline="")).writerows([["excess","a","b","fail_a","fail_b","fail_together","expected_if_independent"]]+[list(o) for o in out])
