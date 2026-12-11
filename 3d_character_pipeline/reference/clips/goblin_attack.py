"""Example clip (biped, keyed + planted-foot IK): goblin overhand dagger attack, 2.4 s.   Run: python3 clips/goblin_attack.py OUTDIR
Known: check_clip reports 18/72 frames (1.1-1.67 s, the lunge) with Thigh_L overlapping the pelvis volume by <= 1.3 cm (hips pitch +12 deg with the pelvis pushed forward); not fixed.
Shows: keyframes as OFFSETS from the bind pose, a root (pelvis) offset, a separate fast 'roll' curve for the blade so the EDGE leads the chop."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np, model_lib as G, rig_lib as R, clip_lib as K
T = 2.4; Z = (0, 0, 0)
KEYS = [
 (0.00, {}, Z),
 (0.55, {"Hips": (-8, 0, 0), "Spine": (-16, 0, 0), "Neck": (6, 0, 0), "Head": (6, 0, 0), "Shoulder_R": (-95, 0, 25), "Elbow_R": (-45, 0, 0),
         "Hand_R": (-35, 0, 0), "Shoulder_L": (15, 0, -10), "Elbow_L": (-10, 0, 0), "Ear_L": (0, 0, -20), "Ear_R": (0, 0, 20)}, (0, -0.02, -0.07)),   # wind-up
 (0.95, {"Hips": (-10, 0, 0), "Spine": (-20, 0, 0), "Neck": (8, 0, 0), "Head": (8, 0, 0), "Shoulder_R": (-110, 0, 30), "Elbow_R": (-60, 0, 0),
         "Hand_R": (-40, 0, 0), "Shoulder_L": (20, 0, -12), "Elbow_L": (-12, 0, 0), "Ear_L": (0, 0, -24), "Ear_R": (0, 0, 24)}, (0, -0.03, -0.09)),  # coil
 (1.12, {"Hips": (12, 0, 0), "Spine": (22, 0, 0), "Neck": (-10, 0, 0), "Head": (-10, 0, 0), "Shoulder_R": (-40, 0, 8), "Elbow_R": (50, 0, 0),
         "Hand_R": (-30, 0, 0), "Shoulder_L": (50, 0, -15), "Elbow_L": (-5, 0, 0), "Ear_L": (0, 0, -30), "Ear_R": (0, 0, 30)}, (0, -0.05, 0.10)),     # STRIKE (fast)
 (1.40, {"Hips": (10, 0, 0), "Spine": (18, 0, 0), "Neck": (-8, 0, 0), "Head": (-8, 0, 0), "Shoulder_R": (-38, 0, 8), "Elbow_R": (48, 0, 0),
         "Hand_R": (-28, 0, 0), "Shoulder_L": (45, 0, -15), "Ear_L": (0, 0, -26), "Ear_R": (0, 0, 26)}, (0, -0.045, 0.09)),                       # hold
 (2.10, {"Hips": (2, 0, 0), "Spine": (3, 0, 0), "Shoulder_R": (-6, 0, 2), "Shoulder_L": (6, 0, -2)}, (0, -0.004, 0.01)),
 (2.40, {}, Z),
]
def roll(t):
    """blade roll about the forearm (the Hand's own Y axis = Euler ry): turn in early, hold through the chop, back by the end"""
    return 90.0 * K.hold(t, 0.05, 0.35, 1.40, 2.10)
def pose_at(joints, base, t, ch):
    off, ro = K.sample(KEYS, t); off = dict(off); K.add_offset(off, "Hand_R", (0, roll(t), 0))
    return K.apply_clip(joints, base, t, ch, off, ro, foot_gain=0.0)        # feet stay planted: the pelvis never rises
def idle_at(joints, base, t, ch): R.apply_pose(joints, base, t, ch); return 0.0
CLIPS = [dict(name="Attack", fn=pose_at, T=T, fps=30, loop=False)]        # exported as a glTF animation next to the built-in Idle

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."; os.makedirs(out, exist_ok=True)
    ch = G.load_character(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "characters", "goblin.py"))
    R.write_rigged_glb(ch.build(), os.path.join(out, "goblin_clips_rigged.glb"), ch, clips=CLIPS)       # real GLB: Idle + Attack
    if len(sys.argv) > 2 and sys.argv[2] == "glb": sys.exit(0)
    P = K.Poser(ch, pose_at); I = K.Poser(ch, idle_at); K.check_clip(P, ch, T)
    print(K.make_panel_gif(ch, [("idle", I, T, None), ("attack", P, T, None)], os.path.join(out, "goblin_idle_attack.gif"), workers=4)[0][0])
