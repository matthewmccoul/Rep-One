"""Procedural octopus: mantle (head sac, squeezable by joint scale), eyes, 8 six-segment tentacles, 4 ink puffs (leaf joints,
hidden by rest_scale, grown by joint scale).  Idle (breathing + drifting tentacles) and Jet_and_ink clip.
Tentacles are posed from WORLD DIRECTIONS with clip_lib.aim_rotation (no hand-tuned Euler angles)."""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
import model_lib as G
from model_lib import Node, T, ellipsoid, frustum, cone, box, settle
import clip_lib as K

MATS = {
    "skin":  ((0.82, 0.30, 0.20, 1), 0.6, 0.0),
    "skin2": ((0.95, 0.58, 0.42, 1), 0.6, 0.0),
    "eye":   ((0.95, 0.95, 0.86, 1), 0.3, 0.0),
    "iris":  ((0.95, 0.70, 0.10, 1), 0.3, 0.0),
    "pupil": ((0.02, 0.02, 0.03, 1), 0.3, 0.0),
    "ink":   ((0.34, 0.16, 0.50, 0.55), 0.9, 0.0),     # translucent: a cloud, not a solid
}
HEAD_R = (0.19, 0.16, 0.19)
BODY_VOLUMES = [("Body", (0, 0, 0), HEAD_R)]
NARM, NSEG = 8, 6
LEN = [0.17, 0.15, 0.13, 0.115, 0.10, 0.085]
RAD = [0.050, 0.041, 0.033, 0.026, 0.019, 0.013, 0.006]      # radius at the top of segment j; RAD[j+1] at its far end
E_REST = [48, 32, 16, 6, -4, -12]                              # degrees below horizontal (negative = tip curls up)
RING_R, RING_Y = 0.11, -0.09
TL = 3.2                                                       # idle loop = clip length = GIF length
FUNNEL = np.array([0.0, -0.15, 0.22])
INK_T0 = [0.50, 0.58, 0.66, 0.74]
INK_OFF = [(0.0, 0.0), (0.07, 0.04), (-0.07, 0.08), (0.03, 0.12)]   # (dx, dz) jitter of each puff
D_JET = 1.1                                                    # metres travelled backward (-Z)

def az(k): return math.radians((k + 0.5) * 45.0)
def vec_o(k): a = az(k); return np.array([math.sin(a), 0, math.cos(a)])
def vec_t(k): a = az(k); return np.array([math.cos(a), 0, -math.sin(a)])
UP = np.array([0.0, 1, 0]); ZF = np.array([0.0, 0, 1])
def nrm(v): v = np.asarray(v, float); return v / np.linalg.norm(v)

def rest_dir(k, j):
    e = math.radians(E_REST[j]); return nrm(vec_o(k) * math.cos(e) - UP * math.sin(e))

def on_ellipsoid(yaw, el, r=0.96):
    d = np.array([math.sin(math.radians(yaw)) * math.cos(math.radians(el)), math.sin(math.radians(el)), math.cos(math.radians(yaw)) * math.cos(math.radians(el))])
    return d, d * np.array(HEAD_R) * r

def ink_mesh(seed):
    rng = np.random.RandomState(seed); parts = [((0, 0, 0), 0.14)]
    for _ in range(5): parts.append((tuple(rng.uniform(-0.10, 0.10, 3)), float(rng.uniform(0.08, 0.12))))
    m = None
    for c, r in parts:
        e = T(ellipsoid(r, r * 0.9, r, 10, 7), c)
        m = e if m is None else G.Mesh(np.vstack([m.v, e.v]), np.vstack([m.f, e.f + len(m.v)]), np.vstack([m.uv, e.uv]))
    return m

def build():
    body = Node("Body", (0, 0.5, 0))
    body.add(ellipsoid(*HEAD_R, 16, 12), "skin")
    body.add(T(ellipsoid(0.16, 0.05, 0.16, 14, 6), (0, -0.10, 0)), "skin2")                 # web between the arms
    body.add(T(cone(0.032, 0.09, 8), (0, -0.12, 0.14), r=(110, 0, 0)), "skin2")             # funnel
    for s in (1, -1):                                                                       # eyes: white ball, iris, slit pupil
        d, p = on_ellipsoid(s * 62, 12, 0.98); rr = (-12, s * 62, 0)
        body.add(T(ellipsoid(0.065, 0.072, 0.040, 12, 8), p, r=rr), "eye")
        body.add(T(ellipsoid(0.050, 0.056, 0.030, 10, 8), p + d * 0.018, r=rr), "iris")
        body.add(T(ellipsoid(0.040, 0.012, 0.030, 10, 6), p + d * 0.034, r=rr), "pupil")
        body.add(T(ellipsoid(0.075, 0.030, 0.045, 10, 6), p + np.array([0, 0.055, 0]), r=rr), "skin")   # brow
    mantle = body.child(Node("Mantle", (0, 0.06, -0.08), (-35, 0, 0)))                     # leaf joint: squeezed by joint scale
    mantle.add(T(ellipsoid(0.17, 0.27, 0.17, 16, 12), (0, 0.2, 0)), "skin")
    for c in ((0.09, 0.30, 0.08), (-0.08, 0.36, 0.09), (0.0, 0.18, 0.14), (0.06, 0.12, -0.12)):   # spots
        mantle.add(T(ellipsoid(0.03, 0.03, 0.02, 6, 4), c, r=(0, math.degrees(math.atan2(c[0], c[2])), 0)), "skin2")
    for k in range(NARM):
        a = az(k); parent = body
        for j in range(NSEG):
            pos = (RING_R * math.sin(a), RING_Y, RING_R * math.cos(a)) if j == 0 else (0, -LEN[j - 1], 0)
            n = parent.child(Node(f"Arm{k}_{j}", pos))
            mat = "skin2" if j >= 4 else "skin"
            n.add(T(frustum(RAD[j + 1], RAD[j], LEN[j], 10), (0, -LEN[j], 0)), mat)
            n.add(ellipsoid(RAD[j] * 1.02, RAD[j] * 1.02, RAD[j] * 1.02, 8, 6), mat)
            parent = n
    for i in range(4):
        ink = body.child(Node(f"Ink{i}", tuple(FUNNEL)))
        ink.add(ink_mesh(i + 3), "ink"); ink.rest_scale = np.full(3, 1e-3); ink.scale = np.full(3, 1e-3)   # .scale too, or the static GLB/preview shows the ink
    # rest pose of the arms from directions
    M = G.trs(body)
    for k in range(NARM):
        Mp = M
        for j in range(NSEG):
            n = next(x for x in _all(body) if x.name == f"Arm{k}_{j}")
            n.rot = K.aim_rotation(Mp, (0, -1, 0), rest_dir(k, j)); Mp = Mp @ G.trs(n)
    settle(body, SPEC)
    return body

def _all(n):
    out = [n]
    for c in n.kids: out += _all(c)
    return out

# ------------------------------------------------------------------ animation
def ease_out(u): u = min(1.0, max(0.0, u)); return (1 - (1 - u) ** 3) * K.smooth(u / 0.12)

def jet_terms(t):
    """envelopes of the action, all 0 (or at rest) at t=0 and t=TL"""
    ru = K.ramp
    disp = -D_JET * ease_out((t - 0.50) / 1.0) * (1 - ru(t, 1.9, 3.1))             # metres along Z (backward)
    dy = 0.30 * ru(t, 0.45, 0.85) * (1 - ru(t, 2.2, 3.1))
    pitch = -22.0 * K.hold(t, 0.40, 0.70, 1.8, 2.8)
    sxz = 1 + 0.10 * ru(t, .15, .5) - 0.34 * ru(t, .50, .62) + 0.24 * ru(t, .80, 1.6)
    sy = 1 - 0.03 * ru(t, .15, .5) + 0.10 * ru(t, .50, .62) - 0.07 * ru(t, .80, 1.6)
    return disp, dy, pitch, sxz, sy

def arm_dir(k, j, t, jet):
    ph = 2 * math.pi * t / TL; o, tg = vec_o(k), vec_t(k); w = (0.35 + 0.65 * j / 5.0)
    d = rest_dir(k, j) + w * (0.16 * tg * math.sin(ph - 0.9 * j + 0.8 * k) + 0.10 * UP * (0.5 + 0.5 * math.sin(2 * ph - 0.7 * j + 1.3 * k)))
    d = nrm(d)
    if jet:
        cf = K.hold(t, 0.15, 0.5, 0.52, 0.72)
        d_flare = nrm(o * 0.8 + UP * 0.15 + ZF * 0.1)
        cs = K.ramp(t - 0.035 * j, 0.55, 0.85) * (1 - K.ramp(t - 0.06 * j, 1.9, 2.9))
        flut = tg * 0.14 * (j / 5.0) * math.sin(2 * math.pi * 1.6 * t - 1.0 * j + k) * cs
        d_stream = nrm(ZF + o * (0.10 + 0.06 * j) + UP * (-0.10 + 0.05 * j - 0.6 * max(0.0, -o[2]) * (1.0 if j < 3 else 0.3)) + flut)
        d = nrm((1 - cf) * d + cf * d_flare); d = nrm((1 - cs) * d + cs * d_stream)
    return d

def pose_state(joints, base, t, ch, jet):
    by = {n.name: n for n, _ in joints}
    for (n, _), (r, p) in zip(joints, base): n.rot, n.pos = r, p.copy(); n.scale = n.rest_scale.copy()
    body = by["Body"]; b0 = base[0]; ph = 2 * math.pi * t / TL
    dy = 0.010 * (0.5 + 0.5 * math.sin(ph + 0.4)); rot = np.array([1.5 * math.sin(ph + 1.0), 2.0 * math.sin(ph), 1.5 * math.sin(ph + 2.2)])
    br = math.sin(2 * ph + 0.3); sxz, sy = 1 + 0.045 * br, 1 - 0.02 * br
    disp = 0.0
    if jet:
        d_, dy_, pitch, mxz, my = jet_terms(t); disp = d_; dy += dy_; rot[0] += pitch; sxz *= mxz; sy *= my
    body.pos = b0[1] + np.array([0, dy, disp]); body.rot = tuple(np.array(b0[0]) + rot)
    K.set_scale(joints, "Mantle", (sxz, sy, sxz))
    M = G.trs(body)
    for k in range(NARM):
        Mp = M
        for j in range(NSEG):
            n = by[f"Arm{k}_{j}"]; n.rot = K.aim_rotation(Mp, (0, -1, 0), arm_dir(k, j, t, jet)); Mp = Mp @ G.trs(n)
    if jet:
        Minv = np.linalg.inv(M)
        for i in range(4):
            te = INK_T0[i]; dte, dyte, pte, _, _ = jet_terms(te)
            # world position of the funnel at emission (body rotation at te included), then the puff stays there and drifts a little
            Mt = G.trs(Node("x", b0[1] + np.array([0, 0.005 + dyte, dte]), tuple(np.array(b0[0]) + np.array([pte, 0, 0]))))
            pw = (Mt @ np.append(FUNNEL, 1))[:3] + np.array([INK_OFF[i][0], 0, INK_OFF[i][1]]) + np.array([0, 0.06, 0.0]) * max(0, t - te)
            s = 1e-3 + (1.0 + 0.45 * K.ramp(t, te + 0.2, 2.2)) * K.ramp(t, te, te + 0.5) * (1 - K.ramp(t, 2.85, 2.95))      # hidden again at the very end
            if te <= t < 2.95: by[f"Ink{i}"].pos = (Minv @ np.append(pw, 1))[:3]     # hidden (scale 1e-3) outside this window: stay at the bind position so the clip closes exactly
            K.set_scale(joints, f"Ink{i}", s)
    if jet: K.set_alpha("ink", 1.0 - K.ramp(t, 1.9, 2.85))          # the cloud fades out (opacity), then is hidden
    return 0.0

def pose(t): return {}, (0, 0, 0)          # required by the loader; the real idle is SPEC["hooks"]["apply_pose"]
def idle_at(joints, base, t, ch): return pose_state(joints, base, t, ch, False)
def jet_at(joints, base, t, ch): return pose_state(joints, base, t, ch, True)

SPEC = dict(
    name="octopus", materials=MATS, pelvis="Body", loop_seconds=TL, fps_keys=30, contacts=[],
    body_volumes=BODY_VOLUMES,
    limbs=[f"Arm{k}_{j}" for k in range(NARM) for j in range(1, NSEG)],
    overlap_ok=[],
    reach_chains=[(f"arm{k}", (f"Arm{k}_0", f"Arm{k}_2", f"Arm{k}_5")) for k in range(NARM)],
    outward_joints=[], mirror_pairs=[],
    report_joints=["Body", "Mantle", "Arm0_0", "Arm0_1"], lean_joints=("Body",),
    gif_views=((14, 35), (8, 90)),
    hooks={"apply_pose": idle_at},
)
CLIPS = [dict(name="Jet_and_ink", fn=jet_at, T=TL, fps=60, loop=False)]
