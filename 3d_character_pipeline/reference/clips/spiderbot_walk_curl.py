"""Example clips (8 legs of 4 bones, NOT the engine's 3-joint IK): walk (alternating-tetrapod gait, treadmill view) and curl-into-a-ball
(shape change). Run: python3 clips/spiderbot_walk_curl.py OUTDIR   (idle + walk + ball, 6 panels).  Character: characters/spiderbot.py
Shows: per-leg gait phase, foot targets = bind foot + (stride offset, lift), IK from the character's own leg solver, scrolling ground
marks that make the loop seamless, a curl as a joint-angle BLEND (rest → curled) with lowest-vertex grounding."""
import sys, os, math; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, ".."))
import numpy as np, model_lib as G, rig_lib as R, clip_lib as K
ch = G.load_character(os.path.join(HERE, "..", "characters", "spiderbot.py")); SB = ch
G.MATS["ground"] = ((0.30, 0.36, 0.48, 1), 0.9, 0.0)
NF = 96; T_LOOP = 4.8                       # every panel: 96 frames over 4.8 s
TC = 1.6; S = 0.24; STANCE = 0.55; LIFT = 0.10   # walk cycle seconds / body travel per cycle (= ground-mark spacing) / fraction of the cycle a foot is planted / foot lift (m)
GROUP_A = {"L1", "R2", "L3", "R4"}          # alternating tetrapod: these four step together, the other four half a cycle later

def walk_at(joints, base, t, ch_):
    by = {n.name: n for n, _ in joints}; idx = {n.name: i for i, (n, _) in enumerate(joints)}
    K.reset(joints, base); W0 = R.world_mats(joints)
    home = {name: W0[idx[f"Foot_{name}"]][:3, 3].copy() for name, _, _ in SB.LEGS}
    ph = 2 * math.pi * t / TC; s = math.sin
    by["Body"].pos = base[idx["Body"]][1] + np.array([0.0, 0.012 * s(2 * ph + 0.4), 0.0]); by["Body"].rot = (1.2 * s(2 * ph), 0.0, 1.8 * s(ph))
    by["Abdomen"].rot = (base[idx["Abdomen"]][0][0] + 3 * s(2 * ph + 1.0), 3 * s(ph), 0)
    by["Head"].rot = (1.5 * s(2 * ph), 8 * s(ph + 0.5), 0); by["Eye"].rot = (0, 16 * s(2 * ph + 1.3), 0)
    Wp = R.world_mats(joints)[idx["Body"]]; worst = 0.0
    for name, sd, i in SB.LEGS:
        u = (t / TC + (0.0 if name in GROUP_A else 0.5)) % 1.0
        if u < STANCE: rel, lift = S * (0.275 - u), 0.0                                   # planted: foot slides BACK relative to the body (body moves forward)
        else: sw = (u - STANCE) / (1 - STANCE); rel, lift = S * (-0.275 + 0.55 * K.smooth(sw)), LIFT * math.sin(math.pi * sw)   # swing: forward + lift
        nodes = SB.leg_nodes(by, name)
        for n in nodes[:4]: n.rot = base[idx[n.name]][0]
        res = SB.ik_leg(nodes, Wp, home[name] + np.array([0.0, lift, rel]), iters=80); worst = max(worst, res)
        if res > 1e-3: raise RuntimeError(f"walk IK failed leg {name} t={t:.2f} residual {res*1000:.1f} mm")
        SB.flatten_foot(nodes, Wp, np.eye(3))
    return {"ik_worst": worst, "scroll": S * (t / TC)}

CURL = dict(femur=118.0, tibia=69.0, tarsus=59.0, head=55.0, abdomen=0.0, eye=0.0, antenna=-35.0,       # legs sweep DOWN and IN *under* the body
            head_pos=(0.0, -0.02, 0.13), abd_pos=(0.0, 0.15, -0.03), eye_pos=(0.0, 0.0, 0.03))
def curl_amount(t): return K.hold(t, 0.4, 1.8, 3.2, 4.5)
def curl_at(joints, base, t, ch_):
    by = {n.name: n for n, _ in joints}; idx = {n.name: i for i, (n, _) in enumerate(joints)}
    K.reset(joints, base); c = curl_amount(t); lerp = lambda a, b: a + c * (b - a); p = CURL
    for name, sd, i in SB.LEGS:
        for part, key in (("Femur", "femur"), ("Tibia", "tibia"), ("Tarsus", "tarsus")):
            n = by[f"{part}_{name}"]; r0 = base[idx[n.name]][0]; n.rot = (lerp(r0[0], p[key]), r0[1], r0[2])
    for nm, key, pk in (("Head", "head", "head_pos"), ("Abdomen", "abdomen", "abd_pos"), ("Eye", "eye", "eye_pos")):
        n = by[nm]; r0 = base[idx[nm]][0]; p0 = base[idx[nm]][1]; n.rot = (lerp(r0[0], p[key]), r0[1], r0[2]); n.pos = np.array([lerp(p0[k], p[pk][k]) for k in range(3)])
    for side in "LR": n = by[f"Antenna_{side}"]; r0 = base[idx[n.name]][0]; n.rot = (lerp(r0[0], p["antenna"]), r0[1], r0[2])
    by["Body"].rot = (0.0, 0.0, 2.0 * c * math.sin(3 * 2 * math.pi * t / T_LOOP))
    K.ground_by_lowest(joints, by["Body"]); return 0.0
def idle_at(joints, base, t, ch_): R.apply_pose(joints, base, t, ch); return 0.0
CLIPS = [dict(name="Walk", fn=walk_at, T=T_LOOP, fps=30, loop=True),         # walks IN PLACE (no root motion): the engine moves the model
         dict(name="Ball", fn=curl_at, T=T_LOOP, fps=30, loop=False)]

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."; os.makedirs(out, exist_ok=True)
    R.write_rigged_glb(ch.build(), os.path.join(out, "spiderbot_clips_rigged.glb"), ch, clips=CLIPS)
    if len(sys.argv) > 2 and sys.argv[2] == "glb": sys.exit(0)
    W = K.Poser(ch, walk_at); C = K.Poser(ch, curl_at); I = K.Poser(ch, idle_at)
    class Scroll:                                   # ground marks that follow the walk's treadmill scroll
        def __init__(s, p): s.p = p
        def __call__(s, t): return K.ground_strips(S, S * (t / TC))
    rows = [("idle", I, T_LOOP, lambda t: K.ground_strips(S, 0.0)), ("walk", W, T_LOOP, Scroll(W)), ("ball", C, T_LOOP, lambda t: K.ground_strips(S, 0.0))]
    print(K.make_panel_gif(ch, rows, os.path.join(out, "spider_idle_walk_ball.gif"), views=((16, 35), (6, 90)), size=330, nf=NF, workers=4)[0][0])
