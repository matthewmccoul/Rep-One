"""TEMPLATE character file. Copy to characters/<your_creature>.py and replace the body of build(), pose() and SPEC.
As shipped it builds a tiny block biped so you can see the whole pipeline run first:

    python3 run_pipeline.py characters/_template.py OUT          # model, check, rig, gif, verify

A character file = three things the engine needs and nothing else:
    build()   -> root Node (a joint tree; each joint carries mesh parts), ends with settle(root, SPEC)
    pose(t)   -> ({joint_name: (drx, dry, drz) degrees}, (dx, dy, dz) pelvis offset)   for 0 <= t < loop_seconds
    SPEC      -> dict of facts about THIS creature (below). Everything optional is marked.
REQUIRED in SPEC: name, materials, pelvis (the joint that carries the body). Everything else may be empty or absent: contacts, limbs, body_volumes, overlap_ok, hooks.
pose(t) may be omitted if SPEC['hooks']['apply_pose'] is given (an idle that uses joint scale needs that hook).

If your creature does not fit (not 3-joint legs, no ground contacts, flies...): you do NOT have to fight the engine.
  - leave "contacts" empty (settle() then only grounds the lowest vertex; IK is skipped), or
  - give a function in SPEC["hooks"]: "settle" (root, spec), "apply_pose" (joints, base, t, ch), "checks" (ch), or
  - skip an engine file and write your own script: every function in model_lib / rig_lib / check_lib is standalone,
    and the checks in 04_stance.md are a method, not a script.
Conventions: metres, Y-up, character faces +Z, character's LEFT is +X. Euler degrees = Rx*Ry*Rz (Z first).
A frustum is built with its radius r0 at y=0 (the DISTAL end when hung from a joint) and r1 at y=h."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from model_lib import Node, T, ellipsoid, frustum, cone, box, settle
from rig_lib import smoothbump          # smoothbump(t, centre, width): Gaussian accent for flicks / gusts

MATS = {                                # name -> (rgba, roughness, metallic)
    "body": ((0.55, 0.60, 0.70, 1), 0.7, 0.0),
    "trim": ((0.85, 0.65, 0.20, 1), 0.4, 0.8),
}

# Solid masses that limbs must not enter: (joint the volume is attached to, centre in that joint's frame, radii).
# Single source of truth: build() makes the torso meshes FROM these and the penetration check tests against them.
BODY_VOLUMES = [("Hips", (0, 0, 0), (0.15, 0.10, 0.10)),
                ("Spine", (0, 0.15, 0), (0.16, 0.18, 0.11))]


def build():
    root = Node("Root")
    hips = root.child(Node("Hips", (0, 0.9, 0), (3, 0, 0)))              # y is re-solved by settle()
    hips.add(T(ellipsoid(*BODY_VOLUMES[0][2]), BODY_VOLUMES[0][1]), "body")
    spine = hips.child(Node("Spine", (0, 0.08, 0), (5, 0, 0)))
    spine.add(T(ellipsoid(*BODY_VOLUMES[1][2]), BODY_VOLUMES[1][1]), "body")
    head = spine.child(Node("Head", (0, 0.36, 0), (0, 0, 0)))
    head.add(T(ellipsoid(0.10, 0.11, 0.10), (0, 0.10, 0)), "body")
    head.add(T(box(0.12, 0.02, 0.01), (0, 0.11, 0.10)), "trim", True)    # last arg True = flat-shaded
    for s, side in ((1, "L"), (-1, "R")):                                 # s = +1 for the character's left (+X)
        sh = spine.child(Node(f"Shoulder_{side}", (s * 0.20, 0.30, 0), (0, 0, s * 8)))   # +Rz swings a hanging limb toward +X
        sh.add(T(ellipsoid(0.05, 0.05, 0.05)), "body")
        sh.add(T(frustum(0.03, 0.04, 0.24, 8), (0, -0.24, 0)), "body")   # r0 (0.03) is the DISTAL end
        el = sh.child(Node(f"Elbow_{side}", (0, -0.24, 0), (-25, 0, 0)))
        el.add(T(frustum(0.025, 0.032, 0.22, 8), (0, -0.22, 0)), "body")
        hd = el.child(Node(f"Hand_{side}", (0, -0.22, 0), (0, 0, 0)))
        hd.add(T(ellipsoid(0.035, 0.045, 0.02), (0, -0.03, 0)), "trim")
    for s, side in ((1, "L"), (-1, "R")):
        th = hips.child(Node(f"Thigh_{side}", (s * 0.09, -0.05, 0), (-20, 0, s * 4)))
        th.add(T(frustum(0.04, 0.06, 0.42, 8), (0, -0.42, 0)), "body")
        kn = th.child(Node(f"Knee_{side}", (0, -0.42, 0), (35, 0, 0)))
        kn.add(T(frustum(0.03, 0.045, 0.40, 8), (0, -0.40, 0)), "body")
        ft = kn.child(Node(f"Foot_{side}", (0, -0.40, 0), (0, 0, 0)))    # orientation is solved by settle(); +Y must be 'sole normal'
        ft.add(T(box(0.09, 0.05, 0.22), (0, -0.03, 0.06)), "trim", True)
    settle(root, SPEC)
    return root


def pose(t):
    """Idle keys: small periodic offsets on the authored rest angles. Use whole-number multiples of the base
    phase so the loop closes (last key == first). Legs are NOT keyed: IK plants the contacts."""
    ph = 2 * math.pi * t / SPEC["loop_seconds"]; s, c = math.sin, math.cos
    o = {"Hips": (1.0 * s(2 * ph), 2.0 * c(ph), 2.0 * s(ph)),
         "Spine": (2.0 * s(ph), -1.0 * c(ph), -1.5 * s(ph)),
         "Head": (1.5 * s(2 * ph + 0.3), 6 * s(ph - 0.8), 2 * s(ph + 0.8)),
         "Shoulder_L": (3 * s(ph + 0.5), 0, 1.5 * s(ph)), "Shoulder_R": (-3 * s(ph + 0.9), 0, -1.5 * s(ph)),
         "Elbow_L": (4 * s(ph + 0.9), 0, 0), "Elbow_R": (3 * s(2 * ph + 0.4), 0, 0)}
    root_off = (0.010 * s(ph), 0.008 * s(2 * ph + 0.6), 0.003 * s(ph + 0.8))   # weight shift + breathing bob (metres)
    return o, root_off


SPEC = dict(
    name="template",                    # output file stem
    materials=MATS,
    pelvis="Hips",                      # joint carrying the whole body: gets the keyed translation and the grounding
    loop_seconds=2.4, fps_keys=30,      # idle loop length; keys per second in the GLB
    # Ground contacts. Each chain = (hip, mid, end): 3 joints, `end` touches the ground. FIRST one is the reference;
    # settle() bends every other chain's `mid` joint (x-rotation) until its `end` is level with the reference, then
    # flattens each sole. IK then keeps each `end` planted while the pelvis moves. Empty list = no contacts/IK.
    contacts=[dict(chain=("Thigh_L", "Knee_L", "Foot_L")), dict(chain=("Thigh_R", "Knee_R", "Foot_R"))],
    toe_out_deg=12,                     # outward yaw of each sole (optional; default 12). Sign comes from body side.
    # level_max_delta_deg=60,           # (optional) settle() refuses to bend a mid joint further than this from authored
    body_volumes=BODY_VOLUMES,          # check A: limbs must not enter these
    limbs=["Shoulder_L", "Shoulder_R", "Elbow_L", "Elbow_R", "Hand_L", "Hand_R", "Thigh_L", "Thigh_R", "Knee_L", "Knee_R"],
    # allowed overlaps: (limb_joint, skip_first_n_parts or None for all parts, volume_joint or None for all volumes)
    # overlap_ok: (limb_joint, skip_first_n_parts or None for all parts, volume_joint or None for all volumes). skip_first_n_parts=1 skips the first part (e.g. a shoulder ball). A thigh that sits
    # inside the belly volume needs ("Thigh_L", None, None); a limb made of a ball plus tubes needs skip=1 so only the tubes are checked.
    overlap_ok=[("Shoulder_L", 1, None), ("Shoulder_R", 1, None), ("Thigh_L", None, "Hips"), ("Thigh_R", None, "Hips")],
    reach_chains=[("leg L", ("Thigh_L", "Knee_L", "Foot_L")), ("leg R", ("Thigh_R", "Knee_R", "Foot_R")),
                  ("arm L", ("Shoulder_L", "Elbow_L", "Hand_L")), ("arm R", ("Shoulder_R", "Elbow_R", "Hand_R"))],   # check D
    outward_joints=["Shoulder_L", "Shoulder_R", "Thigh_L", "Thigh_R"],        # check B: hanging axis must point away from the body
    mirror_pairs=[("Shoulder_L", "Shoulder_R"), ("Elbow_L", "Elbow_R"), ("Thigh_L", "Thigh_R"), ("Knee_L", "Knee_R")],  # check H
    report_joints=["Hips", "Spine", "Head", "Thigh_L", "Knee_L", "Foot_L", "Thigh_R", "Knee_R", "Foot_R", "Shoulder_L", "Shoulder_R"],
    lean_joints=("Hips", "Spine", "Head"),
    # balance_skip_mats=("metal",),     # (optional) materials left out of the centre-of-mass estimate (e.g. thin props)
    gif_views=((14, 35), (14, 105)),    # (elevation, azimuth) per panel
    # shadow_radius=0.4,                # (optional) ground-shadow size in the GIF; default scales with height
    # hooks={"settle": fn, "apply_pose": fn, "checks": fn},   # (optional) replace engine parts for creatures that don't fit
)
