"""Dragon action clip: FIRE BREATH, 4.0 s. Rear back (neck arcs back, head cocks up, wings lift, chest rises), snap the neck forward-down with the
jaw wide open (0.2 s strike), breathe a flame cone for ~1.4 s with a sweeping head and flapping wings, then settle back to rest.
All four paws stay planted (apply_clip IK, foot_gain=0, pelvis never rises). The flame is geometry that only exists while g(t) > 0."""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, ".."))
import numpy as np, model_lib as G, rig_lib as R, clip_lib as K
T = 4.0; Z = (0, 0, 0)

def wings(rz, ry=0.0, elb=0.0, wr=0.0):
    d = {}
    for s, side in ((1, "L"), (-1, "R")):
        d[f"WingRoot_{side}"] = (0, s * ry, s * rz); d[f"WingElbow_{side}"] = (0, s * elb, s * elb * 0.5); d[f"WingWrist_{side}"] = (0, 0, s * wr)
    return d

WIND = dict(Hips=(-5, 0, 0), Spine=(-5, 0, 0), Neck1=(-12, 0, 0), Neck2=(-14, 0, 0), Neck3=(-14, 0, 0), Head=(-2, 0, 0), Jaw=(12, 0, 0),
            Tail1=(6, 0, 0), Tail2=(4, 0, 0), Tail3=(3, 0, 0), **wings(24, -4, 4, 6))
COIL = dict(Hips=(-7, 0, 0), Spine=(-6, 0, 0), Neck1=(-15, 0, 0), Neck2=(-17, 0, 0), Neck3=(-16, 0, 0), Head=(-3, 0, 0), Jaw=(4, 0, 0),
            Tail1=(8, 0, 0), Tail2=(5, 0, 0), Tail3=(4, 0, 0), **wings(32, -6, 6, 8))
STRIKE = dict(Hips=(3, 0, 0), Spine=(5, 0, 0), Neck1=(6, 0, 0), Neck2=(8, 0, 0), Neck3=(10, 0, 0), Head=(-28, 0, 0), Jaw=(40, 0, 0),
              Tail1=(-3, 0, 0), Tail2=(-2, 0, 0), **wings(15, 10, -4, -6))
RECOV = dict(Hips=(-1, 0, 0), Spine=(-1, 0, 0), Neck1=(-4, 0, 0), Neck2=(-4, 0, 0), Neck3=(-3, 0, 0), Head=(4, 0, 0), Jaw=(6, 0, 0),
             **wings(8, 2, 1, 2))
KEYS = [(0.00, {}, Z),
        (0.55, WIND, (0, -0.04, -0.05)),
        (1.00, COIL, (0, -0.06, -0.07)),
        (1.20, STRIKE, (0, -0.05, 0.10)),      # fast snap forward (0.2 s)
        (2.60, STRIKE, (0, -0.05, 0.10)),      # hold while the flame burns
        (3.30, RECOV, (0, -0.012, 0.02)),
        (4.00, {}, Z)]

def flame_g(t): return K.hold(t, 1.22, 1.40, 2.55, 2.95)

def pose_at(joints, base, t, ch):
    off, ro = K.sample(KEYS, t); off = dict(off)
    a = K.hold(t, 1.25, 1.45, 2.55, 3.0)                                        # sweep / flap envelope (0 at both ends)
    for k, (amp, ph) in enumerate(((7, 0.0), (9, 0.5), (10, 1.0))): K.overlay(off, f"Neck{k+1}", a, 1.1, t, (0, amp, 0), ph)
    K.overlay(off, "Head", a, 1.1, t, (0, 8, 0), 1.4); K.overlay(off, "Jaw", a, 6.0, t, (3, 0, 0), 0.3)
    K.overlay(off, "WingRoot_L", a, 1.7, t, (0, 0, 7), 0.0); K.overlay(off, "WingRoot_R", a, 1.7, t, (0, 0, -7), 0.5)
    K.overlay(off, "WingElbow_L", a, 1.7, t, (0, 0, 4), -0.8); K.overlay(off, "WingElbow_R", a, 1.7, t, (0, 0, -4), -0.3)
    for i in range(6): K.overlay(off, f"Tail{i+1}", K.hold(t, 0.4, 1.0, 2.8, 3.5), 0.9, t, (0, 4 + 2 * i, 0), -0.7 * i)
    r = K.apply_clip(joints, base, t, ch, off, ro, foot_gain=0.0)
    ch.set_flame({n.name: n for n, _ in joints}, flame_g(t), t)
    return r

def idle_at(joints, base, t, ch): R.apply_pose(joints, base, t, ch); return 0.0

CLIPS = [dict(name="Fire_breath", fn=pose_at, T=T, fps=30, loop=False)]   # the flame is leaf joints scaled from hidden (rest_scale 1e-3) to full size

if __name__ == "__main__":
    ch = G.load_character(os.path.join(HERE, "..", "characters", "dragon.py"))
    P = K.Poser(ch, pose_at)
    K.check_clip(P, ch, T)
    if len(sys.argv) > 1:
        os.makedirs(sys.argv[1], exist_ok=True); R.write_rigged_glb(ch.build(), os.path.join(sys.argv[1], "dragon_clips_rigged.glb"), ch, clips=CLIPS)
