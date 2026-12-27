"""Statics by hand (support polygon) and a separate planar equations-of-motion model (scipy, no physics engine)."""
import math,numpy as np; from scipy.integrate import solve_ivp
g=9.81; HALF,Wt,R,RC,PX,PY,TR=.241,.072,.096,.075,-.39,.155,.04
MB,CB=15.969,np.array([-.1511,.0012,.3027]); al=math.atan(1/12)
PAY={"empty":None,"5kg centre":(5,-.25,0,.51),"5kg left side":(5,-.25,.10,.51),"5kg front rim":(5,-.10,0,.60),"5kg rear rim":(5,-.40,0,.60)}
def com(p,cs):
    L=[(MB,*CB),(1.66,0,0,R)]+[(.4,PX-TR*math.cos(a),s*PY-TR*math.sin(a),RC) for a,s in zip(cs,(1,-1))]+[(.3,PX,s*PY,.095) for s in(1,-1)]+([p] if p else [])
    m=sum(l[0] for l in L); return m,np.array([sum(l[0]*l[i] for l in L)/m for i in(1,2,3)])
def tip(p,dir_,cs):
    """angle (deg) of tilt, falling towards dir_, at which the com leaves the support polygon"""
    m,c=com(p,cs); P=[(0,s*(HALF+Wt/2)) for s in(1,-1)]+[(PX-TR*math.cos(a),s*PY-TR*math.sin(a)) for a,s in zip(cs,(1,-1))]; P=np.array(P)
    ce=P.mean(0); P=P[np.argsort(np.arctan2(*(P-ce).T[::-1]))]; best=1e9; d=np.array(dir_)
    for a,b in zip(P,np.roll(P,-1,0)):
        n=np.array([b[1]-a[1],-(b[0]-a[0])]); n/=np.hypot(*n); dn=n@d
        if dn>1e-9: best=min(best,n@(a-c[:2])/dn)
    return math.degrees(math.atan(best/c[2])),best,m,c
A=[math.radians(x) for x in range(0,360,30)]
print("load             mass com(x,y,z)            | tilt angle: nose-down, tail-down, left, right (worst caster angles) | flat brake a, down 1:12 brake a, sideways a on flat, on 1:12 cross slope, push at 0.7 m N fwd/side")
for n,p in PAY.items():
    r={}
    for k,d in dict(fwd=(1,0),back=(-1,0),left=(0,1),right=(0,-1)).items(): r[k]=min((tip(p,d,(a,b)) for a in A for b in A),key=lambda q:q[0])
    m,c=r["fwd"][2:]; aF=g*math.tan(math.radians(r["fwd"][0])); lat=min(r["left"],r["right"],key=lambda q:q[0]); aS=g*math.tan(math.radians(lat[0]))
    dn=g*(r["fwd"][1]*math.cos(al)-c[2]*math.sin(al))/c[2]; sl=g*(lat[1]*math.cos(al)-lat[3][2]*math.sin(al))/lat[3][2]
    print(f"{n:15s} {m:.2f} {np.round(c,3)} | "+" ".join(f"{r[k][0]:.1f}" for k in("fwd","back","left","right"))+f" | {aF:.2f} {dn:.2f} {aS:.2f} {sl:.2f} | {m*g*r['fwd'][1]/.7:.0f} {m*g*lat[1]/.7:.0f}")
m,c=com(None,(0,0)); L=PX-TR; m5,c5=com(PAY["5kg centre"],(0,0))
for nm,mm,cc in(("empty",m,c),("5kg",m5,c5)):
    up=(-L+cc[0]-cc[2]*math.tan(al))/-L; dw=(-L+cc[0]+cc[2]*math.tan(al))/-L
    print(nm,"front share up/down ramp %.2f %.2f"%(up,dw),"least grip to climb 1:12 (3 pct rolling drag) %.2f"%((math.sin(al)+.03)/math.cos(al)/up),"least grip to hold/brake down 1:12 %.2f"%(math.tan(al)/dw),"grade force N %.1f"%(mm*g*math.sin(al)),"drag: gears %.1f rolling %.1f"%(2*.249/R,.03*mm*g))
    Nd=mm*g*(-L+cc[0])/-L/2; Nc=mm*g/2-Nd
    for h in(.013,.02,.025,.03):
        xd=math.sqrt(R*R-(R-h)**2); xc=math.sqrt(RC*RC-(RC-h)**2)
        print("  lip %2.0f mm from rest: drive torque each %.2f Nm, grip needed %.2f | both casters push %.0f N = %.2f Nm per motor, grip needed %.2f"%(h*1e3,Nd*xd,xd/(R-h),2*Nc*xc/(RC-h),Nc*xc/(RC-h)*R,2*Nc*xc/(RC-h)/(2*Nd)))
# ---------- planar equations of motion ----------
STALL,W0=9.18,84*2*math.pi/60; KE=STALL/W0; F0=.25*STALL/9.2
def planar(T,v0,vcmd,lip=None,xl=.45,slope=0.,mu=.9,cap=4.59,pay=None,power=True,dec=2.5,acc=1.,who="both",k=1.2e5,ko=2.,drag=1.):
    """states: x,z,th (nose-down +), vx,vz,w, wheel speeds wd, wc, controller integral. Two circles on a rigid body, unilateral spring contacts."""
    m,c=com(pay,(0,0)); sz=[((.6,.35),3.12),((.4,.25),2)]; Iyy=1.45+(5*((c[0]+.25)**2+(.51-c[2])**2) if pay else 0)  # body+wheels about com
    Jd=2*(5e-6*71.2**2+.5*.83*R*R); Jc=2*.5*.4*RC*RC; W=[(np.array([0,R])-c[[0,2]],R,Jd),(np.array([-.43,RC])-c[[0,2]],RC,Jc)]
    gx,gz=(-g*math.sin(slope),-g*math.cos(slope))
    def ground(x,z,r,on):
        """penetration list: (depth, normal)"""
        o=[]; 
        if not on or lip is None or x<xl or True:
            if on and lip and x>=xl:
                if r-(z-lip)>0: o.append((r-(z-lip),np.array([0,1.])))
            else:
                if r-z>0: o.append((r-z,np.array([0,1.])))
                if on and lip:
                    d=np.array([x-xl,z-lip]); q=np.hypot(*d)
                    if z>=lip and q<r: o.append((r-q,d/q))
        return o
    ig=[0]
    def cmd(t):
        if t<0: return v0
        return min(vcmd,v0+acc*t) if vcmd>=v0 else max(vcmd,v0-dec*t)
    def f(t,y):
        x,z,th,vx,vz,w,wd,wc,I=y; F=np.array([m*gx,m*gz]); M=0.; dw=[0,0]; cs,sn=math.cos(th),math.sin(th); cc=drag*np.array([.025,.04]); Ns=[2*59.,2*34.]
        if power:
            e=cmd(t)/R-wd; u=.6*.5*e+(KE*cmd(t)/R+F0*math.tanh(cmd(t)/R/.05))/(STALL+F0)+I; dI=1.5*e if abs(u)<1 or u*e<0 else 0; u=max(-1,min(1,u)); tq=max(-cap-F0,min(cap+F0,(STALL+F0)*u-KE*wd))
        else: tq=0; dI=0
        Tm=2*(tq-drag*F0*math.tanh(wd/.05))
        for i,(rb,r,J) in enumerate(W):
            p=np.array([cs*rb[0]+sn*rb[1],-sn*rb[0]+cs*rb[1]]); pos=np.array([x,z])+p; vel=np.array([vx+w*p[1],vz-w*p[0]]); ww=(wd,wc)[i]; tw=0
            rr=-cc[i]*Ns[i]*r*math.tanh(ww/.05); on=who=="both" or (who=="drive")==(i==0)
            for d,n in ground(*pos,r,on):
                vn=vel@n; N=max(0,2*k*d*(1-ko*vn)); tt=np.array([n[1],-n[0]]); slip=vel@tt-ww*(r-d); Ft=-mu*N*math.tanh(slip/.01); fo=N*n+Ft*tt; F=F+fo
                q=pos-np.array([x,z])-n*(r-d); M+=q[1]*fo[0]-q[0]*fo[1]; tw-=Ft*(r-d)
            dw[i]=(tw+rr+(Tm if i==0 else 0))/J
        # contact torque about com already uses forces at the contact point; wheels take their share, so give the body the motor reaction
        for i,(rb,r,J) in enumerate(W): M-=dw[i]*J*1.0
        return [vx,vz,w,F[0]/m,F[1]/m,M/Iyy,dw[0],dw[1],dI]
    s=solve_ivp(f,(0,T),[c[0],c[2]-.0005,0,v0,0,0,v0/R,v0/RC,0],method="LSODA",rtol=1e-5,atol=1e-7,max_step=.004); return s,c
if __name__=="__main__":
    s,c=planar(5,0,2.,cap=9.18,acc=9); print("planar top speed %.3f"%s.y[3,-1])
    for sl,v,nm in((-al,0,"nose down from rest"),(-al,.5,"nose down from 0.5"),(-al,.77,"nose down from 0.77"),(0,.77,"flat 0.77")):
        for dr in(.5,1.,2.): s,c=planar(2,v,0,slope=sl,power=False,drag=dr); print("planar power cut",nm,"drag x",dr,"2 s: %.2f m, v %.2f"%(s.y[0,-1]-c[0],s.y[3,-1]))
    for nm in("empty","5kg front rim"):
        for sl in(0,-al):
            for de in(2.5,20.):
                s,c=planar(1.2,.77,0,slope=sl,cap=4.59 if de<3 else 9.18,dec=de,pay=PAY[nm]); zc=s.y[1]-c[2]*np.cos(s.y[2])+(-c[0]-.43)*0+np.sin(s.y[2])*(.43+c[0])
                print("planar stop",nm,"slope %.3f"%sl,"dec",de,"dist %.3f nose-down max %.2f deg"%(s.y[0].max()-c[0],math.degrees(s.y[2].max())))
    for who in("both","drive","caster"):
        for h in(.013,.02,.03):
            r=[]
            for v in(.3,.5,.77):
              for pn in("empty","5kg centre"):
                s,c=planar(max(1.8/v,3.2),0,v,lip=h,who=who,pay=PAY[pn]); r.append(f"{v}{'+5' if pn!='empty' else ''}:{'over' if s.y[0,-1]-c[0]>1.0 else 'STUCK'}")
            print("planar lip",who,int(h*1000),"mm",r,flush=True)
    for mu in(.9,.7,.5):
        for who in("drive","caster"):
            r=[]
            for h in(.013,.02,.025,.03):
                rr=R if who=="drive" else RC; s,c=planar(4,0,.5,lip=h,who=who,mu=mu,xl=math.sqrt(rr*rr-(rr-h)**2)+.002+(0 if who=="drive" else -.43)); r.append(f"{h*1000:.0f}:{'over' if s.y[0,-1]-c[0]>.4 else 'STUCK'}")
            print("planar from rest, mu",mu,who,r,flush=True)
