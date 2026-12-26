"""Wheel-fault detector: threshold and time. Healthy imperfect carts (full mission: lips, slopes, gusts, nudges) against the same kind of cart with one fault."""
import csv; from imp import *
NH,NF=500,200; P=draw(4000,31); H=take(P,np.arange(NH)); r=np.random.default_rng(5)
F=[]; names={1:"dead encoder",2:"dead motor (open)",3:"caster swivel jammed",4:"caster wheel seized"}
for k in names:
    q=take(P,np.arange(1000+200*k,1000+200*k+NF)); q["fault"][:]=k; q["ft"]=r.uniform(2,7,NF); F.append(q)
A=cat([H]+F); R=run(A,"fixed",trace=True); tr=R["trace"]; t=np.arange(tr.shape[0])*.02; ft=A["ft"]; fk=A["fault"]
eL,eR,yaw,cur,tg,ph=[tr[:,:,i] for i in range(6)]; act=ph<3
sig={"wheel speed error, rad/s":np.maximum(eL,eR),"wheel speed error / commanded speed":np.maximum(eL,eR)/np.maximum(tg,1.),"encoder turn rate minus gyro, rad/s":yaw,"motor current, A":cur}
grid={"wheel speed error, rad/s":[.5,1.,1.5,2.,2.5,3.,4.],"wheel speed error / commanded speed":[.15,.25,.35,.5,.7],"encoder turn rate minus gyro, rad/s":[.1,.2,.3,.5,.8],"motor current, A":[3.,4.,5.,5.9]}
rows=[]
def first_alarm(s,thr,tw):
    n=max(1,int(round(tw/.02))); above=(s>thr)&act; run_=np.zeros(s.shape[1],int); ta=np.full(s.shape[1],np.inf)
    for i in range(s.shape[0]):
        run_=np.where(above[i],run_+1,0); new=(run_>=n)&~np.isfinite(ta); ta[new]=t[i]
    return ta
for nm,s in sig.items():
    for thr in grid[nm]:
        for tw in(.1,.2,.3,.5,1.):
            ta=first_alarm(s,thr,tw); row=[nm,thr,tw,100*np.isfinite(ta[fk==0]).mean()]
            for k in names:
                m=fk==k; det=np.isfinite(ta[m])&(ta[m]>=ft[m]); lat=(ta[m]-ft[m])[det]; pre=np.isfinite(ta[m])&(ta[m]<ft[m])
                row+=[100*(det|pre).mean(),np.median(lat) if det.any() else np.nan]
            rows.append(row)
hd=["signal","threshold","time_s","false_alarm_pct_healthy"]+sum([[names[k]+" caught_pct",names[k]+" median_delay_s"] for k in names],[])
csv.writer(open("q6_detector.csv","w",newline="")).writerows([hd]+[[x if isinstance(x,str) else "%.3g"%x for x in r_] for r_ in rows])
for r_ in rows: print(" | ".join(x if isinstance(x,str) else "%.3g"%x for x in r_))
f=fails(R); print("what the faults do with NO detector (fixed cart): fault | off path % | max off path median m | stuck % | corridor %")
for k in [0]+list(names): m=fk==k; print(" ",names.get(k,"healthy"),"%.0f | %.2f | %.0f | %.0f"%(100*f["offpath"][m].mean(),np.median(R["emax"][m]),100*f["stuck"][m].mean(),100*f["corridor"][m].mean()))
np.save("q6_summary.npy",np.array([[r_[1],r_[2],r_[3],r_[4],r_[6],r_[8],r_[10]] for r_ in rows if r_[0].startswith("wheel speed error, rad")]))
