"""Independent MuJoCo model of the cart. Numbers from params/cart.yaml and the CAD STEP (parts.json); [A] = assumed here.
Frame: x forward, y left, z up, origin on the ground under the drive axle."""
import json, math, os, sys
import numpy as np, yaml, mujoco
HERE=os.path.dirname(os.path.abspath(__file__))
P=yaml.safe_load(open("params/cart.yaml"))
G=9.81; W=P["wheel"]; C=P["caster"]; D=P["drivetrain"]; B=P["body"]; M=D["motor"]
R=W["radius"]; TR=D["track_width"]; PX=C["pin_x"]; PY=C["pin_y"]; CR=C["radius"]; TL=C["trail"]
TS=M["stall_torque"]                       # at 12 V, from the maker's page
T_GEAR=0.25                                # N.m: no-load current 0.25 A of 9.2 A stall, i.e. 2.7 % of stall torque
W0=M["no_load_rpm"]*2*math.pi/60/(1-T_GEAR/TS)   # frictionless no-load speed, so the net line hits 84 rpm
ARM=0.025                                  # [A] rotor inertia 5e-6 kg.m2 x 71.2^2, seen at the wheel

def body_inertia():
    """Body inertia about its own centre from the CAD parts: volume x density, each part as its bounding box, scaled to
    the mass in cart.yaml. Bucket shell added as in the CAD. Returns (mass from CAD volumes, com, inertia per kg)."""
    rho={"post":1150,"rail_l2":1150,"rail":0.5/(0.02*0.02),"cross":1250,"upright":1250,"mast":1250,"hdpe":950,"asa":1070}
    mass={"battery_20ah":2.4,"gearmotor":0.501,"pi5":.09,"jetson":.176,"fuse":.2,"contactor":.25,"dcdc":.08,"roboclaw":.061,
          "bno":.003,"sensor_c1":.11,"axle":0.0,"sensor_l2":.23,"estop_box":.19,"gnss_antenna":.25,"headlight":.1,"light_":.1}
    rows=[]; seen=[]
    for p in json.load(open(HERE+"/parts.json")):
        if "/body/" not in p["path"]: continue
        n=p["name"]; m=None
        for k,v in mass.items():
            if n.startswith(k) or k in n: m=v
        if m is None:
            r=2700
            for k,v in rho.items():
                if k in n: r=v
            if "5_small" in p["path"]: r=7850
            if "caster_plate" in n: r=7850
            m=p["vol"]*1e-9*r
        lo,hi,c=(np.array(p[k])/1000 for k in("lo","hi","c")); rows.append((n,m,c,hi-lo))
    return rows

def xml(world, cargo=0.0, cargo_pos=(-0.25,0,0.51), mu=0.9, dt=0.001, tc=0.008, shape="sphere", crr=0.02, grav=(0,0,-G),
        volts=12.0, r_l=R, r_r=R, eff_l=1.0, eff_r=1.0, cap=None, swivel=(0.03,0.03), crr_c=None, integ="implicitfast",
        caster_mass=None, body_mass=None, yaw0=0.0, swing0=(0,0), gear_fric=T_GEAR, imp=".95 .99 .001"):
    m=body_mass or B["mass"]; com=B["com"]
    I=INERTIA*m
    tot=m+2*W["mass"]+2*(C["wheel_mass"]+C["fork_mass"])+cargo
    xc=(m*com[0]+2*(C["wheel_mass"]*(PX-TL)+C["fork_mass"]*(PX-TL/2))+cargo*cargo_pos[0])/tot
    share=1+xc/(-(PX-TL)); Nd=tot*G*share/2; Nc=tot*G*(1-share)/2; crr_c=crr if crr_c is None else crr_c
    fw,ff=(C["wheel_mass"],C["fork_mass"]) if caster_mass is None else caster_mass
    def wheel(side,r,eff,col):
        y=TR/2*side; n="L" if side>0 else "R"
        geoms=(f'<geom type="cylinder" size="{r} {W["width"]/2-.004}" euler="90 0 0" class="w"/>' if shape=="cylinder" else
               "".join(f'<geom type="sphere" size="{r}" pos="0 {s*.027} 0" class="w"/>' for s in(1,-1)))
        iy=W["mass"]*r*r*0.65; i=iy/2+W["mass"]*W["width"]**2/12
        return f'''<body name="w{n}" pos="0 {y} {r}"><joint name="d{n}" type="hinge" axis="0 1 0" armature="{ARM}" damping="0.0"
          frictionloss="{gear_fric+crr*Nd*r}"/><inertial pos="0 0 0" mass="{W["mass"]}" diaginertia="{i} {iy} {i}"/>{geoms}</body>'''
    def cast(side,sw,q0):
        n="L" if side>0 else "R"; y=PY*side
        g=(f'<geom type="cylinder" size="{CR} {C["width"]/2-.003}" euler="90 0 0" class="c"/>' if shape=="cylinder" else f'<geom type="sphere" size="{CR}" class="c"/>')
        iw=fw*CR*CR*.5
        return f'''<body name="f{n}" pos="{PX} {y} {CR}"><joint name="s{n}" type="hinge" axis="0 0 1" ref="0" frictionloss="{sw}" damping="0.004"/>
          <inertial pos="{-TL/2} 0 .06" mass="{ff}" diaginertia="{ff*.0035} {ff*.0035} {ff*.0012}"/>
          <geom type="box" size=".035 .024 .025" pos="{-TL/2} 0 .015" class="body"/>
          <body name="cw{n}" pos="{-TL} 0 0"><joint name="r{n}" type="hinge" axis="0 1 0" frictionloss="{crr_c*Nc*CR+.003}"/>
          <inertial pos="0 0 0" mass="{fw}" diaginertia="{iw*.55} {iw} {iw*.55}"/>{g}</body></body>'''
    F=B["frame"]; bk=B["bucket"]
    bx=lambda x0,x1,y0,y1,z0,z1,n:f'<geom name="{n}" type="box" pos="{(x0+x1)/2} {(y0+y1)/2} {(z0+z1)/2}" size="{(x1-x0)/2} {(y1-y0)/2} {(z1-z0)/2}" class="body"/>'
    shell="".join([bx(-.055,.055,.174,.180,.072,.182,"plateL"),bx(-.055,.055,-.180,-.174,.072,.182,"plateR"),
        bx(-.019,.019,.055,.174,.077,.115,"motorL"),bx(-.019,.019,-.174,-.055,.077,.115,"motorR"),
        bx(F["x_min"],F["x_max"],-.2,.2,.185,.211,"deck"),bx(-.490,-.470,-.01,.01,.185,.825,"mast"),
        bx(bk["x_min"],bk["x_max"],-.15,.15,bk["z_min"],bk["z_max"],"bucket")])
    cg="" if cargo<=0 else f'<body name="cargo" pos="{cargo_pos[0]} {cargo_pos[1]} {cargo_pos[2]}"><inertial pos="0 0 0" mass="{cargo}" diaginertia="{cargo*.008} {cargo*.012} {cargo*.014}"/></body>'
    cr=lambda e:(f'forcelimited="true" forcerange="{-cap} {cap}"' if cap else "")
    act="".join(f'<general name="m{n}" joint="d{n}" gaintype="fixed" biastype="affine" gainprm="{TS*volts/12*e}" biasprm="0 0 {-TS/W0*e}" ctrllimited="true" ctrlrange="-1 1" {cr(e)}/>' for n,e in(("L",eff_l),("R",eff_r)))
    il=I
    return f'''<mujoco><option timestep="{dt}" integrator="{integ}" cone="elliptic" impratio="20" gravity="{grav[0]} {grav[1]} {grav[2]}" iterations="60" tolerance="1e-9"/>
    <compiler angle="degree" autolimits="false"/>
    <default><geom solref="{tc} 1" solimp="{imp}"/>
     <default class="ground"><geom contype="1" conaffinity="2" friction="{mu} .004 .0001" condim="4"/></default>
     <default class="w"><geom contype="2" conaffinity="1" condim="4" friction="{mu} .004 .0001" mass="0"/></default>
     <default class="c"><geom contype="2" conaffinity="1" condim="4" friction="{mu} .004 .0001" mass="0"/></default>
     <default class="body"><geom contype="2" conaffinity="1" condim="3" friction=".3 .004 .0001" mass="0"/></default></default>
    <worldbody>{world}
     <body name="cart" pos="0 0 0.0005" euler="0 0 {math.degrees(yaw0)}"><freejoint name="root"/>
      <inertial pos="{com[0]} {com[1]} {com[2]}" mass="{m}" fullinertia="{il[0,0]} {il[1,1]} {il[2,2]} {il[0,1]} {il[0,2]} {il[1,2]}"/>
      {shell}{cg}{wheel(1,r_l,eff_l,0)}{wheel(-1,r_r,eff_r,0)}{cast(1,swivel[0],0)}{cast(-1,swivel[1],0)}</body>
    </worldbody><actuator>{act}</actuator></mujoco>'''

_rows=body_inertia()
# bucket (1.0 kg) and wiring/others that the CAD draws or not: bucket solid may be a thin shell in the STEP; use its listed 1 kg
_r=[(n,(1.0 if n=="bucket" else m),c,s) for n,m,c,s in _rows]
CADM=sum(m for _,m,_,_ in _r); CADCOM=sum(m*c for _,m,c,_ in _r)/CADM
_I=np.zeros((3,3))
for n,m,c,s in _r:
    d=c-CADCOM; _I+=m*(np.diag([(s[1]**2+s[2]**2),(s[0]**2+s[2]**2),(s[0]**2+s[1]**2)])/12+np.dot(d,d)*np.eye(3)-np.outer(d,d))
INERTIA=_I/CADM; INERTIA[0,1]=INERTIA[1,0]=INERTIA[1,2]=INERTIA[2,1]=0

FLAT='<geom name="floor" type="plane" size="50 50 .1" class="ground"/>'
def step_box(x0,x1,h,y0=-3,y1=3,name="lip"):
    return f'<geom name="{name}" type="box" class="ground" pos="{(x0+x1)/2} {(y0+y1)/2} {h/2-.1}" size="{(x1-x0)/2} {(y1-y0)/2} {h/2+.1}"/>'
def ramp_box(x0,z0,slope,length,name,y0=-3,y1=3,t=.2):
    """top face starts at (x0,z0) and rises at `slope` (rise/run) over horizontal `length`"""
    a=math.atan(slope); L=length/math.cos(a); cx=x0+length/2+math.sin(a)*t/2; cz=z0+slope*length/2-math.cos(a)*t/2
    return f'<geom name="{name}" type="box" class="ground" pos="{cx} {(y0+y1)/2} {cz}" euler="0 {-math.degrees(a)} 0" size="{L/2} {(y1-y0)/2} {t/2}"/>'
def tilt(grade=0.,side=0.):
    """gravity for a world tilted: grade>0 uphill in +x; side>0 ground falls towards -y"""
    v=np.array([-grade,-side,-1.]); return tuple(G*v/np.linalg.norm(v))

class Sim:
    def __init__(s,world=FLAT,accel=D["max_accel"],decel=D["max_decel"],kp=0.6,ki=3.0,khead=1.5,wmax=0.6,hold=False,ctrl_dt=.005,swing0=None,drag=None,**k):
        s.k=k; s.m=mujoco.MjModel.from_xml_string(xml(world,**k)); s.d=mujoco.MjData(s.m); s.a,s.b=accel,decel; s.kp,s.ki,s.kh=kp,ki,khead
        s.n=max(1,round(ctrl_dt/s.m.opt.timestep)); s.T=s.n*s.m.opt.timestep; s.v=0.;s.w=0.; s.i=[0.,0.]; s.hold=hold; s.wmax=wmax; s.free=False; s.prio=False
        s.j=lambda n:s.m.joint(n).dofadr[0]; s.qL,s.qR=s.j("dL"),s.j("dR"); s.sL=s.m.joint("sL").qposadr[0]; s.sR=s.m.joint("sR").qposadr[0]; s.sdL=s.j("sL"); s.sdR=s.j("sR")
        s.gt=s.m.geom_bodyid; s.cart=s.m.body("cart").id; s.volts=k.get("volts",12.)
        s.wind=np.zeros(3); s.cop=np.array([-.21,0,.42]); s.log=[]; s.yref=0.
        s.wb=[s.m.body(n).id for n in("wL","wR","cwL","cwR")]
        if swing0: s.d.qpos[s.sL],s.d.qpos[s.sR]=swing0
        s.grounded=set()
    def yaw(s):
        q=s.d.qpos; return math.atan2(2*(q[3]*q[6]+q[4]*q[5]),1-2*(q[5]**2+q[6]**2))
    def up(s): return s.d.xmat[s.cart][8]
    def loads(s):
        """normal force on each of the four wheels, and names of body parts touching the ground"""
        N=dict.fromkeys(s.wb,0.); f=np.zeros(6)
        for i in range(s.d.ncon):
            c=s.d.contact[i]
            for g in(c.geom1,c.geom2):
                b=s.gt[g]
                if b in N: mujoco.mj_contactForce(s.m,s.d,i,f); N[b]+=f[0]
                elif b!=0 and c.dist<0: s.grounded.add(s.m.geom(g).name or s.m.body(b).name)
        return [N[b] for b in s.wb]
    def estop(s):
        s.free=True; s.m.actuator_gainprm[:]=0; s.m.actuator_biasprm[:]=0
    def step(s,v,w=0.):
        d=s.d; T=s.T
        if s.hold: w=max(-s.wmax,min(s.wmax,w+s.kh*(s.yref-s.yaw())))
        dv=v-s.v; lim=(s.b if (abs(v)<abs(s.v) or v*s.v<0) else s.a)*T; s.v+=max(-lim,min(lim,dv)); s.w+=max(-4*T,min(4*T,w-s.w))
        U=[]
        for k,(q,sg) in enumerate(((s.qL,-1),(s.qR,1))):
            sp=(s.v+sg*s.w*TR/2)/R; e=sp-d.qvel[q]; ff=sp/W0*12/s.volts
            u=ff+s.kp*e+s.i[k]
            if abs(u)<1 or u*e<0: s.i[k]+=s.ki*e*T
            U.append(u)
        if s.prio:                      # steering priority: slow both wheels together rather than lose the difference
            ex=max(abs(U[0]),abs(U[1]))-1
            if ex>0: c=ex*(1 if U[0]+U[1]>0 else -1); U=[U[0]-c,U[1]-c]
        d.ctrl[0],d.ctrl[1]=(max(-1,min(1,u)) for u in U)
        if s.wind.any():
            f=s.wind; p=d.xpos[s.cart]+d.xmat[s.cart].reshape(3,3)@s.cop-d.xipos[s.cart]
            d.xfrc_applied[s.cart,:3]=f; d.xfrc_applied[s.cart,3:]=np.cross(p,f)
        mujoco.mj_step(s.m,d,s.n)
    def vel(s):
        y=s.yaw(); vx,vy=s.d.qvel[0],s.d.qvel[1]; return vx*math.cos(y)+vy*math.sin(y), -vx*math.sin(y)+vy*math.cos(y)
    def rec(s,loads=False):
        r=[s.d.time,s.d.qpos[0],s.d.qpos[1],s.d.qpos[2],s.yaw(),*s.vel(),s.d.qvel[5],s.d.qpos[s.sL],s.d.qpos[s.sR],s.up(),*s.d.actuator_force]
        if loads: r+=s.loads()
        s.log.append(r)
    def run(s,t,v,w=0.,loads=False):
        n=int(round(t/s.T))
        for _ in range(n): s.step(v,w); s.rec(loads)
        return np.array(s.log)
SET={"base: 1 ms, tyre 8 ms, spheres":dict(dt=.001,tc=.008,shape="sphere"),
     "fine: 0.5 ms, hard tyre 4 ms":dict(dt=.0005,tc=.004,shape="sphere"),
     "hard, cylinder wheels":dict(dt=.001,tc=.008,shape="cylinder"),
     "soft tyre (0.8 mm sag), cylinders":dict(dt=.001,tc=.02,shape="cylinder",imp=".5 .5 .001")}
if __name__=="__main__":
    print("CAD body mass (my densities, no wiring/small sensors):",round(CADM,2),"com",CADCOM.round(3),"yaml",B["mass"],B["com"])
    for n,m,c,s in sorted(_r,key=lambda r:-r[1])[:14]: print("  ",n,round(m,2))
    print("inertia at yaml mass",(INERTIA*B["mass"]).round(3).tolist())
