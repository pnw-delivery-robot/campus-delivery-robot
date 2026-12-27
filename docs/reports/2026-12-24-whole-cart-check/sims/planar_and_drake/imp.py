"""imperfect_second: vectorised top-view (planar) model of N imperfect carts at once, plus the controller/motor code that the Drake runs reuse.
Every number marked ASSUMED is mine. Frame: x forward, y left; u = [vx, vy, yaw rate, left wheel speed, right wheel speed] at the axle midpoint."""
import numpy as np, math
G=9.81; R0=.096; RC=.075; B=.241; PX=-.39; PY=.155
W0=84*2*math.pi/60; KE0=12/W0; KT0=9.18/9.2; RM0=12/9.2; JR=5e-6*71.2**2; JW=.5*.83*R0**2+JR
S1,S2=4.6,6.2; XL=1.2
VAR={"drawn":dict(vs=.77,vmax=.82,dec=2.5,relay=False,ilim=15.,prio=False,tmo=None),
     "fixed":dict(vs=.55,vmax=.60,dec=2.2,relay=True,ilim=6.,prio=True,tmo=.3)}
NOM=dict(kt=1.,ke=1.,lash=0.,tf=.25,crr=.025,crrc=.0375,dly=.02,jit=0.,drop=0.,voc=12.8,rp=.04,rad=1.,toe=0.,sw=.05,trail=.04,merr=0.,cerr=0.,cm=0.,
         encn=0.,miss=0.,gb=0.,fixlat=.1,fixn=.02,mumul=1.)
def draw(N,seed=0):
    r=np.random.default_rng(seed); U=lambda a,b,s=None:r.uniform(a,b,N if s is None else s); LU=lambda a,b,s=None:np.exp(U(np.log(a),np.log(b),s)); ar=np.arange(N); P={}
    base=U(.8,1.1); kt=np.stack([base,base],1); kt[ar,r.integers(0,2,N)]*=1-np.minimum(np.abs(r.normal(0,.05,N)),.2); P["kt"]=kt   # ranges.yaml stall 7.3-10.1, mismatch 5/10 %
    P["ke"]=U(.913,1.105)[:,None]*U(.97,1.03,(N,2))                    # no-load 76-92 rpm
    P["lash"]=np.radians(U(.3,3.))                                      # ASSUMED backlash at the wheel, deg
    P["tf"]=LU(.05,.8)[:,None]*U(.7,1.3,(N,2))                          # ASSUMED gearbox+bearing drag per motor at the wheel, N.m (0.25 from no-load current)
    P["crr"]=U(.015,.05); P["crrc"]=P["crr"]*U(1.2,2.5)                # ranges.yaml
    P["dly"]=U(.02,.15); P["jit"]=U(0,.05); P["drop"]=U(0,.15)         # ASSUMED
    P["voc"]=U(10.5,13.6); P["rp"]=U(.02,.06)*U(1,4)                   # ranges.yaml (cold x4)
    P["rad"]=1+U(-.005,.005,(N,2)); P["toe"]=np.radians(U(-1,1,(N,2))) # ASSUMED
    P["sw"]=LU(.02,1.,(N,2)); P["trail"]=U(.02,.06)                    # ASSUMED (real caster unknown)
    P["merr"]=U(-.1,.1); P["cerr"]=np.stack([U(-.03,.03),U(-.02,.02),U(-.04,.04)],1)   # ASSUMED
    P["cm"]=U(0,5); P["cpos"]=np.stack([U(-.4,-.1),U(-.1,.1),U(.45,.6)],1)
    P["encn"]=U(0,.02); mi=np.zeros((N,2)); mi[ar,r.integers(0,2,N)]=U(0,.03); P["miss"]=mi   # ASSUMED
    P["gb"]=np.radians(U(-.5,.5)); P["fixlat"]=U(.1,.6); P["fixn"]=U(.02,.15)                # ASSUMED
    P["mumul"]=U(.7,1.,(N,4))                                           # ASSUMED per-wheel grip
    k=r.random(N); P["mu"]=np.where(k<.6,U(.6,.9),np.where(k<.9,U(.45,.8),U(.1,.4)))        # dry 60 %, wet 30 %, wet leaves 10 % (mix ASSUMED)
    k=r.random(N); P["slope"]=np.where(k<.5,U(0,.05),U(.05,.12)); P["sdir"]=U(-np.pi,np.pi)
    P["lip"]=r.triangular(.006,.013,.030,N); P["lipang"]=np.radians(U(-20,20))
    P["gust"]=r.triangular(12,15,25,N); P["cd"]=U(.9,1.3); P["gdir"]=U(-np.pi,np.pi); P["gt"]=U(1,12); P["gdur"]=U(1,3)
    P["nf"]=U(15,60); P["ndir"]=U(-np.pi,np.pi); P["nt"]=U(1,12); P["ndur"]=U(.3,1.)        # ASSUMED nudge
    P["turn"]=r.choice([-1.,1.],N); P["c0"]=U(-np.pi,np.pi,(N,2))
    P["fault"]=np.zeros(N,int); P["ft"]=np.full(N,1e9); P["fside"]=r.integers(0,2,N)
    P["rb"]=np.full((N,2),1.75); P["seed"]=np.full(N,seed)
    return P
def perfect(P,keep_env=True):
    """same draws, but every cart imperfection set to its nominal"""
    Q={k:v.copy() for k,v in P.items()}
    for k,v in NOM.items(): Q[k]=np.full_like(P[k],v,dtype=float)
    return Q
def take(P,idx): return {k:v[idx] for k,v in P.items()}
def cat(Ps): return {k:np.concatenate([p[k] for p in Ps]) for k in Ps[0]}
wrap=lambda a:(a+np.pi)%(2*np.pi)-np.pi
def proj(x,y,turn):
    """arc length along the path, offset to its left, path heading, curvature. Path: 2.5 m straight, 90 deg arc of 1 m radius, straight."""
    A=x<=2.5; ph=np.arctan2(x-2.5,1-turn*y); Bq=(~A)&(ph<np.pi/2)&(ph>=0); d=np.hypot(x-2.5,y-turn)
    s=np.where(A,x,np.where(Bq,2.5+ph,2.5+np.pi/2+turn*y-1)); e=np.where(A,y,np.where(Bq,turn*(1-d),-turn*(x-3.5)))
    return s,e,np.where(A,0.,np.where(Bq,turn*ph,turn*np.pi/2)),np.where(Bq,turn*1.,0.)
class Ctl:
    def __init__(s,P,var,dt,mission="full",Tcut=19.,seed=0):
        V=dict(VAR[var]) if isinstance(var,str) else var; N=len(P["mu"]); s.P=P; s.N=N; s.dt=dt; s.V=V; s.mission=mission; s.Tcut=Tcut
        s.rng=np.random.default_rng(777+seed); s.phase=np.zeros(N,int); s.tstop=np.full(N,np.inf); s.tcut=np.full(N,np.inf)
        s.est=np.zeros((N,3)); s.H=int(.65/dt)+2; s.ht=np.zeros((s.H,N,3)); s.he=np.zeros((s.H,N,3)); s.k=0; s.tick=max(1,int(round(.048/dt))); s.fixk=int(round(.2/dt))
        s.KQ=8; s.cq=np.zeros((s.KQ,N,2)); s.cv=np.zeros((s.KQ,N),bool); s.act=np.zeros((N,2)); s.tact=np.zeros(N); s.nt=0; s.pd=np.zeros(N,bool)
        s.tgt=np.zeros((N,2)); s.I=np.zeros((N,2)); s.cur=np.zeros((N,2)); s.u=np.zeros((N,2)); s.lash=np.ones((N,2)); s.vscale=np.ones(N); s.ar=np.arange(N); s.sig={}
        s.heat=np.zeros((N,2)); s.eres=np.zeros((N,2)); s.pres=np.zeros((N,2)); s.imax=np.zeros((N,2))
    def step(s,t,om,x,y,psi,r):
        P=s.P; dt=s.dt; N=s.N; V=s.V; ar=s.ar
        omm=om*(1-P["miss"])*(1+P["encn"][:,None]*s.rng.standard_normal((N,2)))
        fl=t>=P["ft"]; de=(P["fault"]==1)&fl
        if de.any(): omm[de,P["fside"][de]]=0.
        vo=(omm[:,0]+omm[:,1])*.5*R0; ro=(omm[:,1]-omm[:,0])*R0/(2*B); rg=r+P["gb"]+.003*s.rng.standard_normal(N)
        s.est[:,2]+=rg*dt; s.est[:,0]+=vo*np.cos(s.est[:,2])*dt; s.est[:,1]+=vo*np.sin(s.est[:,2])*dt
        h=s.k%s.H; s.ht[h,:,0]=x; s.ht[h,:,1]=y; s.ht[h,:,2]=psi; s.he[h]=s.est
        if s.k%s.fixk==0:
            lag=np.round(P["fixlat"]/dt).astype(int); j=(s.k-lag)%s.H; ok=(s.k>=lag)
            inn=s.ht[j,ar]-s.he[j,ar]+s.rng.standard_normal((N,3))*np.stack([P["fixn"],P["fixn"],np.full(N,.035)],1); inn[:,2]=wrap(inn[:,2])
            s.est[:,:2]+=.3*inn[:,:2]*ok[:,None]; s.est[:,2]+=.1*inn[:,2]*ok
        if s.k%s.tick==0:
            sp,e,pp,kap=proj(s.est[:,0],s.est[:,1],P["turn"])
            if s.mission=="full":
                g1=(s.phase==0)&(sp>=S1); s.phase[g1]=1; s.tstop[g1]=t
                bk=(s.phase==1)&(t>=s.tstop+2.); s.phase[bk]=2
                ct=((s.phase==2)&(sp>=S2))|((s.phase<3)&(t>=s.Tcut)); s.phase[ct]=3; s.tcut[ct]=t
            elif s.mission=="estop":
                ct=(s.phase<3)&(t>=.5); s.phase[ct]=3; s.tcut[ct]=t
            elif s.mission=="cruise":
                ct=(s.phase<3)&(t>=s.Tcut); s.phase[ct]=3; s.tcut[ct]=t
            v=np.where((s.phase==0)|(s.phase==2),V["vs"],0.); w=np.clip(kap*v+2.*wrap(pp-s.est[:,2])-1.5*e,-1.,1.); w=np.where(v>0,w,0.)
            dp=s.rng.random(N)<np.where(s.pd,np.maximum(P["drop"],.5*(P["drop"]>0)),P["drop"]); s.pd=dp
            q=s.nt%s.KQ; s.cq[q,:,0]=v; s.cq[q,:,1]=w; s.cv[q]=~dp
            lg=np.floor((P["dly"]+P["jit"]*s.rng.random(N))/(s.tick*dt)).astype(int); j=(s.nt-lg)%s.KQ; ok=s.cv[j,ar]&(s.nt-lg>=0)
            s.act[ok]=s.cq[j,ar][ok]; s.tact[ok]=t; s.nt+=1
        if V["tmo"]:
            to=t-s.tact>V["tmo"]; s.act[to]=0.
        vc=s.act[:,0]*(s.vscale if V["prio"] else 1.); wc=s.act[:,1]; g=np.stack([vc-wc*B,vc+wc*B],1)/R0; wm=V["vmax"]/R0
        if V["prio"]:
            ex=np.maximum(np.abs(g).max(1)-wm,0.); g=g-np.sign(vc)[:,None]*ex[:,None]
        g=np.clip(g,-wm,wm)
        up=(np.abs(g)>np.abs(s.tgt))&(g*s.tgt>=0); lim=np.where(up,1.0,V["dec"])/R0*dt; s.tgt+=np.clip(g-s.tgt,-lim,lim)
        e=s.tgt-omm; u=.3*e+s.I+KE0*s.tgt/12.; sat=np.abs(u)>=1; s.I=np.clip(s.I+np.where(~sat|(u*e<0),1.5*e*dt,0.),-1,1); u=np.clip(u,-1,1)
        vb=np.maximum(P["voc"]-P["rp"]*(np.abs(s.cur*s.u).sum(1)+2.),6.); ke=P["ke"]*KE0
        i=(u*vb[:,None]-ke*om)/RM0; il=np.clip(i,-V["ilim"],V["ilim"]); T=P["kt"]*KT0*il
        if V["prio"]: s.vscale=np.clip(s.vscale+np.where((sat|(i!=il)).any(1),-1.5,.5)*dt,.3,1.)
        dm=(P["fault"]==2)&fl
        if dm.any(): T[dm,P["fside"][dm]]=0.; il[dm,P["fside"][dm]]=0.
        cut=s.phase==3
        if cut.any():
            if V["relay"]:
                ib=-ke*om/(RM0+P["rb"]); Tb=ke*ib                       # relay joins the motor leads through rb (inf = that relay failed open)
                s.eres[cut]+=(ib**2*np.where(np.isfinite(P["rb"]),P["rb"],0.)*dt)[cut]; s.pres=np.maximum(s.pres,np.where(cut[:,None]&np.isfinite(P["rb"]),ib**2*P["rb"],0.)); s.imax=np.maximum(s.imax,np.where(cut[:,None],np.abs(ib),0))
            else: ib=np.zeros((N,2)); Tb=ib
            T=np.where(cut[:,None],Tb,T); il=np.where(cut[:,None],ib,il); s.I[cut]=0.; s.tgt[cut]=0.
        s.cur=il; s.u=u; s.heat+=il**2*RM0*dt
        b=np.maximum(P["lash"],1e-4)[:,None]; s.lash=np.clip(s.lash+2*np.sign(T)*np.sqrt(np.abs(T)/(2*b*JR))*dt,-1,1)
        T=np.where(((s.lash>=1)&(T>0))|((s.lash<=-1)&(T<0))|(P["lash"][:,None]<=1e-4),T,0.)
        s.sig=dict(eL=np.abs(e[:,0]),eR=np.abs(e[:,1]),yaw=np.abs(ro-rg),cur=np.abs(il).max(1),tg=np.abs(s.tgt).max(1)); s.k+=1
        return T
PTS=np.array([(.13,.2),(.13,-.2),(0,.277),(0,-.277),(-.47,.2),(-.47,-.2),(-.535,.05),(-.535,-.05)])
def mass_props(P):
    mb=19.03*(1+P["merr"]); m=mb+P["cm"]; ce=np.array([-.157,0,.268])+P["cerr"]; com=(mb[:,None]*ce+P["cm"][:,None]*P["cpos"])/m[:,None]
    Io=.9*mb/19.03+mb*(ce[:,0]**2+ce[:,1]**2)+P["cm"]*(P["cpos"][:,0]**2+P["cpos"][:,1]**2); return m,com,Io
def run(P,var,T=25.,dt=.004,mission="full",v0=0.,psi0=None,Tcut=19.,trace=False,seed=0,hold=6.,x0=None,lipmask=None):
    N=len(P["mu"]); c=Ctl(P,var,dt,mission,Tcut,seed); ar=np.arange(N); m,com,Io=mass_props(P); cx,cy,hc=com.T
    x=np.zeros(N) if x0 is None else x0.copy(); y=np.zeros(N); psi=np.zeros(N) if psi0 is None else psi0.copy(); u=np.zeros((N,5)); u[:,0]=v0; u[:,3]=v0/(R0*P["rad"][:,0]); u[:,4]=v0/(R0*P["rad"][:,1])
    if v0: c.tgt[:]=v0/R0; c.act[:,0]=v0; c.I[:]=0.
    dl=P["c0"].copy() if mission=="full" else np.zeros((N,2)); M=np.zeros((N,5,5)); M[:,0,0]=m; M[:,1,1]=m; M[:,2,2]=Io; M[:,0,2]=M[:,2,0]=-m*cy; M[:,1,2]=M[:,2,1]=m*cx; M[:,3,3]=M[:,4,4]=JW; M/=dt
    al=np.arctan(P["slope"]); gw=G*np.sin(al)[:,None]*np.stack([np.cos(P["sdir"]),np.sin(P["sdir"])],1); Wn=m*G*np.cos(al)
    Fg=.5*1.2*P["cd"]*P["gust"]**2; a_f=np.zeros((N,2)); th=np.zeros(N); thd=np.zeros(N); Itip=m*(hc**2+.02)+1.
    tipped=np.zeros(N,bool); emax=np.zeros(N); cmax=np.zeros(N); stuckt=np.zeros(N); stuck=np.zeros(N,bool); lift=np.zeros(N,bool)
    xs=np.full(N,np.nan); ys=xs.copy(); dstop=np.full(N,np.inf); xc=xs.copy(); yc=xs.copy(); dcut=np.full(N,np.inf); pathc=np.zeros(N); vend=np.zeros(N); yawc=xs.copy(); yawturn=np.zeros(N); tdone=np.full(N,np.inf)
    Rw=R0*P["rad"]; mu4=P["mu"][:,None]*P["mumul"]; yw=np.array([B,-B]); E=10; A_=np.zeros((N,E,5)); Fl_prev=np.zeros((N,2)); tr=P["trail"]; pinx=PX; piny=np.array([PY,-PY])
    ct,st=np.cos(P["toe"]),np.sin(P["toe"]); A_[:,0:2,0]=-ct; A_[:,0:2,1]=-st; A_[:,0:2,2]=yw*ct; A_[ar,0,3]=Rw[:,0]; A_[ar,1,4]=Rw[:,1]; A_[:,2:4,0]=-st; A_[:,2:4,1]=ct; A_[:,2:4,2]=yw*st; A_[:,8,3]=1; A_[:,9,4]=1
    la=P["lipang"]; nl=np.stack([np.cos(la),-np.sin(la)],1); h=P["lip"]; dd=np.stack([np.sqrt(2*R0*h-h*h)]*2+[np.sqrt(2*RC*h-h*h)]*2,1); rr=np.array([R0,R0,RC,RC]); TR=[] ; n=int(round(T/dt)); eps=np.array([.004]*8+[.02]*2)
    jam=np.zeros((N,2),bool); seiz=np.zeros((N,2),bool); sat=np.zeros((N,E),bool); sat[:,8:]=bool(v0); sg=np.ones((N,E))
    for k in range(n):
        t=k*dt; cs,sn=np.cos(psi),np.sin(psi); vx,vy,r=u[:,0],u[:,1],u[:,2]
        Tm=c.step(t,u[:,3:5],x,y,psi,r)
        fj=(t>=P["ft"]); jam[ar,P["fside"]]=(P["fault"]==3)&fj; seiz[ar,P["fside"]]=(P["fault"]==4)&fj
        # forces in the body frame: gravity along the slope, gust, nudge
        gb=np.stack([gw[:,0]*cs+gw[:,1]*sn,-gw[:,0]*sn+gw[:,1]*cs],1)
        gon=(t>=P["gt"])&(t<P["gt"]+P["gdur"]) if mission=="full" else np.zeros(N,bool); rel=P["gdir"]-psi; Fw=np.stack([np.cos(rel),np.sin(rel)],1)*(Fg*(.15*np.abs(np.cos(rel))+.20*np.abs(np.sin(rel)))*gon)[:,None]
        non=(t>=P["nt"])&(t<P["nt"]+P["ndur"]) if mission=="full" else np.zeros(N,bool); rel=P["ndir"]-psi; Fn=np.stack([np.cos(rel),np.sin(rel)],1)*(P["nf"]*non)[:,None]
        Mx=m*(gb[:,0]-a_f[:,0])*hc+Fw[:,0]*.4+Fn[:,0]*.7; My=m*(gb[:,1]-a_f[:,1])*hc+Fw[:,1]*.4+Fn[:,1]*.7
        zx=cx+Mx/Wn; zy=cy+My/Wn; xr=PX-tr; fr=np.clip(zx/xr,0,1); Nr=Wn*fr; Nf=Wn-Nr
        lf=np.clip(.5+zy/(2*B),0,1); lr_=np.clip(.5+zy/(2*PY),0,1); Nw=np.stack([Nf*lf,Nf*(1-lf),Nr*lr_,Nr*(1-lr_)],1)
        out=np.maximum(np.maximum(zx,xr-zx),np.abs(zy)-(.277+(.155-.277)*fr)); thd+=Wn*out/Itip*dt; th+=thd*dt; z0=th<=0; th[z0]=0; thd[z0]=np.maximum(thd[z0],0); thd[z0&(out<0)]=0
        tipped|=th>.2; lift|=out>0
        # contact elements
        muN=mu4*Nw; cd_,sd_=np.cos(dl),np.sin(dl); px=pinx-tr[:,None]*cd_; py=piny-tr[:,None]*sd_
        A_[:,4:6,0]=-sd_; A_[:,4:6,1]=cd_; A_[:,4:6,2]=px*cd_+py*sd_; A_[:,6:8,0]=cd_; A_[:,6:8,1]=sd_; A_[:,6:8,2]=px*sd_-py*cd_
        fm=np.empty((N,E)); fm[:,0:2]=muN[:,:2]; fm[:,2:4]=np.sqrt(np.maximum(muN[:,:2]**2-Fl_prev**2,(.1*muN[:,:2])**2))
        free=(P["sw"]/tr[:,None]<muN[:,2:])&~jam; fm[:,4:6]=np.where(jam,muN[:,2:],np.minimum(P["sw"]/tr[:,None],muN[:,2:])); fm[:,6:8]=np.where(seiz,muN[:,2:],P["crrc"][:,None]*Nw[:,2:])
        fm[:,8:10]=P["tf"]+P["crr"][:,None]*Nw[:,:2]*R0; kk=fm/eps
        f=M@u[:,:,None]; f=f[:,:,0]; Fx=m*gb[:,0]+Fw[:,0]+Fn[:,0]; Fy=m*gb[:,1]+Fw[:,1]+Fn[:,1]
        f[:,0]+=Fx+m*(r*vy+cx*r*r); f[:,1]+=Fy+m*(-r*vx+cy*r*r); f[:,2]+=cx*m*gb[:,1]-cy*m*gb[:,0]-.2*(Fw[:,1]+Fn[:,1])-m*(cx*r*vx+cy*r*vy); f[:,3:5]+=Tm
        # lip: each wheel that is on the edge is pushed back along the lip's normal
        wx=np.stack([np.zeros(N),np.zeros(N),px[:,0],px[:,1]],1); wy=np.stack([np.full(N,B),np.full(N,-B),py[:,0],py[:,1]],1)
        Xw=x[:,None]+wx*cs[:,None]-wy*sn[:,None]; Yw=y[:,None]+wx*sn[:,None]+wy*cs[:,None]; uu=((XL+Yw*np.tan(la)[:,None])-Xw)*np.cos(la)[:,None]
        on=(uu>0)&(uu<dd)
        if lipmask is not None: on&=lipmask
        if on.any() and mission=="full":
            Fm=np.where(on,Nw*uu/np.sqrt(np.maximum(rr**2-uu**2,1e-6)),0.); fwx=-Fm*nl[:,0:1]; fwy=-Fm*nl[:,1:2]; fbx=fwx*cs[:,None]+fwy*sn[:,None]; fby=-fwx*sn[:,None]+fwy*cs[:,None]
            f[:,0]+=fbx.sum(1); f[:,1]+=fby.sum(1); f[:,2]+=(wx*fby-wy*fbx).sum(1)
        for _ in range(4):
            k2=np.where(sat,0.,kk); Am=M+np.einsum("ne,nei,nej->nij",k2,A_,A_); f2=f-np.einsum("ne,nei->ni",np.where(sat,fm*sg,0.),A_); un=np.linalg.solve(Am,f2[:,:,None])[:,:,0]
            sl=np.einsum("nei,ni->ne",A_,un); ns=np.where(sat,sl*sg>0,np.abs(kk*sl)>fm); ch=ns!=sat; sg=np.where(ns&~sat,np.sign(sl),sg); sat=ns
            if not ch.any(): break
        Fe=np.where(sat,fm*sg,kk*sl); Fl_prev=Fe[:,0:2]
        acc=np.stack([(un[:,0]-u[:,0])/dt-r*vy,(un[:,1]-u[:,1])/dt+r*vx],1); a_f+=(acc-a_f)*(dt/.03); u=un
        wn=np.einsum("nei,ni->ne",A_[:,4:6],u); dl=wrap(dl+np.where(free,wn/tr[:,None],0.)*dt)
        dxw=(u[:,0]*cs-u[:,1]*sn)*dt; dyw=(u[:,0]*sn+u[:,1]*cs)*dt; x=x+dxw; y=y+dyw; psi=psi+u[:,2]*dt; sp=np.hypot(u[:,0],u[:,1])
        # scoring
        ph=c.phase; mov=(ph==0)|(ph==2)
        if mission=="full":
            _,e,_,_=proj(x,y,P["turn"]); emax=np.maximum(emax,np.where(ph<3,np.abs(e),0))
            if k%5==0:
                for qx,qy in PTS:
                    _,e2,_,_=proj(x+qx*cs-qy*sn,y+qx*sn+qy*cs,P["turn"]); cmax=np.maximum(cmax,np.where(ph<3,np.abs(e2),0))
            stuckt=np.where(mov&(sp<.02)&(t>1.),stuckt+dt,0.); stuck|=stuckt>3.
            s1=(ph==1)&np.isnan(xs); xs[s1]=x[s1]; ys[s1]=y[s1]; d1=(ph==1)&(sp<.02)&~np.isfinite(dstop); dstop[d1]=np.hypot(x-xs,y-ys)[d1]
        c3=(ph==3)&np.isnan(xc); xc[c3]=x[c3]; yc[c3]=y[c3]; yawc[c3]=psi[c3]; in3=(ph==3)&(t<=c.tcut+hold)
        pathc+=np.where(in3,sp*dt,0.); d3=(ph==3)&(sp<.02)&~np.isfinite(dcut); dcut[d3]=pathc[d3]; vend=np.where(in3,sp,vend); yawturn=np.where(in3,np.abs(psi-yawc),yawturn)
        if trace and k%5==0: TR.append(np.stack([c.sig["eL"],c.sig["eR"],c.sig["yaw"],c.sig["cur"],c.sig["tg"],ph.astype(float),x,y,psi,u[:,0],th],1))
        if (ph==3).all() and t>np.max(c.tcut)+hold+.1: break
    done=c.tcut<Tcut-1e-9 if mission=="full" else np.ones(N,bool)
    res=dict(emax=emax,cmax=cmax,dstop=dstop,dcut=dcut,pathc=pathc,vend=vend,tipped=tipped,lift=lift,stuck=stuck|~done,tcut=c.tcut,yawturn=yawturn,
             heat=c.heat,eres=c.eres,pres=c.pres,imax=c.imax,xend=x,yend=y,thmax=th)
    if trace: res["trace"]=np.array(TR)
    return res
LINES=dict(offpath=.5,stop=.30,estop=.60,roll=1.0,corridor=.60)
def fails(r):
    f=dict(offpath=r["emax"]>.5,stop=~(r["dstop"]<=.30)&np.isfinite(r["tcut"])&(r["emax"]<=.5)&~r["stuck"],estop=~(r["dcut"]<=.60),roll=(r["pathc"]>1.0)|(r["vend"]>.1),stuck=r["stuck"],tip=r["tipped"],corridor=r["cmax"]>.6)
    f["any"]=np.any(list(f.values()),0); return f
def wilson(k,n,z=1.96):
    if n==0: return (0,0,0)
    p=k/n; d=1+z*z/n; c=(p+z*z/(2*n))/d; w=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d; return p,max(0,c-w),min(1,c+w)
