"""Knight character file (plate armor, full helm, visor, blue plume): build() + pose(t) + SPEC.
Run:  python3 run_pipeline.py characters/knight.py OUT
Written for the engine by porting the blind-test agent's knight; its design decisions are kept."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from model_lib import Node, T, ellipsoid, frustum, cone, box, settle
from rig_lib import smoothbump

# ------------------------------------------------------------------ materials
MATS = {
    "steel":     ((0.66, 0.69, 0.74, 1), 0.35, 0.9),
    "steel_dark":((0.45, 0.48, 0.55, 1), 0.4, 0.9),
    "mail":      ((0.30, 0.32, 0.36, 1), 0.6, 0.7),
    "gold":      ((0.85, 0.65, 0.18, 1), 0.35, 0.9),
    "leather":   ((0.30, 0.18, 0.09, 1), 0.9, 0.0),
    "plume":     ((0.08, 0.27, 0.95, 1), 0.8, 0.0),
    "visor_dark":((0.02, 0.02, 0.03, 1), 0.5, 0.0),
}

# Body volumes (joint, centre, radii in that joint's local frame): the SINGLE source of truth,
# used by build() to make the torso meshes and by pose_check.py for penetration tests.
BODY_VOLUMES = [("Hips", (0, 0, 0), (0.17, 0.11, 0.13)),
                ("Spine", (0, 0.20, 0.0), (0.19, 0.22, 0.14)),
                ("Spine", (0, 0.03, 0.0), (0.16, 0.10, 0.12))]
# number of leading parts of a joint that are armour meant to overlap the body (pauldron plates)
OVERLAP_PARTS = {"Shoulder_": 3}

def build():
    root = Node("Knight_Root")
    hips = root.child(Node("Hips", (0, 1.0, 0), (1, 0, 1)))   # y is re-solved by settle()
    hips.add(T(ellipsoid(*BODY_VOLUMES[0][2], 10, 6), BODY_VOLUMES[0][1]), "mail")
    hips.add(T(frustum(0.175, 0.185, 0.045, 12), (0, 0.04, 0), s=(1, 1, 0.85)), "leather")        # belt
    hips.add(T(box(0.06, 0.06, 0.015), (0, 0.065, 0.16)), "gold", True)                             # buckle
    # faulds / tassets: two overlapping flared lames
    hips.add(T(frustum(0.20, 0.215, 0.10, 12, cap0=False, cap1=False), (0, -0.09, 0), s=(1, 1, 0.88)), "steel")
    hips.add(T(frustum(0.215, 0.23, 0.09, 12, cap0=False, cap1=False), (0, -0.17, 0), s=(1, 1, 0.88)), "steel_dark")
    hips.add(T(box(0.14, 0.17, 0.02), (0, -0.20, 0.17), (-6, 0, 0)), "steel", True)                 # front tasset
    # sword on the left hip (scabbard + cross-guard + grip + pommel), swept back
    sw = (0.245, -0.10, -0.02); sr = (12, 0, 2)
    hips.add(T(box(0.045, 0.62, 0.025), (0, -0.40, 0), (0, 0, 0)), "leather", True)
    hips.parts[-1] = (T(box(0.045, 0.62, 0.025), (sw[0], sw[1] - 0.30, sw[2] - 0.05), sr), "leather", True)
    hips.add(T(box(0.14, 0.02, 0.03), (sw[0], sw[1] + 0.03, sw[2] + 0.0), sr), "gold", True)
    hips.add(T(frustum(0.016, 0.016, 0.13, 6), (sw[0], sw[1] + 0.03, sw[2]), sr), "leather")
    hips.add(T(ellipsoid(0.03, 0.03, 0.03, 8, 6), (sw[0], sw[1] + 0.175, sw[2] + 0.03), sr), "gold")

    spine = hips.child(Node("Spine", (0, 0.10, 0), (3, 0, 0)))
    spine.add(T(ellipsoid(*BODY_VOLUMES[2][2], 10, 6), BODY_VOLUMES[2][1]), "mail")
    for i, y in enumerate((-0.03, 0.03, 0.09)):                                                      # waist lames
        spine.add(T(frustum(0.175 - 0.005 * i, 0.185 - 0.005 * i, 0.07, 12, cap0=False, cap1=False), (0, y, 0), s=(1, 1, 0.8)), "steel_dark" if i % 2 else "steel")
    spine.add(T(ellipsoid(0.21, 0.23, 0.15, 12, 8), (0, 0.205, 0.015)), "steel")                      # breastplate (front-heavy)
    spine.add(T(ellipsoid(0.20, 0.22, 0.12, 12, 8), (0, 0.205, -0.04)), "steel_dark")                 # backplate
    spine.add(T(box(0.025, 0.30, 0.03), (0, 0.20, 0.168), (0, 0, 0)), "gold", True)                   # central ridge
    spine.add(T(frustum(0.215, 0.20, 0.03, 12, cap0=False, cap1=False), (0, 0.37, 0), s=(1, 1, 0.7)), "gold")  # collar trim

    neck = spine.child(Node("Neck", (0, 0.40, 0.0), (-2, 0, 0)))
    neck.add(T(frustum(0.095, 0.08, 0.08, 10), (0, -0.02, 0)), "steel_dark")                          # gorget
    neck.add(T(frustum(0.10, 0.095, 0.03, 10, cap0=False, cap1=False), (0, -0.02, 0)), "gold")
    head = neck.child(Node("Head", (0, 0.07, 0.0), (1, 0, 0)))
    head.add(T(ellipsoid(0.125, 0.15, 0.14, 14, 10), (0, 0.13, 0)), "steel")                          # helm skull
    head.add(T(frustum(0.115, 0.12, 0.09, 12), (0, 0.0, 0), s=(1, 1, 1.05)), "steel")                 # lower helm / bevor
    head.add(T(box(0.16, 0.12, 0.07), (0, 0.10, 0.115)), "steel_dark", True)                          # visor plate
    head.add(T(box(0.14, 0.024, 0.012), (0, 0.125, 0.153)), "visor_dark", True)                       # eye slit
    for dx in (-0.045, -0.015, 0.015, 0.045):                                                          # breaths
        head.add(T(box(0.008, 0.045, 0.012), (dx, 0.055, 0.153)), "visor_dark", True)
    head.add(T(box(0.17, 0.014, 0.014), (0, 0.168, 0.15)), "gold", True)                              # brow band
    head.add(T(box(0.03, 0.045, 0.26), (0, 0.285, -0.01)), "gold", True)                              # crest ridge
    plume = head.child(Node("Plume", (0, 0.30, -0.02), (0, 0, 0)))
    plume.add(T(frustum(0.035, 0.025, 0.05, 8), (0, -0.01, 0)), "gold")                               # plume holder
    for (y, z, ry, rz, rx) in ((0.06, -0.02, 0.06, 0.06, 0.035), (0.10, -0.07, 0.07, 0.07, 0.04), (0.10, -0.14, 0.07, 0.07, 0.04),
                               (0.07, -0.20, 0.065, 0.06, 0.035), (0.02, -0.24, 0.05, 0.05, 0.03)):
        plume.add(T(ellipsoid(rx, ry, rz, 8, 6), (0, y, z)), "plume")

    # arms: pauldron (3 lames, overlap-by-design: first 3 parts), rerebrace, couter, vambrace, gauntlet
    for s, side in ((1, "L"), (-1, "R")):
        sh = spine.child(Node(f"Shoulder_{side}", (s * 0.255, 0.35, 0.0),
                              ((-8, 0, 10) if side == "L" else (-12, 0, -12))))
        sh.add(T(ellipsoid(0.11, 0.085, 0.115, 10, 6), (s * 0.03, 0.02, 0)), "steel")
        sh.add(T(ellipsoid(0.115, 0.07, 0.12, 10, 6), (s * 0.04, -0.04, 0)), "steel_dark")
        sh.add(T(ellipsoid(0.115, 0.06, 0.12, 10, 6), (s * 0.045, -0.09, 0)), "steel")
        sh.add(T(frustum(0.040, 0.050, 0.28, 8), (0, -0.28, 0)), "steel_dark")
        el = sh.child(Node(f"Elbow_{side}", (0, -0.28, 0), ((-18, 0, 0) if side == "L" else (-42, 0, 0))))
        el.add(T(ellipsoid(0.055, 0.055, 0.055, 8, 6)), "steel")
        el.add(T(cone(0.02, 0.05, 6), (0, 0.0, -0.05), (-90, 0, 0)), "steel")                        # couter spike
        el.add(T(frustum(0.040, 0.052, 0.27, 8), (0, -0.27, 0)), "steel")
        hd = el.child(Node(f"Hand_{side}", (0, -0.27, 0), (0, 0, 0)))
        hd.add(T(frustum(0.05, 0.048, 0.05, 8, cap0=False, cap1=False), (0, -0.04, 0)), "gold")      # cuff
        hd.add(T(box(0.075, 0.09, 0.045), (0, -0.09, 0.0)), "steel_dark", True)                       # gauntlet back
        hd.add(T(ellipsoid(0.04, 0.035, 0.03, 8, 6), (0, -0.145, 0.01)), "steel")                    # knuckles
        hd.add(T(box(0.02, 0.05, 0.02), (s * -0.045, -0.09, 0.015), (0, 0, s * 20)), "steel", True)  # thumb

    # legs: cuisse, poleyn (knee cop), greave, sabaton
    for s, side in ((1, "L"), (-1, "R")):
        th = hips.child(Node(f"Thigh_{side}", (s * 0.105, -0.07, 0.0), ((-12, 0, 3) if side == "L" else (-26, 4, -4))))
        th.add(T(ellipsoid(0.07, 0.07, 0.07, 8, 6)), "mail")
        th.add(T(frustum(0.058, 0.075, 0.44, 10), (0, -0.44, 0)), "steel")                           # cuisse
        kn = th.child(Node(f"Knee_{side}", (0, -0.44, 0.0), ((36, 0, 0) if side == "L" else (36, 0, 0))))
        kn.add(T(ellipsoid(0.065, 0.065, 0.07, 8, 6), (0, 0, 0.012)), "steel_dark")                  # poleyn
        kn.add(T(cone(0.025, 0.05, 6), (0, 0, 0.07), (90, 0, 0)), "gold")                            # knee spike
        kn.add(T(frustum(0.046, 0.062, 0.42, 10), (0, -0.42, 0)), "steel")                           # greave
        kn.add(T(frustum(0.05, 0.05, 0.035, 10, cap0=False, cap1=False), (0, -0.33, 0)), "gold")
        ft = kn.child(Node(f"Foot_{side}", (0, -0.42, 0.0), (0, 0, 0)))   # orientation solved by settle()
        ft.add(T(ellipsoid(0.06, 0.05, 0.12, 10, 6), (0, -0.05, 0.05)), "steel_dark")                # sabaton
        ft.add(T(cone(0.045, 0.1, 8, sx=1.0, sz=0.8), (0, -0.055, 0.16), (90, 0, 0)), "steel")       # pointed toe
        ft.add(T(box(0.1, 0.02, 0.2), (0, -0.095, 0.05)), "leather", True)                           # sole
    settle(root, SPEC)
    return root


def pose(t):
    """Return {joint: (drx, dry, drz)} degrees and hips translation offset for time t.
    Knight idle: slow breathing in the chest, subtle weight shift, head scans, plume sways."""
    ph = 2 * math.pi * t / SPEC["loop_seconds"]
    s, c = math.sin, math.cos
    breath = s(ph)
    o = {}
    o["Hips"] = (0.6 * s(2 * ph), 1.5 * c(ph), 1.5 * s(ph))
    o["Spine"] = (1.2 * breath, -1.0 * c(ph), -1.2 * s(ph) + 0.6 * s(ph + 1.0))
    o["Neck"] = (-0.8 * breath, 3 * s(ph - 0.4), 0)
    o["Head"] = (1.5 * s(2 * ph + 0.3), 7 * s(ph - 0.8), 1.5 * s(ph + 0.8))
    o["Shoulder_L"] = (1.5 * s(ph + 0.5), 0, 1.5 * breath)
    o["Shoulder_R"] = (-1.5 * s(ph + 0.9), 0, -1.5 * breath)
    o["Elbow_L"] = (3 * s(ph + 0.9), 0, 0)
    o["Elbow_R"] = (2.5 * s(2 * ph + 0.4), 0, 0)
    o["Hand_L"] = (3 * s(ph + 1.4), 0, 3 * s(ph))
    o["Hand_R"] = (3 * s(2 * ph + 1.2), 2 * s(ph), 4 * s(ph + 0.7))
    # plume: lags the head (sway + bob), a soft gust bump near the middle of the loop
    g = smoothbump(t, 1.5, 0.25)
    o["Plume"] = (-5 * s(ph - 1.2) - 6 * g, 3 * s(ph - 0.6), 4 * s(ph + 0.5))
    # legs are NOT keyed by hand: the IK in apply_pose() keeps both feet planted while the hips move
    hips_off = (0.008 * s(ph), 0.006 * s(2 * ph + 0.6), 0.003 * s(ph + 0.8))
    return o, hips_off

SPEC = dict(
    name="knight",
    materials=MATS,
    pelvis="Hips",
    loop_seconds=2.4, fps_keys=30,
    contacts=[dict(chain=("Thigh_L", "Knee_L", "Foot_L")), dict(chain=("Thigh_R", "Knee_R", "Foot_R"))],
    toe_out_deg=12,
    body_volumes=BODY_VOLUMES,
    limbs=["Shoulder_L", "Shoulder_R", "Elbow_L", "Elbow_R", "Hand_L", "Hand_R", "Thigh_L", "Thigh_R", "Knee_L", "Knee_R"],
    overlap_ok=[("Shoulder_L", 3, None), ("Shoulder_R", 3, None),      # three pauldron lames overlap the torso by design
                ("Thigh_L", None, "Hips"), ("Thigh_R", None, "Hips")],
    reach_chains=[("leg L", ("Thigh_L", "Knee_L", "Foot_L")), ("arm L", ("Shoulder_L", "Elbow_L", "Hand_L")),
                  ("leg R", ("Thigh_R", "Knee_R", "Foot_R")), ("arm R", ("Shoulder_R", "Elbow_R", "Hand_R"))],
    outward_joints=["Shoulder_L", "Thigh_L", "Shoulder_R", "Thigh_R"],
    mirror_pairs=[("Shoulder_L", "Shoulder_R"), ("Elbow_L", "Elbow_R"), ("Hand_L", "Hand_R"),
                  ("Thigh_L", "Thigh_R"), ("Knee_L", "Knee_R"), ("Foot_L", "Foot_R")],
    report_joints=["Hips", "Spine", "Neck", "Head", "Plume", "Thigh_L", "Knee_L", "Foot_L", "Thigh_R", "Knee_R", "Foot_R",
                   "Shoulder_L", "Elbow_L", "Shoulder_R", "Elbow_R"],
    lean_joints=("Hips", "Spine", "Head"),
    gif_views=((14, 35), (14, 105)),
)
