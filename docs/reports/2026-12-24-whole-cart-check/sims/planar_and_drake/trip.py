from study import *
print("run into a wall-like 80 mm kerb at speed (both drive wheels), and drop off a 30 mm edge with speed")
for p in PAY:
    for sl in(0.,-AL):
        for v in(.5,.77):
            c=Cart(payload=PAY[p],v0=v,ramp=(sl,0),blocks=[(.45,3,-2,2,.08)],x0=.2); c.run(2.,v); a=c.a(); print(p,"slope %.3f v %.2f nose-down max %.1f deg, caster lift %.0f mm"%(sl,v,math.degrees(a["pitch"].max()),1000*(a["zl"].max()-RC)))
# caster jams sideways while turning on side slope etc: worst roll
for p in PAY:
    c=Cart(payload=PAY[p],ramp=(0,AL)); c.run(1.,.5); c.run(4.,.4,1.); a=c.a(); print("turning on 1:12 cross slope",p,"roll %.1f lift mm %.0f"%(math.degrees(np.abs(a["roll"]).max()),1000*max(a[k].max()-r for k,r in(("zL",R),("zR",R),("zl",RC),("zr",RC)))))
