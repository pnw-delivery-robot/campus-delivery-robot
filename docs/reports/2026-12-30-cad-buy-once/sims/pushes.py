"""Least push that tips the standing cart, brakes on, by direction, and what each unmeasured number does to it."""
import sys, json
from imp import *
from multiprocessing import Pool
def tips(F, secs, deg, z, cargo=0.0, mu=.75, ms=1.0, dcom=(0,0,0), cgy=0., cross=0., free=False, cz=.50, pv=None):
    q=draw(5); q.update(cargo=cargo, cargo_z=cz, lip_mm=0., bumps=[(.9,0,0.)], grade=0., estop=0)
    p=realise(q,{"all":0.}); p.update(mu=[mu]*4, patch_ratio=None, cross=cross, grade=0., slide=(0,0), cg=(-.29 if cargo else -.25, cgy, cz)); p["dcom"]=dcom; p["mscale"]=ms; p["cargo"]=cargo; p["lip_mm"]=0.; p["one_sided"]=0; p["lip_skew"]=0; p.update(pv or {})
    m=mujoco.MjModel.from_xml_string(build_xml(p,Path(6.,2.,.8,12.),.001)); d=mujoco.MjData(m)
    for n in("dL","dR"): m.dof_frictionloss[m.joint(n).dofadr[0]]=0. if free else 60.      # brakes on: the shaft holds
    c=m.body("cart").id; mujoco.mj_step(m,d,400); a=math.radians(deg); hand=np.array([-.2,0,z]); t0=d.time
    fn=np.array([F*math.cos(a),F*math.sin(a),0.])
    while d.time-t0<secs+1.5:
        if d.time-t0<secs:
            d.xfrc_applied[c,:3]=fn; d.xfrc_applied[c,3:]=np.cross(d.xmat[c].reshape(3,3)@hand+d.xpos[c]-d.xipos[c],fn)
        else: d.xfrc_applied[c]=0
        mujoco.mj_step(m,d,10)
        if d.xmat[c][8]<math.cos(math.radians(30)): return True
    return False
def least(kw):
    lo,hi=5.,900.
    if not tips(hi,**kw): return hi
    while hi-lo>2: mid=(lo+hi)/2; lo,hi=(lo,mid) if tips(mid,**kw) else (mid,hi)
    return round(hi)
if __name__=="__main__":
    base=dict(secs=2.,deg=90,z=.65)
    jobs={}
    for sec in (2.,.3):
        for nm,deg in (("side",90),("front",0),("rear",180),("rear corner",130)):
            for cg in (0.,2.5,5.): jobs[f"{nm} {sec}s cargo {cg}"]=dict(secs=sec,deg=deg,z=.65,cargo=cg)
    for z in (.4,.5,.607,.7,.8): jobs[f"side 2s at {z}"]=dict(base,z=z)
    for n,kw in {"grip 0.4":dict(mu=.4),"grip 1.0":dict(mu=1.0),"weight -10%":dict(ms=.9),"weight +10%":dict(ms=1.1),"middle 30 mm higher":dict(dcom=(0,0,.03)),"middle 20 mm to that side":dict(dcom=(0,.02,0)),"middle 30 mm back":dict(dcom=(-.03,0,0)),"middle 30 mm forward":dict(dcom=(.03,0,0)),
                 "side slope 2 deg":dict(cross=math.tan(math.radians(2))),"side slope 1:12":dict(cross=1/12),"5 kg food, 60 mm to that side":dict(cargo=5.,cgy=.06)}.items():
        for sec in (2.,.3): jobs[f"side {sec}s {n}"]=dict(base,secs=sec,**kw)
    with Pool(2) as P: r=P.map(least,jobs.values(),chunksize=1)
    for k,v in zip(jobs,r): print(f"{k:42} {v:5} N", flush=True)
