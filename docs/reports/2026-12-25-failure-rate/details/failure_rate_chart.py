import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, sys
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":12})
fig,ax=plt.subplots(1,3,figsize=(13.5,5.3),gridspec_kw={"width_ratios":[1,1.5,1.2],"wspace":.2})
ink,mut,old,new,red="#1f2328","#667080","#b9c4d0","#2a6fbb","#c2410c"
def pair(a,labels,b,n,title):
    for i in range(len(labels)):
        for k,(v,c) in enumerate(((b[i],old),(n[i],new))):
            x=i+(k-.5)*.38; a.bar(x,v,.36,color=c); a.text(x,v+.8,f"{v:.0f}",ha="center",weight="bold",color=ink)
    a.set_xticks(range(len(labels)),labels); a.set_title(title,loc="left",fontsize=12.5,color=ink)
pair(ax[0],["Simulator 1","Simulator 2"],[22.2,17.8],[15.8,11.2],"Hard test, 12 m\nfailed or dangerous")
pair(ax[1],["Lips as they\nprobably are","Lips measured,\ncart stops first","Tall lips\nfixed"],[40,32,27],[32,29,15],"Whole route, 375 m\ndid not arrive without help")
g=ax[2]; g.plot([5,10,20,40],[0,2/60*100,56/60*100,57/60*100],"o-",color=new,lw=2); g.plot([5,10,20,40],[0,0,50/60*100,56/60*100],"o--",color="#5b9bd8",lw=2)
g.text(21,97,"simulator 1",color=new); g.text(23,80,"simulator 2",color="#3f7fbf"); g.set_xticks([5,10,20,40]); g.set_xlabel("seconds without GPS"); g.set_ylim(0,108)
g.set_title("Same, tall lips fixed,\nby length of the GPS gap",loc="left",fontsize=12.5,color=ink)
for a in ax[:2]: a.set_ylim(0,48); a.tick_params(axis="x",length=0); a.axhline(5,color=red,lw=1.4,ls="--")
ax[0].text(-.42,5.6,"goal: 5",color=red); ax[0].set_ylabel("trips out of 100")
h=[plt.Rectangle((0,0),1,1,color=c) for c in (old,new)]; ax[1].legend(h,["24 Dec cart","cart now"],frameon=False,loc="upper right")
for a in ax: a.spines[["top","right"]].set_visible(False); a.grid(axis="y",color="#e6e8eb"); a.set_axisbelow(True)
fig.text(.06,.008,"Simulation only, not evidence about the real cart. Fresh trips nobody tuned on. Middle: both simulators combined, GPS gaps of 10 s assumed. Nobody has measured the lips or the gaps yet.",color=mut,fontsize=9.5)
fig.subplots_adjust(left=.06,right=.985,top=.86,bottom=.2); fig.savefig(sys.argv[1],dpi=150)
