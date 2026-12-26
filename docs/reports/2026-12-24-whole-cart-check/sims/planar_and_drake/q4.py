"""ONE caster alone meets a 20 mm square lip: hand sum, top-view planar model, Drake 3D. Trail and swivel friction swept (both unknown for the real caster)."""
import sys,csv,math,numpy as np
H=.020; RC=.075; R=.096; B=.241; PY=.155; PX=-.39; d=math.sqrt(RC*RC-(RC-H)**2)
PAYS={"empty":None,"5 kg rear rim":(5,-.40,0,.60)}
if sys.argv[1]=="hand":
    for pn,p in PAYS.items():
        for tr in(.015,.025,.04,.06):
            m=19.03+(p[0] if p else 0); cx=(19.03*-.157+(p[0]*p[1] if p else 0))/m; L=-(PX-tr); Nc=m*9.81*(-cx)/L/2; Nd=m*9.81/2-Nc; F=Nc*d/(RC-H)
            near=(F/2+F*PY/(2*B)); far=(F/2-F*PY/(2*B)); tq=near*R+.25+.025*Nd*R
            print(f"hand {pn:14s} trail {tr*1000:2.0f} mm: caster load {Nc:.1f} N, push needed at the caster {F:.1f} N, drive-wheel force near/far side {near:.1f}/{far:.1f} N, torque near side {tq:.2f} N.m (6 A = 5.99, half stall 4.59), grip needed at the near wheel {near/Nd:.2f}, energy to lift {Nc*H:.2f} J vs kinetic at 0.3 m/s {.5*(m+5.5)*.09:.2f} J")
elif sys.argv[1]=="planar":
    from imp import *
    rows=[]
    for pn,p in PAYS.items():
      for mu in(.9,.6):
        for mode,v in(("from rest",.55),("rolling",.3),("rolling",.55)):
            TRL=[.015,.025,.04,.06]; SW=[.02,.3,1.]; n=12; P=perfect(draw(n,1)); P["slope"][:]=0; P["gust"][:]=0; P["nf"][:]=0; P["mu"][:]=mu; P["c0"][:]=0; P["lip"][:]=H; P["lipang"][:]=0
            P["trail"]=np.repeat(TRL,3); P["sw"]=np.tile(SW,4)[:,None]*np.ones((1,2)); P["turn"][:]=1
            if p: P["cm"][:]=p[0]; P["cpos"][:]=p[1:]
            x0=XL-d+.0005-(PX-P["trail"]) if mode=="from rest" else np.full(n,XL-d-(PX-P["trail"])-.4)
            mask=np.zeros((n,4),bool); mask[:,2]=True; var=dict(VAR["fixed"]); var["vs"]=v; r=run(P,var,T=6.,x0=x0,lipmask=mask,Tcut=5.9)
            for i in range(n): rows.append([pn,mu,mode,v,P["trail"][i],P["sw"][i,0],"over" if r["xend"][i]>x0[i]+.45+(0 if mode=="from rest" else .4) else "STUCK",round(float(r["xend"][i]-x0[i]),3)])
    csv.writer(open("q4_planar.csv","w",newline="")).writerows([["cargo","grip","mode","speed","trail_m","swivel_Nm","result","advance_m"]]+rows)
    st=[r for r in rows if r[6]=="STUCK"]; print("planar: %d of %d cases stuck"%(len(st),len(rows))); [print("  ",r) for r in st[:40]]
else:
    import cartsim; from cartsim import *
    rows=[]
    def case(pn,mu,mode,v,tr,sw,cap=5.99,ang=0.):
        cartsim.TR=tr; xw=PX-tr*math.cos(ang); gap=.001 if mode=="from rest" else .25; xe=xw+d+gap
        c=Cart(dt=1e-3,mu=mu,payload=PAYS[pn],blocks=[(xe,xe+4,-2,2,H)],only=["tl"],cap=cap,v0=0. if mode=="from rest" else v,casters=(ang,0.)); c.swl={"l":sw,"r":sw}
        if mode=="from rest": c.run(.3,0.)
        c.run(5.,v,every=20); a=c.a(); over=a["zl"][-1]>RC+H-.004 and a["x"][-1]>.5
        return [pn,mu,mode,v,tr,sw,cap,round(math.degrees(ang)),"over" if over else "STUCK",round(float(a["x"][-1]),3),round(float(np.degrees(np.abs(a["yaw"]).max())),1),round(float(max(np.abs(a["tL"]).max(),np.abs(a["tR"]).max())),2)]
    for pn in PAYS:
      for mu in(.9,.6):
        for mode,v in(("from rest",.55),("rolling",.3),("rolling",.55)):
          for tr in(.015,.025,.04,.06):
            for sw in(.02,.3,1.): rows.append(case(pn,mu,mode,v,tr,sw))
    for pn in PAYS:
        for mu in(.9,.6):
            for mode,v in(("from rest",.3),("rolling",.3),("rolling",.5)): rows.append(case(pn,mu,mode,v,.04,.05,cap=4.59))
            rows.append(case(pn,mu,"from rest",.55,.04,.05,ang=.35)); rows.append(case(pn,mu,"from rest",.55,.04,1.,ang=.35))
    csv.writer(open("q4_drake.csv","w",newline="")).writerows([["cargo","grip","mode","speed","trail_m","swivel_Nm","torque_cap_Nm","caster_start_deg","result","advance_m","max_yaw_deg","peak_torque_Nm"]]+rows)
    st=[r for r in rows if r[8]=="STUCK"]; print("drake: %d of %d cases stuck"%(len(st),len(rows))); [print("  ",r) for r in st]
    import collections; cnt=collections.Counter((r[0],r[1],r[2],r[3],r[8]) for r in rows if r[6]==5.99 and r[7]==0); [print("  ",k,v) for k,v in sorted(cnt.items(),key=str)]
