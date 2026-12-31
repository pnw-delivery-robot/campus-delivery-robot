"""Slab edges over wide guesses, the same draws for every version of the cart. SIMULATION ONLY, nothing measured.

    python edges.py 400 "drawn" "8 in, offset 55 mm"      400 random edges for each named version (V below); no names: all
Set up the folder first: setup.sh."""
import sys, imp, json, collections
from imp import *
from multiprocessing import Pool
CAP=6.0*KT; CR0,PX0=imp.CR,imp.PX; X=3.0; M0=dict(imp.B)
def aux(x,y,r,c,w=.02):
    s=""
    for k,sy in(("L",1),("R",-1)):
        s+=f'<body name="aux{k}" pos="{x} {sy*y} {r+c}"><joint name="aux{k}" type="hinge" axis="0 1 0" frictionloss=".02"/><inertial pos="0 0 0" mass=".06" diaginertia="4e-5 4e-5 4e-5"/><geom type="cylinder" size="{r} {w/2}" euler="90 0 0" class="c" friction=".5 .004 .0001"/></body>'
    return s
ZA="0.057"; ZB="0.072"
V={"drawn":{}, "8 in casters":dict(r=.1016,lift=0),
   "helper wheels r38 c18 x-.30":dict(aux=(-.30,.06,.038,.018)),
   "helper wheels r50 c18 x-.30":dict(aux=(-.30,.06,.050,.018)),
   "8 in, offset 55 mm":dict(r=.1016,trail=.055),"6 in, offset 55 mm":dict(trail=.055),
   "motor limit 9 A":dict(cap=1.5),"grip +0.2":dict(grip=.2),"no small front wheels":dict(noanti=1),"small front wheels 15 mm higher":dict(anti=.015),
   "rocking rear axle":dict(p=dict(kflex=.5,pivot_range=8)),"soft contact":dict(tc=.03),"hard contact":dict(tc=.008),"8 in, hard contact":dict(tc=.008,r=.1016,trail=.055),
   "down the edge":dict(down=1),
   "rear springs 60":dict(p=dict(kflex=60,pivot_range=5)),"rear springs 120":dict(p=dict(kflex=120,pivot_range=4)),"rear springs 250":dict(p=dict(kflex=250,pivot_range=4)),"rocking, 4 deg stops":dict(p=dict(kflex=.5,pivot_range=4)),
   **{f"twist {k}":dict(p=dict(kflex=k)) for k in(500,1000,2000,4000)},
   "met square":dict(square=1),"met square, at 0.55, running":dict(square=2),
   "battery 60 mm forward":dict(dcom=.017)}
def sample(i):
    g=np.random.default_rng(90000+i)
    return dict(h=float(g.uniform(.010,.045)),skew=float(g.uniform(-40,40)),mu=float(g.uniform(.4,.9)),cargo=float(g.choice([0,1,2.5,5])),cgx=float(g.uniform(-.36,-.20)),
      v=float(g.choice([.55,.55,.3])),start=str(g.choice(["run","run","stand"])),side=str(g.choice(["full","full","L","R"])),gap=float(g.uniform(.0,.25)),grade=float(g.uniform(-.04,.04)))
def go(a):
    name,q=a; o=V[name]; q=dict(q); CAP=6.0*KT*o.get("cap",1.); q["mu"]+=o.get("grip",0)
    if o.get("square"): q["skew"]*=.25
    if o.get("square")==2: q.update(v=.55,start="run")
    A=ANTI if not o.get("noanti") else ""
    if o.get("anti"): A=A.replace(ZA,ZB)
    r=o.get("r",CR0); imp.CR=r; imp.PX=o.get("px",PX0)
    z=draw(5); z.update(cargo=q["cargo"],bumps=[(.9,0,0.)],grade=0.,estop=0)
    p=realise(z,{"all":0.}); p.update(mu=[q["mu"]]*2+[.8*q["mu"]/.9]*2,patch_ratio=None,cross=0.,grade=q["grade"],slide=(0,0),cg=(q["cgx"],0,.48),lip_mm=0.,one_sided=0); p["dcom"]=(o.get("dcom",0),0,0)
    p.update(o.get("p",{})); p["trail_l"]=p["trail_r"]=o.get("trail",p["trail_l"])
    xml=build_xml(p,Path(9.,2.,.8,16.),.001,tc=o.get('tc',.02)); h=q["h"]; sk=math.radians(q["skew"]); s=q["side"]
    # a slab beyond x=3, its edge turned by the skew; "L" or "R": only that half of the walk is higher
    half=6 if s=="full" else 3; oy=0 if s=="full" else (3 if s=="L" else -3)
    cx=X+4*math.cos(sk)-oy*math.sin(sk); cy=4*math.sin(sk)+oy*math.cos(sk)
    slab=f'<geom name="lip" type="box" class="ground" pos="{cx} {cy} {h/2-.05}" size="4 {half} {h/2+.05}" euler="0 0 {q["skew"]}"/>'
    xml=xml.replace('<body name="cart" pos="0 0 0.003">',slab+f'<body name="cart" pos="{X-.8} 0 .004">').replace(f'{ANTI}</body>',A+(aux(*o["aux"]) if "aux" in o else "")+'</body>',1)
    if o.get("down"):
        xml=xml.replace(f'<geom name="floor" type="plane"',f'<geom name="floor" pos="0 0 {-h}" type="plane"').replace(slab,f'<geom name="lip" type="box" class="ground" pos="{X-4*math.cos(sk)-oy*math.sin(sk)} {-4*math.sin(sk)+oy*math.cos(sk)} {-h/2-.05}" size="4 {half} {h/2+.05}" euler="0 0 {q["skew"]}"/>')
        if s!="full": xml=xml.replace(slab,"").replace('<body name="cart" pos="0 0 0.003">',f'<geom type="box" class="ground" pos="{X-4*math.cos(sk)+oy*math.sin(sk)} {-4*math.sin(sk)-oy*math.cos(sk)} {-h/2-.05}" size="4 {half} {h/2+.05}" euler="0 0 {q["skew"]}"/><body name="cart" pos="0 0 0.003">').replace(f'<geom name="floor"',f'<geom type="box" class="ground" pos="{X+4} 0 {-h/2-.05-.0}" size="0.001 6 .001"/><geom name="floor"')
    m=mujoco.MjModel.from_xml_string(xml); d=mujoco.MjData(m); a=[m.joint(n).dofadr[0] for n in("dL","dR")]
    for k in(0,1): d.qvel[a[k]]=q["v"]/R
    d.qvel[0]=q["v"]
    for n in("rL","rR"): d.qvel[m.joint(n).dofadr[0]]=q["v"]/r
    I=[0.,0.]; best=-9; tb=0; back=imp.PX-.04-r
    stop=X-back-(q["gap"]+abs(math.tan(sk))*.1525+.02) if q["start"]=="stand" else None; hold=0
    goal=X-back+.1+abs(math.tan(sk))*.2
    while d.time<16:
        qq=d.qpos; yaw=math.atan2(2*(qq[3]*qq[6]+qq[4]*qq[5]),1-2*(qq[5]**2+qq[6]**2)); w=max(-.4,min(.4,-2.5*yaw-1.5*qq[1])); vt=q["v"]
        if stop and qq[0]>stop-.05:
            if hold<1.5: vt=0; w=0; hold+=.003; tb=d.time
            else: stop=None; vt=q["v"]
        for k,sg in((0,-1),(1,1)):
            tgt=(vt+sg*w*TR/2)/R; e=tgt-d.qvel[a[k]]; I[k]=max(-CAP,min(CAP,I[k]+e*3.*.003)); d.qfrc_applied[a[k]]=max(-CAP,min(CAP,e*1.2+I[k]))
        mujoco.mj_step(m,d,3)
        if d.xmat[m.body("cart").id][8]<.87: return "tipped"
        if qq[0]>goal: return "over"
        if abs(qq[1])>1.2: return "off"
        if qq[0]>best+.01: best,tb=qq[0],d.time
        if d.time-tb>3: break
    d_e=(X-qq[0])/max(.3,math.cos(sk))            # the edge, seen from the drive axle
    return "caster" if d_e<-.15 else ("drive" if d_e<.12 else "nose")
def table(names,n):
    Q=[sample(i) for i in range(n)]
    with Pool(4) as P: res=P.map(go,[(k,q) for k in names for q in Q],chunksize=8)
    for j,k in enumerate(names):
        r=res[j*n:(j+1)*n]; B=collections.defaultdict(list)
        for q,x in zip(Q,r): B[("run" if q["start"]=="run" else "stand",int((q["h"]*1000-10)//5)*5+10)].append(x!="over")
        print(f"{k:32s}",collections.Counter(r),"stuck % by height 10,15..40:",*(s+" "+" ".join(f"{100*np.mean(B[(s,h)]):.0f}" for h in range(10,45,5)) for s in("run","stand")),flush=True)
if __name__=="__main__": table(sys.argv[2:] or list(V),int(sys.argv[1]))
