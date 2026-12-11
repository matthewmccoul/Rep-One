"""Eight-legged robot walker. Body (carapace) + Abdomen (rear power unit) + Head (sensor cluster) + 8 legs
(Coxa, Femur, Tibia, Tarsus, Foot).  Does NOT fit the engine's 3-joint contact chains -> uses hooks settle/apply_pose/checks.
Leg local frame: the leg extends along local +Z; Coxa yaw (ry) fans it out; Rx(+a) pitches the leg DOWN, Rx(-a) UP."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import model_lib as G
from model_lib import Node, T, ellipsoid, frustum, cone, box, settle
import rig_lib as R
import check_lib as C
from rig_lib import smoothbump

MATS = {
    "shell": ((0.34, 0.38, 0.45, 1), 0.5, 0.6),     # gunmetal blue-grey
    "plate": ((0.90, 0.58, 0.10, 1), 0.5, 0.3),     # safety orange armour
    "dark":  ((0.10, 0.11, 0.13, 1), 0.7, 0.4),     # joints, vents, pads
    "glow":  ((0.15, 0.90, 1.00, 1), 0.3, 0.0),     # sensor lenses / core
}
BODY_VOLUMES = [("Body", (0, 0, 0), (0.21, 0.09, 0.25)),
                ("Abdomen", (0, 0, 0), (0.13, 0.115, 0.18))]
FOOT_R = 0.02                                     # foot pad half-height: foot joint sits this high at rest
LEN = dict(coxa=0.07, femur=0.30, tibia=0.42, tarsus=0.20)
YAW = [32, 64, 102, 138]                           # leg yaw (deg from +Z toward the leg's side), front -> rear
COXA_RING = [30, 62, 100, 132]                     # where each coxa sits on the carapace ellipse (deg)
REACH = [0.50, 0.52, 0.52, 0.50]                   # authored coxa->foot ground distance along the leg
# deliberate small asymmetry (metres) per leg, so the stance is not a perfect mirror
REACH_ADJ = {"L1": 0.00, "L2": 0.025, "L3": -0.02, "L4": 0.015, "R1": 0.02, "R2": -0.015, "R3": 0.01, "R4": -0.025}
LEGS = [(f"{side}{i+1}", s, i) for s, side in ((1, "L"), (-1, "R")) for i in range(4)]
FEMUR_RX, TIBIA_RX, TARSUS_RX = -42, 108, 12     # authored starting angles (IK then solves them)

def seg(L, r_prox, r_dist, nu=8):
    """tube along local +Z from the joint; r_prox at the joint, r_dist at the far end"""
    return T(frustum(r_prox, r_dist, L, nu), r=(90, 0, 0))

def build():
    root = Node("Root")
    body = root.child(Node("Body", (0, 0.42, 0)))
    bx, by_, bz = BODY_VOLUMES[0][2]
    body.add(ellipsoid(bx, by_, bz, 16, 10), "shell")
    body.add(T(ellipsoid(0.13, 0.05, 0.18), (0, -0.065, 0.0)), "dark")                     # underside battery pod
    body.add(T(box(0.25, 0.028, 0.15), (0, 0.082, 0.10), r=(-7, 0, 0)), "plate", True)     # front dorsal armour plate
    body.add(T(box(0.30, 0.030, 0.17), (0, 0.083, -0.09), r=(5, 0, 0)), "plate", True)     # rear dorsal armour plate
    for k in range(4):                                                                        # vent slats on the rear plate
        body.add(T(box(0.17, 0.006, 0.014), (0, 0.101 + 0.0035 * (k - 1.5), -0.045 - 0.04 * k + 0.0 ), r=(5, 0, 0)), "dark", True)
    body.add(T(ellipsoid(0.035, 0.012, 0.035), (0, 0.100, 0.115)), "glow")                  # power-core light
    for s in (1, -1):                                                                         # side sensor pods
        body.add(T(box(0.03, 0.05, 0.12), (s * 0.19, 0.012, 0.0), r=(0, 0, s * 12)), "dark", True)
    # --- abdomen (rear power unit)
    ab = body.child(Node("Abdomen", (0, 0.035, -0.30), (10, 0, 0)))
    ab.add(ellipsoid(*BODY_VOLUMES[1][2], 14, 9), "shell")
    ab.add(T(ellipsoid(0.085, 0.028, 0.13), (0, 0.105, -0.005)), "plate")                   # dorsal cap
    for z in (-0.10, -0.03, 0.04, 0.11):                                                      # dark ring bands
        r = 0.13 * math.sqrt(max(0.0, 1 - (z / 0.18) ** 2)) * 0.995
        ab.add(T(frustum(r * 0.9, r * 0.9, 0.022, 14, False, False, sx=1.0, sz=0.885), (0, -0.0, z), r=(90, 0, 0)), "dark")
    ab.add(T(frustum(0.05, 0.035, 0.07, 10), (0, 0.0, -0.20), r=(-90, 0, 0)), "dark")        # exhaust nozzle (points back)
    ab.add(T(ellipsoid(0.03, 0.03, 0.012), (0, 0.0, -0.275)), "glow")
    # --- head / sensor cluster
    head = body.child(Node("Head", (0, 0.0, 0.25), (0, 0, 0)))
    head.add(T(ellipsoid(0.10, 0.075, 0.085), (0, 0, 0.04)), "shell")
    head.add(T(box(0.17, 0.03, 0.11), (0, 0.062, 0.05), r=(-12, 0, 0)), "plate", True)       # brow armour
    head.add(T(box(0.13, 0.035, 0.03), (0, -0.075, 0.10), r=(-20, 0, 0)), "dark", True)      # lower mandible plate
    for s in (1, -1):
        head.add(T(box(0.022, 0.07, 0.03), (s * 0.045, -0.085, 0.115), r=(-15, 0, s * 8)), "dark", True)   # fangs/clamps
        head.add(T(ellipsoid(0.018, 0.018, 0.012), (s * 0.075, 0.015, 0.105)), "glow")       # small side eyes
        head.add(T(ellipsoid(0.014, 0.014, 0.010), (s * 0.055, 0.045, 0.115)), "glow")
    eye = head.child(Node("Eye", (0, 0.005, 0.10), (0, 0, 0)))                                # scanning main lens turret
    eye.add(T(frustum(0.052, 0.046, 0.045, 14), (0, 0, 0), r=(90, 0, 0)), "dark")
    eye.add(T(ellipsoid(0.034, 0.034, 0.02), (0, 0, 0.05)), "glow")
    for s, side in ((1, "L"), (-1, "R")):
        an = head.child(Node(f"Antenna_{side}", (s * 0.05, 0.07, 0.0), (-25, 0, s * 14)))
        an.add(T(ellipsoid(0.014, 0.014, 0.014)), "dark")
        an.add(T(frustum(0.009, 0.004, 0.17, 6), r=(-90, 0, 0)), "dark")
        an.add(T(ellipsoid(0.012, 0.012, 0.012), (0, 0, -0.17)), "glow")
    # --- legs
    for name, s, i in LEGS:
        phi = math.radians(COXA_RING[i])
        k = 0.972
        pos = (s * bx * math.sin(phi) * k, -0.02, bz * math.cos(phi) * k)
        cx = body.child(Node(f"Coxa_{name}", pos, (0, s * YAW[i], 0)))
        cx.add(ellipsoid(0.050, 0.050, 0.050, 10, 6), "dark")
        cx.add(seg(LEN["coxa"] + 0.01, 0.040, 0.038), "shell")
        fe = cx.child(Node(f"Femur_{name}", (0, 0, LEN["coxa"]), (FEMUR_RX, 0, 0)))
        fe.add(ellipsoid(0.046, 0.046, 0.046, 10, 6), "dark")
        fe.add(seg(LEN["femur"], 0.040, 0.032), "shell")
        fe.add(T(box(0.056, 0.012, 0.19), (0, 0.038, 0.17), r=(0, 0, 0)), "plate", True)         # femur armour strip
        ti = fe.child(Node(f"Tibia_{name}", (0, 0, LEN["femur"]), (TIBIA_RX, 0, 0)))
        ti.add(ellipsoid(0.038, 0.038, 0.038, 10, 6), "dark")
        ti.add(seg(LEN["tibia"], 0.030, 0.020), "shell")
        ti.add(T(box(0.046, 0.010, 0.16), (0, 0.028, 0.12)), "plate", True)                        # shin guard
        ta = ti.child(Node(f"Tarsus_{name}", (0, 0, LEN["tibia"]), (TARSUS_RX, 0, 0)))
        ta.add(ellipsoid(0.026, 0.026, 0.026, 8, 6), "dark")
        ta.add(seg(LEN["tarsus"], 0.020, 0.012), "dark")
        ft = ta.child(Node(f"Foot_{name}", (0, 0, LEN["tarsus"]), (0, 0, 0)))
        ft.add(T(ellipsoid(0.026, FOOT_R, 0.026, 10, 6)), "glow" if False else "dark")
    settle(root, SPEC)
    return root

# ---------------------------------------------------------------- leg IK (shared by settle hook and apply_pose hook)
def leg_nodes(by, name):
    return [by[f"{k}_{name}"] for k in ("Coxa", "Femur", "Tibia", "Tarsus", "Foot")]

def ik_leg(nodes, Wp, target, iters=40):
    """Solve coxa yaw, femur pitch, tibia pitch (deltas on the nodes' current rots) so the Foot origin hits `target`.
    Wp = world matrix of the coxa's parent. Leaves nodes[0..2].rot set; returns residual (m)."""
    cx, fe, ti = nodes[:3]; b = [tuple(cx.rot), tuple(fe.rot), tuple(ti.rot)]
    def foot(p):
        cx.rot = (b[0][0], b[0][1] + p[0], b[0][2]); fe.rot = (b[1][0] + p[1], b[1][1], b[1][2]); ti.rot = (b[2][0] + p[2], b[2][1], b[2][2])
        M = Wp
        for n in nodes: M = M @ G.trs(n)
        return M[:3, 3]
    p = np.zeros(3)
    for _ in range(iters):
        f = foot(p) - target
        if np.linalg.norm(f) < 1e-7: break
        J = np.stack([(foot(p + np.eye(3)[i] * 0.25) - foot(p)) / 0.25 for i in range(3)], 1)
        step = np.linalg.solve(J, f)
        m = np.abs(step).max()
        if m > 15: step *= 15 / m
        p = p - step
    return float(np.linalg.norm(foot(p) - target))

def flatten_foot(nodes, Wp, R_target):
    M = Wp
    for n in nodes[:4]: M = M @ G.trs(n)
    nodes[4].rot = G.euler_from_matrix(M[:3, :3].T @ R_target)

def settle_hook(root, spec):
    joints = R.flatten(root); by = {n.name: n for n, _ in joints}; idx = {n.name: i for i, (n, _) in enumerate(joints)}
    W = R.world_mats(joints)
    for name, s, i in LEGS:
        nodes = leg_nodes(by, name)
        c0 = W[idx[nodes[0].name]][:3, 3]; yaw = math.radians(s * YAW[i])
        d = REACH[i] + REACH_ADJ[name]
        target = np.array([c0[0] + d * math.sin(yaw), FOOT_R, c0[2] + d * math.cos(yaw)])
        # authored body height is the Body y; target is on the ground ring in world space
        Wp = W[idx["Body"]]
        res = ik_leg(nodes, Wp, target)
        if res > 1e-4:
            raise RuntimeError(f"settle hook: leg {name} cannot reach its ground target (residual {res*1000:.1f} mm): lower the body or shorten REACH")
        flatten_foot(nodes, Wp, np.eye(3))
    # engine grounding step (no contacts -> only 'lowest vertex to y=0' via the pelvis)
    G.settle(root, {**spec, "hooks": {}, "contacts": []})

def apply_pose_hook(joints, base, t, ch):
    spec = ch.SPEC; idx = {n.name: i for i, (n, _) in enumerate(joints)}; by = {n.name: n for n, _ in joints}
    for (n, _), (br, bp) in zip(joints, base): n.rot, n.pos = br, bp.copy()
    W0 = R.world_mats(joints)
    tg = {name: (W0[idx[f"Foot_{name}"]][:3, 3].copy(), W0[idx[f"Foot_{name}"]][:3, :3].copy()) for name, _, _ in LEGS}
    off, root_off = ch.pose(t)
    for (n, _), (br, bp) in zip(joints, base):
        d = off.get(n.name, (0, 0, 0)); n.rot = tuple(br[k] + d[k] for k in range(3))
        if n.name == spec["pelvis"]: n.pos = bp + np.array(root_off)
    W = R.world_mats(joints); Wp = W[idx["Body"]]
    for name, s, i in LEGS:
        nodes = leg_nodes(by, name)
        res = ik_leg(nodes, Wp, tg[name][0])
        if res > 1e-3: raise RuntimeError(f"IK failed leg {name} at t={t:.2f}: residual {res*1000:.1f} mm")
        flatten_foot(nodes, Wp, tg[name][1])

def pose(t):
    Tl = SPEC["loop_seconds"]; ph = 2 * math.pi * t / Tl; s, c = math.sin, math.cos
    o = {"Body": (1.0 * s(ph + 0.3), 1.5 * s(ph + 1.0), 1.2 * s(2 * ph + 0.5)),
         "Abdomen": (3.0 * s(2 * ph + 0.2), 2.0 * s(ph + 2.0), 0),
         "Head": (2.0 * s(2 * ph + 1.0), 12 * s(ph - 0.4), 0),
         "Eye": (0, 22 * s(2 * ph + 0.9) + 8 * s(ph), 0),
         "Antenna_L": (6 * s(2 * ph + 0.3), 0, 5 * s(ph + 0.4)), "Antenna_R": (6 * s(2 * ph + 2.1), 0, -5 * s(ph + 1.6))}
    for k, (name, sd, i) in enumerate(LEGS):                      # subtle leg shifts: tarsus offsets, IK keeps the feet planted
        o[f"Tarsus_{name}"] = (5.0 * s((1 + (k % 2)) * ph + 0.8 * k), 0, 0)
    root_off = (0.006 * s(ph + 0.5), 0.010 * s(ph), 0.004 * s(2 * ph + 0.6))   # hover/breathing bob + slow sway (m)
    return o, root_off

# ---------------------------------------------------------------- own checks: all 8 feet, whole loop
def checks(ch):
    spec = ch.SPEC; Tl = spec["loop_seconds"]
    root = ch.build(); joints = R.flatten(root); base = [(n.rot, n.pos.copy()) for n, _ in joints]
    idx = {n.name: i for i, (n, _) in enumerate(joints)}; feet = [f"Foot_{n}" for n, _, _ in LEGS]
    W = R.world_mats(joints)
    print("== spiderbot checks ==")
    fy = [W[idx[f]][1, 3] for f in feet]
    print(f"   rest: foot joint heights {min(fy):.4f}..{max(fy):.4f} (expect {FOOT_R}); feet planted at rest: {sum(abs(y-FOOT_R) < 1e-3 for y in fy)}/8")
    pts = np.vstack([m.v @ W[ji][:3, :3].T + W[ji][:3, 3] for ji, (n, _) in enumerate(joints) for m, *_ in n.parts])
    print(f"   rest: lowest vertex {pts[:,1].min():+.5f} m; bounds x {pts[:,0].min():.2f}..{pts[:,0].max():.2f} z {pts[:,2].min():.2f}..{pts[:,2].max():.2f} y max {pts[:,1].max():.2f}")
    bs = dict(spec, contacts=[dict(chain=("x", "x", f)) for f in feet])
    com, marg = C.balance(joints, W, bs); print(f"   J balance (8 feet): COM ({com[0]:.3f},{com[1]:.3f},{com[2]:.3f}) margin {marg*100:+.1f} cm")
    # leg-leg clearance at rest: min distance between joint origins of non-adjacent legs on same side + between neighbours
    P = {n: W[idx[n]][:3, 3] for n in idx}
    print("   foot spacing (nearest neighbour, cm): " + ", ".join(f"{n}:{min(np.linalg.norm(P['Foot_'+n]-P['Foot_'+m])*100 for m,_,_ in LEGS if m!=n):.0f}" for n, _, _ in LEGS))
    bind = {f: W[idx[f]] for f in feet}; drift = {f: 0.0 for f in feet}; dy = 0.0; rd = 0.0; lo = 9.0
    kn = {f: [99, -99] for f in feet}; nk = int(Tl * 30) * 2 + 1; pen = 0
    for t in np.linspace(0, Tl, nk):
        R.apply_pose(joints, base, t % Tl, ch); Wt = R.world_mats(joints)
        for f in feet:
            drift[f] = max(drift[f], np.linalg.norm(Wt[idx[f]][:3, 3] - bind[f][:3, 3])); rd = max(rd, np.abs(Wt[idx[f]][:3, :3] - bind[f][:3, :3]).max())
            a = joints[idx["Tibia_" + f[5:]]][0].rot[0]; kn[f] = [min(kn[f][0], a), max(kn[f][1], a)]
        lo = min(lo, np.vstack([m.v @ Wt[ji][:3, :3].T + Wt[ji][:3, 3] for ji, (n, _) in enumerate(joints) for m, *_ in n.parts])[:, 1].min())
        if C.penetration(joints, Wt, spec): pen += 1
    print(f"   loop ({nk} samples at 2x key rate): max foot drift {max(drift.values())*1000:.4f} mm (worst {max(drift, key=drift.get)}); orientation dev {rd:.2e}")
    print(f"   loop: lowest vertex {lo:+.5f} m (the planted pads; body never below), frames with body penetration {pen}")
    print("   tibia pitch range per leg: " + ", ".join(f"{f[5:]} {v[0]:.1f}..{v[1]:.1f}" for f, v in kn.items()))
    for (n, _), (r, p) in zip(joints, base): n.rot, n.pos = r, p

LIMBS = [f"{k}_{n}" for n, _, _ in LEGS for k in ("Coxa", "Femur", "Tibia", "Tarsus")]
SPEC = dict(
    name="spiderbot", materials=MATS, pelvis="Body", loop_seconds=2.4, fps_keys=30,
    contacts=[],                                   # engine contact chains do not fit 4-bone legs -> hooks do the work
    hooks={"settle": settle_hook, "apply_pose": apply_pose_hook, "checks": checks},
    body_volumes=BODY_VOLUMES, limbs=LIMBS,
    overlap_ok=[(f"Coxa_{n}", None, None) for n, _, _ in LEGS] + [(f"Femur_{n}", 1, None) for n, _, _ in LEGS],
    reach_chains=[(f"leg {n}", (f"Femur_{n}", f"Tibia_{n}", f"Foot_{n}")) for n, _, _ in LEGS],
    outward_joints=[f"Coxa_{n}" for n, _, _ in LEGS],
    mirror_pairs=[(f"{k}_L{i}", f"{k}_R{i}") for i in range(1, 5) for k in ("Coxa", "Femur", "Tibia", "Tarsus")],
    report_joints=["Body", "Abdomen", "Head", "Coxa_L1", "Femur_L1", "Tibia_L1", "Tarsus_L1", "Coxa_R4", "Femur_R4", "Tibia_R4"],
    lean_joints=("Body", "Abdomen", "Head"),
    gif_views=((16, 35), (16, 110)),
)
