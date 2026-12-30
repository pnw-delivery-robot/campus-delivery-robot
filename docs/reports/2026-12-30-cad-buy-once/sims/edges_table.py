"""The table of the report: 1,000 edges, the cart as drawn and with a rocking rear axle, by height and by how it met the edge."""
from edges import *
if __name__=="__main__":
    n=1000; Q=[sample(i) for i in range(1000,1000+n)]
    names=["drawn","rocking rear axle"]
    with Pool(4) as P: r=P.map(go,[(k,q) for k in names for q in Q],chunksize=8)
    for j,k in enumerate(names):
        x=r[j*n:(j+1)*n]
        for lab,f in(("straight (under 10 deg), 0.55, moving",lambda q:q["start"]=="run" and q["v"]>.5 and abs(q["skew"])<10),("askew or slow, moving",lambda q:q["start"]=="run" and not(q["v"]>.5 and abs(q["skew"])<10)),("from a stand",lambda q:q["start"]!="run")):
            print(k,"|",lab,"|",*[f'{h}-{h+5}: {sum(1 for q,y in zip(Q,x) if f(q) and h<=q["h"]*1000<h+5 and y!="over")}/{sum(1 for q in Q if f(q) and h<=q["h"]*1000<h+5)}' for h in range(10,45,5)])
        print(collections.Counter(x),"tipped", [round(q["h"],3) for q,y in zip(Q,x) if y=="tipped"])
