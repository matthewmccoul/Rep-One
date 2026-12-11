"""European-style dragon: heavy quadruped, S-curved neck, horned head with hinged jaw, long spiked tail, two bat-membrane wings
(shoulder / elbow / wrist / 4 finger spars + membrane panels), and a flame made of puffs that only exists during the action clip.
Contacts: 4 paws, each a 3-joint chain (fits the engine's built-in IK). Wings/neck/tail/jaw are free appendages."""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from model_lib import Node, T, ellipsoid, frustum, cone, box, settle, Mesh

MATS = {
    "scale":  ((0.20, 0.45, 0.24, 1), 0.7, 0.0),
    "belly":  ((0.80, 0.68, 0.40, 1), 0.8, 0.0),
    "dark":   ((0.10, 0.20, 0.13, 1), 0.7, 0.0),
    "bone":   ((0.90, 0.85, 0.68, 1), 0.5, 0.0),
    "spike":  ((0.45, 0.33, 0.20, 1), 0.6, 0.0),
    "membr":  ((0.66, 0.14, 0.16, 1), 0.8, 0.0),
    "eye":    ((1.00, 0.88, 0.10, 1), 0.3, 0.0),
    "mouth":  ((0.55, 0.10, 0.12, 1), 0.8, 0.0),
    "fl_y":   ((1.00, 0.95, 0.55, 0.35), 0.3, 0.0),
    "fl_o":   ((1.00, 0.60, 0.08, 0.35), 0.3, 0.0),
    "fl_r":   ((1.00, 0.30, 0.05, 0.35), 0.3, 0.0),
}
BODY_VOLUMES = [("Hips", (0, 0, 0), (0.44, 0.42, 0.62)),
                ("Spine", (0, 0, 0.05), (0.50, 0.50, 0.68))]

# ---------------------------------------------------------------- helpers
def _rto(d):
    """rotation matrix taking +Y to unit vector d"""
    y = np.array([0, 1.0, 0]); v = np.cross(y, d); c = float(y @ d)
    if np.linalg.norm(v) < 1e-9: return np.eye(3) if c > 0 else np.diag([1.0, -1, -1])
    vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + vx + vx @ vx / (1 + c)

def tube(a, b, r0, r1, nu=8, caps=True):
    """frustum from point a (radius r0) to point b (radius r1), any direction (local frame)"""
    a = np.array(a, float); b = np.array(b, float); d = b - a; L = np.linalg.norm(d)
    m = frustum(r0, r1, L, nu, cap0=caps, cap1=caps)
    return Mesh(m.v @ _rto(d / L).T + a, m.f, m.uv)

def membrane(tris):
    """double-sided flat sheet from a list of triangles (3 points each); use flat=True when adding"""
    v, f = [], []
    for t in tris:
        i = len(v); v += [list(p) for p in t]; f.append([i, i + 1, i + 2])
        i = len(v); v += [list(p) for p in (t[0], t[2], t[1])]; f.append([i, i + 1, i + 2])
    return Mesh(v, f)

def spike(node, pos, h, r, tilt=-18, mat="spike", roll=0):
    node.add(T(cone(r, h, 6), pos, r=(tilt, 0, roll)), mat, True)

# ---------------------------------------------------------------- wing geometry (rest frame axes == body axes)
WING_ROOT = (0.30, 0.38, 0.12)          # on Spine (left; x mirrored)
ELBOW = np.array([0.50, 0.30, -0.40])    # relative to wing root
WRIST_REL = np.array([0.60, 0.60, 0.65]) # relative to elbow
FING = [((0.90, 0.10, -0.40), 1.35), ((0.65, -0.30, -0.70), 1.45), ((0.40, -0.60, -0.70), 1.30), ((0.15, -0.80, -0.55), 1.05)]
BODY_PT = np.array([0.20, 0.09, -0.95])  # membrane trailing attach point on the flank (relative to wing root)

def build_wing(spine, s, side):
    wr = spine.child(Node(f"WingRoot_{side}", (s * WING_ROOT[0], WING_ROOT[1], WING_ROOT[2])))
    sx = np.array([s, 1, 1.0])
    E = ELBOW * sx; Wr_abs = E + WRIST_REL * sx
    wr.add(T(ellipsoid(0.13, 0.13, 0.15), (0, 0, 0)), "scale")
    wr.add(tube((0, 0, 0), E, 0.10, 0.075, 8), "scale")
    el = wr.child(Node(f"WingElbow_{side}", E))
    el.add(T(ellipsoid(0.085, 0.085, 0.085)), "scale")
    el.add(tube((0, 0, 0), WRIST_REL * sx, 0.075, 0.05, 8), "scale")
    el.add(T(cone(0.04, 0.22, 6), (0, 0.0, -0.05), r=(-70, 0, 0)), "bone", True)      # elbow spur pointing back
    wrist = el.child(Node(f"WingWrist_{side}", WRIST_REL * sx))
    wrist.add(T(ellipsoid(0.07, 0.07, 0.07)), "scale")
    wrist.add(tube((0, 0, 0), (s * 0.05, 0.22, 0.12), 0.04, 0.005, 6), "bone")         # thumb claw
    tips = []
    for k, (d, L) in enumerate(FING):
        d = np.array(d) * sx; d = d / np.linalg.norm(d); tip = d * L; tips.append(tip)
        fg = wrist.child(Node(f"Finger{k+1}_{side}", (0, 0, 0)))
        fg.add(tube((0, 0, 0), tip, 0.040 - 0.004 * k, 0.008, 6), "bone")
        fg.add(tube(tip, tip + d * 0.14, 0.012, 0.0, 5), "bone")                       # claw-ish tip
    tips = np.array(tips); O = np.zeros(3); Bw = BODY_PT * sx - (E + WRIST_REL * sx); Sw = -(E + WRIST_REL * sx) + np.array([0, 0.13, 0.0]); Ew = -WRIST_REL * sx
    mids = [(tips[i] + tips[i + 1]) / 2 * 0.80 for i in range(3)]               # scalloped trailing edge
    mB = (tips[3] + Bw) / 2 * 0.85
    tri = []
    for i in range(3): tri += [(O, tips[i], mids[i]), (O, mids[i], tips[i + 1])]
    tri += [(O, tips[3], mB), (O, mB, Bw), (O, Bw, Sw), (O, Sw, Ew)]
    # membrane panels hang on the wrist (they move rigidly with the wing; fingers are keyed in unison)
    wrist.add(membrane(tri), "membr", True)
    return wr

# ---------------------------------------------------------------- flame (parts are resized per frame by set_flame; at rest they are 1 mm)
N_PUFF = 9
FLAME_MAT = ["fl_y", "fl_y", "fl_o", "fl_o", "fl_o", "fl_r", "fl_r", "fl_r", "fl_r"]
_UNIT = ellipsoid(1, 1, 1, 8, 6)

def set_flame(joints_by_name, g, t):
    """g in [0,1]: flame intensity. Every puff is a LEAF joint carrying a unit ellipsoid; its joint scale is the puff size, so it exports as a scale channel.
    g == 0 -> scale stays at rest_scale (1e-3: hidden)."""
    for k in range(N_PUFF):
        n = joints_by_name[f"Flame_{k}"]; u = k / (N_PUFF - 1)
        if g <= 1e-4: n.pos = np.array([0.0, 0.0, 0.0]); continue
        fl = 1 + 0.13 * math.sin(2 * math.pi * 7.0 * t + 1.9 * k)
        r = g * (0.07 + 0.28 * u ** 1.1) * fl
        d = g * (0.10 + 1.9 * u ** 1.15)
        jit = g * 0.05 * u * math.sin(2 * math.pi * 5.0 * t + 2.3 * k)
        n.pos = np.array([jit, 0.35 * jit, d]); n.scale = np.array([r, r, r * 1.35])
    for j in range(4):
        n = joints_by_name[f"Spark_{j}"]
        if g <= 1e-4: n.pos = np.array([0.0, 0, 0]); continue
        a = 2 * math.pi * (j / 4 + 0.7 * t)
        n.pos = np.array([g * 0.30 * math.sin(a), g * (0.12 + 0.15 * math.cos(a * 1.3)), g * (1.9 + 0.35 * j + 0.3 * math.sin(a))])
        n.scale = np.array([g * 0.05, g * 0.05, g * 0.07])

# ---------------------------------------------------------------- build
def build():
    root = Node("Root")
    hips = root.child(Node("Hips", (0, 1.40, 0), (0, 0, 0)))
    hv, sv = BODY_VOLUMES[0], BODY_VOLUMES[1]
    hips.add(T(ellipsoid(*hv[2], 16, 10), hv[1]), "scale")
    hips.add(T(ellipsoid(0.38, 0.30, 0.52, 14, 8), (0, -0.14, 0.46)), "belly")
    for z in (-0.25, 0.10, 0.42): spike(hips, (0, 0.40 * math.sqrt(max(0.1, 1 - (z / 0.62) ** 2)) + 0.0, z), 0.20, 0.05)
    spine = hips.child(Node("Spine", (0, 0.06, 0.88), (0, 0, 0)))
    spine.add(T(ellipsoid(*sv[2], 16, 10), sv[1]), "scale")
    spine.add(T(ellipsoid(0.40, 0.36, 0.56, 14, 8), (0, -0.20, 0.12)), "belly")
    spine.add(T(ellipsoid(0.30, 0.26, 0.34, 12, 8), (0, 0.08, 0.62)), "scale")          # chest/neck root bulge
    for z in (-0.25, 0.05, 0.35): spike(spine, (0, 0.47 * math.sqrt(max(0.1, 1 - ((z - 0.05) / 0.68) ** 2)), z), 0.22, 0.05)
    # --- neck (S-curve)
    n1 = spine.child(Node("Neck1", (0, 0.28, 0.60), (42, 0, 0)))
    n1.add(tube((0, -0.05, 0), (0, 0.46, 0), 0.27, 0.21, 10), "scale"); n1.add(tube((0, 0.0, 0.16), (0, 0.44, 0.15), 0.12, 0.10, 8), "belly")
    spike(n1, (0, 0.18, -0.20), 0.18, 0.045, -20); spike(n1, (0, 0.40, -0.17), 0.16, 0.04, -20)
    n2 = n1.child(Node("Neck2", (0, 0.46, 0), (-26, 0, 0)))
    n2.add(T(ellipsoid(0.21, 0.21, 0.21, 10, 6)), "scale"); n2.add(tube((0, 0, 0), (0, 0.46, 0), 0.21, 0.17, 10), "scale"); n2.add(tube((0, 0.0, 0.14), (0, 0.44, 0.12), 0.10, 0.08, 8), "belly")
    spike(n2, (0, 0.14, -0.17), 0.15, 0.04, -22); spike(n2, (0, 0.36, -0.14), 0.14, 0.035, -22)
    n3 = n2.child(Node("Neck3", (0, 0.46, 0), (-22, 0, 0)))
    n3.add(T(ellipsoid(0.17, 0.17, 0.17, 10, 6)), "scale"); n3.add(tube((0, 0, 0), (0, 0.36, 0), 0.17, 0.15, 10), "scale"); n3.add(tube((0, 0.0, 0.11), (0, 0.34, 0.10), 0.08, 0.07, 8), "belly")
    spike(n3, (0, 0.12, -0.14), 0.13, 0.035, -22)
    # --- head
    head = n3.child(Node("Head", (0, 0.36, 0), (30, 0, 0)))
    head.add(T(ellipsoid(0.17, 0.15, 0.24, 12, 8), (0, 0.0, 0.10)), "scale")
    head.add(T(ellipsoid(0.115, 0.085, 0.30, 12, 8), (0, -0.025, 0.40)), "scale")                   # snout
    head.add(T(ellipsoid(0.10, 0.04, 0.22, 10, 6), (0, 0.075, 0.48)), "scale")                      # nose ridge
    for s in (1, -1):
        head.add(T(ellipsoid(0.035, 0.03, 0.035, 8, 6), (s * 0.055, 0.06, 0.70)), "dark")           # nostrils
        head.add(T(ellipsoid(0.045, 0.045, 0.05, 8, 6), (s * 0.145, 0.075, 0.20)), "eye")           # eyes
        head.add(T(ellipsoid(0.07, 0.03, 0.09, 8, 6), (s * 0.135, 0.125, 0.19), r=(0, 0, s * -15)), "scale")   # brow ridge
        head.add(tube((s * 0.10, 0.10, -0.02), (s * 0.24, 0.30, -0.34), 0.06, 0.008, 7), "bone")  # main horns
        head.add(tube((s * 0.14, 0.00, -0.02), (s * 0.34, -0.02, -0.26), 0.045, 0.006, 6), "bone") # cheek horns
        head.add(tube((s * 0.08, 0.14, 0.10), (s * 0.10, 0.28, 0.02), 0.035, 0.006, 6), "bone")    # small brow horns
        for z in (0.55, 0.64):                                                                       # upper fangs
            head.add(T(cone(0.016, 0.075, 5), (s * 0.085, -0.075, z), r=(180, 0, 0)), "bone", True)
    head.add(tube((0, 0.12, 0.02), (0, 0.22, -0.28), 0.03, 0.005, 6), "bone")                      # nape horn
    for z in (-0.02, -0.14): spike(head, (0, 0.145, z + 0.1), 0.10, 0.03, -25)
    jaw = head.child(Node("Jaw", (0, -0.10, 0.10), (3, 0, 0)))
    jaw.add(T(ellipsoid(0.10, 0.045, 0.30, 12, 6), (0, -0.015, 0.27)), "scale")
    jaw.add(T(ellipsoid(0.07, 0.025, 0.24, 10, 6), (0, 0.02, 0.27)), "mouth")                       # tongue / mouth floor
    jaw.add(T(ellipsoid(0.07, 0.07, 0.07, 8, 6), (0, -0.03, 0.0)), "scale")
    jaw.add(tube((0, -0.06, 0.52), (0, -0.19, 0.50), 0.03, 0.004, 5), "bone")                       # chin spike
    for s in (1, -1):
        for z in (0.40, 0.50):
            jaw.add(T(cone(0.014, 0.065, 5), (s * 0.07, 0.03, z)), "bone", True)                    # lower fangs
    flame = head.child(Node("Flame", (0, -0.075, 0.58), (-16, 0, 0)))
    for k in range(N_PUFF):
        n = flame.child(Node(f"Flame_{k}", (0, 0, 0))); n.add(_UNIT, FLAME_MAT[k]); n.rest_scale = np.full(3, 1e-3)
    for j in range(4):
        n = flame.child(Node(f"Spark_{j}", (0, 0, 0))); n.add(_UNIT, "fl_y"); n.rest_scale = np.full(3, 1e-3)
    HS = 1.3                                                  # head scale (applied to every head/jaw/flame part and offsets)
    for nd in (head, jaw):
        nd.parts = [(Mesh(m.v * HS, m.f, m.uv), mt, fl) for m, mt, fl in nd.parts]
    jaw.pos = jaw.pos * HS; flame.pos = flame.pos * HS
    # --- tail
    prev = hips; L = [0.62, 0.60, 0.56, 0.50, 0.46, 0.42]; R = [0.30, 0.24, 0.19, 0.145, 0.10, 0.065]
    ry = [6, -8, -9, 10, 12, 8]; rx = [4, -4, -5, -6, -6, -4]
    for i in range(6):
        pos = (0, -0.02, -0.56) if i == 0 else (0, 0, -L[i - 1])
        tn = prev.child(Node(f"Tail{i+1}", pos, (rx[i], ry[i], 0)))
        r1 = R[i + 1] if i < 5 else 0.03
        tn.add(tube((0, 0, 0.02), (0, 0, -L[i]), R[i], r1, 8), "scale")
        tn.add(tube((0, -R[i] * 0.4, 0.0), (0, -R[i] * 0.55, -L[i]), R[i] * 0.55, r1 * 0.5, 6), "belly") if i < 3 else None
        for z in (-0.10, -0.38):
            if i == 5 and z < -0.3: continue
            spike(tn, (0, R[i] * 0.85 + 0.0, z), 0.10 + 0.14 * (1 - i / 6), 0.032 + 0.02 * (1 - i / 6), -20)
        prev = tn
    prev.add(T(ellipsoid(0.17, 0.03, 0.26, 10, 6), (0, 0, -0.52)), "spike")                         # arrow-head tail tip
    prev.add(T(ellipsoid(0.04, 0.17, 0.14, 8, 6), (0, 0, -0.46)), "spike")
    # --- wings
    for s, side in ((1, "L"), (-1, "R")): build_wing(spine, s, side)
    # --- legs. Front: shoulder, elbow, paw. Hind: thigh, knee, foot (digitigrade look comes from the shin angle)
    for s, side in ((1, "L"), (-1, "R")):
        sh = spine.child(Node(f"Shoulder_F_{side}", (s * 0.62, -0.20, 0.25), (24 if s > 0 else 30, 0, s * 3)))
        sh.add(T(ellipsoid(0.17, 0.17, 0.17, 10, 6)), "scale")
        sh.add(T(ellipsoid(0.15, 0.27, 0.20, 10, 6), (0, -0.14, 0)), "scale")
        sh.add(T(frustum(0.10, 0.15, 0.60, 10), (0, -0.60, 0)), "scale")
        el = sh.child(Node(f"Elbow_F_{side}", (0, -0.60, 0), (-60 if s > 0 else -62, 0, 0)))
        el.add(T(ellipsoid(0.12, 0.12, 0.12, 8, 6)), "scale")
        el.add(T(frustum(0.085, 0.115, 0.60, 10), (0, -0.60, 0)), "scale")
        el.add(T(cone(0.04, 0.16, 6), (0, 0.0, -0.10), r=(-80, 0, 0)), "bone", True)
        pw = el.child(Node(f"Foot_F_{side}", (0, -0.60, 0)))
        _paw(pw, s)
        th = hips.child(Node(f"Thigh_H_{side}", (s * 0.60, -0.12, -0.05), (-40 if s > 0 else -34, 0, s * 3)))
        th.add(T(ellipsoid(0.20, 0.20, 0.22, 10, 6)), "scale")
        th.add(T(ellipsoid(0.20, 0.36, 0.28, 12, 7), (0, -0.14, 0.02)), "scale")
        th.add(T(frustum(0.11, 0.17, 0.60, 10), (0, -0.60, 0)), "scale")
        kn = th.child(Node(f"Knee_H_{side}", (0, -0.60, 0), (72 if s > 0 else 66, 0, 0)))
        kn.add(T(ellipsoid(0.13, 0.13, 0.13, 8, 6)), "scale")
        kn.add(T(frustum(0.085, 0.12, 0.60, 10), (0, -0.60, 0)), "scale")
        ft = kn.child(Node(f"Foot_H_{side}", (0, -0.60, 0)))
        _paw(ft, s, heel=True)
    settle(root, SPEC)
    return root

def _paw(n, s, heel=False):
    n.add(T(ellipsoid(0.11, 0.06, 0.16, 10, 6), (0, -0.05, 0.05)), "scale")
    for x, a in ((-1, -10), (0, 0), (1, 10)):
        tipx = x * 0.10 + 0.0; 
        n.add(tube((x * 0.06, -0.06, 0.10), (tipx, -0.075, 0.36), 0.040, 0.030, 6), "scale")
        n.add(tube((tipx, -0.075, 0.35), (tipx, -0.105, 0.46), 0.026, 0.0, 5), "bone")           # claw
    if heel: n.add(tube((0, -0.02, -0.06), (0, -0.07, -0.20), 0.04, 0.0, 5), "bone")           # heel spur

# ---------------------------------------------------------------- idle
def pose(t):
    ph = 2 * math.pi * t / SPEC["loop_seconds"]; s, c = math.sin, math.cos
    o = {"Hips": (0.8 * s(2 * ph), 0.7 * s(ph + 0.5), 0.8 * s(ph)),
         "Spine": (1.3 * s(2 * ph + 0.5), 0.8 * s(ph), -0.6 * s(ph + 1.0)),
         "Neck1": (1.4 * s(ph + 0.4) + 0.6 * s(2 * ph), 2.5 * s(ph + 0.9), 0.8 * s(ph)),
         "Neck2": (2.0 * s(ph + 0.9), 3.5 * s(ph + 1.3), 0.8 * s(ph + 0.4)),
         "Neck3": (2.2 * s(ph + 1.5), 4.0 * s(ph + 1.9), 0),
         "Head": (2.0 * s(2 * ph + 0.3), 5.0 * s(ph + 2.2), 1.5 * s(ph)),
         "Jaw": (1.2 + 1.2 * s(2 * ph + 0.8), 0, 0)}
    for i, a in enumerate((3, 4, 5, 6, 7, 8)):
        o[f"Tail{i+1}"] = (1.2 * s(ph - 0.6 * i + 1.0), a * s(ph - 0.7 * i), 0)
    for sd, side in ((1, "L"), (-1, "R")):
        p = 0.0 if sd > 0 else 0.7
        o[f"WingRoot_{side}"] = (1.0 * s(ph + p), 1.5 * s(ph + 0.9 + p), sd * 2.5 * s(ph + 0.2 + p))
        o[f"WingElbow_{side}"] = (0, sd * 2.0 * s(ph - 0.5 + p), sd * 2.0 * s(ph + 0.1 + p))
        o[f"WingWrist_{side}"] = (0, 0, sd * 2.5 * s(ph - 1.0 + p))
        for k in range(4): o[f"Finger{k+1}_{side}"] = (0, 0, sd * 2.5 * s(ph - 1.4 + p))
    root_off = (0.010 * s(ph), 0.008 * s(2 * ph + 0.6), 0.004 * s(ph + 0.8))
    return o, root_off

JOINT_NAMES = ["Hips", "Spine", "Neck1", "Neck2", "Neck3", "Head", "Jaw", "WingRoot_L", "WingElbow_L", "WingWrist_L", "WingRoot_R"]
SPEC = dict(
    name="dragon", materials=MATS, pelvis="Hips", loop_seconds=2.0, fps_keys=30,
    contacts=[dict(chain=("Thigh_H_L", "Knee_H_L", "Foot_H_L")), dict(chain=("Thigh_H_R", "Knee_H_R", "Foot_H_R")),
              dict(chain=("Shoulder_F_L", "Elbow_F_L", "Foot_F_L")), dict(chain=("Shoulder_F_R", "Elbow_F_R", "Foot_F_R"))],
    toe_out_deg=8, level_max_delta_deg=60,
    body_volumes=BODY_VOLUMES,
    limbs=["Shoulder_F_L", "Shoulder_F_R", "Elbow_F_L", "Elbow_F_R", "Foot_F_L", "Foot_F_R",
           "Thigh_H_L", "Thigh_H_R", "Knee_H_L", "Knee_H_R", "Foot_H_L", "Foot_H_R",
           "WingElbow_L", "WingElbow_R", "WingWrist_L", "WingWrist_R"],
    overlap_ok=[("Shoulder_F_L", 2, None), ("Shoulder_F_R", 2, None), ("Thigh_H_L", 2, None), ("Thigh_H_R", 2, None),
                ("WingElbow_L", 1, None), ("WingElbow_R", 1, None)],
    reach_chains=[("hind L", ("Thigh_H_L", "Knee_H_L", "Foot_H_L")), ("hind R", ("Thigh_H_R", "Knee_H_R", "Foot_H_R")),
                  ("fore L", ("Shoulder_F_L", "Elbow_F_L", "Foot_F_L")), ("fore R", ("Shoulder_F_R", "Elbow_F_R", "Foot_F_R"))],
    outward_joints=["Shoulder_F_L", "Shoulder_F_R", "Thigh_H_L", "Thigh_H_R"],
    mirror_pairs=[("Shoulder_F_L", "Shoulder_F_R"), ("Elbow_F_L", "Elbow_F_R"), ("Thigh_H_L", "Thigh_H_R"), ("Knee_H_L", "Knee_H_R"),
                  ("WingRoot_L", "WingRoot_R")],
    report_joints=["Hips", "Spine", "Neck1", "Neck2", "Neck3", "Head", "Jaw", "Tail1", "Tail3", "Tail6", "Shoulder_F_L", "Elbow_F_L", "Foot_F_L",
                   "Shoulder_F_R", "Elbow_F_R", "Foot_F_R", "Thigh_H_L", "Knee_H_L", "Foot_H_L", "Thigh_H_R", "Knee_H_R", "Foot_H_R"],
    lean_joints=("Hips", "Spine", "Neck1", "Neck3", "Head"),
    gif_views=((14, 35), (8, 90)),
)
