"""Example clip (squash and stretch by JOINT SCALE): snowman 'hop and wave', 3.2 s: crouch -> hop (stretch, arms up) -> land squash -> rebound -> wave -> rest.
Each sphere's meshes sit on a leaf joint (BaseSq/TorsoSq/HeadSq, origin = sphere centre) whose scale is set with K.set_scale (volume preserving: sy = s, sxz = 1/sqrt(s)); the
spheres' child joints (arms, head, hat...) are NOT scaled, only repositioned by the same factors, so they never deform.
The Base sphere is grounded by lowest vertex (ground_by_lowest) + an analytic ballistic height h(t) while airborne.
Run: python3 clips/snowman_hop_wave.py OUTDIR      (clip check + <name>_clips_rigged.glb + 4-panel GIF)"""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, ".."))
import numpy as np
import model_lib as G, rig_lib as R, clip_lib as K

ch = G.load_character(os.path.join(HERE, "..", "characters", "snowman.py")); SN = ch
T_ACT = 3.2
T_UP0, T_LAND, HOP_H = 0.62, 1.12, 0.31         # takeoff, landing (s), apex height (m): H = g*(0.5)^2/8 = 0.306 for a ballistic 0.5 s flight
S = lambda x: x
KEYS = [
    (0.00, {}, (0, 0, 0)),
    (0.40, {"SQ_B": (-0.17, 0, 0), "SQ_T": (-0.12, 0, 0), "SQ_H": (-0.07, 0, 0), "Torso": (10, 0, 0), "Head": (12, 0, 0),
            "Hat": (-6, 0, 0), "Shoulder_L": (20, 0, -38), "Shoulder_R": (20, 0, 38), "ScarfTail": (4, 0, 0)}, (0, 0, 0)),
    (0.62, {"SQ_B": (0.10, 0, 0), "SQ_T": (0.10, 0, 0), "SQ_H": (0.06, 0, 0), "Torso": (-6, 0, 0), "Head": (-8, 0, 0),
            "Hat": (8, 0, 0), "Shoulder_L": (0, 0, 45), "Shoulder_R": (0, 0, -45), "Elbow_L": (0, 0, 8), "Elbow_R": (0, 0, -8),
            "ScarfTail": (-14, 0, 0)}, (0, 0, 0)),
    (0.87, {"SQ_B": (0.05, 0, 0), "SQ_T": (0.05, 0, 0), "SQ_H": (0.04, 0, 0), "Torso": (-4, 0, 0), "Head": (-4, 0, 0),
            "Hat": (4, 0, 0), "Shoulder_L": (0, 0, 62), "Shoulder_R": (0, 0, -62), "Elbow_L": (0, 0, 12), "Elbow_R": (0, 0, -12),
            "ScarfTail": (-22, 0, 0), "Hand_L": (0, 0, 14), "Hand_R": (0, 0, -14)}, (0, 0, 0)),
    (1.10, {"SQ_B": (0.04, 0, 0), "SQ_T": (0.04, 0, 0), "SQ_H": (0.03, 0, 0), "Torso": (2, 0, 0), "Head": (2, 0, 0),
            "Hat": (0, 0, 0), "Shoulder_L": (0, 0, 40), "Shoulder_R": (0, 0, -40), "Elbow_L": (0, 0, 8), "Elbow_R": (0, 0, -8),
            "ScarfTail": (-16, 0, 0)}, (0, 0, 0)),
    (1.12, {"SQ_B": (-0.05, 0, 0), "SQ_T": (-0.04, 0, 0), "SQ_H": (-0.02, 0, 0), "Torso": (3, 0, 0), "Head": (3, 0, 0),
            "Shoulder_L": (0, 0, 32), "Shoulder_R": (0, 0, -32), "ScarfTail": (-10, 0, 0)}, (0, 0, 0)),
    (1.30, {"SQ_B": (-0.19, 0, 0), "SQ_T": (-0.14, 0, 0), "SQ_H": (-0.09, 0, 0), "Torso": (8, 0, 0), "Head": (8, 0, 0),
            "Hat": (-10, 0, 0), "Shoulder_L": (10, 0, -12), "Shoulder_R": (10, 0, 12), "ScarfTail": (0, 0, 0)}, (0, 0, 0)),
    (1.58, {"SQ_B": (0.04, 0, 0), "SQ_T": (0.04, 0, 0), "SQ_H": (0.03, 0, 0), "Torso": (-3, 0, 0), "Head": (-2, 0, 0),
            "Hat": (6, 0, 0), "Shoulder_L": (0, 0, 8), "Shoulder_R": (0, 0, -8), "ScarfTail": (-6, 0, 0)}, (0, 0, 0)),
    (1.85, {"Shoulder_L": (0, 0, 20), "Head": (0, 0, -3), "Torso": (0, 0, -2)}, (0, 0, 0)),
    (2.15, {"Shoulder_L": (-4, 0, 60), "Elbow_L": (0, 0, 10), "Head": (-3, 8, 5), "Torso": (0, 0, 2), "Shoulder_R": (3, 0, -7),
            "Hat": (0, 0, -4)}, (0, 0, 0)),
    (2.75, {"Shoulder_L": (-4, 0, 60), "Elbow_L": (0, 0, 10), "Head": (-3, 8, 5), "Torso": (0, 0, 2), "Shoulder_R": (3, 0, -7),
            "Hat": (0, 0, -4)}, (0, 0, 0)),
    (3.20, {}, (0, 0, 0)),
]
SPHERES = {"Base": SN.C_B, "Torso": SN.C_T, "Head": SN.C_H}
SQKEY = {"Base": "SQ_B", "Torso": "SQ_T", "Head": "SQ_H"}


def hop_height(t):
    if t <= T_UP0 or t >= T_LAND: return 0.0
    u = (t - T_UP0) / (T_LAND - T_UP0); return 4 * HOP_H * u * (1 - u)


def airborne(t): return hop_height(t) > 1e-9


def scale_about(m, c, s):
    c = np.array(c, float); return G.Mesh((m.v - c) * np.array(s) + c, m.f, m.uv)


def scales(off):
    out = {}
    for j, k in SQKEY.items():
        sy = 1.0 + off.get(k, (0, 0, 0))[0]; sxz = 1.0 / math.sqrt(sy); out[j] = (sxz, sy, sxz)
    return out


def pose_at(joints, base, t, ch_):
    by = {n.name: n for n, _ in joints}; idx = {n.name: i for i, (n, _) in enumerate(joints)}
    K.reset(joints, base)
    off, ro = K.sample(KEYS, t)
    # wave + secondary overlays, all under envelopes that are 0 at both ends
    wv = K.hold(t, 2.10, 2.30, 2.65, 2.85)
    K.overlay(off, "Elbow_L", wv, 3.1, t, (0, 0, 24), 0.0); K.overlay(off, "Hand_L", wv, 3.1, t, (0, 0, 22), 0.9)
    K.overlay(off, "Shoulder_L", wv, 1.55, t, (0, 0, 5), 0.4); K.overlay(off, "Head", wv, 1.55, t, (0, 0, 3), 1.3)
    K.overlay(off, "Hat", wv, 3.1, t, (2, 0, 3), 1.8); K.overlay(off, "ScarfTail", wv, 2.2, t, (-2, 0, 4), 0.5)
    K.overlay(off, "Shoulder_R", wv, 1.1, t, (3, 0, 2), 2.0)
    sc = scales(off)
    for n, (br, bp) in zip((x for x, _ in joints), base):
        d = off.get(n.name, (0, 0, 0)); n.rot = tuple(br[i] + d[i] for i in range(3))
    for jn, c in SPHERES.items():
        n = by[jn]; K.set_scale(joints, jn + "Sq", sc[jn])            # joint scale about the sphere centre (the leaf's origin) -> exported as a glTF scale channel
        for kid in n.kids:
            if kid.name.endswith("Sq"): continue
            p0 = base[idx[kid.name]][1]; kid.pos = np.array(c) + (p0 - np.array(c)) * np.array(sc[jn])
    by["Torso"].pos = np.array([0.0, SN.D_BT * sc["Base"][1] - SN.C_T[1], 0.0])
    by["Head"].pos = np.array([0.0, SN.C_T[1] + SN.D_TH * sc["Torso"][1] - SN.C_H[1], 0.0])
    K.ground_by_lowest(joints, by["Base"])
    by["Base"].pos = by["Base"].pos + np.array([0.0, hop_height(t), 0.0])
    return 0.0


def idle_at(joints, base, t, ch_): R.apply_pose(joints, base, t, ch); return 0.0
CLIPS = [dict(name='Hop_and_wave', fn=pose_at, T=T_ACT, fps=60, loop=False)]



if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "out"; os.makedirs(out, exist_ok=True)
    R.write_rigged_glb(ch.build(), os.path.join(out, "snowman_clips_rigged.glb"), ch, clips=CLIPS)
    if len(sys.argv) > 2 and sys.argv[2] == "glb": sys.exit(0)
    P = K.Poser(ch, pose_at); I = K.Poser(ch, idle_at); K.check_clip(P, ch, T_ACT)
    print(K.make_panel_gif(ch, [("idle", I, T_ACT, None), ("hop + wave", P, T_ACT, None)], os.path.join(out, "snowman_idle_hop_wave.gif"), workers=4, vivid=40)[0][0])
