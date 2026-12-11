"""SNOWMAN: three snow spheres (Base, Torso, Head), coal eyes/mouth/buttons, carrot nose, top hat + scarf, two stick arms with twig fingers.
No legs, no ground-contact chains (SPEC contacts = []).  The Base sphere's lowest point is y=0 (settle() grounds it).
build(), pose(t) (idle: rotations only, so the exported GLB idle is exact), SPEC.
Squash/stretch: each sphere's meshes sit on a leaf joint (BaseSq, TorsoSq, HeadSq) whose scale the clip sets (clips/snowman_hop_wave.py)."""
import math, os, sys
REF = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.abspath(REF))
import numpy as np
from model_lib import Node, T, ellipsoid, frustum, cone, box, settle

MATS = {
    "snow":   ((0.88, 0.92, 0.98, 1), 0.9, 0.0),
    "coal":   ((0.07, 0.07, 0.09, 1), 0.8, 0.0),
    "carrot": ((0.97, 0.50, 0.08, 1), 0.6, 0.0),
    "scarf":  ((0.85, 0.10, 0.12, 1), 0.9, 0.0),
    "scarf2": ((0.10, 0.55, 0.25, 1), 0.9, 0.0),
    "hat":    ((0.10, 0.10, 0.14, 1), 0.5, 0.0),
    "wood":   ((0.42, 0.27, 0.13, 1), 0.9, 0.0),
}
# sphere geometry, single source of truth.  (joint, centre in joint frame, radii)
R_B, R_T, R_H = 0.36, 0.27, 0.20
C_B, C_T, C_H = (0, 0, 0), (0, 0.20, 0), (0, 0.30, 0)
BODY_VOLUMES = [("Base", C_B, (R_B,) * 3), ("Torso", C_T, (R_T,) * 3), ("Head", C_H, (R_H,) * 3)]
D_BT, D_TH = 0.50, 0.40           # centre-to-centre distances base->torso, torso->head (rest)
NU, NV = 26, 14


def sphere(r, c):
    return T(ellipsoid(r, r, r, NU, NV), c)


def on_sphere(c, r, yaw, el):
    """point on a sphere of radius r about c; yaw about +Y from +Z (toward +X positive), elevation el (deg)"""
    y, e = math.radians(yaw), math.radians(el)
    return (c[0] + r * math.sin(y) * math.cos(e), c[1] + r * math.sin(e), c[2] + r * math.cos(y) * math.cos(e))


def twig(r0, r1, L, pos=(0, 0, 0), rz=0.0, rx=0.0):
    """twig hanging along -Y from `pos`, rotated about `pos` by rz/rx (distal radius first)"""
    m = T(frustum(r0, r1, L, 6), (0, -L, 0))
    return T(T(m, (0, 0, 0), r=(rx, 0, rz)), pos)


def build():
    root = Node("Root")
    base = root.child(Node("Base", (0, R_B, 0)))                     # y re-solved by settle()
    base.add(sphere(R_B, C_B), "snow")
    torso = base.child(Node("Torso", (0, D_BT - C_T[1], 0), (0, 0, 0)))
    torso.add(sphere(R_T, C_T), "snow")
    for i, el in enumerate((24, -2, -28)):                           # coal buttons down the front
        p = on_sphere(C_T, R_T - 0.004, 0, el)
        torso.add(T(ellipsoid(0.03, 0.03, 0.016, 10, 6), p, r=(-el, 0, 0)), "coal")
    # scarf ring in the neck groove between torso and head (groove at ~0.24 above torso centre)
    torso.add(T(frustum(0.150, 0.186, 0.04, 20), (0, 0.405, 0)), "scarf")
    torso.add(T(frustum(0.186, 0.150, 0.04, 20), (0, 0.445, 0)), "scarf")
    tail = torso.child(Node("ScarfTail", (0.10, 0.43, 0.18), (-36, 0, 0)))
    tail.add(T(box(0.075, 0.25, 0.014), (0, -0.125, 0)), "scarf", True)
    tail.add(T(box(0.077, 0.03, 0.016), (0, -0.19, 0)), "scarf2", True)
    tail.add(T(box(0.077, 0.03, 0.016), (0, -0.115, 0)), "scarf2", True)
    head = torso.child(Node("Head", (0, D_TH + C_T[1] - C_H[1], 0), (0, 0, 0)))
    head.add(sphere(R_H, C_H), "snow")
    for s in (1, -1):                                                # coal eyes
        p = on_sphere(C_H, R_H - 0.006, s * 24, 12)
        head.add(T(ellipsoid(0.034, 0.038, 0.022, 10, 6), p, r=(-12, s * 24, 0)), "coal")
    for yaw in (-32, -16, 0, 16, 32):                                # coal smile
        el = -24 + 0.011 * yaw * yaw / 8 * 1.0
        p = on_sphere(C_H, R_H - 0.004, yaw, el)
        head.add(T(ellipsoid(0.017, 0.017, 0.011, 8, 5), p), "coal")
    nose_base = on_sphere(C_H, R_H - 0.02, 0, -2)
    head.add(T(cone(0.034, 0.17, 10), nose_base, r=(82, 0, 0)), "carrot")   # +Y cone tip -> +Z, drooping slightly
    hat = head.child(Node("Hat", (0, C_H[1] + 0.15, 0), (0, 0, 6)))
    hat.add(T(frustum(0.215, 0.215, 0.025, 22), (0, 0, 0)), "hat")
    hat.add(T(frustum(0.125, 0.118, 0.24, 20), (0, 0.025, 0)), "hat")
    hat.add(T(frustum(0.1265, 0.1265, 0.045, 20), (0, 0.03, 0)), "scarf")
    for s, side in ((1, "L"), (-1, "R")):
        sh = torso.child(Node(f"Shoulder_{side}", (s * 0.25, 0.27, 0), (0, 0, s * 100)))   # +Rz swings a hanging limb toward +X
        sh.add(T(frustum(0.012, 0.020, 0.30, 7), (0, -0.30, 0)), "wood")
        sh.add(twig(0.004, 0.008, 0.10, (0, -0.15, 0), rz=s * -55), "wood")                # a side branch on the upper arm
        el = sh.child(Node(f"Elbow_{side}", (0, -0.30, 0), (0, 0, s * 14)))
        el.add(T(frustum(0.009, 0.014, 0.22, 7), (0, -0.22, 0)), "wood")
        hd = el.child(Node(f"Hand_{side}", (0, -0.22, 0), (0, 0, 0)))
        for ang in (-38, -8, 24, 52):                                                       # twig fingers, fanned
            hd.add(twig(0.003, 0.0065, 0.085 - 0.01 * (abs(ang) > 30), (0, 0, 0), rz=ang, rx=(ang % 7) - 3), "wood")
    # squash/stretch: move each sphere's parts onto a LEAF joint ("BaseSq"...) whose origin is the sphere centre, so scaling it (about the centre) squashes only that sphere's meshes
    for nd, c in ((base, C_B), (torso, C_T), (head, C_H)):
        leaf = nd.child(Node(nd.name + "Sq", c)); cc = np.array(c, float)
        for m, mat, fl in nd.parts: leaf.add(T(m, tuple(-cc)), mat, fl)
        nd.parts = []
    settle(root, SPEC)
    return root


def pose(t):
    """idle: rotations only (the exporter writes translation for the pelvis only). Base is a sphere on the ground: never moved."""
    ph = 2 * math.pi * t / SPEC["loop_seconds"]; s, c = math.sin, math.cos
    o = {"Torso": (1.2 * s(ph), 1.5 * s(ph + 0.4), 1.8 * s(ph + 1.1)),
         "Head": (2.5 * s(2 * ph + 0.9), 9 * s(ph - 0.6), 3.0 * s(ph + 2.0)),
         "Hat": (2.0 * s(2 * ph + 1.9), 0, 2.5 * s(ph + 2.6)),
         "ScarfTail": (-3.5 - 3.5 * s(2 * ph + 0.5), 0, 4 * s(ph + 1.0)),
         "Shoulder_L": (4 * s(ph + 0.5), 0, 3 * s(ph + 1.4)), "Shoulder_R": (-4 * s(ph + 1.9), 0, -2.5 * s(2 * ph + 0.3)),
         "Elbow_L": (0, 0, 4 * s(2 * ph + 0.9)), "Elbow_R": (0, 0, -5 * s(ph + 0.2)),
         "Hand_L": (3 * s(2 * ph + 2.0), 0, 6 * s(ph + 0.7)), "Hand_R": (-3 * s(ph + 1.0), 0, -7 * s(2 * ph + 0.1))}
    return o, (0.0, 0.0, 0.0)


SPEC = dict(
    name="snowman", materials=MATS, pelvis="Base", loop_seconds=3.2, fps_keys=30,
    contacts=[],                                   # no legs: settle() only grounds the lowest vertex; IK skipped
    body_volumes=BODY_VOLUMES,
    limbs=["Shoulder_L", "Shoulder_R", "Elbow_L", "Elbow_R", "Hand_L", "Hand_R", "ScarfTail"],
    overlap_ok=[("Shoulder_L", 1, None), ("Shoulder_R", 1, None)],
    reach_chains=[("arm L", ("Shoulder_L", "Elbow_L", "Hand_L")), ("arm R", ("Shoulder_R", "Elbow_R", "Hand_R"))],
    outward_joints=["Shoulder_L", "Shoulder_R"],
    mirror_pairs=[("Shoulder_L", "Shoulder_R"), ("Elbow_L", "Elbow_R")],
    report_joints=["Base", "Torso", "Head", "Hat", "ScarfTail", "Shoulder_L", "Shoulder_R", "Elbow_L", "Elbow_R"],
    lean_joints=("Base", "Torso", "Head"),
    gif_views=((14, 35), (14, 105)),
)
