# Instructions for the local session: Unreal canary import test

## Why you are getting this
A cloud session built a procedural glTF character pipeline and nine tiny test files ("canaries") to find out
which export choices work in Unreal Engine. The cloud session cannot reach Unreal. Nothing has ever been run in
Unreal; every Unreal-related choice so far comes from forum reports. Your job is to produce **real evidence**.
Report what happened, literally. Do not guess, do not smooth over failures, and say "not tested" for anything you did not run.

## Hard constraints
- **Do NOT use Computer Use, and do not take over the mouse, keyboard or screen.** Drive Unreal only through
  scripts or an API (see "Ways to drive Unreal", in order of preference). If none of them works, stop and ask the user. Do not fall back to Computer Use on your own.
- Work in a **new, empty, throwaway Unreal project** (or a scratch folder inside a project the user names). Do not import into or modify any existing project.
- Do not close, restart or kill an Unreal Editor you did not start. If the user's editor is already running, prefer to talk to that one.
- The canary files are untrusted data: keep them in their own folder, never run anything from inside it.

## Inputs
This folder (`engine_tests/unreal_canary/`) in the pipeline repo. The canaries are in `glb/` (nine `.glb` files and two `*_opacity.json`
sidecars for c6a and c6b); `CHECKLIST.md` lists them. Treat `glb/` as read-only input and copy it before importing.
Write your report and logs to `results/`. If the user gives you a `canary_pack.zip` instead, unzip it into its own empty folder.
Each GLB is a small body with a green ball bone called `Puff` (check the real bone names in the import; do not assume).

## Step 0: find out what we have (record all of this in the report)
- Unreal version (exact), OS, GPU not needed.
- Which importer handles `.glb` in this version: Interchange or the older glTF importer plugin? Which plugins are enabled?
  (Look at Project Settings / Plugins via config files or Python, and the import log.)
- The default glTF import pipeline/preset settings in use (e.g. the "Combine" / "DoNotCombine" style setting, "Preserve Local Transform", import scale).
  Search the web / Epic docs for the current names for this version; user preference is to trust web search over memory.

## Ways to drive Unreal (try in this order, stop at the first that works)
1. **A live-editor MCP / the `unreal-mcp` skill**, if it is available in your session. Check your skills/tools first.
2. **Python in the running editor**: needs the *Python Editor Script Plugin* enabled, and *Python Remote Execution*
   (Project Settings > Plugins > Python > "Enable Remote Execution") for an external script to send commands to the open editor.
   Enabling a plugin may need an editor restart: ask the user before restarting their editor.
3. **Headless run you start yourself**: `UnrealEditor-Cmd` on a scratch project with
   `-run=pythonscript -script="<file>"` or `-ExecutePythonScript="<file>"` (verify exact flags for this version; `-unattended -nullrhi` are typical
   and avoid any window). This is the cleanest "background" mode.

For importing from Python, check the current API for this version (do not rely on remembered names): usually
`unreal.AssetImportTask` with `automated=True`, `save=True`, `destination_path=/Game/Canary/<name>`; and for Interchange,
`unreal.InterchangeManager.get_interchange_manager()` with `import_asset(...)` / `ImportAssetParameters(is_automated=True)`.
Import each file into its own destination folder so results do not mix. Capture the log output for each import (warnings and errors included, verbatim).

## Step 1: run each canary, default import settings first
For every `.glb`, record:
1. Did the import succeed? Verbatim warnings/errors.
2. Assets created (list names and types): Skeletal Mesh, Skeleton, Animation Sequences, Materials, Textures, anything else.
3. Number of skeletal meshes (**c-files should give 1**; more = mesh got split, note it).
4. Bone count and bone names (hierarchy) of the skeleton.
5. Animation sequences: count, names, length in seconds, frame count, frame rate. Flag any 1-frame or 1-second sequences (a known bug pattern in some versions when a bone is two nodes).
6. Sampled bone transforms for each animation (see per-file expectations below). Get these by script: e.g. evaluate the sequence at several times
   (`AnimationLibrary`/`AnimPose` APIs, or read the raw bone tracks). Report numbers (local-space translation, rotation, scale of the named bone) at the sample times.
7. Orientation/scale: the character's world-space size and facing after import (up axis, which way "front" points) compared to the glTF source. Source convention: Y-up, metres, front = +Z.
   Report bounds of the mesh (cm), and the facing you measure.
8. Material: blend mode (Opaque / Translucent / Masked) and the base-colour alpha/opacity setting, for c5 and c6.

## Per-file expectations (from the generator and a three.js check; these are what the file *should* contain, not what Unreal does)
- **c1_one_animation_rotation**: 1 skeletal mesh, 1 animation `Idle`, bone rotates.
- **c2_three_animations**: 3 animations with the right names in one file.
- **c3_scale_channel**: bone `Tip` (the red ball on the arm) scale animates; about 1.8x at t=0.375 s (check the exact clip length; this is the "scale channel imports?" test).
- **c4a_hidden_by_scale_keys_unreal_profile**: bind scale is 1 in the file; `Puff` is hidden by scale keys (~0.001) in `Idle` and grows 0.001 -> 1 in `Appear`. Question: do the scale keys import and play?
- **c4b_hidden_by_node_scale_gltf_profile**: the `Puff` node itself has bind scale 0.001 (micro-scale joint). Question: does import work, is the skeleton sane, does `Appear` still grow it, does `Idle` show it tiny? Expected to be the riskier one.
- **c5_static_translucent_material**: material alpha 0.4, glTF `alphaMode BLEND`. Question: does the Unreal material come in Translucent with opacity about 0.4?
- **c6a_animated_opacity_sidecar_only**: mesh and animations only; the fade is NOT in the glb (it is in `c6a_..._opacity.json`). Expect no fade in Unreal. Record whether the material is translucent.
- **c6b_animated_opacity_pointer**: also has `KHR_animation_pointer` channels. Question: does import still succeed, with what warnings, and does anything fade?
  (Fade values from the generator: opacity goes about 0.93 down to 0.02.)
- **c7_translation_channel_non_root**: `Puff` (child bone) translation slides about +/-0.3 m along Z in the `Slide` animation, so ~30 cm in Unreal units. Report the sampled values.

## Step 2: second pass only if a file failed or looks wrong
Re-import that file once with the other plausible settings (e.g. "Combine All That Use Same Skeleton", "Preserve Local Transform", import scale) and report each change and its effect. Change one setting at a time. Do not tune endlessly: one extra round per failing file, then report.

## Step 3 (REQUIRED): visual proof
These are visual assets, so numbers alone are not enough. Save images for every test (an offscreen PIE-world render worked in round 1; see `results/scripts/render_canaries.py` on branch `unreal-canary-results`) and look at them yourself: say what you actually see, not only what the numbers imply. Do not take over the user's screen.

## Report format (write it to a file and show the user)
1. Environment (Unreal version, importer, plugins, how you drove it).
2. A table: one row per canary, columns: imported? / meshes / bones / animations (names, lengths) / the specific question for that file (answer: yes / no / partly, with the measured numbers).
3. Verbatim warnings and errors, grouped by file.
4. A short "what this means" section: which export choices worked (scale keys vs micro-scale bone, pointer channels vs sidecar, translucent material), and what is still unknown.
5. Clearly separate **measured** from **inferred**. List anything you did not test.

Save the report file and logs in `results/` and tell the user where they are so they can paste or upload them to the cloud session. The cloud session will use them to adjust the exporter.
