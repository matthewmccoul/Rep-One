"""Canary pack: tiny rigged .glb files, each isolating ONE feature, built with the real exporter (rig_lib.write_rigged_glb).
Import each into the engine; the README says what you should see. A failure points at exactly one feature."""
import sys, os, math, types; sys.path.insert(0, os.environ.get("PIPELINE_REFERENCE", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "reference")))
import numpy as np
import model_lib as G, rig_lib as R, clip_lib as K
from model_lib import Node, T, ellipsoid, box
OUT = sys.argv[1] if len(sys.argv) > 1 else "out"; os.makedirs(OUT, exist_ok=True)

def mats(alpha_puff=1.0):
    return {"body": ((0.2, 0.5, 0.9, 1), 0.6, 0.0), "arm": ((0.9, 0.7, 0.1, 1), 0.6, 0.0), "tip": ((0.9, 0.2, 0.2, 1), 0.6, 0.0),
            "puff": ((0.2, 0.9, 0.3, alpha_puff), 0.6, 0.0)}

def make(name, clips, alpha_puff=1.0, hidden_puff=False, idle=True, nose=False, **kw):
    spec = dict(name=name, materials=mats(alpha_puff), pelvis="Hips", loop_seconds=2.0, fps_keys=30, contacts=[], limbs=[], body_volumes=[])
    def build():
        root = Node("Root"); hips = root.child(Node("Hips", (0, 0.5, 0))); hips.add(T(box(0.3, 0.3, 0.2), (0, 0, 0)), "body")
        arm = hips.child(Node("Arm", (0.2, 0.1, 0), (0, 0, -90))); arm.add(T(box(0.08, 0.4, 0.08), (0, -0.2, 0)), "arm")      # hangs along -Y, rotated to point +X
        tip = arm.child(Node("Tip", (0, -0.4, 0))); tip.add(T(ellipsoid(0.07, 0.07, 0.07, 12, 8), (0, 0, 0)), "tip")
        puff = hips.child(Node("Puff", (-0.3, 0.2, 0))); puff.add(T(ellipsoid(0.12, 0.12, 0.12, 12, 8), (0, 0, 0)), "puff")
        if nose: hips.child(Node("Nose", (0, 0.05, 0.1))).add(T(box(0.06, 0.06, 0.3), (0, 0, 0.15)), "tip")   # long red nose on the +Z (front) side
        if hidden_puff: puff.rest_scale = np.full(3, 1e-3)
        G.settle(root, spec); return root
    ch = types.SimpleNamespace(SPEC=spec, build=build, CLIPS=clips)
    ch.pose = (lambda t: ({"Arm": (0, 0, 8 * math.sin(2 * math.pi * t / 2.0))}, (0, 0.01 * math.sin(2 * math.pi * t / 2.0), 0))) if idle else (lambda t: ({}, (0, 0, 0)))
    G.set_materials(spec["materials"]); R.write_rigged_glb(build(), f"{OUT}/{name}.glb", ch, **kw); return ch

def wave(j, b, t, ch):
    K.reset(j, b); by = {n.name: n for n, _ in j}; by["Arm"].rot = (0, 0, b[2][0][2] + 60 * math.sin(2 * math.pi * t / 1.5)); return 0.0
def spin(j, b, t, ch):
    K.reset(j, b); by = {n.name: n for n, _ in j}; by["Hips"].rot = (0, 360 * t / 1.5, 0); return 0.0
def pulse(j, b, t, ch):
    K.reset(j, b); K.set_scale(j, "Tip", 1 + 0.8 * math.sin(2 * math.pi * t / 1.5)); return 0.0
def appear(j, b, t, ch):
    K.reset(j, b); K.set_scale(j, "Puff", 1e-3 + (1 - 1e-3) * K.ramp(t, 0.2, 1.0)); return 0.0
def slide(j, b, t, ch):
    K.reset(j, b); by = {n.name: n for n, _ in j}; by["Puff"].pos = b[4][1] + np.array([0, 0, 0.3 * math.sin(2 * math.pi * t / 1.5)]); return 0.0
def fade(j, b, t, ch):
    K.reset(j, b); K.set_alpha("puff", 1 - K.ramp(t, 0.2, 1.3)); return 0.0
C = lambda n, f: dict(name=n, fn=f, T=1.5, fps=30, loop=False)
make("c1_one_animation_rotation", [])                                                    # Idle only: rotation + pelvis translation
make("c2_three_animations", [C("Wave", wave), C("Spin", spin)])                          # Idle + Wave + Spin in one file
make("c3_scale_channel", [C("Pulse", pulse)])                                            # the red tip ball scales 0.2x..1.8x
make("c4a_hidden_by_scale_keys_unreal_profile", [C("Appear", appear)], hidden_puff=True)                  # green ball: node scale 1, hidden by a scale channel (Idle too), grows in 'Appear'
make("c4b_hidden_by_node_scale_gltf_profile", [C("Appear", appear)], hidden_puff=True, profile="gltf")     # same, but the node itself has scale 1e-3 (micro-scale joint)
make("c5_static_translucent_material", [], alpha_puff=0.4)                               # green ball at 40% opacity, no animation
make("c6a_animated_opacity_sidecar_only", [C("Fade", fade)])                             # fade lives only in c6a_..._opacity.json (default)
make("c6b_animated_opacity_pointer", [C("Fade", fade)], opacity="both")                  # fade also as KHR_animation_pointer channels
make("c7_translation_channel_non_root", [C("Slide", slide)])                             # green ball slides 30 cm along Z (translation on a child joint)
make("c8_facing_nose_on_plus_z", [], nose=True)                                          # long red nose on source +Z (= glTF front); static-ish Idle only: which way does it point in Unreal?
print(sorted(os.listdir(OUT)))
