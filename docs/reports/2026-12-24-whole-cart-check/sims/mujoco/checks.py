"""Solver and model checks on the PERFECT cart (size 0), against hand numbers."""
from imp import *
q = draw(0); base = dict(q); base.update(lip_mm=0., cargo=5.0, estop=0, grade=0., L=12., phi=math.radians(45), Rt=2.0)
sv = {"all": 0.}
def tr(qq, cart, **kw):
    o = simulate(qq, sv, cart, trace=True, **kw); return o, o["trace"]
print("== perfect cart, flat, 5 kg")
for cart in ("drawn", "fixed"):
    o, t = tr(base, cart); v = np.hypot(np.diff(t[:, 1]), np.diff(t[:, 2])) / np.diff(t[:, 0])
    vset = CARTS[cart]["v"]; dec = CARTS[cart]["dec"]
    print(f" {cart}: result {o['result']}, cruise speed {np.median(v[40:100]):.3f} m/s (asked {vset}), stop distance {o['stop_dist']} m; by hand v2/2a + v x 0.06 s delay = {vset**2/2/dec + vset*.06:.3f} m; worst sideways {o['y_max']} m")
print("== E-stop on a 1:12 down slope, perfect cart, 5 kg")
m_tot = B["mass"] + 2 * W["mass"] + 2 * .7 + 5
for cart in ("drawn", "fixed"):
    qq = dict(base); qq.update(grade=-1 / 12, estop=1, estop_s=3.0, rext=1.75)
    o, t = tr(qq, cart); print(f" {cart}: {o['result']}, travel in 5 s {o['stop_dist']} m, speed at 5 s {o['end_speed']} m/s")
a = math.atan(1 / 12); F = m_tot * G * math.sin(a); drag = 2 * T_GEAR / R + CRR0 * m_tot * G
k = TS / W0 * RM / (RM + 1.75)
print(f" by hand: pull down the slope {F:.1f} N, gear + rolling drag {drag:.1f} N; coasting acceleration {(F-drag)/(m_tot+2*ARM/R**2):.2f} m/s2 -> {.5*(F-drag)/(m_tot+2*ARM/R**2)*25+CARTS['drawn']['v']*5:.1f} m in 5 s from 0.77 m/s")
print(f"          with leads joined through 1.75 ohm: brake {k:.3f} N.m per rad/s per motor -> creep speed {(F-drag)*R/2/k*R:.3f} m/s")
print("== same runs at a 0.5 ms step and with hard round wheels")
for nm, kw in (("0.5 ms", dict(dt=.0005)), ("hard spheres", dict(shape="sphere", tc=.008, imp=".95 .99 .001")), ("softer tyre 3 mm sag", dict(tc=.04))):
    for cart in ("drawn", "fixed"):
        o, t = tr(base, cart, **kw); print(f" {nm}, {cart}: {o['result']}, stop {o['stop_dist']} m, sideways {o['y_max']} m, torque rms {o['tq_rms']}")
# static wheel loads
p = realise(base, sv); path = Path(6., 2., .8, 12.); m = mujoco.MjModel.from_xml_string(build_xml(p, path)); d = mujoco.MjData(m); mujoco.mj_step(m, d, 1500)
N = {}; f = np.zeros(6)
for i in range(d.ncon):
    c = d.contact[i]; mujoco.mj_contactForce(m, d, i, f); g = m.geom(c.geom2).name or m.geom(c.geom1).name; N[g] = N.get(g, 0) + f[0]
xc = (B["mass"] * B["com"][0] + 2 * .4 * (PX - TL) + 2 * .3 * (PX - TL / 2) + 5 * -.25) / m_tot
print("== static wheel loads, N:", {k: round(v, 1) for k, v in N.items()}, "| by hand drive", round(m_tot * G * (1 + xc / -(PX - TL)) / 2, 1), "caster", round(m_tot * G * (xc / (PX - TL)) / 2, 1), "| tyre sag mm", round((R - d.xpos[m.body('rotL').id][2]) * 1000, 2))
print("== sideways push that tips it, by hand: F = m g x half-width / height:", round(m_tot * G * .2 / .6), "N at 0.6 m,", round(m_tot * G * .2 / .8), "N at 0.8 m (half-width 0.20 m between a front wheel and a caster)")
