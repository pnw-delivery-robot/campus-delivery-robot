"""Imperfect cart in MuJoCo. Builds on cartsim.py (round 1). Every number marked [A] is assumed by this reviewer.
draw(i)      -> the raw random draw for run i (task + every imperfection at 'size 1')
realise(q,sv)-> actual numbers after scaling each kind of imperfection by sv[kind]
simulate(q, sv, cart, ...) -> one run, returns a dict of outcomes
Failure rules, fixed before any run (see RULES)."""
from cartsim import *
import random, bisect, sys
sys.path.insert(0, "sw/cart_perception")
from cart_perception import core as MON      # the real monitor logic (ROS-free)
FOOT_X = P["footprint"]["x_min"]; FOOT_HW = P["footprint"]["half_width"]
KT = TS / 9.2            # N.m per A at the wheel (maker: 9.18 N.m and 9.2 A at stall, 12 V)
RM = 12 / 9.2            # motor resistance, ohm
CPR = 1993.6             # encoder counts per wheel turn (28 per motor turn x 71.2) [maker]
MU0 = 0.75               # nominal grip, dry concrete typical (ranges.yaml)
CRR0 = 0.025
KFLEX_MAX = 12000.       # N.m/rad: above this the frame is modelled rigid (the 2 ms step cannot integrate a stiffer spring)
RULES = dict(tip_deg=30, off_path_m=0.5, stop_m=0.6, creep_m=0.05, estop_m=1.0, estop_watch_s=5.0, stuck_s=8.0)
KINDS = ["motor_weak", "backlash", "friction", "delay", "drops", "battery", "radius", "toe", "caster_stick", "caster_wobble",
         "caster_trail", "flex", "loose", "mass_com", "cargo_shift", "encoder", "imu", "gps", "mount", "grip", "bumps",
         "side_slope", "wind", "nudge"]
CARTS = {
    # as drawn in round 1
    "drawn": dict(v=0.77, dec=2.5, amps=None, prio=False, wd=None, mon=None, short=False, wmax=0.6),
    # the brief's fixed cart
    "fixed": dict(v=0.55, dec=2.2, amps=6.0, prio=True, wd=0.3, mon=(0.20, 0.2), short=True, wmax=0.6),
    # final_check: the cart as it now is. Every command goes through core.limit_command (reverse 0.3, yaw limit wmax), commands older than 0.3 s
    # are zero, core.WheelFault (its own defaults) watches each wheel, leads joined through 1.5 ohm when power is off.
    "final": dict(v=D["service_speed"], dec=D["max_decel"], amps=6.0, prio=True, wd=0.3, mon="core", short=True, wmax=0.4, monitor=True, rext=1.5, w_req=1.5),
}


IM = yaml.safe_load(open("imperfections.yaml")); RG = yaml.safe_load(open("ranges.yaml"))
V_NOM = 13.1; R_NOM = 0.04; LAT_NOM = 0.010


def draw(i, base=100000):
    """Ranges: imperfections.yaml (v2) and ranges.yaml, drawn triangular(low, typical, high); [A] = my own."""
    r = np.random.default_rng(base + i); u = lambda a, b: float(r.uniform(a, b)); sg = lambda: 1 if r.random() < .5 else -1
    def t(a, b, c):
        lo, hi = min(a, c), max(a, c); b = min(max(b, lo), hi)
        return float(r.triangular(lo, b, hi)) if hi > lo else float(lo)
    def T(sec, key, src=IM):
        d = src[sec][key]; return t(d["low"], d["typical"], d["high"])
    q = dict(run=i)
    # ---- task (not scaled) [A]
    q["L"] = u(10, 15); q["Rt"] = u(1.0, 2.5); q["phi"] = math.radians(u(30, 90)) * sg()
    sl = r.random() < .5
    q["grade"] = (t(.05, .0833, .0834) * sg()) if sl else 0.0
    q["estop"] = int(sl and r.random() < .5); q["estop_s"] = u(2.0, 5.5)
    q["lip_mm"] = 0.0 if r.random() < .3 else u(3, 20); q["one_sided"] = int(r.random() < .3); q["lip_skew"] = T("world_disturbance", "approach_angle_to_lip") * sg()
    q["cargo"] = u(0, 5); q["cargo_z"] = u(.45, .56); q["rext"] = u(1.5, 2.0)
    # ---- imperfections at size 1
    gap = T("motor_gearbox", "left_right_gap"); ws_ = sg(); q["weak_side"] = ws_
    for n, sd in (("l", 1), ("r", -1)):
        q["stall_" + n] = T("motor_gearbox", "stall_torque_scale") * (1 - gap if sd == ws_ else 1); q["nls_" + n] = T("motor_gearbox", "no_load_speed_scale") * (1 - gap / 2 if sd == ws_ else 1)
        q["ilim_" + n] = T("motor_gearbox", "current_limit_error"); q["dead_" + n] = T("motor_gearbox", "driver_deadband")
        q["bl_" + n] = T("motor_gearbox", "backlash")
        q["drag_" + n] = T("motor_gearbox", "drag_torque_unpowered"); q["bear_" + n] = T("bearings_wheels", "bearing_friction_wheel"); q["cbear_" + n] = T("casters", "wheel_bearing_friction")
        q["dia_" + n] = T("bearings_wheels", "wheel_diameter_signed") * sg(); q["runout_" + n] = T("bearings_wheels", "wheel_runout")
        q["toe_" + n] = T("bearings_wheels", "toe_signed") * sg(); q["cam_" + n] = T("bearings_wheels", "camber_signed") * sg()
        q["sw_" + n] = T("casters", "swivel_friction"); q["trail_" + n] = T("casters", "trail")
        q["pin_fa_" + n] = T("casters", "pin_tilt_signed") * sg(); q["pin_side_" + n] = T("casters", "pin_tilt_signed") * sg(); q["cast0_" + n] = u(-180, 180)
        q["enc_miss_" + n] = T("sensors", "encoder_missed_counts")
    q["wear"] = T("bearings_wheels", "wheel_wear"); q["crr"] = T("rolling_resistance_crr", "smooth_concrete", RG); q["cast_roll"] = T("rolling_resistance_crr", "caster_150x30mm_multiplier", RG)
    q["lat"] = T("timing", "command_latency"); q["jit"] = T("timing", "command_jitter"); q["act_ticks"] = u(0, 1.2)                    # act_ticks [A]: 0 or 3 ms inside the driver
    q["p_drop"] = T("timing", "packet_loss"); q["burst"] = int(r.random() < .15); q["burst_len"] = T("timing", "stall_gap"); q["burst_at"] = u(.1, .9)   # 15 % of runs [A]
    q["v_rest"] = T("power", "supply_voltage_rest"); q["r_src"] = T("power", "source_resistance")
    q["ecc_mm"] = u(0, 1.5); q["cast_high"] = T("casters", "height_mismatch") * sg()                                                # caster wheel out of round [A]
    q["kflex_deg"] = T("mass_frame", "frame_twist_stiffness"); q["oos"] = T("mass_frame", "frame_out_of_square") * sg()
    q["loose_side"] = sg(); q["play"] = t(0, .5, 2.0)                                                                              # deg of free toe play at one wheel [A]
    q["mscale"] = T("mass_frame", "body_mass_scale"); q["dcx"] = T("mass_frame", "com_x_signed") * sg(); q["dcy"] = T("mass_frame", "com_y_signed") * sg(); q["dcz"] = T("mass_frame", "com_z_shift"); q["iscale"] = T("mass_frame", "inertia_scale")
    a_ = u(0, 6.283); o_ = T("mass_frame", "cargo_offset_xy"); q["cg_x"] = o_ * math.cos(a_); q["cg_y"] = o_ * math.sin(a_); q["slide"] = T("mass_frame", "cargo_slides"); q["cg_mu"] = u(.2, .5)   # sliding grip of the load [A]
    q["enc_noise"] = u(0, .2)                                                                                                      # chance of +-1 count per 10 ms [A]
    q["gy_drift"] = T("sensors", "imu_yaw_drift_signed") * sg() / 60; q["gy_sf"] = T("sensors", "imu_yaw_scale_signed") * sg(); q["gy_walk"] = u(0, .02)     # deg/s; walk [A]
    q["gps_sig"] = T("sensors", "rtk_fixed_error"); q["gps_late"] = t(.05, .15, .40); q["gps_miss"] = u(0, .3)                          # late, missed [A]
    q["float"] = int(r.random() < T("sensors", "rtk_not_fixed_time_open")); q["float_sig"] = T("sensors", "rtk_float_error"); q["float_at"] = u(.1, .8); q["float_dir"] = u(0, 6.283)
    q["mount_yaw"] = T("sensors", "imu_mount_yaw_signed") * sg(); q["imu_tilt"] = T("sensors", "lidar_roll_signed"); q["imu_tilt_dir"] = u(0, 6.283)
    kind = r.random() < .5; q["mu_base"] = T("friction_mu", "dry_concrete" if kind else "wet_concrete", RG); q["mu_d"] = [u(0, .10) for _ in range(4)]   # wheel-to-wheel spread [A]
    q["patch"] = int(r.random() < .5); q["patch_side"] = sg(); q["patch_at"] = u(.1, .8); q["patch_len"] = u(.5, 3.0); q["split"] = T("world_disturbance", "friction_split")
    nb = int(r.integers(2, 7)); q["bumps"] = [(u(.05, .95), int(r.integers(0, 4)), T("world_disturbance", "bump_height") * 1000) for _ in range(nb)]
    q["cross"] = T("slopes", "cross_slope", RG) * sg(); q["grade_d"] = u(-.02, .02)                                                   # slope not as surveyed [A]
    q["wind"] = T("wind_m_s", "mean", RG); q["gusty"] = int(r.random() < .3); q["gust"] = T("wind_m_s", "gust", RG); q["gust_len"] = T("world_disturbance", "gust_duration"); q["gust_at"] = u(.1, .8); q["wind_dir"] = u(0, 360); q["cd"] = T("wind_m_s", "drag_coefficient", RG)
    q["nudge"] = int(r.random() < .5); q["nudge_f"] = u(30, 60); q["nudge_len"] = 0.3      # the task's own numbers; imperfections.yaml goes to 150 N and 1 s, reached here at size 2.5-3 (force only)
    q["nudge_dir"] = u(0, 360); q["nudge_at"] = u(.1, .9); q["nudge_z"] = u(.4, .8)
    return q


def realise(q, sv):
    """sv: dict kind -> scale (0 = perfect, 1 = as drawn, 3 = three times worse). value = nominal + scale x (draw - nominal), clipped to what is physical."""
    s = lambda k: sv.get(k, sv.get("all", 1.0)); p = dict(q); c = lambda v, a, b: max(a, min(b, v))
    a = s("motor_weak")
    for n in "lr":
        p["eff_" + n] = c(1 + a * (q["stall_" + n] - 1), .2, 1.5); p["nls_" + n] = c(1 + a * (q["nls_" + n] - 1), .4, 1.5)
        p["ilim_" + n] = c(1 + a * (q["ilim_" + n] - 1), .5, 1.5); p["dead_" + n] = c(a * q["dead_" + n], 0, .4)
        p["bl_" + n] = c(s("backlash") * q["bl_" + n], 0, 15)
        f = s("friction"); p["fric_" + n] = max(.05, T_GEAR + f * (q["drag_" + n] - T_GEAR)) + f * q["bear_" + n]; p["cbear_" + n] = .003 + f * q["cbear_" + n]
        rr = s("radius"); p["r_" + n] = R * (1 - c(rr * (q["wear"] + q["dia_" + n]) / 1, -.05, .15)); p["runout_" + n] = c(rr * q["runout_" + n], 0, .01)
        tt = s("toe"); p["toe_" + n] = c(tt * q["toe_" + n], -8, 8); p["cam_" + n] = c(tt * q["cam_" + n], -8, 8)
        p["sw_" + n] = .02 + s("caster_stick") * (q["sw_" + n] - .02)
        cw = s("caster_wobble"); p["pin_fa_" + n] = c(cw * q["pin_fa_" + n], -10, 10); p["pin_side_" + n] = c(cw * q["pin_side_" + n], -10, 10); p["cast0_" + n] = c(cw * q["cast0_" + n], -180, 180)
        p["trail_" + n] = c(TL + s("caster_trail") * (q["trail_" + n] - TL), .004, .09)
        p["enc_miss_" + n] = c(s("encoder") * q["enc_miss_" + n], 0, .5)
    f = s("friction"); p["crr"] = max(.005, CRR0 + f * (q["crr"] - CRR0)); p["cast_roll"] = 1 + f * (q["cast_roll"] - 1)
    cw = s("caster_wobble"); p["ecc"] = c(cw * q["ecc_mm"] / 1000, 0, .006); p["cast_high"] = c(cw * q["cast_high"], -.012, .012)
    dl = s("delay"); p["lat"] = LAT_NOM + dl * (q["lat"] - LAT_NOM); p["jit"] = dl * q["jit"]; p["act_ticks"] = int(round(c(dl * q["act_ticks"], 0, 20)))
    dr = s("drops"); p["p_drop"] = c(dr * q["p_drop"], 0, .9); p["burst_len"] = dr * q["burst_len"] * q["burst"]
    b = s("battery"); p["voc"] = c(V_NOM + b * (q["v_rest"] - V_NOM), 9.5, 14.6); p["rpack"] = c(R_NOM + b * (q["r_src"] - R_NOM), .02, .8)
    kr = q["kflex_deg"] * 57.3; fl = s("flex"); p["kflex"] = kr / fl if fl > 0 else 1e9; p["oos"] = c(fl * q["oos"], -.015, .015)
    lo = s("loose"); pl = {1: 0., -1: 0.}; pl[q["loose_side"]] = c(lo * q["play"], 0, 8); p["play_l"], p["play_r"] = pl[1], pl[-1]
    mc = s("mass_com"); p["mscale"] = c(1 + mc * (q["mscale"] - 1), .7, 2); p["dcom"] = (mc * q["dcx"], mc * q["dcy"], mc * q["dcz"]); p["iscale"] = c(1 + mc * (q["iscale"] - 1), .4, 2)
    cg = s("cargo_shift"); p["cg"] = (-.25 + c(cg * q["cg_x"], -.17, .17), c(cg * q["cg_y"], -.12, .12), q["cargo_z"]); p["slide"] = (c(cg * q["slide"], 0, .17), c(cg * q["slide"] * .6, 0, .12))
    p["enc_noise"] = c(s("encoder") * q["enc_noise"], 0, 1)
    im = s("imu"); p["gy_bias"] = math.radians(im * q["gy_drift"]); p["gy_sf"] = im * q["gy_sf"]; p["gy_noise"] = math.radians(im * q["gy_walk"])
    gp = s("gps"); p["gps_sig"] = gp * q["gps_sig"]; p["gps_late"] = .05 + gp * q["gps_late"]; p["gps_miss"] = c(gp * q["gps_miss"], 0, .9); p["float_sig"] = gp * q["float_sig"] * q["float"]
    mo = s("mount"); p["mount_yaw"] = math.radians(mo * q["mount_yaw"]); p["imu_tilt"] = math.radians(c(mo * q["imu_tilt"], 0, 20))
    g = s("grip"); mb = MU0 + g * (q["mu_base"] - MU0); p["mu"] = [c(mb - g * d, .05, 1.2) for d in q["mu_d"]]; p["patch_ratio"] = c(1 + g * (q["split"] - 1), .05, 1) if q["patch"] else None
    bm = s("bumps"); p["bumps"] = [(a_, w, c(bm * h, 0, 30) / 1000) for a_, w, h in q["bumps"]]
    ss = s("side_slope"); p["cross"] = ss * q["cross"]; p["grade"] = q["grade"] + ss * q["grade_d"]
    wn = s("wind"); A = .5 * 1.25 * q["cd"]; p["wind_f"] = wn * A * q["wind"] ** 2; p["gust_f"] = wn * A * q["gust"] ** 2 * q["gusty"]
    p["nudge_f"] = s("nudge") * q["nudge_f"] * q["nudge"]
    return p


class Path:
    def __init__(s, L1, Rt, phi, L):
        s.L1, s.Rt, s.phi, s.L = L1, Rt, phi, L; s.sg = 1 if phi > 0 else -1; s.a = abs(phi); s.La = Rt * s.a; s.L2 = L - L1 - s.La
        s.c = (L1, s.sg * Rt); s.p2 = (L1 + Rt * math.sin(s.a), s.sg * Rt * (1 - math.cos(s.a))); s.cs, s.sn = math.cos(phi), math.sin(phi)
    def pose(s, d):
        if d <= s.L1: return d, 0., 0., 0.
        if d <= s.L1 + s.La:
            th = (d - s.L1) / s.Rt; return s.L1 + s.Rt * math.sin(th), s.sg * s.Rt * (1 - math.cos(th)), s.sg * th, s.sg / s.Rt
        u = d - s.L1 - s.La; return s.p2[0] + u * s.cs, s.p2[1] + u * s.sn, s.phi, 0.
    def proj(s, x, y):
        """nearest point: (distance along path, signed sideways error (+ = left), plain distance)"""
        u = min(x, s.L1); best = (u, y, math.hypot(x - u, y))
        dx, dy = x - s.c[0], y - s.c[1]; th = math.atan2(dx, -s.sg * dy); th = max(0., min(s.a, th)); r = math.hypot(dx, dy)
        px, py = s.c[0] + s.Rt * math.sin(th), s.c[1] - s.sg * s.Rt * math.cos(th); dd = math.hypot(x - px, y - py)
        if dd < best[2]: best = (s.L1 + s.Rt * th, s.sg * (s.Rt - r), dd)
        dx, dy = x - s.p2[0], y - s.p2[1]; u = dx * s.cs + dy * s.sn; e = -dx * s.sn + dy * s.cs; uu = max(0., u); dd = math.hypot(u - uu, e)
        if dd < best[2]: best = (s.L1 + s.La + uu, e, dd)
        return best


def build_xml(p, path, dt=.001, shape="cylinder", tc=.02, imp=".5 .5 .001"):
    m = B["mass"] * p["mscale"]; com = [B["com"][k] + p["dcom"][k] for k in range(3)]; I = INERTIA * m * p["iscale"]
    cargo = p["cargo"]; tot = m + 2 * W["mass"] + 2 * (C["wheel_mass"] + C["fork_mass"]) + cargo
    xc = (m * com[0] + 2 * (C["wheel_mass"] * (PX - TL) + C["fork_mass"] * (PX - TL / 2)) + cargo * p["cg"][0]) / tot
    share = 1 + xc / (-(PX - TL)); Nd = tot * G * share / 2; Nc = tot * G * (1 - share) / 2
    world = '<geom name="floor" type="plane" size="60 60 .1" class="ground"/>'
    h = p["lip_mm"] / 1000
    if h > 0:
        if p["one_sided"]: world += step_box(3, 5, h, .09, 4)
        else: world += f'<geom name="lip" type="box" class="ground" pos="4 0 {h/2-.1}" size="1 6 {h/2+.1}" euler="0 0 {p["lip_skew"]}"/>'
    for k, (a, w, bh) in enumerate(p["bumps"]):
        if bh < .0003: continue
        d = a * path.L
        if 2.4 < d < 5.6: d = 5.6 + (d - 2.4) * .3
        x, y, psi, _ = path.pose(d); off = (TR / 2, -TR / 2, PY, -PY)[w]
        x -= math.sin(psi) * off; y += math.cos(psi) * off
        world += f'<geom name="bump{k}" type="box" class="ground" pos="{x} {y} {bh/2-.01}" size=".015 .05 {bh/2+.01}" euler="0 0 {math.degrees(psi)}"/>'
    def wheel(side):
        n = "L" if side > 0 else "R"; r = p["r_" + n.lower()]; y = TR / 2 * side; mu = p["mu"][0 if side > 0 else 1]; ro = p["runout_" + n.lower()]
        fr = f'friction="{mu} .004 .0001"'
        geoms = (f'<geom name="g{n}" type="cylinder" size="{r} {W["width"]/2-.004}" pos="{ro} 0 0" euler="90 0 0" class="w" {fr}/>' if shape == "cylinder" else
                 f'<geom name="g{n}" type="sphere" size="{r}" pos="0 .027 0" class="w" {fr}/><geom name="g{n}b" type="sphere" size="{r}" pos="0 -.027 0" class="w" {fr}/>')
        iy = W["mass"] * r * r * 0.65; i = iy / 2 + W["mass"] * W["width"] ** 2 / 12
        play = p["play_" + n.lower()]; bl = p["bl_" + n.lower()]
        kj = f'<joint name="k{n}" type="hinge" axis="0 0 1" limited="true" range="{-play} {play}" frictionloss="0.15" damping="0.05" armature="0.002"/>' if play > .02 else ""
        fl = p["fric_" + n.lower()] + p["crr"] * Nd * r
        winert = f'<inertial pos="0 0 0" mass="{W["mass"]}" diaginertia="{i} {iy} {i}"/>'
        if bl > .02:
            inner = f'''<joint name="d{n}" type="hinge" axis="0 1 0" armature="{ARM}" frictionloss="{fl}"/><inertial pos="0 0 0" mass="0.01" diaginertia="1e-5 1e-5 1e-5"/>
             <body name="w{n}"><joint name="b{n}" type="hinge" axis="0 1 0" limited="true" range="{-bl/2} {bl/2}" solreflimit="0.006 1"/>{winert}{geoms}</body>'''
        else:
            inner = f'<joint name="d{n}" type="hinge" axis="0 1 0" armature="{ARM}" frictionloss="{fl}"/>{winert}{geoms}'
        toe = p["toe_" + n.lower()]; cam = p["cam_" + n.lower()]
        return f'<body name="kn{n}" pos="0 {y} {r}" euler="{cam} 0 {toe}">{kj}<inertial pos="0 0 0" mass="0.02" diaginertia="2e-5 2e-5 2e-5"/><body name="rot{n}">{inner}</body></body>'
    def cast(side):
        n = "L" if side > 0 else "R"; y = PY * side; tl = p["trail_" + n.lower()]; sw = p["sw_" + n.lower()]; mu = p["mu"][2 if side > 0 else 3]
        fw, ff = C["wheel_mass"], C["fork_mass"]; iw = fw * CR * CR * .5; ecc = p["ecc"] if side > 0 else p["ecc"] * .5; cant = 0.
        dz = (p["cast_high"] + p["oos"]) if side > 0 else 0.; nl = n.lower()
        g = (f'<geom name="c{n}" type="cylinder" size="{CR} {C["width"]/2-.003}" pos="{ecc} 0 0" euler="90 0 0" class="c" friction="{mu} .004 .0001"/>' if shape == "cylinder"
             else f'<geom name="c{n}" type="sphere" size="{CR}" pos="{ecc} 0 0" class="c" friction="{mu} .004 .0001"/>')
        return f'''<body name="f{n}" pos="0 {y} {CR-.2+dz}" euler="{p["pin_side_"+nl]} {p["pin_fa_"+nl]} 0"><joint name="s{n}" type="hinge" axis="0 0 1" frictionloss="{sw}" damping="0.004"/>
          <inertial pos="{-tl/2} 0 .06" mass="{ff}" diaginertia="{ff*.0035} {ff*.0035} {ff*.0012}"/>
          <geom type="box" size=".035 .024 .025" pos="{-tl/2} 0 .015" class="body"/>
          <body name="cw{n}" pos="{-tl} 0 0" euler="{cant} 0 0"><joint name="r{n}" type="hinge" axis="0 1 0" frictionloss="{min(.4,p["crr"]*p["cast_roll"])*Nc*CR+p["cbear_"+nl]}"/>
          <inertial pos="0 0 0" mass="{fw}" diaginertia="{iw*.55} {iw} {iw*.55}"/>{g}</body></body>'''
    F = B["frame"]; bk = B["bucket"]
    bx = lambda x0, x1, y0, y1, z0, z1, n: f'<geom name="{n}" type="box" pos="{(x0+x1)/2} {(y0+y1)/2} {(z0+z1)/2}" size="{(x1-x0)/2} {(y1-y0)/2} {(z1-z0)/2}" class="body"/>'
    shell = "".join([bx(-.019, .019, .055, .174, .077, .115, "motorL"), bx(-.019, .019, -.174, -.055, .077, .115, "motorR"),
                     bx(F["x_min"], F["x_max"], -.2, .2, .185, .211, "deck"), bx(-.490, -.470, -.01, .01, .185, .825, "mast"),
                     bx(bk["x_min"], bk["x_max"], -.15, .15, bk["z_min"], bk["z_max"], "bucket")])
    cgx = ""
    if cargo > .2:
        sx, sy = p["slide"]; fl = p["cg_mu"] * cargo * G
        js = ""
        if sx > .001: js += f'<joint name="cgx" type="slide" axis="1 0 0" limited="true" range="{-sx} {sx}" frictionloss="{fl}"/>'
        if sy > .001: js += f'<joint name="cgy" type="slide" axis="0 1 0" limited="true" range="{-sy} {sy}" frictionloss="{fl}"/>'
        cgx = f'<body name="cargo" pos="{p["cg"][0]} {p["cg"][1]} {p["cg"][2]}">{js}<inertial pos="0 0 0" mass="{cargo}" diaginertia="{cargo*.008} {cargo*.012} {cargo*.014}"/></body>'
    kf = p["kflex"]; cf = 2 * .5 * math.sqrt(kf * .04)
    fj = f'<joint name="flex" type="hinge" axis="1 0 0" stiffness="{kf}" damping="{cf}"/>' if kf < KFLEX_MAX else ""
    if p.get("pivot_range"): fj = f'<joint name="flex" type="hinge" axis="1 0 0" stiffness="{kf}" damping="1.0" frictionloss="0.3" limited="true" range="{-p["pivot_range"]} {p["pivot_range"]}"/>'
    rear = f'''<body name="rear" pos="{PX} 0 .2">{fj}
      <inertial pos="0 0 0" mass="0.05" diaginertia="1e-3 1e-4 1e-3"/>{cast(1)}{cast(-1)}</body>'''
    act = "".join(f'<general name="m{n}" joint="d{n}" gaintype="fixed" biastype="affine" gainprm="{TS*e}" biasprm="0 0 {-TS/W0*e/ns}" ctrllimited="true" ctrlrange="-1 1" forcelimited="true" forcerange="-99 99"/>'
                  for n, e, ns in (("L", p["eff_l"], p["nls_l"]), ("R", p["eff_r"], p["nls_r"])))
    gv = tilt(p["grade"], p["cross"])
    return f'''<mujoco><option timestep="{dt}" integrator="implicitfast" cone="elliptic" impratio="20" gravity="{gv[0]} {gv[1]} {gv[2]}" iterations="60" tolerance="1e-9"/>
    <compiler angle="degree" autolimits="false"/>
    <default><geom solref="{tc} 1" solimp="{imp}"/>
     <default class="ground"><geom contype="1" conaffinity="2" friction="0.02 .004 .0001" condim="4"/></default>
     <default class="w"><geom contype="2" conaffinity="1" condim="4" mass="0"/></default>
     <default class="c"><geom contype="2" conaffinity="1" condim="4" mass="0"/></default>
     <default class="body"><geom contype="2" conaffinity="1" condim="3" friction=".3 .004 .0001" mass="0"/></default></default>
    <worldbody>{world}
     <body name="cart" pos="0 0 0.003"><freejoint name="root"/>
      <inertial pos="{com[0]} {com[1]} {com[2]}" mass="{m}" fullinertia="{I[0,0]} {I[1,1]} {I[2,2]} {I[0,1]} {I[0,2]} {I[1,2]}"/>
      {shell}{cgx}{wheel(1)}{wheel(-1)}{rear}</body>
    </worldbody><actuator>{act}</actuator></mujoco>'''


def simulate(q, sv, cart="fixed", dt=.001, shape="cylinder", tc=.02, imp=".5 .5 .001", over=None, trace=False, seed_off=0):
    """One run. Returns dict(result=..., and measures). 'over' overrides cart settings (for trial fixes)."""
    K = dict(CARTS[cart]); K.update(over or {}); p = realise(q, sv)
    if K.get("shim_mm") is not None:      # casters shimmed level: what is left of the height error is within +-shim_mm
        lim_ = K["shim_mm"] / 1000; p["cast_high"] = max(-lim_, min(lim_, p["cast_high"] + p["oos"])); p["oos"] = 0.
    if K.get("ops"):                      # operating rules: no wind over 12 m/s, no wet leaves/snow/ice, battery over 11.5 V under load, nobody pushing hard
        A_ = .5 * 1.25 * q["cd"]; s_ = lambda k: sv.get(k, sv.get("all", 1.0))
        p["wind_f"] = min(p["wind_f"], A_ * 144.); p["gust_f"] = min(p["gust_f"], A_ * 144.)
        p["patch_ratio"] = None                                        # no slippery patch; rain-wet concrete stays
        p["voc"] = max(p["voc"], 11.5 + p["rpack"] * 8.)               # [A] 8 A typical draw
        p["nudge_f"] = min(p["nudge_f"], 30.)                          # [A] a brush in passing, not a shove
    if K.get("shim") is not None: p["cast_high"] *= K["shim"]; p["oos"] *= K["shim"]        # trial: casters shimmed level (what is left of the height error)
    if K.get("pivot"): p["kflex"] = K["pivot"][0]; p["pivot_range"] = K["pivot"][1]         # trial: rear caster beam on a centre pivot with stops
    path = Path(6.0, q["Rt"], q["phi"], q["L"]); L = path.L
    m = mujoco.MjModel.from_xml_string(build_xml(p, path, dt, shape, tc, imp)); d = mujoco.MjData(m)
    rnd = random.Random(777 + q["run"] + seed_off)
    nin = max(1, round(K.get("tc_in", .003) / dt)); Tc = nin * dt; NOUT = max(1, round(.05 / Tc)); af_ = K.get("enc_f", .3)
    jd = lambda n: m.joint(n).dofadr[0]; jq = lambda n: m.joint(n).qposadr[0]
    vL, vR = jd("dL"), jd("dR"); aL, aR = jq("dL"), jq("dR"); cartid = m.body("cart").id
    gid = [m.geom(n).id for n in ("gL", "gR", "cL", "cR")]; g2 = [m.geom(n).id for n in ("gLb", "gRb")] if shape != "cylinder" else []
    eff = (p["eff_l"], p["eff_r"]); voc, rp = p["voc"], p["rpack"]; V = voc
    cap = [K["amps"] * KT * e * il if K["amps"] else 99. for e, il in zip(eff, (p["ilim_l"], p["ilim_r"]))]; dead = (p["dead_l"], p["dead_r"]); nls = (p["nls_l"], p["nls_r"]); emiss = (p["enc_miss_l"], p["enc_miss_r"])
    m.actuator_forcerange[0] = (-cap[0], cap[0]); m.actuator_forcerange[1] = (-cap[1], cap[1])
    v_set = K["v"]; acc = K.get("acc", D["max_accel"]); soft = K.get("soft_start"); dec = K["dec"]; wmax = K["wmax"]; kp, ki = K.get("kp", .3), K.get("ki", 3.0)
    kpsi, ky, look = K.get("kpsi", 2.5), K.get("ky", 2.5), K.get("look", .15)
    vs = ws = 0.; vred = 0.; integ = [0., 0.]; tgt = (0., 0.); t_rx = 0.; mon_out = (0., 0.); WF = [MON.WheelFault(), MON.WheelFault()] if K["mon"] == "core" else None; tail = []; wzmax = 0.; off_v = float("nan"); fault_at = float("nan"); lim_n = 0; cmd_n = 0; vse_last = 0.; queue = []; ubuf = [(0., 0.)] * (p["act_ticks"] + 1)
    cnt0 = [0, 0]; wm = [0., 0.]; odo = [0., 0.]; gyro_int = 0.
    ax = (math.sin(p["imu_tilt"]) * math.cos(q["imu_tilt_dir"]), math.sin(p["imu_tilt"]) * math.sin(q["imu_tilt_dir"]), math.cos(p["imu_tilt"]))
    xh = yh = th = 0.; gm = [0., 0.]; gq = []; tau_g = 40.; fl0 = q["float_at"] * L / K["v"]; fo = 0.; gps_ok = True; hold_v = K.get("float_v")
    T_est = L / v_set
    burst0 = q["burst_at"] * T_est; burst1 = burst0 + p["burst_len"]
    gust0 = q["gust_at"] * T_est; nud0 = q["nudge_at"] * T_est; wa = math.radians(q["wind_dir"]); na = math.radians(q["nudge_dir"])
    patch0 = q["patch_at"] * L; patch1 = patch0 + q["patch_len"]; pside = (0, 2) if q["patch_side"] > 0 else (1, 3); patched = False
    for nm, key in (("sL", "cast0_l"), ("sR", "cast0_r")): d.qpos[jq(nm)] = math.radians(p[key])
    cop = np.array([-.22, 0, .38]); hand = np.array([-.3, 0, q["nudge_z"]])
    res = ""; tripped = False; mis_t = [0., 0.]; stop_t = None; stop_p = None; es_t = None; es_p = None; es_s = None
    ymax = 0.; tiltmin = 1.; tqmax = 0.; sq = 0.; nsq = 0; vmin = 99.; prog_s = 0.; prog_t = 0.; wd_stops = 0; wd_on = False; sat = 0
    p_half = None; s_true = 0.; e_true = 0.; tr = []; stopping = False; slack = 0.
    mon = K["mon"]; wd = K["wd"]; outer_k = 0; tick = 0; gps_k = 0; slow_lip = K.get("slow_lip");
    Tmax = 2.5 * L / v_set + 25
    # settle
    mujoco.mj_step(m, d, int(.4 / dt)); t0 = d.time
    for k_ in (0, 1): cnt0[k_] = int(math.floor(d.qpos[(aL, aR)[k_]] * CPR / 6.283185307))
    while True:
        t = d.time - t0
        # ---------------- outer loop, 20 Hz: pose estimate, path follower, events, checks
        if tick % NOUT == 0:
            x, y = d.qpos[0], d.qpos[1]; qq = d.qpos
            yaw = math.atan2(2 * (qq[3] * qq[6] + qq[4] * qq[5]), 1 - 2 * (qq[5] ** 2 + qq[6] ** 2))
            s_true, e_true, dist = path.proj(x, y); up = d.xmat[cartid][8]; tiltmin = min(tiltmin, up)
            if stop_t is None and es_t is None:
                ymax = max(ymax, dist); vyb = -d.qvel[0] * math.sin(yaw) + d.qvel[1] * math.cos(yaw)
                tail.append(abs(vyb + d.qvel[5] * FOOT_X)); wzmax = max(wzmax, abs(d.qvel[5]))
            if trace: tr.append((t, x, y, yaw, xh, yh, th, vs, ws, V, d.actuator_force[0], d.actuator_force[1], s_true, e_true))
            if not (math.isfinite(x) and math.isfinite(up)) or d.warning[mujoco.mjtWarning.mjWARN_BADQACC].number > 0: res = "sim error"; break
            if up < math.cos(math.radians(RULES["tip_deg"])): res = "tipped"; break
            if dist > RULES["off_path_m"] and stop_t is None and es_t is None: res = "off path"; off_v = math.hypot(d.qvel[0], d.qvel[1]); break
            # forces from outside
            f = np.zeros(3); tq = np.zeros(3)
            Fw = p["gust_f"] if (p["gust_f"] > 0 and gust0 < t < gust0 + q["gust_len"]) else p["wind_f"]
            if Fw > 0:
                fw = np.array([Fw * .17 * math.cos(wa), Fw * .24 * math.sin(wa), 0.]); f += fw; tq += np.cross(d.xmat[cartid].reshape(3, 3) @ cop + d.xpos[cartid] - d.xipos[cartid], fw)
            if p["nudge_f"] > 0 and nud0 < t < nud0 + q["nudge_len"]:
                fn = np.array([p["nudge_f"] * math.cos(na), p["nudge_f"] * math.sin(na), 0.]); f += fn; tq += np.cross(d.xmat[cartid].reshape(3, 3) @ hand + d.xpos[cartid] - d.xipos[cartid], fn)
            d.xfrc_applied[cartid, :3] = f; d.xfrc_applied[cartid, 3:] = tq
            # slippery patch under one side
            if p["patch_ratio"] is not None:
                inp = patch0 < s_true < patch1
                if inp != patched:
                    patched = inp
                    for w_ in pside: m.geom_friction[gid[w_], 0] = max(.05, p["mu"][w_] * p["patch_ratio"]) if inp else p["mu"][w_]
                    if g2: m.geom_friction[g2[0 if q["patch_side"] > 0 else 1], 0] = m.geom_friction[gid[pside[0]], 0]
            # E-stop on the slope
            if q["estop"] and es_t is None and stop_t is None and s_true >= q["estop_s"]:
                es_t = t; es_p = (x, y); es_s = s_true
                m.actuator_gainprm[:, 0] = 0
                for k_ in (0, 1): m.actuator_biasprm[k_, 2] = (-TS / W0 * eff[k_] / nls[k_] * RM / (RM + K.get("rext", q["rext"]))) if K["short"] else 0.; m.actuator_forcerange[k_] = (-99, 99)
            if es_t is not None:
                if t - es_t >= RULES["estop_watch_s"]:
                    dd = math.hypot(x - es_p[0], y - es_p[1]); vend = math.hypot(d.qvel[0], d.qvel[1]); slack = vend
                    res = "rolls away" if dd > RULES["estop_m"] else "ok"; stop_dist = dd; break
            else:
                # estimator: encoders + gyro, then GPS when it arrives
                dsl = odo[0] * 6.283185307 / CPR * R; dsr = odo[1] * 6.283185307 / CPR * R; odo[0] = odo[1] = 0.
                if WF is not None and not tripped and outer_k > 0:      # real WheelFault, 20 Hz, against what the monitor sent
                    cl_, cr_ = MON.wheel_speeds(mon_out[0], mon_out[1], TR) if K.get("wf") == "cmd" else MON.wheel_speeds(vse_last, ws, TR)   # "cmd": against the monitor's command (README plan); default: against the driver's own target after steering priority
                    if WF[0].update(cl_, dsl / (NOUT * Tc), t) | WF[1].update(cr_, dsr / (NOUT * Tc), t): tripped = True; fault_at = t
                ds = .5 * (dsl + dsr); th += gyro_int; gyro_int = 0.; xh += ds * math.cos(th); yh += ds * math.sin(th)
                if outer_k % 4 == 0:      # GPS at 5 Hz
                    a_ = math.exp(-.2 / tau_g); b_ = p["gps_sig"] * math.sqrt(1 - a_ * a_)
                    gm[0] = a_ * gm[0] + b_ * rnd.gauss(0, 1); gm[1] = a_ * gm[1] + b_ * rnd.gauss(0, 1)
                    fon = p["float_sig"] > 0 and fl0 < t < fl0 + 10; fo += ((p["float_sig"] if fon else 0.) - fo) * .08      # float: the fix walks off over ~2.5 s, comes back after 10 s
                    if rnd.random() >= p["gps_miss"]:
                        gq.append((t + p["gps_late"], x + gm[0] + fo * math.cos(q["float_dir"]), y + gm[1] + fo * math.sin(q["float_dir"]), not fon))
                while gq and gq[0][0] <= t:
                    _, zx, zy, gps_ok = gq.pop(0)
                    if K.get("use_fix_flag") and not gps_ok: continue        # trial fix: ignore GPS that says 'not fixed', carry on by wheels and gyro
                    ix, iy = zx - xh, zy - yh; xh += .15 * ix; yh += .15 * iy
                    if vs > .2: th += .2 * (-ix * math.sin(th) + iy * math.cos(th))
                sh, eh, _ = path.proj(xh, yh)
                if stopping or sh >= L:
                    if not stopping: stopping = True; stop_t = t; stop_p = (x, y)
                    cmd = (0., 0.)
                else:
                    _, _, psi, kap = path.pose(min(L, sh + look)); vc = v_set
                    if kap != 0 and not K.get("monitor"): vc = min(vc, .8 * wmax / abs(kap))          # any path follower slows for a bend it cannot otherwise make [A]
                    if hold_v is not None and not gps_ok: vc = min(vc, hold_v)
                    if soft is not None and sh < soft[1]: vc = min(vc, soft[0])   # trial: creep the first part so the casters swing round before speed builds
                    if slow_lip and q["lip_mm"] > 0 and (2.6 < sh < 3.3 or 4.6 < sh < 5.6): vc = min(vc, slow_lip)
                    er = psi - th - p["mount_yaw"]; er = (er + math.pi) % (2 * math.pi) - math.pi
                    wc = vc * kap + kpsi * er - ky * eh; wl_ = K.get("w_req", wmax) if K.get("monitor") else wmax; cmd = (vc, max(-wl_, min(wl_, wc)))      # with the monitor the follower asks freely (to w_req [A]); the monitor limits
                if not (burst0 < t < burst1) and rnd.random() >= p["p_drop"]:
                    bisect.insort(queue, (t + p["lat"] + abs(rnd.gauss(0, p["jit"])) if p["jit"] > 0 else t + p["lat"], cmd))
                if stop_t is not None:
                    if p_half is None and t - stop_t >= 2.: p_half = (x, y)
                    if t - stop_t >= 4.:
                        stop_dist = math.hypot(x - stop_p[0], y - stop_p[1]); cr = math.hypot(x - p_half[0], y - p_half[1]); slack = cr
                        res = "not stopped" if (stop_dist > RULES["stop_m"] or cr > RULES["creep_m"]) else "ok"; break
                else:
                    if s_true > prog_s + .05: prog_s = s_true; prog_t = t
                    if t - prog_t > RULES["stuck_s"] or t > Tmax:
                        res = "self-stop" if tripped else "stuck"; stop_dist = float("nan"); break
            outer_k += 1
        # ---------------- inner loop, 100 Hz: the motor driver
        if es_t is None:
            while queue and queue[0][0] <= t: tgt = queue.pop(0)[1]; t_rx = t
            vt, wt = tgt
            if wd is not None and t - t_rx > wd:
                vt = wt = 0.
                if not wd_on: wd_on = True; wd_stops += 1
            else: wd_on = False
            if K.get("monitor"):
                v0_ = vt; vt, wt = MON.limit_command(vt, wt, 0.3, wmax); cmd_n += 1; lim_n += vt < v0_ - 1e-9
            mon_out = (vt, wt)
            if tripped: vt = wt = 0.
            dv = vt - vs; lim = (dec if abs(vt) < abs(vs) else acc) * Tc; vs += max(-lim, min(lim, dv)); ws += max(-4 * Tc, min(4 * Tc, wt - ws))
            U = [0., 0.]; vse = vs - vred if vs >= 0 else vs + vred; vse_last = vse
            for k_, (qa, sgn) in enumerate(((aL, -1.), (aR, 1.))):
                cnt = int(math.floor(d.qpos[qa] * CPR / 6.283185307)); dc = cnt - cnt0[k_]; cnt0[k_] = cnt
                if emiss[k_] > 0: dc = dc * (1 - emiss[k_] * 2 * rnd.random())
                if p["enc_noise"] > 0 and rnd.random() < p["enc_noise"]: dc += 1 if rnd.random() < .5 else -1
                dc = round(dc); odo[k_] += dc; wm[k_] += af_ * (dc * 6.283185307 / CPR / Tc - wm[k_])
                sp = (vse + sgn * ws * TR / 2) / R; e_ = sp - wm[k_]; u = sp / W0 + kp * e_ + integ[k_]
                if abs(u) < 1 or u * e_ < 0: integ[k_] += ki * e_ * Tc
                if abs(u) < dead[k_]: u = 0.
                U[k_] = u
                if mon and mon != "core" and not tripped and t > .5:
                    if abs(e_) * R > mon[0]:
                        mis_t[k_] += Tc
                        if mis_t[k_] > mon[1]: tripped = True
                    else: mis_t[k_] = 0.
            if K["prio"]:
                ex = max(abs(U[0]), abs(U[1])) - 1
                if ex > 0:        # steering first: lower the common speed target (so the wheel-speed alarm compares with what is really asked) and shift both duties now
                    c_ = ex * (1 if U[0] + U[1] > 0 else -1); U = [U[0] - c_, U[1] - c_]; vred = min(abs(vs), vred + .3 * ex * R / (1 / W0 + kp))
                else: vred = max(0., vred - .5 * Tc)
            if abs(U[0]) >= 1 or abs(U[1]) >= 1: sat += 1
            ubuf.append((max(-1., min(1., U[0])), max(-1., min(1., U[1])))); uu = ubuf.pop(0); d.ctrl[0], d.ctrl[1] = uu
            g_ = ax[0] * d.qvel[3] + ax[1] * d.qvel[4] + ax[2] * d.qvel[5]
            gyro_int += (g_ * (1 + p["gy_sf"]) + p["gy_bias"] + (p["gy_noise"] * rnd.gauss(0, 1) if p["gy_noise"] > 0 else 0.)) * Tc
            # battery sag
            f0, f1 = d.actuator_force[0], d.actuator_force[1]
            cur = (abs(f0) / (KT * eff[0]) if f0 * uu[0] > 0 else 0.) + (abs(f1) / (KT * eff[1]) if f1 * uu[1] > 0 else 0.) + 2.0
            V += .1 * (voc - rp * cur - V); V = max(6., V)
            m.actuator_gainprm[0, 0] = TS * eff[0] * V / 12; m.actuator_gainprm[1, 0] = TS * eff[1] * V / 12
            af = max(abs(f0), abs(f1)); tqmax = max(tqmax, af); sq += f0 * f0 + f1 * f1; nsq += 2; vmin = min(vmin, V)
        mujoco.mj_step(m, d, nin); tick += 1
    out = dict(result=res, t_end=round(t, 2), s_end=round(s_true, 3), y_max=round(ymax, 3), tilt=round(math.degrees(math.acos(max(-1, min(1, tiltmin)))), 2),
               stop_dist=round(stop_dist, 3) if res in ("ok", "not stopped", "rolls away") else float("nan"), end_speed=round(slack, 3),
               tq_peak=round(tqmax, 2), tq_rms=round(math.sqrt(sq / max(nsq, 1)), 2), v_min=round(vmin, 2), tripped=int(tripped), wd_stops=wd_stops,
               sat_frac=round(sat / max(tick, 1), 3), estopped=int(es_t is not None),
               tail_max=round(max(tail, default=0.), 3), tail_p95=round(float(np.percentile(tail, 95)) if tail else 0., 3), wz_max=round(wzmax, 3), off_v=round(off_v, 3),
               fault_at=round(fault_at, 2), lim_frac=round(lim_n / max(cmd_n, 1), 3), grade_real=round(p["grade"], 4))
    if trace: out["trace"] = np.array(tr)
    return out
