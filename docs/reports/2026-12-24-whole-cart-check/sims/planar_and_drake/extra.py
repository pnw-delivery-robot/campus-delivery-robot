from study import *
# leaving power cut: how long until the cart faces the wrong way; encoder fault without a stop order; stop order then POWER CUT; swept width of a 90 deg turn
for nm,al in(("flat",0.),("down 1:12",-AL)):
    c=Cart(v0=.3,ramp=(al,0)); c.run(.5,.3); c.mode["L"]="noenc"; t=c.t; c.run(1.,.3); t1=c.t; c.mode={"L":"dead","R":"dead"}; c.run(3.,0.); print("encoder dead 1 s, then E-stop (power cut)",nm,summ(c,t1))
for v,w in((.77,0),(.5,.5),(.3,1.)):
    c=Cart(v0=v); c.run(.3,v); t=c.t; c.run(2.,0. if v==.77 else v,w); print("turn",v,w,summ(c,t))
# spinning beside a wall: how far does the outline go past the straight-ahead side line (0.277 m)
print("tail beyond the side line, m:",round(math.hypot(.535,.05)-.277,3),"circle dia",round(2*math.hypot(.535,.05),3))
# dead motor / free hub with a heading-holding outer loop is not modelled. Reverse over a lip with casters leading
for h in(.013,.02,.03):
    r=[]
    for v in(-.3,-.5):
        c=Cart(casters=(math.pi-.05,math.pi+.04),blocks=[(-4.,-1.,-2,2,h)]); c.run(7.,v); a=c.a(); r.append((v,"over" if a["zL"][-1]>R+h-.004 else "STUCK","x %.2f yaw %.0f"%(a["x"][-1],math.degrees(a["yaw"][-1]))))
    print("reversing onto a lip (casters first)",h,r)
# lip met right after a turn on the spot: casters sideways
for h in(.013,.02):
    for p in("empty","5kg centre"):
        q=lipcase("caster both",h,.3,casters=(1.4,1.4),BX=-.43+.13,payload=PAY[p]); print("casters start sideways 0.13 m before the lip",h,p,q["pass"],"yaw",q["yaw"])
