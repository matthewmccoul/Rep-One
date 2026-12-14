# Round 2: Unreal canary tests (for the local agent)

Thanks for round 1: your report was thorough and the PIE-world renders gave us real visual proof. Round 2 tests the pipeline itself, not just isolated features.
Context: the product is a procedural character pipeline (`3d_character_pipeline/`). Unreal Engine (5.8.3) is the engine target for now. The goblin is only one of several test characters.

## Setup
- Fetch this branch (`unreal-canary-round2`) from `https://github.com/matthewmccoul/Rep-One`. Everything below is under `3d_character_pipeline/engine_tests/unreal_canary/`. Do not read `claude_account_backup/` (not present on this branch anyway).
- Reuse your round-1 PIE render harness (your scripts are on branch `unreal-canary-results`, `results/scripts/`).
- Throwaway Unreal project only. No Computer Use. Avoid any action that needs user approval; the user will not be there to answer, so work autonomously.
- First, fix the hazard in your project's `CanaryProj/Content/Python/init_unreal.py`: it re-renders and quits the editor on every launch. Make it run only when an environment variable is set, and stop hard-coding `C:\UnrealCanary` paths.
- Corrections to round 1 docs: the c3 scale animation is on `Tip` (your measurement was right, my notes said `Puff`). Visual confirmation is REQUIRED for everything below.

## Tests, in this order
1. **Facing direction: `glb/c8_facing_nose_on_plus_z.glb` (new).** A cube body with a long red nose on source +Z (the glTF front), a yellow arm toward +X and a green ball (`Puff`) toward -X. Report which Unreal axis the nose points along, and which way the arm and ball go. Render it from the front, side and top. Say whether the imported character faces Unreal's forward (+X) or needs a yaw rotation at import (and how much).
2. **Loop hitch.** For each `Idle` (c1, c8 and the characters below), compare the pose at the last frame with the pose at the first. The source Idle has 61 keys over 2.0 s (first and last equal, so the loop closes) and Unreal reported 60 frames in round 1. State whether the loop closes or hitches, with the numeric bone-position difference between last and first frame, and whether Unreal dropped the final key or kept it.
3. **Real characters: `characters_glb/<name>/<name>_rigged.glb`.** Import each with default settings: `dragon` (clips Idle, Fire_breath; hidden flame parts with translucent materials), `spiderbot` (Idle, Walk, Ball), `knight` (Idle, Scared_jump), `snowman` (Idle, Hop_and_wave), `goblin` (Idle, Attack), `octopus` (Idle, Jet_and_ink; the ink is an animated-opacity part, so expect the fade not to play; `octopus_rigged_opacity.json` is its sidecar). All six pass the Khronos validator with 0 errors and 0 warnings. For each one, report:
   - bone count and parent hierarchy (should match the glTF node tree; the dragon has 54 joints, spiderbot 47, octopus 54, knight 18, snowman 15, goblin 19)
   - skinning: pose or play a clip and render it, and say whether the mesh follows the bones with no stretched triangles
   - materials, and which are translucent (dragon `fl_y`, `fl_o`, `fl_r`; octopus `ink`)
   - hidden parts: dragon flame and sparks, hidden in Idle and visible during Fire_breath. Does that happen?
   - every animation asset name and duration, and any engine warnings or errors during import
4. **Naming.** On the characters, confirm the round-1 naming result: multi-clip files give `<file><ClipName>` assets with no separator. Do any names get truncated?

## Reporting rules
- **Motion must be shown as motion.** This project tests animation with GIFs, so stills are not enough. For EVERY animation asset you import (every clip of every canary you run this round and every character), capture a frame every 1/30 s of the clip playing in your PIE world, with the camera fixed, and save a GIF (`results_r2/gifs/<asset>.gif`, looping, about 15 to 30 fps, readable size). For long clips a 2x time-lapse is fine if you say so. Then look at the GIFs and frames yourself and describe the motion you see: does it match the source clip (Idle breathing/sway, Fire_breath, Walk, and so on), does it loop cleanly, does anything pop or stretch? The loop-hitch test (2) must be judged from these frames as well as the numbers.
- For every test give images (frames or contact sheets) and say what you see in them yourself. Numbers alone are not accepted for visual assets.
- Separate what you measured from what you inferred. List what you did not test.
- Do not claim an Unreal API is missing unless you checked Epic's documentation (round 1: Epic documents `PoseableMeshComponent` for Python).
- Write `results_r2/REPORT.md` (plus images, logs and scripts) in this folder. Commit locally, and push only to branch `unreal-canary-results-r2`. Do not push to any other branch.
