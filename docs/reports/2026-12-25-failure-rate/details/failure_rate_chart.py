import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, sys
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":12})
fig,(a,b)=plt.subplots(1,2,figsize=(12.5,5.4),gridspec_kw={"width_ratios":[1.7,1.15],"wspace":.16})
ink,mut="#1f2328","#667080"; c1,c2="#2a6fbb","#8fb8e0"
v=["24 Dec cart,\nfirst steering","24 Dec cart,\nbetter steering","Now: front wheels,\nframe forward"]
s1=[30.0,22.5,12.5]; s2=[25.8,18.2,8.0]
for i in range(3):
    for k,(s,c,n) in enumerate(((s1,c1,"Simulator 1"),(s2,c2,"Simulator 2"))):
        x=i+(k-.5)*.36; a.bar(x,s[i],.34,color=c,label=n if i==0 else None); a.text(x,s[i]+.7,f"{s[i]:g}",ha="center",color=ink,weight="bold")
a.axhline(5,color="#c2410c",lw=1.5,ls="--"); a.text(-.82,5.6,"goal: 5",color="#c2410c",ha="left"); a.set_xlim(-.85,2.45)
a.set_xticks(range(3),v); a.set_ylim(0,42); a.legend(frameon=False,loc="upper right"); a.set_title("Hard test, 12 m\nshoves and lips on purpose",loc="left",color=ink,fontsize=13)
v=["24 Dec cart,\nbetter steering","Now"]; m=[34,29]; lo=[16,13]; hi=[51,45]
b.bar(range(2),m,.5,color=c1); b.errorbar(range(2),m,yerr=[[m[i]-lo[i] for i in range(2)],[hi[i]-m[i] for i in range(2)]],fmt="none",ecolor=ink,capsize=6,lw=1.3)
for i in range(2): b.text(i+.07,m[i]+1,f"{m[i]}",color=ink,weight="bold")
b.set_xticks(range(2),v); b.set_ylim(0,60); b.set_title("Whole route, 375 m\nnot arrived without help",loc="left",color=ink,fontsize=13)
b.text(.5,56,"thin line: the likely range",ha="center",color=mut,fontsize=10.5)
for x in (a,b):
    x.spines[["top","right"]].set_visible(False); x.tick_params(axis="x",length=0); x.grid(axis="y",color="#e6e8eb"); x.set_axisbelow(True)
a.set_ylabel("trips out of 100 that go wrong")
fig.text(.075,.005,"Simulation only, not evidence about the real cart. Hard test: 400 fresh trips a bar, failed or dangerous. Whole route: lips from published counts, not measured here.",color=mut,fontsize=9.5)
fig.subplots_adjust(left=.075,right=.985,top=.86,bottom=.17); fig.savefig(sys.argv[1],dpi=160)
