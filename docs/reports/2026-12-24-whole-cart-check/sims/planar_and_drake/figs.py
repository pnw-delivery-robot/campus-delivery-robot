import csv,json,numpy as np,matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from imp import wilson,draw,take,run,fails,VAR
K=["offpath","stop","estop","roll","stuck","tip","corridor","any"]; LAB=["off path\n>0.5 m","commanded stop\n>0.30 m","E-stop\n>0.60 m","rolls away\n>1 m in 6 s","stuck or\ntoo slow","tips","outline leaves\n1.2 m corridor","any"]
D={v:list(csv.DictReader(open(f"mc_{v}.csv"))) for v in("drawn","fixed")}; dk={(r[0],r[1]):r for r in csv.reader(open("drake_vs_planar.csv"))}
fig,ax=plt.subplots(figsize=(10,4.2)); x=np.arange(len(K)); out=[["failure","as_drawn_pct","lo","hi","fixed_pct","lo","hi","n"]]
for j,(v,c,nm) in enumerate((("drawn","#b5651d","as drawn (0.77 m/s, no relay)"),("fixed","#2a6f97","fixed cart (0.55 m/s, relay 1.75 ohm, 6 A)"))):
    n=len(D[v]); W=[wilson(sum(int(r[k]) for r in D[v]),n) for k in K]; p=np.array([w[0] for w in W])*100; lo=p-np.array([w[1] for w in W])*100; hi=np.array([w[2] for w in W])*100-p
    ax.bar(x+(j-.5)*.36,p,.36,yerr=[lo,hi],color=c,label=nm+f", planar, n={n}",capsize=2)
    ax.plot(x+(j-.5)*.36,[float(dk[(v,k)][3]) for k in K],"kD" if j else "ko",ms=5,mfc="w",label=f"Drake 3D, {nm.split(' (')[0]}, n=80")
    for i,k in enumerate(K):
        if j==0: out.append([k,round(p[i],1),round(p[i]-lo[i],1),round(p[i]+hi[i],1)])
        else: out[i+1]+=[round(p[i],1),round(p[i]-lo[i],1),round(p[i]+hi[i],1),n]
ax.set_xticks(x); ax.set_xticklabels(LAB,fontsize=8); ax.set_ylabel("runs that fail, %"); ax.set_title("Every cart imperfect, same random draws for both designs (simulation only; 95 % intervals)",fontsize=10); ax.legend(fontsize=7); ax.spines[["top","right"]].set_visible(False)
fig.tight_layout(); fig.savefig("fig1_failure_rates.png",dpi=140); csv.writer(open("q1_failure_rates.csv","w",newline="")).writerows(out)
R=[r for r in csv.DictReader(open("q5_resistor.csv")) if r["v0"]=="0.55"]; csv.DictWriter(open("q5_resistor.csv","w",newline=""),R[0].keys()).writeheader(); csv.DictWriter(open("q5_resistor.csv","a",newline=""),R[0].keys()).writerows(R)
g=lambda sl,k:[float(r[k]) for r in R if r["slope"]==sl and r["rb_ohm"]!="inf"]; rb=[float(r["rb_ohm"]) for r in R if r["slope"]=="0.083" and r["rb_ohm"]!="inf"]
fig,a=plt.subplots(1,3,figsize=(11,3.6))
a[0].plot(rb,g("0","stop_med_m"),"o-",label="flat, median"); a[0].plot(rb,g("0","stop_p95_m"),"o--",label="flat, 95th"); a[0].axhline(.507,color="grey",ls=":"); a[0].text(.1,.47,"no relay (open): 0.51 m median",fontsize=7); a[0].set_ylabel("stop distance from 0.55 m/s, m"); a[0].legend(fontsize=7)
a[1].plot(rb,g("0.083","travel6s_med_m"),"o-",label="1:12, median"); a[1].plot(rb,g("0.083","travel6s_p95_m"),"o--",label="1:12, 95th"); a[1].plot(rb,g("0.12","travel6s_p95_m"),"s--",label="12 % slope, 95th"); a[1].set_ylabel("travel in 6 s after power cut, m"); a[1].legend(fontsize=7)
a[2].plot(rb,g("0.083","casters_unload_pct"),"o-",label="random carts, 1:12"); a[2].plot([.01,.5,1,1.5,2,3],[40.6,8.8,.4,0,0,0],"s--",label="5 kg at front rim, 1:12"); a[2].set_ylabel("runs where the rear casters unload, %"); a[2].legend(fontsize=7)
for q in a: q.set_xlabel("braking resistor, ohm (0 = plain short)"); q.spines[["top","right"]].set_visible(False)
fig.suptitle("Braking relay: a short stops hardest but lifts the casters; more ohms creep further on a ramp (500 random carts each point, simulation only)",fontsize=9); fig.tight_layout(); fig.savefig("fig2_brake_resistor.png",dpi=140)
S=np.load("q6_summary.npy"); fig,ax=plt.subplots(figsize=(6,4.2))
for tw,c in((.1,"#999"),(.2,"#2a6f97"),(.3,"#b5651d"),(.5,"#444")):
    m=S[:,1]==tw; ax.plot(S[m,2],S[m,3],"o-",color=c,label=f"dead encoder, held {tw} s"); 
    if tw in(.2,.5): ax.plot(S[m,2],S[m,4],"s--",color=c,label=f"dead motor, held {tw} s")
    if tw==.2:
        for q in S[m]: ax.annotate("%g"%q[0],(q[2],q[3]),fontsize=7,xytext=(3,-9),textcoords="offset points")
ax.set_xscale("log"); ax.set_xlabel("healthy imperfect carts stopped by mistake, % of runs"); ax.set_ylabel("faulty carts caught, %"); ax.set_ylim(30,101); ax.legend(fontsize=7); ax.set_title("Wheel-speed mismatch detector (labels: threshold, rad/s)",fontsize=9); ax.spines[["top","right"]].set_visible(False); fig.tight_layout(); fig.savefig("fig3_fault_detector.png",dpi=140)
# what makes the as-drawn cart leave the path: add only steering priority, or only the lower speed
P=take(draw(4000,11),np.arange(500))
for nm,ch in(("as drawn",{}),("as drawn + steering priority only",dict(prio=True)),("as drawn + 0.55 m/s only",dict(vs=.55)),("as drawn + command timeout only",dict(tmo=.3)),("fixed",None)):
    v=dict(VAR["drawn"],**ch) if ch is not None else "fixed"; f=fails(run(P,v)); print(nm,"off path %.0f%%, corridor %.0f%%, any %.0f%%"%(100*f["offpath"].mean(),100*f["corridor"].mean(),100*f["any"].mean()),flush=True)
