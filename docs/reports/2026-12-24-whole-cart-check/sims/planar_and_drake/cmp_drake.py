import json,csv; from imp import *
D={}
for l in open("drake_mc.jsonl"):
    d=json.loads(l)
    if "error" not in d: D[(d["var"],d["i"])]=d
out=[["variant","failure","n","drake_pct","planar_pct","both_agree_pct"]]
for var in("fixed","drawn"):
    pl={int(r["i"]):r for r in csv.DictReader(open(f"mc_{var}.csv"))}; ids=sorted(i for v,i in D if v==var); n=len(ids)
    def df(d): 
        f=dict(offpath=d["emax"]>.5,estop=not d["dcut"]<=.6,roll=d["pathc"]>1. or d["vend"]>.1,stuck=bool(d["stuck"]),tip=bool(d["tipped"]),corridor=d["cmax"]>.6)
        f["stop"]=(not d["dstop"]<=.3) and d["tcut"]<19-1e-9 and d["emax"]<=.5 and not d["stuck"]; f["any"]=any(f.values()); return f
    F=[df(D[(var,i)]) for i in ids]
    for k in("offpath","stop","estop","roll","stuck","tip","corridor","any"):
        a=np.array([f[k] for f in F]); b=np.array([int(pl[i][k]) for i in ids]).astype(bool); out.append([var,k,n,round(100*a.mean(),1),round(100*b.mean(),1),round(100*(a==b).mean(),1)])
    a=np.array([D[(var,i)]["dstop"] for i in ids]); b=np.array([float(pl[i]["dstop"]) for i in ids]); m=np.isfinite(a)&np.isfinite(b); print(var,"commanded stop distance median: drake %.3f planar %.3f (n %d)"%(np.median(a[m]),np.median(b[m]),m.sum()))
    a=np.array([D[(var,i)]["emax"] for i in ids]); b=np.array([float(pl[i]["emax"]) for i in ids]); print(var,"off-path median: drake %.3f planar %.3f; rank correlation %.2f"%(np.median(a),np.median(b),np.corrcoef(np.argsort(np.argsort(a)),np.argsort(np.argsort(b)))[0,1]))
for r in out: print(r)
csv.writer(open("drake_vs_planar.csv","w",newline="")).writerows(out)
