"""The same random carts and the same controller code (imp.Ctl, N=1) on the Drake 3D plant from sim_second (cartsim.Cart).
Not carried into 3D: toe error, mass error (com error and cargo are), per-caster grip (mean used). usage: drake_mc.py seed i0 i1 variant out.csv [mission]"""
import sys, time, json, math, numpy as np
import cartsim; from cartsim import *
import imp as I
from pydrake.all import ExternallyAppliedSpatialForce, SpatialForce
def one(P,var,mission="full",v0=0.,T=25.,Tcut=19.,hold=6.,seed=0,log=None):
    g=lambda k:P[k][0]; al=math.atan(g("slope")); sd=g("sdir"); sa=-math.sin(al)*math.cos(sd); a1=math.asin(sa); b1=math.asin(-math.sin(al)*math.sin(sd)/math.cos(a1))
    cartsim.TR=float(g("trail")); mu=g("mu"); mm=P["mumul"][0]; h=g("lip")
    pay=(float(g("cm")),*[float(v) for v in P["cpos"][0]]) if g("cm")>.05 else None
    blocks=[(I.XL,9.,-8.,8.,float(h),-float(g("lipang")))] if mission=="full" else []
    c=Cart(dt=2e-3,mu=mu*mm[1],mu_l=mu*mm[0],mu_c=mu*mm[2:].mean(),payload=pay,ramp=(a1,b1),blocks=blocks,v0=v0,casters=tuple(P["c0"][0]) if mission=="full" else (0.,0.),
           bodycom=list(np.array(CB)+P["cerr"][0]),radius_err=float(P["rad"][0,0]/P["rad"][0,1]-1))
    ctl=I.Ctl(P,var,.004,mission,Tcut,seed); p=c.p; pc=c.pc
    if v0: ctl.tgt[:]=v0/I.R0; ctl.act[:,0]=v0
    ai={a:p.GetJointActuatorByName(a).input_start() for a in("aL","aR","bsl","bsr","bcl","bcr")}; u=np.zeros(p.num_actuators())
    m=c.mbody+3.06; Nd=.31*m*G; Nc=.19*m*G; tf=P["tf"][0]; crr=g("crr"); crrc=g("crrc"); sw=P["sw"][0]; Fg=.5*1.2*g("cd")*g("gust")**2
    emax=cmax=0.; stuckt=0.; stuck=False; tipped=False; xs=None; dstop=math.inf; xc=None; dcut=math.inf; pathc=0.; vend=0.; yawc=0.; yawturn=0.; turn=P["turn"]; T_=np.zeros(2); px=py=0.; n=int(T/2e-3); port=p.get_applied_spatial_force_input_port(); fon=False
    for k in range(n):
        t=k*2e-3; v=p.GetVelocities(pc)
        if k%2==0:
            X=p.EvalBodyPoseInWorld(pc,c.body); V=p.EvalBodySpatialVelocityInWorld(pc,c.body); rpy=RollPitchYaw(X.rotation()); x,y,_=X.translation(); psi=rpy.yaw_angle()
            if k==0: psi_u=psi
            psi_u+=I.wrap(psi-psi_u); om=np.array([[v[c.iv["L"]],v[c.iv["R"]]]])
            T_=ctl.step(t,om,np.array([x]),np.array([y]),np.array([psi_u]),np.array([V.rotational()[2]]))[0]
            ph=ctl.phase[0]; sp=math.hypot(*V.translational()[:2]); tipped|=abs(rpy.roll_angle())>.2 or abs(rpy.pitch_angle())>.2
            if mission=="full":
                gon=g("gt")<=t<g("gt")+g("gdur"); non=g("nt")<=t<g("nt")+g("ndur")
                if gon or non or fon:
                    L=[]; fon=gon or non
                    for on,d,F,hh in((gon,g("gdir"),0,.4),(non,g("ndir"),g("nf"),.7)):
                        if on:
                            if hh==.4: rel=d-psi; F=Fg*(.15*abs(math.cos(rel))+.20*abs(math.sin(rel)))
                            e=ExternallyAppliedSpatialForce(); e.body_index=c.body.index(); e.p_BoBq_B=np.array([-.2,0,hh]); e.F_Bq_W=SpatialForce(np.zeros(3),np.array([F*math.cos(d),F*math.sin(d),0.])); L.append(e)
                    port.FixValue(pc,L)
                _,e,_,_=I.proj(np.array([x]),np.array([y]),turn)
                if ph<3: emax=max(emax,abs(e[0]))
                if k%10==0 and ph<3:
                    cs,sn=math.cos(psi),math.sin(psi); _,e2,_,_=I.proj(x+I.PTS[:,0]*cs-I.PTS[:,1]*sn,y+I.PTS[:,0]*sn+I.PTS[:,1]*cs,np.full(8,turn[0])); cmax=max(cmax,np.abs(e2).max())
                stuckt=stuckt+.004 if (ph in(0,2) and sp<.02 and t>1.) else 0.; stuck|=stuckt>3.
                if ph==1 and xs is None: xs=(x,y)
                if ph==1 and sp<.02 and not math.isfinite(dstop): dstop=math.hypot(x-xs[0],y-xs[1])
            if ph==3:
                if xc is None: xc=(x,y); yawc=psi_u
                if t<=ctl.tcut[0]+hold:
                    pathc+=math.hypot(x-px,y-py); vend=sp; yawturn=abs(psi_u-yawc)
                    if sp<.02 and not math.isfinite(dcut): dcut=pathc
                elif t>ctl.tcut[0]+hold+.1: break
            px,py=x,y
            if log is not None and k%10==0: log.append((t,x,y,psi_u,sp,ph))
        for q,j in(("L",0),("R",1)):
            w=v[c.iv[q]]; u[ai["a"+q]]=T_[j]-(tf[j]+crr*Nd*R)*math.tanh(w/.05)
        for q,j in(("l",0),("r",1)):
            u[ai["bs"+q]]=-sw[j]*math.tanh(v[c.iv["s"+q]]/.1); u[ai["bc"+q]]=-crrc*Nc*RC*math.tanh(v[c.iv["c"+q]]/.2)
        c.port.FixValue(pc,u); c.t+=2e-3; c.sim.AdvanceTo(c.t)
    done=ctl.tcut[0]<Tcut-1e-9 if mission=="full" else True
    return dict(emax=emax,cmax=cmax,dstop=dstop,dcut=dcut,pathc=pathc,vend=vend,tipped=tipped,stuck=stuck or not done,tcut=ctl.tcut[0],yawturn=yawturn,eres=ctl.eres[0].sum(),pres=ctl.pres[0].max())
if __name__=="__main__":
    seed,i0,i1=map(int,sys.argv[1:4]); var=sys.argv[4]; out=sys.argv[5]; P=I.draw(4000,seed); t0=time.time()
    with open(out,"a") as f:
        for i in range(i0,i1):
            if time.time()-t0>160: break
            try: r=one(I.take(P,[i]),var,seed=i)
            except Exception as e: r=dict(error=str(e)[:80])
            f.write(json.dumps(dict(i=i,var=var,**{k:(float(v) if not isinstance(v,(bool,str)) else v) for k,v in r.items()}))+"\n"); f.flush()
