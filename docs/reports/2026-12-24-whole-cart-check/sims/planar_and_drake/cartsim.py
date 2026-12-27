"""Blind second check of the cart in Drake (discrete SAP-type solver, hydroelastic tyre patches).
Everything geometric comes from params/cart.yaml; CHOSEN = my assumption."""
import math, sys, yaml, numpy as np
sys.path.insert(0, "tools")
from pydrake.all import (MultibodyPlant, DiagramBuilder, AddMultibodyPlant, MultibodyPlantConfig, Simulator, SpatialInertia,
    UnitInertia, RotationalInertia, RigidTransform, RollPitchYaw, RotationMatrix, RevoluteJoint, Cylinder, Box, HalfSpace, Ellipsoid, Sphere, CollisionFilterDeclaration, GeometrySet, CoulombFriction,
    ProximityProperties, AddRigidHydroelasticProperties, AddCompliantHydroelasticProperties, AddContactMaterial, SpatialVelocity)
P = yaml.safe_load(open("params/cart.yaml")); C = yaml.safe_load(open("params/components.yaml"))
G = 9.81; W = P["wheel"]; K = P["caster"]; D = P["drivetrain"]; M = D["motor"]; B = P["body"]
R, RC, TR, HALF = W["radius"], K["radius"], K["trail"], D["track_width"]/2
PX, PY = K["pin_x"], K["pin_y"]
STALL, W0 = M["stall_torque"], M["no_load_rpm"]*2*math.pi/60
FRIC = STALL*0.25/9.2                      # gearbox+brush drag at the output from the 0.25 A no-load current
KE = STALL/W0                              # torque lost per rad/s
ROTOR = 5e-6; GEAR = 71.2                  # CHOSEN rotor inertia (RS-555 size motor), maker does not publish it
CRR_D, CRR_C = 0.025, 0.04                 # CHOSEN rolling resistance (same class of numbers as a hand cart on concrete)
SWIVEL = 0.05                              # CHOSEN swivel friction, N.m
PAD = 0.05
def body_inertia():
    """Inertia of the 15.97 kg body about its own com, from the repo's part list with box sizes (CHOSEN sizes)."""
    import placement_search as ps
    sz = {"frame rail":(.6,.4,.35,2.2),"brackets":(.55,.38,.2,2.2),"HDPE floor":(.55,.36,.006,1),"HDPE elec":(.25,.34,.004,1),"drive plates":(.11,.40,.13,2.),
          "2 gear":(.037,.32,.037,1.2),"bucket":(.4,.3,.25,1.8),"antenna":(.1,.1,.02,1),"E-stop":(.05,.08,.08,1),"two rails":(.03,.36,.02,1),"LiDAR,":(.1,.3,.1,1),
          "wiring":(.5,.3,.03,1),"electronics box":(.2,.34,.1,1.8),"3D LiDAR":(.05,.05,.42,1.3),"tube":(.03,.4,.03,1),"USB":(.06,.02,.015,1)}
    it=[]
    for k,(m,x,z) in ps.FIXED.items():
        s=next(v for kk,v in sz.items() if k.startswith(kk)); it.append((m,x,0.03 if k.startswith("E-stop") else 0,z,s))
    parts={k:v for g in("sensors","compute","power") for k,v in C[g].items()}
    for k,s in C["layout"].items():
        q=parts[s.get("part",k)]; a=[v/1000 for v in s["at"]]; it.append((q["mass"],*a,(*[v/1000 for v in q["size"]],1)))
    m=sum(i[0] for i in it); c=[sum(i[0]*i[j] for i in it)/m for j in(1,2,3)]
    I=np.zeros((3,3))
    for q,x,y,z,(a,b,h,f) in it:
        d=np.array([x,y,z])-c; I+=q*(d@d*np.eye(3)-np.outer(d,d))+f*q/12*np.diag([b*b+h*h,a*a+h*h,a*a+b*b])
    return m,c,I
MB,CB,IB = body_inertia()

class Cart:
    def __init__(s, dt=1e-3, mu=0.9, mu_l=None, payload=None, ramp=(0,0), blocks=(), yaw=0., v0=0., x0=0., y0=0., casters=(0.,0.),
                 E_d=6e4, E_c=1.2e5, diss=5., relax=.01, cap=4.59, bodycom=None, rotor=ROTOR, wheel_off=False, radius_err=0., comy=0., 
                 approx="lagged", ff=True, mu_c=None, only=None):
        """ramp=(alpha,beta): alpha>0 = nose uphill (gravity pulls -x), beta>0 = left side high (gravity pulls -y); by tilting gravity.
        blocks: (x0,x1,y0,y1,height[,yaw]); casters: swivel angles, 0 = trailing for forward driving."""
        s.ff=ff; s.dt=dt; s.cap=cap; s.mu=mu
        b=DiagramBuilder(); cfg=MultibodyPlantConfig(time_step=dt,contact_model="point",discrete_contact_approximation=approx,stiction_tolerance=1e-3)
        from pydrake.all import AddMultibodyPlant
        p,sg=AddMultibodyPlant(cfg,b); s.p=p
        m,c,I=MB,np.array(bodycom or [CB[0],comy,CB[2]]),IB
        if payload:                                                       # (kg,x,y,z) as a 0.2 m cube
            q=payload[0]; r=np.array(payload[1:4]); cn=(m*c+q*r)/(m+q)
            I2=np.zeros((3,3))
            for mm,rr,II in((m,c,I),(q,r,q/12*.08*np.eye(3))):
                d=rr-cn; I2+=II+mm*(d@d*np.eye(3)-np.outer(d,d))
            m,c,I=m+q,cn,I2
        def SI(m,c,I): return SpatialInertia.MakeFromCentralInertia(m,c,RotationalInertia(I[0,0],I[1,1],I[2,2],I[0,1],I[0,2],I[1,2]))
        s.mbody=m; s.cbody=c; s.body=p.AddRigidBody("body",SI(m,c,I))
        def cyl(m,r,w): return SpatialInertia(m,np.zeros(3),UnitInertia.SolidCylinder(r,w,[0,1,0]))
        ry=RigidTransform(RotationMatrix.MakeXRotation(math.pi/2))
        s.geo={}
        def tyre(body,r,w,E,mu,name):
            """tyre = spheres of the wheel radius side by side across its width. Spheres, because Drake finds exact normals for them; for
            thin discs and cylinders on a box EDGE its normals were wrong (t4.py) and the wheel bounced off every lip; mu/2 because Drake pairs friction as
            2ab/(a+b) and the ground's value is huge"""
            n=3 if w>.05 else 2; b_=.008 if w>.05 else .005; s.geo.setdefault(name,[])
            for i in range(n):
                q=ProximityProperties(); AddContactMaterial(diss,E/n,CoulombFriction(mu/2,mu/2),q); q.AddProperty("material","relaxation_time",relax)
                y=(w/2-b_)*(2*i/(n-1)-1); s.geo[name].append(p.RegisterCollisionGeometry(body,RigidTransform([0,y,0]),Sphere(r),name+str(i),q))
        s.wj={}
        for n,sy in(("L",1),("R",-1)):
            wb=p.AddRigidBody("w"+n,cyl(W["mass"],R,W["width"])); re=R*(1+(radius_err if n=="L" else 0))
            mm=mu if n=="R" or mu_l is None else mu_l
            if not(wheel_off and n=="L"): tyre(wb,re,W["width"],E_d,mm,"t"+n)
            s.wj[n]=p.AddJoint(RevoluteJoint("j"+n,p.GetFrameByName("body"),p.GetFrameByName("w"+n),[0,1,0],0.) if False else RevoluteJoint("j"+n,
                p.AddFrame(__import__("pydrake.all",fromlist=["x"]).FixedOffsetFrame("f"+n,s.body.body_frame(),RigidTransform([0,sy*HALF,R]))),wb.body_frame(),[0,1,0],0.))
            a=p.AddJointActuator("a"+n,s.wj[n]); a.set_default_rotor_inertia(rotor); a.set_default_gear_ratio(GEAR)
        if wheel_off:
            q=ProximityProperties(); AddContactMaterial(diss,1e6,CoulombFriction(.2,.2),q)
            for cx in(-.055,.055): p.RegisterCollisionGeometry(s.body,RigidTransform([cx,.177,.077]),__import__("pydrake.all",fromlist=["x"]).Sphere(.005),"plate%g"%cx,q)
        s.sj={}; s.cj={}
        from pydrake.all import FixedOffsetFrame
        for n,sy in(("l",1),("r",-1)):
            fk=p.AddRigidBody("k"+n,SpatialInertia(K["fork_mass"],np.array([-.02,0,.02]),UnitInertia(2.1e-3,2.6e-3,1.5e-3)))
            f=p.AddFrame(FixedOffsetFrame("p"+n,s.body.body_frame(),RigidTransform([PX,sy*PY,RC])))
            s.sj[n]=p.AddJoint(RevoluteJoint("s"+n,f,fk.body_frame(),[0,0,1],0.005)); p.AddJointActuator("bs"+n,s.sj[n])
            cw=p.AddRigidBody("c"+n,cyl(K["wheel_mass"],RC,K["width"])); tyre(cw,RC,K["width"],E_c,mu_c or mu,"t"+n)
            f=p.AddFrame(FixedOffsetFrame("q"+n,fk.body_frame(),RigidTransform([-TR,0,0])))
            s.cj[n]=p.AddJoint(RevoluteJoint("c"+n,f,cw.body_frame(),[0,1,0],0.)); p.AddJointActuator("bc"+n,s.cj[n])
        q=ProximityProperties(); pass
        def gp(mm):
            q=ProximityProperties(); AddContactMaterial(diss,1e9,CoulombFriction(1e6,1e6),q); q.AddProperty("material","relaxation_time",relax); return q
        W_=p.world_body()
        p.RegisterCollisionGeometry(W_,RigidTransform([0,0,-.5]),Box(60,60,1),"ground",gp(mu))
        for i,k in enumerate(blocks):
            x1,x2,y1,y2,h=k[:5]; yw=k[5] if len(k)>5 else 0
            # rotate about the middle of the front edge
            X=RigidTransform(RotationMatrix.MakeZRotation(yw),[x1,(y1+y2)/2,0])@RigidTransform([(x2-x1)/2,0,h/2-.02])
            g=p.RegisterCollisionGeometry(W_,X,Box(x2-x1,y2-y1,h+.04),"blk%d"%i,gp(mu))
            if only: sg.collision_filter_manager().Apply(CollisionFilterDeclaration().ExcludeBetween(GeometrySet([g]),GeometrySet([q for n,l in s.geo.items() if n not in only for q in l])))
        al,be=ramp; s.gvec=G*np.array([-math.sin(al),-math.sin(be)*math.cos(al),-math.cos(be)*math.cos(al)]); p.mutable_gravity_field().set_gravity_vector(s.gvec)
        p.Finalize(); s.d=b.Build(); s.sim=Simulator(s.d); s.ctx=s.sim.get_mutable_context(); s.pc=p.GetMyMutableContextFromRoot(s.ctx)
        p.SetFreeBodyPose(s.pc,s.body,RigidTransform(RotationMatrix.MakeZRotation(yaw),[x0,y0,0.0]))
        vv=np.array([math.cos(yaw),math.sin(yaw),0])*v0
        p.SetFreeBodySpatialVelocity(s.pc,s.body,SpatialVelocity(np.zeros(3),vv))
        for n,a in zip("lr",casters): s.sj[n].set_angle(s.pc,a)
        for n in "LR": s.wj[n].set_angular_rate(s.pc,v0/R)
        for n,a in zip("lr",casters): s.cj[n].set_angular_rate(s.pc,v0*math.cos(a)/RC)
        s.iv={n:s.wj[n].velocity_start() for n in "LR"}|{"s"+n:s.sj[n].velocity_start() for n in "lr"}|{"c"+n:s.cj[n].velocity_start() for n in "lr"}
        s.iq={"s"+n:s.sj[n].position_start() for n in "lr"}
        s.ia={"L":0,"R":0}; s.tgt={"L":v0/R,"R":v0/R}; s.I={q:0. if ff or not v0 else (KE*v0/R+FRIC)/(STALL+FRIC) for q in "LR"}
        s.mode={"L":"pi","R":"pi"}       # pi | dead (open circuit) | brake (shorted) | noenc | free (hub slips on shaft) 
        s.swl={"l":SWIVEL,"r":SWIVEL}; s.cwl={"l":None,"r":None}; s.port=p.get_actuation_input_port()
        s.log=[]; s.names=["aL","aR"]; s.enc={"L":0.,"R":0.}; s.sim.set_publish_every_time_step(False) if hasattr(s.sim,"set_publish_every_time_step") else None
        W_tot=s.mbody*G; s.Nd=.31*(s.mbody+3)*G; s.Nc=.19*(s.mbody+3)*G; s.t=0.; s.tau={}
    kp=.6; ki=3.0
    def motor(s,n,w,cmd):
        """12 V line, current limit as a torque cap; RoboClaw-like velocity PI with feed-forward, duty in -1..1"""
        md=s.mode[n]; dr=-FRIC*math.tanh(w/.05)
        rr=-CRR_D*s.Nd*R*math.tanh(w/.05)
        if md=="free": return rr
        if md=="dead": return dr+rr
        if md=="brake": return dr+rr-max(-2*STALL,min(2*STALL,KE*w))
        meas=0. if md=="noenc" else w
        e=cmd-meas; ffw=(KE*cmd+(FRIC*math.tanh(cmd/.05)))/(STALL+FRIC)
        u=s.kp*e*.5+s.I[n]+(ffw if s.ff else 0.)
        if abs(u)<1 or u*e<0: s.I[n]+=s.ki*e*s.dt*.5; s.I[n]=max(-1,min(1,s.I[n]))
        u=max(-1,min(1,u)); tq=(STALL+FRIC)*u-KE*w; tq=max(-s.cap-FRIC,min(s.cap+FRIC,tq)); s.tau[n]=tq
        return tq+dr+rr
    def run(s,T,vcmd,wcmd=0.,acc=None,dec=None,hook=None,every=10):
        """vcmd,wcmd: numbers or functions of time; wheel targets are ramped at max_accel / max_decel"""
        acc=acc or D["max_accel"]; dec=dec or D["max_decel"]; p=s.p; n=int(round(T/s.dt)); t00=s.t
        nu=p.num_actuators(); u=np.zeros(nu); ai={a:p.GetJointActuatorByName(a).input_start() for a in("aL","aR","bsl","bsr","bcl","bcr")}
        for k in range(n):
            v=p.GetVelocities(s.pc)
            tt=s.t-t00; vc=vcmd(tt) if callable(vcmd) else vcmd; wc=wcmd(tt) if callable(wcmd) else wcmd
            if hook: hook(s,tt)
            for q,sg in(("L",-1),("R",1)):
                g=(vc+sg*wc*HALF)/R; c=s.tgt[q]; lim=(acc if abs(g)>abs(c) and g*c>=0 else dec)/R*s.dt
                s.tgt[q]=c+max(-lim,min(lim,g-c)); u[ai["a"+q]]=s.motor(q,v[s.iv[q]],s.tgt[q])/GEAR   # drake multiplies effort? set below
            u[ai["aL"]]*=s.gf; u[ai["aR"]]*=s.gf
            for q in "lr":
                w=v[s.iv["s"+q]]; u[ai["bs"+q]]=-s.swl[q]*math.tanh(w/.1)
                w=v[s.iv["c"+q]]; f=s.cwl[q]; u[ai["bc"+q]]=-(CRR_C*s.Nc*RC if f is None else f)*math.tanh(w/.2)
            s.port.FixValue(s.pc,u); s.t+=s.dt; s.sim.AdvanceTo(s.t)
            if k%every==0: s.rec()
        s.rec(); return s
    gf=GEAR
    def jam(s,joint,damp=200.):
        """seize a joint (implicit damping, solved inside the time step)"""
        j=s.cj[joint[1]] if joint[0]=="c" else s.sj[joint[1]] if joint[0]=="s" else s.wj[joint[1]]; j.SetDampingVector(s.pc,np.array([damp]))
    def tilt(s,al,be):
        """swing gravity smoothly while running: adds m(g_new-g_0) at every body's centre of mass"""
        from pydrake.all import ExternallyAppliedSpatialForce,SpatialForce
        g=G*np.array([-math.sin(al),-math.sin(be)*math.cos(al),-math.cos(be)*math.cos(al)])-s.gvec; L=[]
        for n in("body","wL","wR","kl","kr","cl","cr"):
            b=s.p.GetBodyByName(n); f=ExternallyAppliedSpatialForce(); f.body_index=b.index(); f.p_BoBq_B=b.CalcCenterOfMassInBodyFrame(s.pc); f.F_Bq_W=SpatialForce(np.zeros(3),b.get_mass(s.pc)*g); L.append(f)
        s.p.get_applied_spatial_force_input_port().FixValue(s.pc,L)
    def rec(s):
        X=s.p.EvalBodyPoseInWorld(s.pc,s.body); V=s.p.EvalBodySpatialVelocityInWorld(s.pc,s.body); r=RollPitchYaw(X.rotation()); t=X.translation(); v=s.p.GetVelocities(s.pc); q=s.p.GetPositions(s.pc)
        vb=X.rotation().transpose()@V.translational()
        s.log.append([s.t,*t,r.roll_angle(),r.pitch_angle(),r.yaw_angle(),vb[0],vb[1],V.rotational()[2],v[s.iv["L"]],v[s.iv["R"]],q[s.iq["sl"]],q[s.iq["sr"]],s.tau.get("L",0),s.tau.get("R",0),
            *[s.p.EvalBodyPoseInWorld(s.pc,s.p.GetBodyByName(b)).translation()[2] for b in("wL","wR","cl","cr")],*[s.p.EvalBodyPoseInWorld(s.pc,s.p.GetBodyByName(b)).translation()[0] for b in("wL","wR","cl","cr")]])
    COL=["t","x","y","z","roll","pitch","yaw","vx","vy","wz","wL","wR","sl","sr","tL","tR","zL","zR","zl","zr","xL","xR","xl","xr"]
    def a(s): return dict(zip(s.COL,np.array(s.log).T))
    def loads(s):
        """vertical force per tyre, N"""
        o=s.p.get_contact_results_output_port().Eval(s.pc); out={}
        for i in range(o.num_point_pair_contacts()):
            c=o.point_pair_contact_info(i); b=[s.p.get_body(x).name() for x in(c.bodyA_index(),c.bodyB_index())]; k=[x for x in b if x!="WorldBody"][0]
            out[k]=out.get(k,0)+abs(c.contact_force()[2])
        return out
