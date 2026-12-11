"""Example clip (opacity): the spider robot stands in its idle and fades to 0% opacity, 4.8 s (hold 0.6 s, fade 0.6 -> 3.6 s, invisible to the end).
Opacity is per MATERIAL per frame: K.set_alpha(material, a) multiplies the material's authored alpha by a (0 = invisible). Every frame must call it again
(the materials are re-registered before each frame). Exported to the .glb as a KHR_animation_pointer channel on each material's baseColorFactor.
Run: python3 clips/spiderbot_fade.py OUTDIR      (clip check + <name>_clips_rigged.glb + checkerboard GIF)"""
import sys, os; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, ".."))
import numpy as np, model_lib as G, rig_lib as R, clip_lib as K
ch = G.load_character(os.path.join(HERE, "..", "characters", "spiderbot.py"))
T = 4.8

def fade_at(joints, base, t, ch_):
    R.apply_pose(joints, base, t, ch_)                                   # the ordinary idle motion keeps running while it fades
    a = 1.0 - K.ramp(t, 0.6, 3.6)
    for name in ch_.SPEC["materials"]: K.set_alpha(name, a)
    return 0.0

CLIPS = [dict(name="Fade_out", fn=fade_at, T=T, fps=30, loop=False)]

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "out"; os.makedirs(out, exist_ok=True)
    R.write_rigged_glb(ch.build(), os.path.join(out, "spiderbot_fade_rigged.glb"), ch, clips=CLIPS)
    if len(sys.argv) > 2 and sys.argv[2] == "glb": sys.exit(0)
    P = K.Poser(ch, fade_at); I = K.Poser(ch, K.idle_pose); K.check_clip(P, ch, T)
    print(K.make_panel_gif(ch, [("idle", I, T, None), ("fade to 0%", P, T, None)], os.path.join(out, "spiderbot_fade.gif"), workers=4, checker=16)[0][0])
