"""Goblin character file: build() + pose(t) + SPEC. The engine (model_lib / rig_lib / check_lib) is
character-agnostic; everything that is about THIS creature lives here.
Run:  python3 run_pipeline.py characters/goblin.py OUT"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from model_lib import Node, T, ellipsoid, frustum, cone, box, settle
from rig_lib import smoothbump

MATS = {
    "skin":      ((0.38, 0.56, 0.20, 1), 0.85, 0.0),
    "skin_dark": ((0.28, 0.42, 0.15, 1), 0.85, 0.0),
    "cloth":     ((0.42, 0.27, 0.14, 1), 0.95, 0.0),
    "leather":   ((0.22, 0.14, 0.08, 1), 0.9, 0.0),
    "metal":     ((0.62, 0.64, 0.68, 1), 0.35, 0.9),
    "bone":      ((0.90, 0.86, 0.72, 1), 0.7, 0.0),
    "eye":       ((0.95, 0.80, 0.10, 1), 0.3, 0.0),
    "pupil":     ((0.02, 0.02, 0.02, 1), 0.3, 0.0),
    "mouth":     ((0.35, 0.08, 0.08, 1), 0.8, 0.0),
}

# Body volumes (joint, centre, radii in that joint's local frame): the SINGLE source of truth,
# used by build() to make the torso meshes and by pose_check.py for penetration tests.
BODY_VOLUMES = [("Hips", (0, 0, 0), (0.17, 0.11, 0.13)),
                ("Spine", (0, 0.15, 0.03), (0.19, 0.21, 0.17)),
                ("Spine", (0, 0.04, 0.07), (0.20, 0.10, 0.13))]

def build():
    root = Node("Goblin_Root")
    hips = root.child(Node("Hips", (0, 0.50, 0), (8, 0, 3)))   # y is re-solved by settle()
    hips.add(T(ellipsoid(*BODY_VOLUMES[0][2]), BODY_VOLUMES[0][1]), "cloth")
    # loincloth + belt
    hips.add(T(frustum(0.175, 0.19, 0.04, 12), (0, 0.05, 0), s=(1, 1, 0.85)), "leather")
    hips.add(T(box(0.07, 0.07, 0.01), (0, 0.07, 0.15)), "metal", True)
    hips.add(T(box(0.19, 0.25, 0.02), (0, -0.115, 0.185), (-40, 0, 0)), "cloth", True)    # front flap
    hips.add(T(box(0.17, 0.22, 0.02), (0, -0.10, -0.115), (-10, 0, 0)), "cloth", True)     # back flap

    spine = hips.child(Node("Spine", (0, 0.08, 0), (18, 0, -4)))         # hunched, counter-tilted vs pelvis
    spine.add(T(ellipsoid(*BODY_VOLUMES[1][2]), BODY_VOLUMES[1][1]), "skin")   # pot belly / chest
    spine.add(T(ellipsoid(*BODY_VOLUMES[2][2]), BODY_VOLUMES[2][1]), "skin")
    # ragged vest
    spine.add(T(frustum(0.2, 0.17, 0.2, 12, cap0=False, cap1=False), (0, 0.06, 0.03), s=(1, 1, 0.85)), "leather")
    # shoulder spikes / ridge on back
    for i, (y, h) in enumerate([(0.30, 0.07), (0.20, 0.06), (0.10, 0.05)]):
        spine.add(T(cone(0.025, h, 6), (0, y, -0.15), (-100 - 8 * i, 0, 0)), "skin_dark")

    neck = spine.child(Node("Neck", (0, 0.34, 0.03), (-14, 0, 0)))
    neck.add(T(frustum(0.06, 0.05, 0.07, 8), (0, 0, 0)), "skin")
    head = neck.child(Node("Head", (0, 0.07, 0.03), (2, 0, 0)))
    head.add(T(ellipsoid(0.15, 0.13, 0.15, 14, 10), (0, 0.10, 0)), "skin")                # cranium
    head.add(T(ellipsoid(0.11, 0.07, 0.11, 12, 8), (0, 0.02, 0.05)), "skin")              # jaw / cheeks
    head.add(T(ellipsoid(0.04, 0.035, 0.05, 8, 6), (0, 0.065, 0.16)), "skin")             # nose bulb
    head.add(T(cone(0.035, 0.09, 8), (0, 0.075, 0.14), (90, 0, 0)), "skin")               # hooked nose
    # brow ridge
    head.add(T(box(0.26, 0.03, 0.05), (0, 0.155, 0.115), (-10, 0, 0)), "skin_dark", True)
    # mouth + tusks
    head.add(T(box(0.12, 0.018, 0.04), (0, -0.015, 0.145), (-4, 0, 0)), "mouth", True)
    for s in (-1, 1):
        head.add(T(cone(0.014, 0.065, 6), (s * 0.04, -0.012, 0.15), (-12, 0, s * -8)), "bone")
    # eyes
    for s in (-1, 1):
        head.add(T(ellipsoid(0.035, 0.03, 0.03, 8, 6), (s * 0.065, 0.12, 0.125)), "eye")
        head.add(T(ellipsoid(0.012, 0.018, 0.012, 6, 4), (s * 0.068, 0.12, 0.152)), "pupil")
    # big pointy ears (swept out and slightly back)
    for s in (-1, 1):
        ear = Node("Ear_" + ("L" if s > 0 else "R"), (s * 0.14, 0.12, -0.01), (0, 0, 0))
        ear.add(T(cone(0.06, 0.26, 8, sz=0.35), (0, 0, 0), (0, 0, -s * 78)), "skin")
        ear.add(T(cone(0.04, 0.2, 8, sz=0.15), (s * 0.01, 0, 0.012), (0, 0, -s * 78)), "skin_dark")
        head.child(ear)
    # wispy tuft of hair
    head.add(T(cone(0.03, 0.09, 6), (0, 0.22, -0.02), (-20, 0, 0)), "leather")

    # arms
    for s, side in ((1, "L"), (-1, "R")):
        sh = spine.child(Node(f"Shoulder_{side}", (s * 0.22, 0.28, 0.0), (-40 if side == "R" else -30, 0, s * (13 if side == "R" else 17))))
        sh.add(T(ellipsoid(0.065, 0.065, 0.065), (0, 0, 0)), "skin")
        sh.add(T(frustum(0.032, 0.046, 0.22, 8), (0, -0.22, 0)), "skin")
        el = sh.child(Node(f"Elbow_{side}", (0, -0.22, 0), (-80 if side == "R" else -56, 0, 0)))
        el.add(T(ellipsoid(0.04, 0.04, 0.04, 8, 6)), "skin")
        el.add(T(frustum(0.026, 0.036, 0.2, 8), (0, -0.2, 0)), "skin")
        wr = el.child(Node(f"Hand_{side}", (0, -0.2, 0), (0, 0, 0)))
        wr.add(T(ellipsoid(0.04, 0.05, 0.025, 8, 6), (0, -0.03, 0)), "skin")
        for k, dx in enumerate((-0.022, 0, 0.022)):                                       # claws
            wr.add(T(cone(0.01, 0.05, 5), (dx, -0.075, 0.005), (180, 0, 0)), "bone")
        wr.add(T(cone(0.011, 0.045, 5), (s * -0.04, -0.045, 0.012), (160, 0, s * 35)), "bone")  # thumb claw
        if side == "R":                                                                    # dagger
            wr.add(T(frustum(0.014, 0.014, 0.1, 6), (0, -0.09, 0.0)), "leather")
            wr.add(T(box(0.11, 0.015, 0.03), (0, -0.095, 0.0)), "metal", True)
            wr.add(T(box(0.035, 0.26, 0.01), (0, -0.095, 0.0)), "metal", True)
            wr.parts[-1] = (T(box(0.035, 0.26, 0.01), (0, -0.25, 0.0)), "metal", True)
            wr.add(T(cone(0.0175, 0.07, 4, sz=0.3), (0, -0.38, 0.0), (180, 45, 0)), "metal")
            wr.rot = (-18, 0, 0)

    # legs
    for s, side in ((1, "L"), (-1, "R")):
        th = hips.child(Node(f"Thigh_{side}", (s * 0.11, -0.06, 0.0), (-33 if side == "L" else -46, 0, s * 8)))
        th.add(T(frustum(0.044, 0.066, 0.24, 8), (0, -0.24, 0)), "skin")
        th.add(T(ellipsoid(0.065, 0.07, 0.07, 8, 6), (0, 0, 0)), "skin")
        kn = th.child(Node(f"Knee_{side}", (0, -0.24, 0.0), (56 if side == "L" else 76, 0, 0)))
        kn.add(T(ellipsoid(0.048, 0.048, 0.048, 8, 6)), "skin")
        kn.add(T(frustum(0.033, 0.046, 0.2, 8), (0, -0.2, 0)), "skin")
        # wrapped boot cuff
        kn.add(T(frustum(0.05, 0.05, 0.07, 8, cap0=False, cap1=False), (0, -0.19, 0)), "leather")
        ft = kn.child(Node(f"Foot_{side}", (0, -0.2, 0.0), (0, 0, 0)))   # orientation solved by settle()
        ft.add(T(ellipsoid(0.055, 0.04, 0.11, 8, 6), (0, -0.015, 0.045)), "skin")
        for dx in (-0.028, 0, 0.028):
            ft.add(T(ellipsoid(0.017, 0.016, 0.03, 6, 4), (dx, -0.03, 0.135)), "skin")
            ft.add(T(cone(0.008, 0.03, 4), (dx, -0.03, 0.165), (90, 0, 0)), "bone")
    settle(root, SPEC)
    return root

def pose(t):
    """Return {joint: (drx, dry, drz) degrees} and hips translation offset for time t."""
    ph = 2 * math.pi * t / SPEC["loop_seconds"]
    s, c = math.sin, math.cos
    breath = s(ph)
    o = {}
    o["Hips"] = (1.0 * s(2 * ph), 2.5 * c(ph), 2.5 * s(ph))
    o["Spine"] = (2.2 * breath, -1.5 * c(ph), -2.0 * s(ph) + 1.0 * s(ph + 1.0))   # counter-sways the pelvis
    o["Neck"] = (-1.5 * breath, 4 * s(ph - 0.4), 0)
    o["Head"] = (2.5 * s(2 * ph + 0.3), 9 * s(ph - 0.8), 3 * s(ph + 0.8))
    # arms: chest rise lifts shoulders slightly; fingers/dagger fidget
    o["Shoulder_L"] = (3 * s(ph + 0.5), 0, 2.0 * breath)
    o["Shoulder_R"] = (-3 * s(ph + 0.9), 0, -2.0 * breath)
    o["Elbow_L"] = (5 * s(ph + 0.9), 0, 0)
    o["Elbow_R"] = (4 * s(2 * ph + 0.4), 0, 0)
    o["Hand_L"] = (4 * s(ph + 1.4), 0, 6 * s(ph))
    o["Hand_R"] = (6 * s(2 * ph + 1.2), 4 * s(ph), 8 * s(ph + 0.7))
    # ears: constant gentle sway + a quick flick each loop (L then R)
    fl = smoothbump(t, 1.45, 0.10); fr = smoothbump(t, 1.62, 0.10)
    o["Ear_L"] = (0, -4 * s(ph + 1) - 16 * fl, 3 * s(ph + 2) + 10 * fl)
    o["Ear_R"] = (0, 4 * s(ph + 1.3) + 16 * fr, -3 * s(ph + 2.3) - 10 * fr)
    # legs are NOT keyed by hand: the IK in apply_pose() keeps both feet planted while the hips move
    hips_off = (0.012 * s(ph), 0.011 * s(2 * ph + 0.6), 0.004 * s(ph + 0.8))   # weight shift + breathing bob
    return o, hips_off

SPEC = dict(
    name="goblin",
    materials=MATS,
    pelvis="Hips",                       # carries the whole body; keyed translation + grounding
    loop_seconds=2.4, fps_keys=30,
    contacts=[dict(chain=("Thigh_L", "Knee_L", "Foot_L")),     # first = reference leg
              dict(chain=("Thigh_R", "Knee_R", "Foot_R"))],    # its knee is solved to level the feet
    toe_out_deg=12,
    body_volumes=BODY_VOLUMES,
    limbs=["Shoulder_L", "Shoulder_R", "Elbow_L", "Elbow_R", "Hand_L", "Hand_R", "Thigh_L", "Thigh_R", "Knee_L", "Knee_R"],
    overlap_ok=[("Shoulder_L", 1, None), ("Shoulder_R", 1, None),      # shoulder ball overlaps by design
                ("Thigh_L", None, "Hips"), ("Thigh_R", None, "Hips")], # thigh root sits inside the pelvis by design
    reach_chains=[("leg L", ("Thigh_L", "Knee_L", "Foot_L")), ("arm L", ("Shoulder_L", "Elbow_L", "Hand_L")),
                  ("leg R", ("Thigh_R", "Knee_R", "Foot_R")), ("arm R", ("Shoulder_R", "Elbow_R", "Hand_R"))],
    outward_joints=["Shoulder_L", "Thigh_L", "Shoulder_R", "Thigh_R"],
    mirror_pairs=[("Shoulder_L", "Shoulder_R"), ("Elbow_L", "Elbow_R"), ("Hand_L", "Hand_R"),
                  ("Thigh_L", "Thigh_R"), ("Knee_L", "Knee_R"), ("Foot_L", "Foot_R")],
    report_joints=["Hips", "Spine", "Neck", "Head", "Thigh_L", "Knee_L", "Foot_L", "Thigh_R", "Knee_R", "Foot_R",
                   "Shoulder_L", "Elbow_L", "Shoulder_R", "Elbow_R"],
    lean_joints=("Hips", "Spine", "Head"),
    balance_skip_mats=("metal",),
    gif_views=((14, 35), (14, 105)),
)
