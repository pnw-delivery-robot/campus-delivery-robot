"""Validation against hand formulas"""
from cartsim import *
r2=lambda x:round(float(x),3)
c=Cart(); c.run(2,0.); l=c.loads(); a=c.a()
mt=MB+2*W["mass"]+2*(K["wheel_mass"]+K["fork_mass"]); 
xc=(MB*CB[0]+2*.4*(PX-TR)+2*.3*(PX-.02))/mt; zc=(MB*CB[2]+2*W["mass"]*R+.8*RC+.6*(RC+.02))/mt; Ld=-(PX-TR)
print("mass",r2(mt),"com x,z",r2(xc),r2(zc)); print("1 loads sim",{k:r2(v) for k,v in l.items()},"hand drive each",r2(mt*G*(Ld+xc)/Ld/2),"caster",r2(mt*G*-xc/Ld/2), "creep mm/s",r2(np.mean(a['vx'][-50:])*1000))
# 2 free speed & stall torque: lift by zero gravity? wheel off ground -> use no load: mode with cmd huge
c=Cart(cap=99); c.run(3,2.,acc=50); a=c.a(); w=a["wL"][-1]; drag=(2*CRR_D*c.Nd*R/R+2*CRR_C*c.Nc)/2*R
print("2 top speed sim",r2(w*R),"hand",r2(R*W0*(1-drag/STALL)))
# 3 coast down 1:12 after 1 s, motor open circuit
al=math.atan(1/12); c=Cart(ramp=(-al,0)); c.mode={"L":"dead","R":"dead"}; c.run(3,0.); a=c.a(); i=np.searchsorted(a["t"],1.); j=np.searchsorted(a["t"],2.5)
Jw=ROTOR*GEAR**2+.5*W["mass"]*R*R; meff=mt+2*Jw/R**2+2*.5*.4; F=mt*G*math.sin(al)-2*FRIC/R-2*CRR_D*c.Nd-2*CRR_C*c.Nc
print("3 coast accel sim",r2((a["vx"][j]-a["vx"][i])/1.5),"hand",r2(F/meff),"x at 2s",r2(a["x"][np.searchsorted(a["t"],2.)]))
def locked(**k):
  c=Cart(**k); [c.jam(q) for q in("wL","wR","cl","cr","sl","sr")]; return c
for mu in(.3,.9):
  th=math.radians(25 if mu<.5 else 48); c=locked(mu=mu); 
  if mu>.5: th=math.radians(0); c=locked(mu=mu,v0=3.)
  else: c.tilt(-th,0)
  c.run(.6 if mu<.5 else .25,0.); a=c.a(); i=np.searchsorted(a["t"],.1)
  print("4 locked slide mu",mu,"accel sim",r2((a["vx"][-1]-a["vx"][i])/(a["t"][-1]-a["t"][i])),"hand",r2(G*(math.sin(th)-mu*math.cos(th))))
def tilt(ax,sgn,cast=(0,0),payload=None,rate=4.,start=10.):
  """steady tilt, 4 deg/s after a settle; angle at which the lifting side is up by >1.5 deg more than the tyre squash"""
  c=locked(mu=20.,casters=cast,payload=payload); f=lambda s,tt:s.tilt(*((sgn*math.radians(min(start,start*tt)+max(0,rate*(tt-1.5))),0) if ax=="x" else (0,sgn*math.radians(min(start,start*tt)+max(0,rate*(tt-1.5))))))
  for k in range(26):
    c.run(.5,0.,hook=(lambda s,tt,k=k:f(s,tt+.5*k)))
    if abs(c.log[-1][5 if ax=="x" else 4])>.05: 
      a=c.a(); q=abs(a["pitch" if ax=="x" else "roll"]); t=a["t"][np.argmax(q>.035)]; return start+rate*(t-1.5)
  return 99
def latline(yf,xr,yr,xcg,z):   # tip about the line (0,yf)-(xr,yr), pushing to +y ; gravity component purely lateral
  n=np.array([yf-yr,-(0-xr)]); n=n/np.hypot(*n); n*=np.sign(n@(np.array([0,yf])-np.array([xcg,0]))); d=n@(np.array([0,yf])-np.array([xcg,0])); return math.degrees(math.atan(d/(z*abs(n[1]))))
print("5 tip fwd deg sim",r2(tilt("x",-1,(0,0))),"hand",r2(math.degrees(math.atan(-xc/zc))))
print("5 tip side deg sim",r2(tilt("y",1,(0,0))),"hand",r2(latline(HALF+W['width']/2,PX-TR,PY+.015,xc,zc)))
