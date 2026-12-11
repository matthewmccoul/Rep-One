"""Example clip (biped that LEAVES THE GROUND): knight jumps in fear, arms waving, legs scrambling, 2.4 s.
Run: python3 clips/knight_scared_jump.py OUTDIR.   Shows: pelvis rise + foot_gain tuck, `extra` foot offsets for air-kicks (faded to 0 on the
ground so landings are exact), sine overlays for waving/shaking, a post-landing shiver."""
import sys, os, math; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np, model_lib as G, rig_lib as R, clip_lib as K
T = 2.4; Z = (0, 0, 0)
KEYS = [
 (0.00, {}, Z),
 (0.28, {"Hips": (8, 0, 0), "Spine": (10, 0, 0), "Head": (-10, 0, 0), "Neck": (-4, 0, 0), "Shoulder_L": (-20, 0, 22), "Shoulder_R": (-20, 0, -22),
         "Elbow_L": (-40, 0, 0), "Elbow_R": (-40, 0, 0)}, (0, -0.10, 0.0)),                                      # flinch crouch
 (0.58, {"Hips": (-6, 0, 0), "Spine": (-8, 0, 0), "Head": (-12, 0, 0), "Neck": (-6, 0, 0), "Shoulder_L": (-25, 0, 125), "Shoulder_R": (-25, 0, -125),
         "Elbow_L": (-25, 0, 0), "Elbow_R": (-25, 0, 0)}, (0, 0.08, 0.0)),                                         # launch, arms up
 (0.88, {"Hips": (-4, 0, 0), "Spine": (-6, 0, 0), "Head": (-8, 0, 0), "Neck": (-4, 0, 0), "Shoulder_L": (-25, 0, 140), "Shoulder_R": (-25, 0, -140),
         "Elbow_L": (-30, 0, 0), "Elbow_R": (-30, 0, 0)}, (0, 0.30, 0.0)),                                        # apex
 (1.22, {"Hips": (6, 0, 0), "Spine": (8, 0, 0), "Head": (-6, 0, 0), "Shoulder_L": (-25, 0, 125), "Shoulder_R": (-25, 0, -125),
         "Elbow_L": (-30, 0, 0), "Elbow_R": (-30, 0, 0)}, (0, -0.07, 0.0)),                                        # landing squash (below bind height)
 (1.55, {"Hips": (3, 0, 0), "Spine": (4, 0, 0), "Shoulder_L": (-20, 0, 95), "Shoulder_R": (-20, 0, -95), "Elbow_L": (-30, 0, 0), "Elbow_R": (-30, 0, 0)}, (0, -0.03, 0.0)),
 (2.05, {"Shoulder_L": (-8, 0, 25), "Shoulder_R": (-8, 0, -25), "Elbow_L": (-12, 0, 0), "Elbow_R": (-12, 0, 0)}, (0, -0.006, 0.0)),
 (2.40, {}, Z),
]
def amp(t): return K.hold(t, 0.30, 0.62, 1.65, 2.10)                      # envelope for waving / shaking overlays
def pose_at(joints, base, t, ch):
    off, ro = K.sample(KEYS, t); off = dict(off); a = amp(t); w = 3.3
    K.overlay(off, "Shoulder_L", a, w, t, (0, 0, 24));            K.overlay(off, "Shoulder_R", a, w, t, (0, 0, -24), math.pi)
    K.overlay(off, "Elbow_L", a, w, t, (38, 0, 0), 1.0);          K.overlay(off, "Elbow_R", a, w, t, (38, 0, 0), 1.0 + math.pi)
    K.overlay(off, "Hand_L", a, w, t, (0, 0, 20), 2.0);           K.overlay(off, "Hand_R", a, w, t, (0, 0, 20), 2.0 + math.pi)
    K.overlay(off, "Head", a, 2.5, t, (0, 30, 6));                K.overlay(off, "Plume", a, 4, t, (28, 12, 24), 0.5)
    tr = (1 - K.ramp(t, 1.3, 2.3)) * (1.0 if t > 1.3 else 0.0); K.overlay(off, "Hips", tr, 7, t, (0, 0, 2.0))   # shiver after landing
    e = K.smooth(min(1.0, max(0.0, ro[1]) / 0.12)) * (1.0 if t < 1.25 else 0.0)                             # airborne envelope: 0 on the ground
    ph = 2 * math.pi * 2.6 * t; f = lambda p, s: tuple(e * v for v in (s * 0.05 * math.sin(ph + p), 0.07 + 0.07 * math.sin(ph + p + 1.2), 0.17 * math.sin(ph + p)))
    return K.apply_clip(joints, base, t, ch, off, ro, foot_gain=1.15, extra={"Foot_L": f(0.0, -1), "Foot_R": f(math.pi, 1)})
def idle_at(joints, base, t, ch): R.apply_pose(joints, base, t, ch); return 0.0
CLIPS = [dict(name="Scared_jump", fn=pose_at, T=T, fps=60, loop=False)]     # 60 fps keys: fast waving/shaking loses ~3.5x less between keys than at 30

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."; os.makedirs(out, exist_ok=True)
    ch = G.load_character(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "characters", "knight.py"))
    R.write_rigged_glb(ch.build(), os.path.join(out, "knight_clips_rigged.glb"), ch, clips=CLIPS)
    if len(sys.argv) > 2 and sys.argv[2] == "glb": sys.exit(0)
    P = K.Poser(ch, pose_at); I = K.Poser(ch, idle_at)
    K.check_clip(P, ch, T, planted_when=lambda t: t < 0.3 or t > 1.3)
    print(K.make_panel_gif(ch, [("idle", I, T, None), ("scared jump", P, T, None)], os.path.join(out, "knight_idle_jump.gif"), workers=4)[0][0])
