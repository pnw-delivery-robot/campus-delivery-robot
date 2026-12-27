import sys,time,csv; from imp import *
N=int(sys.argv[1]); var=sys.argv[2]; P=draw(4000,11); P=take(P,np.arange(N)); t=time.time(); r=run(P,var); f=fails(r); print(var,"N",N,"wall %.0f s"%(time.time()-t))
keys=["emax","cmax","dstop","dcut","pathc","vend","tcut","thmax"]
with open(f"mc_{var}.csv","w",newline="") as fh:
    w=csv.writer(fh); w.writerow(["i"]+keys+list(f)+["mu","slope","lip","gust","cargo","tf_mean","swivel_max","trail"])
    for i in range(N): w.writerow([i]+["%.4g"%r[k][i] for k in keys]+[int(f[k][i]) for k in f]+["%.4g"%v for v in(P["mu"][i],P["slope"][i],P["lip"][i],P["gust"][i],P["cm"][i],P["tf"][i].mean(),P["sw"][i].max(),P["trail"][i])])
calm=(P["mu"]>=.45)&(P["gust"]<18)
for nm,sel in(("all",np.ones(N,bool)),("no wet leaves, gust under 18 m/s",calm)):
    print(" ",nm,"n",sel.sum()," ".join("%s %.1f%% [%.1f-%.1f]"%(k,*[100*x for x in wilson(int(v[sel].sum()),int(sel.sum()))]) for k,v in f.items()))
print("  medians: commanded stop %.3f m, E-stop %.3f m, off path %.3f m, outline %.3f m; creep after cut (moving after 6 s) %.1f%%"%(np.median(r["dstop"]),np.median(r["dcut"]),np.median(r["emax"]),np.median(r["cmax"]),100*(r["vend"]>.02).mean()))
