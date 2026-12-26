from cartsim import *
from pydrake.all import SceneGraph, SceneGraphConfig
for shape in("ell","cyl","sph"):
  sg=SceneGraph(); 
  src=sg.RegisterSource("s"); from pydrake.all import GeometryFrame,GeometryInstance,FramePoseVector
  fr=GeometryFrame("f"); fid=sg.RegisterFrame(src,fr)
  sh={"ell":Ellipsoid(.096,.008,.096),"cyl":Cylinder(.096,.016),"sph":__import__("pydrake.all",fromlist=["x"]).Sphere(.096)}[shape]
  gi=GeometryInstance(RigidTransform(RotationMatrix.MakeXRotation(math.pi/2)) if shape=="cyl" else RigidTransform(),sh,"g"); q=ProximityProperties(); AddContactMaterial(1.,1e5,CoulombFriction(1,1),q); gi.set_proximity_properties(q); sg.RegisterGeometry(src,fid,gi)
  h=.02; g2=GeometryInstance(RigidTransform([1,0,h/2-.02]),Box(2,4,h+.04),"b"); g2.set_proximity_properties(q); sg.RegisterAnchoredGeometry(src,g2)
  cx=sg.CreateDefaultContext()
  for x in(-.055,-.052,-.04,-.02,-.01,0.,.02):
    z=.096+ (0 if x<-.05 else h-(.096-math.sqrt(.096**2-min(x,0)**2)) -.001)   # 1 mm into the corner
    if x<-.05: z=.095
    p=FramePoseVector(); p.set_value(fid,RigidTransform([x,0,z])); sg.get_source_pose_port(src).FixValue(cx,p); r=sg.get_query_output_port().Eval(cx).ComputePointPairPenetration()
    d=math.hypot(x,z-h); print(shape,x,"true depth mm",round(1000*(.096-d) if x<0 else 1000*(.096+h-z),2),[(round(1000*k.depth,2),np.round(k.nhat_BA_W,2)) for k in r])
