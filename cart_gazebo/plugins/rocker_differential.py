"""Rocker-bogie differential for Gazebo Harmonic, as a Python system.

Why this exists: a real differential (a bar or gear across the body) makes the right rocker
turn opposite the left one, so the body pitch is the average of the two rockers. That is a
closed kinematic loop, which SDF cannot express. Harmonic's <mimic> constraint does it, but the
DART engine refuses it ("does not support mimic constraints"), and the Bullet engine that
accepts it stalls the cart at a 40 mm bump because of its wheel contacts.

So this system enforces the same rule with a stiff torsional spring-damper on the sum of the
two rocker angles, applied equally to both rocker joints every physics step:

    tau = -k * (theta_left + theta_right) - c * (omega_left + omega_right)

The body takes the reaction, exactly like a differential bar would. Residual error is
roughly (body pitching moment) / k, a fraction of a degree at the default stiffness.

SDF usage (inside the model):
    <plugin filename="gz-sim-python-system-loader-system" name="gz::sim::systems::PythonSystemLoader">
      <module_name>rocker_differential</module_name>
      <left_joint>left_rocker_joint</left_joint>
      <right_joint>right_rocker_joint</right_joint>
      <stiffness>3000</stiffness>
      <damping>20</damping>
    </plugin>
"""

from gz.sim8 import Joint, Model


class RockerDifferential:
    def configure(self, entity, sdf, ecm, event_mgr):
        model = Model(entity)
        left = sdf.get_string("left_joint") if sdf.has_element("left_joint") else "left_rocker_joint"
        right = sdf.get_string("right_joint") if sdf.has_element("right_joint") else "right_rocker_joint"
        self.k = sdf.get_double("stiffness") if sdf.has_element("stiffness") else 3000.0
        self.c = sdf.get_double("damping") if sdf.has_element("damping") else 20.0
        self.left = Joint(model.joint_by_name(ecm, left))
        self.right = Joint(model.joint_by_name(ecm, right))
        for j in (self.left, self.right):
            j.enable_position_check(ecm, True)
            j.enable_velocity_check(ecm, True)

    def pre_update(self, info, ecm):
        if info.paused:
            return
        pl, pr = self.left.position(ecm), self.right.position(ecm)
        vl, vr = self.left.velocity(ecm), self.right.velocity(ecm)
        if not (pl and pr and vl and vr):
            return  # components appear one step after they are enabled
        tau = -self.k * (pl[0] + pr[0]) - self.c * (vl[0] + vr[0])
        self.left.set_force(ecm, [tau])
        self.right.set_force(ecm, [tau])


def get_system():
    return RockerDifferential()
