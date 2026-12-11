#!/usr/bin/env python3
"""run_pipeline.py <character.py> <OUT> [steps...] [--clips clips_file.py]   steps: model rig gif check verify  (default: all)

  model   static GLB + OBJ + 3-view preview.png         (model_lib)
  check   rest-pose and whole-loop stance checks        (check_lib)   <- run BEFORE rig/gif, fix the stance first
  rig     rigged GLB with looping Idle animation        (rig_lib)
  gif     idle GIF                                      (rig_lib)
  verify  independent re-skin of the rigged GLB         (verify_glb)
Each step is independent; replace any of them with your own script if the creature needs it."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import model_lib as G, rig_lib as R, check_lib as C

def main():
    if len(sys.argv) < 3: sys.exit(__doc__)
    argv = sys.argv[:]; clips = None
    if "--clips" in argv: i = argv.index("--clips"); clips = argv[i + 1]; del argv[i:i + 2]
    ch = G.load_character(argv[1], clips); out = argv[2]; steps = argv[3:] or ["model", "check", "rig", "gif", "verify"]
    name = ch.SPEC["name"]; os.makedirs(out, exist_ok=True)
    if "model" in steps:
        root = ch.build(); G.write_glb(root, f"{out}/{name}.glb", name)
        wm = G.world_meshes(root); G.write_obj(wm, f"{out}/{name}.obj", name)
        allv = np.vstack([m.v for m, *_ in wm])
        print(f"parts={len(wm)} tris={sum(len(m.f) for m, *_ in wm)} verts={len(allv)} bounds min {allv.min(0).round(3)} max {allv.max(0).round(3)}")
        G.render(wm, f"{out}/{name}_preview.png")
    if "check" in steps: C.run_checks(ch)
    if "rig" in steps:
        nj, nc, nk = R.write_rigged_glb(ch.build(), f"{out}/{name}_rigged.glb", ch); print(f"joints={nj} animated_channels={nc} keys={nk}")
    if "gif" in steps:
        n, sz = R.make_gif(ch.build(), ch, f"{out}/{name}_idle.gif"); print(f"gif written: {n} frames {sz}")
    if "verify" in steps:
        import verify_glb; verify_glb.main(argv[1], out, clips)

if __name__ == "__main__":
    main()
