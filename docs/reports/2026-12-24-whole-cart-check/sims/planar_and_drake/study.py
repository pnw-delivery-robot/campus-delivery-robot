import json,sys,itertools; from cartsim import *
AL=math.atan(1/12); OUT={}
PAY={"empty":None,"5kg centre":(5,-.25,0,.51),"5kg left side":(5,-.25,.10,.51),"5kg front rim":(5,-.10,0,.60),"5kg rear rim":(5,-.40,0,.60)}
f=lambda x,n=3:round(float(x),n)
def ang(a): return (a+math.pi)%(2*math.pi)-math.pi
def summ(c,t0=0.,t1=None):
    a=c.a(); i=np.searchsorted(a["t"],t0-1e-9); j=len(a["t"])-1 if t1 is None else min(np.searchsorted(a["t"],t1-1e-9),len(a["t"])-1)
    cy,sy=math.cos(a["yaw"][i]),math.sin(a["yaw"][i]); dx,dy=a["x"][j]-a["x"][i],a["y"][j]-a["y"][i]; yw=np.unwrap(a["yaw"])
    return dict(fwd=f(dx*cy+dy*sy),left=f(-dx*sy+dy*cy),yaw=f(math.degrees(yw[j]-yw[i]),1),path=f(np.hypot(np.diff(a["x"][i:j+1]),np.diff(a["y"][i:j+1])).sum()),v=f(a["vx"][j]),wz=f(a["wz"][j],2),
        roll=f(math.degrees(np.abs(a["roll"][i:j+1]).max()),1),pitch=f(math.degrees(np.abs(a["pitch"][i:j+1]).max()),1),tq=f(max(np.abs(a["tL"][i:j+1]).max(),np.abs(a["tR"][i:j+1]).max()),2))
def straight():
    o={}
    for n,k in {"flat":{},"cross slope 1:48":dict(ramp=(0,math.atan(1/48))),"cross 1:48, 5kg":dict(ramp=(0,math.atan(1/48)),payload=PAY["5kg centre"]),"left tyre 1% bigger":dict(radius_err=.01),"5kg left side":dict(payload=PAY["5kg left side"]),
        "start, casters +90 +90":dict(casters=(1.57,1.57)),"start, casters 180 180":dict(casters=(3.13,3.12))}.items():
        for v in(.3,.77):
            c=Cart(**k); c.run(5/v+.4,v); o[f"{n} v={v}"]=summ(c)
    return o
def reach(a):
    """largest distance from the turning point of cart outline points (frame corners, tyres, casters, mast)"""
    pts=[(-.470,.2),(-.470,-.2),(-.4925,.10),(-.505,0),(.13,.2),(.096,.277)]
    r=max(math.hypot(*q) for q in pts); 
    for s,sy in(("sl",1),("sr",-1)):
        for e in(1,-1):
            cx=PX-(TR+RC)*np.cos(a[s])-e*.015*np.sin(a[s])*-1; yy=sy*PY-(TR+RC)*np.sin(a[s])+e*.015*np.cos(a[s]); r=max(r,np.hypot(cx,yy).max())
    return r
def spin():
    o={}
    for p in("empty","5kg centre"):
        rows=[]
        for A,B_ in itertools.product((0,90,180,-90),repeat=2):
            c=Cart(payload=PAY[p],casters=(math.radians(A)+.01,math.radians(B_)+.01),cap=9.18); c.run(3.,0.,1.); a=c.a(); q=max(np.abs(a["tL"]).max(),np.abs(a["tR"]).max()); st=np.abs(a["tL"][-100:]).mean()
            rows.append((f(q,2),A,B_,f(st,2),f(math.degrees(np.unwrap(a["yaw"])[-1]),0),f(math.hypot(a["x"][-1],a["y"][-1]),3)))
        rows.sort(reverse=True); o[p]={"worst (peak Nm, caster L, R, steady Nm, yaw deg in 3 s, axle drift m)":rows[:3],"best":rows[-1]}
        A,B_=rows[0][1:3]
        for cap in(1.,1.5,2.,2.29,3.,4.59):
            c=Cart(payload=PAY[p],casters=(math.radians(A)+.01,math.radians(B_)+.01),cap=cap); c.run(4.,0.,1.); a=c.a(); o[p][f"cap {cap}: yaw after 4 s"]=f(math.degrees(np.unwrap(a["yaw"])[-1]),0)
    c=Cart(cap=9.18,v0=.0); c.run(2.5,.5); c.run(.6,0.); c.run(4.,0.,1.5); o["outline radius seen, straight then spin"]=f(reach(c.a())); o["steady spin outline radius"]=f(reach({k:v[-50:] for k,v in c.a().items()}))
    c=Cart(cap=9.18); c.run(3,.5); c.run(5.,.5,1.); a=c.a(); o["arc v0.5 w1.0 caster angles deg"]=[f(math.degrees(a["sl"][-1]),0),f(math.degrees(a["sr"][-1]),0)]
    return o
def reverse():
    o={}
    for n,cs in {"casters +2 -3":(.035,-.05),"casters +2 +3 (same way)":(.035,.05),"casters +30 +30":(.52,.52)}.items():
        for v in(-.3,-.77):
            for p in("empty","5kg centre"):
                c=Cart(casters=cs,payload=PAY[p]); c.run(6.,v); a=c.a(); fl=(np.abs(np.abs(a["sl"])-math.pi)<.2)&(np.abs(np.abs(a["sr"])-math.pi)<.2); i=np.argmax(fl) if fl.any() else -1
                yy=np.degrees(np.unwrap(a["yaw"])); vy=PX*a["wz"]+a["vy"]
                o[f"{n} v={v} {p}"]=dict(flipped=bool(fl.any()),t=f(a["t"][i],2),dist=f(-a["x"][i],2),yaw_end=f(yy[-1],1),yaw_swing=f(yy.max()-yy.min(),1),y_end=f(a["y"][-1]),tail_side_speed=f(np.abs(vy).max(),2),peak=f(max(np.abs(a["tL"]).max(),np.abs(a["tR"]).max()),2))
    return o
def ramp():
    o={}
    for p in("empty","5kg centre","5kg rear rim"):
        for cap in(2.29,4.59,9.18):
            for v in(.5,.77):
                c=Cart(ramp=(AL,0),payload=PAY[p],cap=cap); c.run(.3,0.); c.run(5.,v); a=c.a(); q=dict(v_end=f(a["vx"][-1]),tq=f(a["tL"][-1],2),x5=f(a["x"][-1],2),pitch_max=f(math.degrees(-a["pitch"].min()),2)); t=c.t; c.run(2.,0.); q["stop dist"]=summ(c,t)["fwd"]; q["creep mm/s"]=f(1000*c.log[-1][7],2); o[f"up {p} cap{cap} v={v}"]=q
        c=Cart(ramp=(AL,0),payload=PAY[p],casters=(1.57,1.57)); c.run(4.,.5); o[f"up {p} start casters 90"]=summ(c)
        c=Cart(ramp=(AL,0),payload=PAY[p]); c.run(3.,0.,1.); o[f"spin on ramp from nose-up {p}"]=summ(c)
        for v in(.5,.77):
            c=Cart(ramp=(-AL,0),payload=PAY[p],v0=v); c.run(1.,v); t=c.t; c.run(2.,0.); a=c.a(); o[f"down {p} stop from {v}"]=summ(c,t)|{"caster_lift_mm":f(1000*(a["zl"][a["t"]>t].max()-.075),1)}
        c=Cart(ramp=(0,AL),payload=PAY[p]); c.run(5.,.5); o[f"across the 1:12 {p}"]=summ(c)
    return o
def lipcase(kind,h,v,BX=.45,T=None,**k):
    c0=9.0
    full=[(BX,c0,-2,2,h)]
    L,only={"step square":(full,None),"step skew 20":([(BX,c0+1,-3,3,h,math.radians(20))],None),"step left half only":([(BX,c0,0.,2,h)],None),
       "drive both":(full,("tL","tR")),"drive one":(full,("tL",)),"caster both":(full,("tl","tr")),"caster one":(full,("tl",))}[kind]; k["only"]=only
    c=Cart(blocks=L,**k); c.run(.15,0.) if not k.get("v0") else 0; 
    c.run(T or max(2.4/v,3.5),v,acc=D["max_accel"]); a=c.a(); s=summ(c)
    up=lambda z,r:bool(z[-1]>r+h-.004) ; q=dict(drive=[up(a["zL"],R),up(a["zR"],R)],caster=[up(a["zl"],RC),up(a["zr"],RC)],x=f(a["x"][-1],2),y=f(a["y"][-1],2),yaw=s["yaw"],roll=s["roll"],pitch=s["pitch"],tq=s["tq"],vmin=f(a["vx"][a["t"]>1.].min(),2))
    need={"drive both":(1,1,0,0),"drive one":(1,0,0,0),"caster both":(0,0,1,1),"caster one":(0,0,1,0),"step left half only":(1,0,1,0)}.get(kind,(1,1,1,1))
    q["pass"]=all(g for g,n in zip(q["drive"]+q["caster"],need) if n); return q
def lips(cap=4.59,pay="empty",kinds=None,hs=(.013,.02,.03),vs=(.3,.5,.77),**k):
    o={}
    for kd in kinds or("step square","step skew 20","step left half only","drive both","drive one","caster both","caster one"):
        for h in hs:
            for v in vs: o[f"{kd} | {int(h*1000)} mm | {v}"]=lipcase(kd,h,v,cap=cap,payload=PAY[pay],**k)
    return o
def brake():
    o={}
    for p in PAY:
        for nm,r in(("flat",0.),("down 1:12",-AL)):
            for dec in(2.5,20.):
                c=Cart(ramp=(r,0),payload=PAY[p],v0=.77,cap=9.18 if dec>3 else 4.59); c.run(1.,.77); t=c.t; c.run(1.5,0.,dec=dec); a=c.a(); m=a["t"]>t
                o[f"{p} {nm} dec {dec}"]=dict(stop=summ(c,t)["fwd"],peak_dec=f(-(np.diff(a["vx"][m][::3])/np.diff(a["t"][m][::3])).min(),1),nose_down_deg=f(math.degrees(a["pitch"][m].max()),1),caster_lift_mm=f(1000*(max(a["zl"][m].max(),a["zr"][m].max())-.075),1))
    return o
def turn():
    o={}
    for p in PAY:
        for w in(1.,2.,3.):
            c=Cart(payload=PAY[p],v0=.5,cap=9.18); c.run(.5,.5); c.run(3.,.5,-w); a=c.a(); s=summ(c); o[f"{p} v.5 w-{w}"]=dict(ay=f(np.abs(a["wz"]*a["vx"]).max(),2),roll=s["roll"],wz=s["wz"],v=s["v"],wheel_lift_mm=f(1000*(a["zL"].max()-R),1))
        c=Cart(payload=PAY[p],v0=.77,cap=9.18); c.run(.3,.77); c.run(2.,.38,-1.6,dec=20.); s=summ(c); a=c.a(); o[f"{p} swerve .77 one wheel braked hard"]=dict(roll=s["roll"],pitch=s["pitch"],lift=f(1000*(max(a["zL"].max()-R,a["zl"].max()-RC)),1))
    return o
def grip():
    o={}
    for mu in(.9,.5,.3,.1):
        for p in("empty","5kg centre"):
            q={}
            c=Cart(mu=mu,payload=PAY[p],v0=.77); c.run(1.,.77); t=c.t; c.run(8. if mu<.2 else 3.,0.); q["stop flat .77"]=summ(c,t)["fwd"]
            c=Cart(mu=mu,payload=PAY[p],v0=.5,ramp=(-AL,0)); c.run(.5,.5); t=c.t; c.run(4.,0.); s=summ(c,t); q["stop down 1:12 .5"]=(s["fwd"],"v after 4 s",s["v"],"yaw",s["yaw"])
            c=Cart(mu=mu,payload=PAY[p],ramp=(AL,0)); c.run(5.,.5); s=summ(c); q["climb 1:12 5 s"]=(s["fwd"],s["v"])
            c=Cart(mu=mu,payload=PAY[p]); c.run(3.,0.,1.); q["spin deg in 3 s"]=summ(c)["yaw"]
            c=Cart(mu=mu,payload=PAY[p],ramp=(0,AL)); c.run(5.,.5); s=summ(c); q["across 1:12 5 s (fwd,left,yaw)"]=(s["fwd"],s["left"],s["yaw"])
            c=Cart(mu=mu,payload=PAY[p],mu_l=.1); c.run(5.,.5); s=summ(c); q["left wheel on ice, flat"]=(s["fwd"],s["left"],s["yaw"])
            o[f"mu {mu} {p}"]=q
    return o
def cut():
    import cartsim; o={}; keep=(cartsim.FRIC,cartsim.CRR_D,cartsim.CRR_C)
    for p in("empty","5kg centre"):
        for nm,al,v0 in(("nose up, at rest",AL,0.),("nose down, at rest",-AL,0.),("nose up, driving .5",AL,.5),("nose down, driving .5",-AL,.5),("nose down, driving .77",-AL,.77),("flat .77",0.,.77)):
            for md,fr in(("dead",.5),("dead",1.),("dead",2.),("brake",1.)):
                cartsim.FRIC,cartsim.CRR_D,cartsim.CRR_C=[q*fr for q in keep]; c=Cart(ramp=(al,0),payload=PAY[p],v0=v0,casters=(.03,-.02)); c.mode={"L":md,"R":md}; c.run(5.,0.); cartsim.FRIC,cartsim.CRR_D,cartsim.CRR_C=keep
                s2=summ(c,0,2.); s5=summ(c); o[f"{p} | {nm} | {md} drag x{fr}"]={"2s":(s2["fwd"],"v",s2["v"],"yaw",s2["yaw"]),"5s":(s5["fwd"],"v",s5["v"],"yaw",s5["yaw"],"left",s5["left"])}
    return o
def liprest():
    """touching the lip, standing still, then told to creep at 0.1 or drive at 0.5"""
    o={}
    for mu in(.9,.7,.5):
        for p in("empty","5kg centre"):
            for cap in(4.59,9.18):
                for kd in("drive both","drive one","caster both","caster one"):
                    r=[]
                    for h in(.013,.02,.025,.03):
                        rr=R if "drive" in kd else RC; bx=math.sqrt(rr*rr-(rr-h)**2)+.002+(0 if "drive" in kd else PX-TR)
                        q=lipcase(kd,h,.5,BX=bx,T=4.,cap=cap,payload=PAY[p],mu=mu); r.append("%d:%s%s"%(h*1000,"over" if q["pass"] else "STUCK"," yaw%.0f"%q["yaw"] if abs(q["yaw"])>5 else ""))
                    o[f"mu{mu} {p} cap{cap} {kd}"]=" ".join(r)
    return o
def lipsum(**k):
    o={}
    for kd in("step square","step skew 20","step left half only","drive both","drive one","caster both","caster one"):
        for h in(.013,.02,.03):
            r=[]
            for v in(.3,.5,.77):
                q=lipcase(kd,h,v,**k); r.append("%.2f:%s vmin%.2f yaw%.0f y%.2f"%(v,"over" if q["pass"] else "STUCK",q["vmin"],q["yaw"],q["y"]))
            o[f"{kd} {int(h*1000)}"]=" | ".join(r)
    return o
def sens():
    o={}
    for n,k in {"base":{},"dt 0.5 ms":dict(dt=5e-4),"dt 2 ms":dict(dt=2e-3),"stiff x3":dict(E_d=1.8e5,E_c=3.6e5),"soft /3":dict(E_d=2e4,E_c=4e4),"solver similar":dict(approx="similar"),"damping x4":dict(diss=20.),"rotor x3":dict(rotor=1.5e-5),"rotor 0":dict(rotor=1e-9),"controller without feed-forward":dict(ff=False)}.items():
        q={}
        c=Cart(casters=(math.pi,1.57),cap=9.18,**k); c.run(1.5,0.,1.); q["spin peak"]=summ(c)["tq"]
        c=Cart(v0=.77,cap=9.18,**k); c.run(.5,.77); t=c.t; c.run(1.,0.,dec=20.); a=c.a(); m=a["t"]>t; q["hard stop m"]=summ(c,t)["fwd"]; q["lift mm"]=f(1000*(a["zl"][m].max()-RC),1)
        c=Cart(ramp=(-AL,0),v0=.5,**k); c.mode={"L":"dead","R":"dead"}; c.run(2.,0.); q["cut down ramp 2 s"]=summ(c)["fwd"]
        c=Cart(v0=.77,**k); c.run(.5,.77); c.mode["L"]="noenc"; t=c.t; c.run(1.,.77); t=c.t; c.run(3.,0.); q["enc dead then stop: yaw 3 s"]=summ(c,t)["yaw"]
        q["lips .3 (sq20,sq30,skew30,left30,cast1-30)"]=" ".join("over" if lipcase(a_,h,.3,**k)["pass"] else "STUCK" for a_,h in(("step square",.02),("step square",.03),("step skew 20",.03),("step left half only",.03),("caster one",.03)))
        o[n]=q
    return o
def fail(dtk={}):
    o={}
    def go(nm,v,setup,p="empty",w=0.,al=0.,**k):
        c=Cart(v0=v,payload=PAY[p],ramp=(al,0),**(dtk|k)); c.run(.5,v); setup(c); t=c.t; c.run(2.,v,w); a=summ(c,t); t2=c.t; tr=c.a(); c.run(4.,0.); b=summ(c,t2); o[nm+f" | {v} | {p}"]={"first 2 s":a,"then told to stop, next 4 s":b}
    for v in(.3,.77):
        go("left motor dead, open",v,lambda c:c.mode.update(L="dead")); go("left motor dead, shorted",v,lambda c:c.mode.update(L="brake"))
        go("left encoder dead",v,lambda c:c.mode.update(L="noenc")); go("left hub slips on shaft",v,lambda c:c.mode.update(L="free"))
        go("left caster wheel seized",v,lambda c:c.jam("cl")); go("left caster swivel seized straight, told to turn left 1 rad/s",v,lambda c:c.jam("sl"),w=1.)
        go("left caster swivel seized at 90 deg",v,lambda c:c.jam("sl"),casters=(1.5,0.)); go("left wheel falls off",v,lambda c:None,wheel_off=True)
        go("no fault",v,lambda c:None)
    go("left motor dead, open, up 1:12",.5,lambda c:c.mode.update(L="dead"),al=AL); go("left motor dead, open, down 1:12",.5,lambda c:c.mode.update(L="dead"),al=-AL); go("left hub slips, up 1:12",.5,lambda c:c.mode.update(L="free"),al=AL)
    go("left hub slips, down 1:12",.5,lambda c:c.mode.update(L="free"),al=-AL)
    go("left encoder dead, 5 kg",.3,lambda c:c.mode.update(L="noenc"),"5kg centre")
    # encoder dies while standing still, told 0
    c=Cart(**dtk); c.mode["L"]="noenc"; c.run(4.,0.); o["left encoder dead, standing, told 0"]=summ(c)
    c=Cart(**dtk); c.mode["L"]="noenc"; c.run(4.,.0,.0); c.run(2.,.3); o["left encoder dead, then start .3"]=summ(c,4.)
    return o
if __name__=="__main__":
    import time
    for n in sys.argv[1:]:
        t=time.time(); r=eval(n)() if "(" not in n else eval(n); print("=====",n,round(time.time()-t),"s"); 
        for k,v in r.items(): print(k,"::",v)
        json.dump(r,open("res_"+"".join(ch if ch.isalnum() else "_" for ch in n)+".json","w"),default=str,indent=1); sys.stdout.flush()
