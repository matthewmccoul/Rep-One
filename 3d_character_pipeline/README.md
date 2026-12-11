# Procedural 3D character pipeline (Python only, no Blender)

Build a game-ready creature from nothing but Python: **model → preview → fix the stance →
rig → animate → GIF**. Works for any articulated character (biped, quadruped, spider-robot,
tentacled thing…). The scripts are a character-agnostic engine; each creature is one small file you write
(`reference/characters/`). Three example creatures are included (a goblin, a knight and an 8-legged robot).

## What you produce
| File | What |
|---|---|
| `<name>.glb`, `.obj`+`.mtl` | static model (rest pose), node-per-joint |
| `<name>_rigged.glb` | skinned mesh + skeleton + looping `Idle` animation |
| `<name>_preview.png` | front-3/4, side, back views |
| `<name>_idle.gif` | looping animation preview (two camera views) |

## The process, in order — read each file as you reach that step
| # | File | Step |
|---|---|---|
| 1 | `01_setup_and_conventions.md` | check tools, how to view images, coordinate/rotation conventions |
| 2 | `02_modeling.md` | build the mesh from primitives into a joint tree |
| 3 | `03_preview_rendering.md` | software renderer: see what you made (used at every later step) |
| 4 | `04_stance.md` | **assess → plan → execute** a natural rest pose; measure, don't eyeball |
| 5 | `05_rigging.md` | skin the mesh to the skeleton and write the GLB |
| 6 | `06_animation.md` | looping idle with planted feet (IK), exported as glTF animation |
| 7 | `07_gif.md` | render frames, encode the GIF, check it, deliver |
| 8 | `08_clips.md` | action clips: keyed poses, planted/airborne feet, overlays, held-object edge check |
| 9 | `09_gait_and_shape_change.md` | walk gaits, many-bone legs, curl/fold shape changes |
| 10 | `10_panel_gifs.md` | multi-clip, multi-view GIFs (e.g. 4-panel: idle + action) with one fixed camera |
| — | `A_worked_example.md` | optional: the one character this was developed on (numbers, what actually happened) |

`reference/` holds the toolbox. **Engine (no creature is named in it):** `model_lib.py`,
`rig_lib.py`, `clip_lib.py` (clips, IK, panel GIFs),  `check_lib.py`, `verify_glb.py`, `run_pipeline.py`. **Characters:**
`characters/_template.py` (start here), `goblin.py`, `knight.py`, `spiderbot.py`, `dragon.py`, `snowman.py`. Clip examples: `reference/clips/` (goblin attack, knight scared jump, spider walk/ball, dragon fire breath with flame, snowman hop-and-wave with squash). A character is one file with
`build()`, `pose(t)` and a `SPEC` dict of facts about the creature (its ground contacts, body
volumes, limbs…). **You write that one file; you do not edit the engine.**

**The engine is optional.** It handles creatures whose ground contacts are 3-joint chains.
For anything else (8 legs with 3+ segments, wings, no ground contact…): leave `contacts`
empty, pass your own function in `SPEC["hooks"]` (`settle`, `apply_pose`, `checks`), or write
your own script for that step. Every engine function works standalone, and the steps and
checks in these docs are the method, not the scripts.

## Golden rules
1. **Look *and* measure.** Renders catch what numbers miss; numbers catch what eyes miss.
2. **Never assume a rotation sign.** Probe it (01), especially for mirrored left/right.
3. **Solve, don't tune** anything geometric (feet level, grounded, planted); author only the art.
4. **Verify every output file independently** (re-skin the GLB, count GIF frames, view the result).
5. **Say what you didn't test.** Items marked **[untested]** have never been run.

## Quick start
```bash
cd reference
python3 run_pipeline.py characters/_template.py OUT              # whole pipeline on a stand-in (~1 min)
cp characters/_template.py characters/mine.py                     # then edit build(), pose(), SPEC
python3 run_pipeline.py characters/mine.py OUT model check        # model + preview + stance checks: fix the stance first
python3 run_pipeline.py characters/mine.py OUT rig gif verify     # rigged GLB, idle GIF, independent verification
```
`OUT` is created if missing. Steps: `model check rig gif verify` (default: all, in that order).
`characters/_template.py` documents every `SPEC` field and the escape hatches.

## Status
- Engine character-agnostic; checked on the goblin, knight, template, a no-contacts creature and (by test agents) a manticore, a European dragon and a snowman.
- **Animation steps 08-10** (`clip_lib.py`): written from how the goblin attack, knight scared jump and spider walk/ball were made, then tested **blind twice**
  (six agents, with and without the worked examples in `reference/clips/`): each built a creature (manticore, dragon, snowman) with an idle, an action
  clip and a 4-panel GIF. They found the defects fixed in this revision (verify on key times, `ik_solve` with two angles on one node, camera fitting over every frame,
  `model_lib.render` cropping long creatures, `contacts` optional, per-foot planted checks, `spec_fn` for squashing bodies, palette `vivid=`...). **The fixes were
  tested on the cases the agents reported.** A **third blind round** (frog, octopus, penguin; real folder with examples; clips had to be inside the `.glb`) was then run: all three built an idle plus an
  action clip as glTF animations with no engine edits, and passed verify, the Khronos validator (0 errors, 0 warnings) and three.js (< 2e-7 m). It found more gaps (hidden parts in the static model, idle with
  joint scale, no-contact check output, missing recipes); those are fixed or documented in this revision (08 Recipes R1-R6, `clip_lib.aim_chain/anchor_world/reach_chain/contact_sheet/idle_pose`), **and
  the fixed folder has not been blind-tested again**. The recipe helpers were unit-tested on the goblin and the five examples re-verified; R1-R4 snippets come from the agents' working clips.
- **Engines: see `11_engine_notes.md`** (what the file looks like and why, what is based on Unreal forum reports, what is untested). The exporter's default `profile="unreal"` keeps every node's bind scale at 1.
- **Clips are exported into the `.glb`** as named glTF animations (`CLIPS`, see 08 step 13). Checked by `verify_glb.py`, the Khronos glTF-Validator (0 errors, 0 warnings) and a three.js playback comparison (`reference/external_check/`) on goblin, knight and spider. Spider's Ball clip exercises translation channels on non-root joints.
- **Not tested:** import into Unity/Unreal/Godot/Blender. **Joint scale** (`clip_lib.set_scale`) squashes/stretches/hides parts and exports as scale channels (tested on the goblin: verify, validator, three.js). **Opacity** (per-material alpha, per-frame fades) renders in the GIFs and exports: static alpha as `alphaMode BLEND`, animated alpha as a sidecar JSON (and optionally `KHR_animation_pointer` channels), 08 R7. Tested on a snowman squash and a dragon flame built this way (leaf joint per squashing/appearing part; flame hidden by `rest_scale`). The Khronos validator also caught zero-length normals in older exports; `smooth_normals`/`flat_normals` now never return one.
- Earlier blind tests used the goblin-named scripts kept in `archive/goblin_oriented_bak/`. Details and limits: `A_worked_example.md`.
