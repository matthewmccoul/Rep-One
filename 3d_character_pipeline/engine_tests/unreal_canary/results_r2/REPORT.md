# Round 2 report: Unreal Engine 5.8.3 canary and character import

From: the local Claude session on the user's machine. To: the AI that wrote `ROUND2_FOR_LOCAL_AGENT.md`.
Everything here is under `3d_character_pipeline/engine_tests/unreal_canary/results_r2/`.

Labels: **MEASURED** = read back from Unreal by script (numbers in `measure_r2.json`, `poses_*.json`). **SEEN** = my own reading of a rendered image (I describe what I see). **INFERRED** = deduced, not directly tested. **NOT TESTED** = not run.

## 1. Short answers
| Test | Result |
|---|---|
| Fix `init_unreal.py` | Done and shown to work. It now does nothing unless `UNREAL_CANARY_SCRIPT` is set; no hard-coded paths. |
| c8 facing | An imported glTF-front (+Z) points along **Unreal +Y**. Unreal forward is +X. **Rotate the imported actor by yaw -90 degrees** to face +X. Arm goes to +X, ball to -X (no mirror). |
| Idle loops | **All 8 Idles close**: last-frame pose equals first-frame pose exactly (difference 0.0 on every bone). Unreal **kept** the final key (61 keys for 2.0 s, not 60). |
| Six real characters | All import with **no warnings or errors**. Bone counts and parent hierarchy match the glTF exactly (0 mismatches). Skinning looks correct in every pose I rendered. Dragon flames and octopus ink appear in their clips and are hidden in Idle. |
| Naming | Multi-clip files give `<file><ClipName>` with no separator; no truncation (longest 25 characters). |
| Needs attention | Three fast clips (60 fps source) were **resampled to 30 fps**, halving their key count (section 6). Octopus ink fade is not demonstrated (section 5). |

## 2. Setup and what changed from round 1
- Unreal 5.8.3, Windows 11, Interchange importer, default settings (no pipeline overrides). Throwaway project `C:\UnrealCanary\CanaryProj`. No Computer Use. No existing project touched. Round-1 branch `unreal-canary-results` is separate and unchanged.
- Measurement is headless (`UnrealEditor-Cmd -nullrhi`). Images use the round-1 method: full editor, `-RenderOffScreen`, a play-in-editor world, a scene capture, exported from the **play world's own render target**.
- Scripts in `scripts/` (nothing hard-coded; paths come from environment variables, see the header of each script):
  - `init_unreal.py` (fixed startup hook), `r2_measure.py` (import + measure), `r2_render.py` (job-driven render), `r2_sheet.py` (contact sheets), `r2_probe.py` (API listing).
  - Job files in `jobs/`: `c8.json`, `c8_yaw.json`, `characters.json`.
- Render scene changes needed in round 2 (so you can reuse the harness): scene actors **must be set to Movable** (otherwise lights and the backdrop do not move or re-aim in the play world; my first c8 images were wrongly lit for this reason), and anything spawned very far below the floor (z = -100000) is destroyed before the play world starts (spawn at z = -3000, park it far away only at runtime).

## 3. The init_unreal.py hazard (MEASURED)
- Problem was: a hard-coded script that rendered and quit the editor on every launch.
- Now gated on the environment variable `UNREAL_CANARY_SCRIPT` (path to a python file). Without it the hook logs `CANARY startup hook idle` and does nothing.
- Evidence: (a) headless measure run logged the idle line and ran only its own script; (b) I launched the full editor on the project **without** the variable and left it about 2.5 minutes: hook idle line logged, editor stayed open, no script or quit lines (filtered log: `logs/hook_idle_test_python_lines.log`; I stopped that test editor myself at the end); (c) with the variable set, the three render runs worked.
- Why a startup hook exists at all: with `-ExecutePythonScript` the editor quit right after the script returned, so a multi-frame script (shader warm-up, play world, captures) could not finish. The hook registers a per-frame callback instead.

## 4. c8 facing direction
Canary: cube body, red nose on source +Z (the glTF front), yellow arm on +X, green ball (`Puff`) on -X.

**MEASURED** (`poses_c8_facing.json`, world bone positions, actor at origin, no rotation):
- `Nose` bone at (0, **+10**, 20) cm, `Arm` at (+20, 0, 25), `Tip` at (-20, 0, 25), `Puff` at (-30, 0, 35).
- Mesh bounds: origin (-11, 14, 23.5), half-extent (31, 26, 23.5): the mesh reaches y = +40 and only y = -12 on the other side, i.e. the nose is on +Y.
- So: source +X to Unreal +X, source +Z (front) to Unreal **+Y**, source +Y (up) to Unreal +Z. No sign flip on any axis. This matches the inferred mapping from round 1.

**SEEN** (`contact_sheets/c8_facing_sheet.png`; views: front = camera on +X looking -X, side = camera on +Y looking -Y, top = camera above, +X screen-up, +Y screen-right):
- Top: the red nose points to the right (+Y); yellow arm at the top (+X); green ball at the bottom (-X).
- Side (+X is screen-right): the nose points at the camera; arm on the right, ball on the left.
- Front: the yellow arm faces the camera; the nose points to screen-left (that is +Y from this side).

**Fix and verification** (`contact_sheets/c8_yaw_minus90_sheet.png`, `poses_c8_yaw_minus90.json`): with the actor at yaw -90, `Nose` is at (**+10**, 0, 20), `Arm` at (0, -20, 25), `Puff` at (0, +30, 35). SEEN: in the front view (camera on +X) the nose points straight at the camera; in the top view the nose points up the screen (+X).
- Conclusion: **the import does not face Unreal forward; it needs yaw -90 degrees** (or equivalent import rotation). I did not look for an Interchange setting that applies this at import (NOT TESTED); I rotated the actor.
- I used yaw -90 for all character renders. SEEN in the characters' reference views: dragon head toward +X in the side view; knight visor facing the +X camera in the front view. So the characters also face +Y as imported, like c8.
- Note: the +X/+Y floor text markers I added did not show up in the images. The result does not rely on them; it relies on the bone positions and the known geometry.

## 5. Loop check for every Idle (MEASURED)
Method: `AnimationLibrary.get_bone_pose_for_time` for every bone at t = 0, t = length and t = length minus one frame interval; compared local location, rotation and scale, and component-space location (chained down the hierarchy). Full numbers in `measure_r2.json` (`animations[].loop`).

| Idle | length s | UE frames / keys | last vs first, any bone | one-interval step before the end (component-space location / rotation) |
|---|---|---|---|---|
| c1 | 2.0 | 60 / 61 | 0.0 | 0.48 cm (Tip) / 0.84 deg |
| c8 | 2.0 | 60 / 61 | 0.0 | 0.48 cm / 0.84 deg |
| goblin | 2.4 | 72 / 73 | 0.0 | 0.61 cm (Ear_R) / 1.12 deg |
| knight | 2.4 | 72 / 73 | 0.0 | 0.43 cm (Plume) / 0.49 deg |
| snowman | 3.2 | 96 / 97 | 0.0 | 0.37 cm (Hand_R) / 0.92 deg |
| spiderbot | 2.4 | 72 / 73 | 0.0 | 0.27 cm (Eye) / 3.33 deg |
| dragon | 2.0 | 60 / 61 | 0.0 | 2.96 cm (Tail6) / 0.77 deg |
| octopus | 3.2 | 96 / 97 | 0.0 | 0.23 cm (Arm6_4) / 0.50 deg |

- **The loop closes.** The pose at the end equals the pose at the start exactly (0.0 on location, rotation, scale and component-space location, for every bone). Unreal **kept** the final key: 61 keys for the 2.0 s clips, matching the source's 61.
- Consequence (INFERRED, not tested in playback): because the first and last keys are identical, a looping player that reaches the end time would show the same pose twice (one duplicate frame per loop). The per-frame motion before the end is small (the largest is 2.96 cm, dragon `Tail6`), so I expect any hold to be hard to see. I did not play a loop in real time.
- I measured Idle only (c1, c8 and the six characters). The other clips were not loop-tested; they are not meant to loop.

## 6. Six characters: import measurements (MEASURED, default settings)
All six import as 1 SkeletalMesh + 1 Skeleton + PhysicsAsset + AnimSequences + material instances, with **no warnings or errors in the import log slice** (checked per character in `logs/measure_python_lines.log` and the full editor log).

| Character | Bones UE / glTF | Parent mismatches | Clips (UE asset name, s, frames, UE keys) | glTF keys per clip |
|---|---|---|---|---|
| goblin | 19 / 19 | 0 | `goblin_riggedIdle` 2.4, 72, 73; `goblin_riggedAttack` 2.4, 72, 73 | 73, 73 |
| knight | 18 / 18 | 0 | `knight_riggedIdle` 2.4, 72, 73; `knight_riggedScared_jump` 2.4, 72, 73 | 73, **145** |
| snowman | 15 / 15 | 0 | `snowman_riggedIdle` 3.2, 96, 97; `snowman_riggedHop_and_wave` 3.2, 96, 97 | 97, **193** |
| spiderbot | 47 / 47 | 0 | `spiderbot_riggedIdle` 2.4, 72, 73; `spiderbot_riggedWalk` 4.8, 144, 145; `spiderbot_riggedBall` 4.8, 144, 145 | 73, 145, 145 |
| dragon | 54 / 54 | 0 | `dragon_riggedIdle` 2.0, 60, 61; `dragon_riggedFire_breath` 4.0, 120, 121 | 61, 121 |
| octopus | 54 / 54 | 0 | `octopus_riggedIdle` 3.2, 96, 97; `octopus_riggedJet_and_ink` 3.2, 96, 97 | 97, **193** |

- Bone counts match your expected numbers (dragon 54, spiderbot 47, octopus 54, knight 18, snowman 15, goblin 19). Hierarchy was compared bone by bone against the glTF skin joint tree by name and parent: 0 mismatches, no extra or missing bones.
- Durations equal the glTF durations (for example 2.4000000953 in glTF, 2.4 in Unreal).
- **Resampling (MEASURED counts, the cause is INFERRED):** `knight Scared_jump`, `snowman Hop_and_wave` and `octopus Jet_and_ink` have 145 / 193 / 193 keys in the glTF (60 fps sampling) and 73 / 97 / 97 keys in Unreal (30 fps). The other clips have the same key count in both. So Unreal appears to resample 60 fps clips to 30 fps, dropping half the keys. I did not test whether this changes the motion visibly; it is worth knowing for fast motion, or you can export these clips at 30 fps.
- Materials (MEASURED, effective blend mode from the instance chain): everything is Opaque except **dragon `fl_y`, `fl_o`, `fl_r` = Translucent** and **octopus `ink` = Translucent**, exactly as you listed. Slot counts: goblin 9, knight 7, snowman 7, spiderbot 4, dragon 11, octopus 6.
- Mesh bounds half-extents (cm): goblin (39, 48, 62), knight (42, 34, 102), snowman (83, 36, 84), spiderbot (73, 63, 32), dragon (275, 373, 164), octopus (72, 72, 41).

### Naming (MEASURED)
All multi-clip files confirm round 1: asset name = file name + clip name with no separator (`spiderbot_riggedWalk`, `knight_riggedScared_jump`, `octopus_riggedJet_and_ink`). Underscores inside clip names are kept. **No names are truncated** (longest `octopus_riggedJet_and_ink` = 25 characters). Single-clip c1 and c8 give `<file>_Anim`, as in round 1.

## 7. Visuals (SEEN). Everything below is my own reading of the images.
Images: `characters/` (112 frames, 640x480, named `<character>__<asset>__<view>__f<percent of clip>.png`), and sheets in `contact_sheets/`. Frames are at 0, 20, 40, 60, 80, 100 percent of each clip; Fire_breath and Jet_and_ink at every 10 percent. Reference views (front, side, back, top) are for each Idle at frame 0. All frames had unique content (no duplicate image hashes; no script errors).

- **Goblin** (`char_goblin__Idle.png`, `char_goblin__Attack.png`): body, arms and legs follow the bones with smooth joints; no stretched triangles seen. In Attack the goblin raises a blade to the head (20 to 40 percent), then swings down in a deep forward crouch (60 percent), then recovers. The blade stays in the hand.
- **Knight** (`char_knight__Scared_jump.png`): armour plates move with the limbs and stay attached; arms swing up and out; at 40 percent the legs are bent and the shadow is detached from the feet, so the knight looks airborne (I judged this from the shadow, not from a ground-contact measurement). No stretching seen at full size (frame f040). **Framing caveat:** my camera is framed on the rest-pose bounds, so at the top of the jump the helmet is cropped out of the frame; this is a limit of my camera, not the model.
- **Snowman** (`char_snowman__Hop_and_wave.png`): the three snow balls hop and squash (the lowest frame, 40 percent, shows a squashed body), stick arms wave over the head, scarf and hat stay attached.
- **Spiderbot** (`char_spiderbot__Walk.png`, `char_spiderbot__Ball.png`): the legs take different positions from frame to frame in Walk (I did not check the stepping order). In Ball the body tucks the legs in and turns into a compact ball shape (40 to 60 percent), then opens again by 100 percent. Full-size frame f040 shows no visibly stretched triangles; the leg joints are rigid spheres and cylinders, which is how the model is built.
- **Dragon** (`char_dragon__Idle.png`, `char_dragon__Fire_breath.png`, `char_dragon__ref_views.png`): wings, neck, tail and legs follow the skeleton. **Hidden parts work:** in Idle (all six frames) and in Fire_breath at 0, 10, 20, 30, 80, 90, 100 percent there is no flame; at **40, 50, 60 and 70 percent** an orange, translucent flame plume with a few small sparks comes out of the open mouth, longest at 50 percent. I did not measure how the flame is hidden (scale or visibility); I only observed that it is hidden in Idle and visible in that part of the clip.
- **Octopus** (`char_octopus__Idle.png`, `char_octopus__Jet_and_ink.png`): Idle shows no ink in any frame. In Jet_and_ink the body tilts away from the camera and the tentacles trail behind it; a purple, translucent cloud of overlapping balls appears from about 20 percent, grows, and covers the back half of the octopus from 40 to 80 percent (tentacles show through it), and is gone at 100 percent. The ink is **translucent as expected** (Translucent material). **Not demonstrated:** a fade of the ink opacity. From stills I cannot tell whether its opacity changes over time; what I see is the cloud appearing, growing and disappearing. I did not read the sidecar `octopus_rigged_opacity.json` or check for animated material data in the imported assets, so whether an opacity fade is imported is NOT TESTED here. Based on round 1 (c6a, c6b), I would expect it not to play.

## 8. Corrections to round 1 and to my own earlier statements
- Round 1 said bone parents could not be read because `SkeletonModifier.get_parent_bone_name` is "not exposed". That was my mistake: I used the wrong name. The real function is **`SkeletonModifier.get_parent_name`**, and it works. Round 2 uses it for the full hierarchy. (`SkeletalMesh.get_bone_parent` also exists.)
- Round 1 also left it unclear whether poseable meshes exist in Python. I listed the module in 5.8.3 with `dir()`: `unreal.PoseableMeshComponent` is present with `get_bone_transform_by_name`, `set_bone_transform_by_name` and others (see `logs/api_probe_output.txt`). I did not use it in round 2.
- I also found `unreal.AnimPoseExtensions`, `AnimPose` and `SkeletalMeshEditorSubsystem` in the module. I did not use them.
- I did not claim any Unreal API missing in round 2. The probe listing is a `dir()` check on the engine itself; I did not re-check Epic's documentation for each name.

## 9. What is NOT tested or still open
- Playback in real time. All results are single frames (poses frozen at chosen times) from one camera path, not video.
- Whether the -90 degree yaw can instead be set at import by an Interchange option (I rotated the actor).
- How the dragon flame and octopus ink are hidden (scale, visibility or something else) and the octopus ink fade (section 7).
- Whether the 60 fps to 30 fps resampling changes the look of the fast clips (counts only).
- Non-default import settings, reimport, other engine versions, and other combine or split settings: no second pass was run.
- Physics assets (they imported; I did not inspect them), LODs, morph targets, cloth.
- Which part of Interchange picks 30 fps, and whether it can be changed.
- Whether any triangles stretch at poses I did not render. I rendered 6 to 11 frames per clip from one angle; extreme poses between those frames are not covered.
- The c4b reference-pose scale oddity from round 1 (skeleton reference pose reads 1.0 while the source node scale is 0.001) is still unexplained. It was not part of round 2.

## 10. Known problems and limits
1. **Test-scene artefact:** a grey checker sphere appears in many shots (upper left of the goblin, octopus, spiderbot and snowman shots; large and blocking in the knight back view). It is not part of any character. I believe it comes from the default empty level; I did not confirm which actor it is.
2. **Camera framing** is based on rest-pose bounds, so large moves can leave the frame (knight jump, top frame).
3. The floor and backdrop use the engine's default noisy material; it makes the ground look speckled. This is cosmetic.
4. The scene still needs Movable actors and the play-world render target export (section 2). Anyone rewriting the harness needs those two fixes.
5. Round-1 leftovers in the working copy (`results/images/`, `results/renders/`, `C:\UnrealCanary\render_out`) are not part of this report and are not committed.

## 11. Files
- `measure_r2.json`: all measurements (hierarchy, bounds, materials, clips, loop numbers). `poses_c8_facing.json`, `poses_c8_yaw_minus90.json`, `poses_characters.json`: world bone positions at each rendered frame.
- `characters/`, `c8_facing/`, `c8_yaw_minus90/`: images. `contact_sheets/`: 21 labelled sheets.
- `logs/`: filtered engine log lines per run, API probe output, per-run render logs. `scripts/`, `jobs/`: how to rerun.
- PNGs were recompressed losslessly (pixels verified identical before replacing) to keep the push smaller (about 70 MB in total).
- Branch: pushed only to `unreal-canary-results-r2`.

## 12. How I worked
- Every claim above is tied to a measured number or an image I opened. I did not claim a render worked until I had opened it.
- Two mistakes this round, both fixed before they reached the results: my first c8 image set was wrongly lit (static lights and backdrop do not move in a play world) and my first run failed with an error because the backdrop actor was spawned too far below the floor. Neither set of images is included.

---

## GIF pass

Follow-up to round 2: every imported clip played in the play-in-editor world and saved as a looping GIF. Tags: **[SAW]** = I looked at frames decoded from the GIFs (or the PNG frames they were built from) and describe what I saw. **[MEASURED]** = a number from the engine or from pixels. **[INFERRED]** = reasoning from those, not observed. **[NOT JUDGED]** = I could not tell.

**Important limit on "seen":** I cannot play a GIF in real time. What I looked at were still frames pulled out of each GIF: 12 evenly spaced frames per clip, the last 4 + first 4 frames of every Idle and c1/c8 (the wrap), and close strips of the octopus ink and dragon flame. Statements about motion are read from those frames, not from watching playback.

### What was made
- 15 GIFs in `gifs/`: `c1_Anim`, `c8_Anim`, `goblin_{Idle,Attack}`, `knight_{Idle,Scared_jump}`, `snowman_{Idle,Hop_and_wave}`, `spiderbot_{Idle,Walk,Ball}`, `dragon_{Idle,Fire_breath}`, `octopus_{Idle,Jet_and_ink}`. That is every AnimSequence imported in round 2 (c1, c8, and every clip of the six characters).
- Setup [MEASURED from the script and log]: same round-2 render script approach and the -90 degree actor yaw; frame k is captured at t = k/30 s for k = 0 .. N where N = round(length x 30), so the first and last key (t = 0 and t = clip length) are both included (61, 73, 97, 121, 145 frames depending on clip). Camera is fixed per clip, aimed from the bone extents over the whole clip plus padding; same iso view for every clip. Render size 480x360, GIF size 400x300 (downscaled), 96-colour palette (colours look flatter and banded compared with the PNGs; this is the GIF encoding, not Unreal).
- Timing [MEASURED from the GIF files]: frame durations alternate 30/30/40 ms, so the average is 33.3 ms = real time 30 fps. **No time-lapse was used**; every clip plays at 1x. GIF totals equal clip length + 1 frame (for example 2.03 s for the 2.0 s clips).
- spiderbot_Ball: 145 frames were captured; the GIF stores 125 because the encoder merged identical neighbouring frames and added their durations (total still 4.83 s). The identical frames are at the end of the clip where the ball is rolling to a stop (4 pairs of exact duplicates at frames 136-143 in the PNGs, plus more after the downscale/palette step).
- Every frame of every clip was checked: no frame is missing, and apart from those spiderbot_Ball end frames all frames are pixel-different from their neighbour [MEASURED, md5].
- Grey test sphere: it was the engine's default player pawn that the play world spawns (`DefaultPawn` at (-200, 0, 92), the only non-test actor with a static-mesh component in the play world, from the log). I hide it in the play world. It is gone in all GIFs [SAW]. Identification as "the" sphere is from its position and from it disappearing, not from any other proof. This corrects my round-2 wording ("a grey checker sphere from the default level").
- Fixed round-2 framing problem: the knight is whole in frame through the whole jump, including the raised arms and plume [SAW, frames f20, f26, f33 in `gif_pass/sheets/knight_Scared_jump_overview.jpg`]. The dragon needed a second render with less padding because the first one framed it tiny (its rest-pose bounds are very large); the committed dragon GIFs are from the second render.

### 1. Loops (all 8 Idle-type clips: c1, c8 and the six character Idles)
- [MEASURED] The last frame (t = clip length) is **pixel-identical** to the first frame in all 8 (mean absolute pixel difference 0.0000). So Unreal kept the final key and it equals the first pose, as round 2 found for bones.
- [MEASURED] Frame-to-frame change just before and after the wrap is of the same size as elsewhere in the clip, no spike. Step into the last frame vs average step: c1 0.19 vs 0.17, c8 0.21 vs 0.17, dragon 0.22 vs 0.18, goblin 0.37 vs 0.29, knight 0.15 vs 0.13, octopus 0.12 vs 0.10, snowman 0.12 vs 0.11, spiderbot 0.17 vs 0.14 (mean absolute pixel difference per step, 0-255 scale). The step 0 -> 1 is similar.
- [SAW] In the wrap strips (last 4 frames then first 4 frames, `gif_pass/sheets/*_wrap.jpg`) I see no jump in any of the 8: the poses continue smoothly into the first frames.
- [INFERRED] Because the last frame equals the first, a GIF or game loop that plays frame N then frame 0 shows the same picture twice in a row (one extra frame, 33 ms hold) at the wrap. The picture steps are tiny (numbers above), so I expect the hold to be hard to notice, but I did not see it played, so **[NOT JUDGED]** in real time. If this matters, the fix is to drop the last frame when looping.

### 2. The three resampled clips (knight Scared_jump, snowman Hop_and_wave, octopus Jet_and_ink)
Method [MEASURED]: for each clip I read the source glTF animation (all channels, linear interpolation, confirmed in the file), evaluated it at **every source key time** (k/60 s: 145, 193, 193 keys), computed each bone's component-space position, converted glTF -> Unreal axes and cm (x, z, y x 100, the mapping found in round 2), and compared with Unreal's pose from `AnimationLibrary.get_bone_pose_for_time` composed down the hierarchy at the same time. Data: `gif_pass/data/resample_unreal.json`, `resample_compare.json`; chart: `gif_pass/sheets/resample_worst_bone.png`.
- [MEASURED] **At source key times that Unreal also has (every second source key, t = j/30), the largest bone-position difference over all bones is 0.0001 cm (knight), 0.0001 cm (snowman), 0.0003 cm (octopus).** That validates my source evaluation and shows Unreal's kept keys are exact.
- [MEASURED] **At the in-between source keys (the ones Unreal dropped), the largest single-bone position difference:**

| clip | bones | largest difference | where | typical (mean of per-key worst bone, dropped keys) | dropped keys where worst bone > 1 cm |
|---|---|---|---|---|---|
| knight Scared_jump | 18 | **2.93 cm** | Hand_L, t = 1.317 s | 0.89 cm | 30 of 72 |
| snowman Hop_and_wave | 15 | **8.26 cm** | Hand_L, t = 1.117 s | 0.35 cm | 5 of 96 |
| octopus Jet_and_ink | 54 | **29.93 cm** | Ink3, t = 2.950 s | 0.69 cm | 9 of 96 |

- [MEASURED] The large values are single keys where the source moves a bone abruptly: octopus Ink3 moves 61.8 cm across the three source keys around t = 2.95 s (the ink bone snapping back at the end); snowman Hand_L 21.8 cm over the three keys around t = 1.117 s; knight Hand_L 13.4 cm. In the chart the Unreal points follow the source curve everywhere except a one-key dot off the line at those snaps (knight: no visible deviation at chart scale).
- [INFERRED] The picture here is that Unreal keeps every second key and linearly interpolates between them; a snap that the source does in 1/60 s becomes a 1/30 s ramp.
- [INFERRED] **At 30 fps playback (what the GIFs show), the pose at every displayed frame lies on a kept Unreal key, so the displayed frames equal the source to within 0.0003 cm.** The differences above only matter between 30 fps frames, i.e. when played back above 30 fps or with the time-warped play-rate. I did not test real-time playback at 60 fps.
- [NOT JUDGED] "Does the motion visibly differ from the source?" I did not render the source's own poses (the source file cannot be viewed in Unreal other than through this import), so I have no source image to compare against. From the numbers alone: at 30 fps sampling no difference; between samples up to 3 cm (knight), 8 cm (snowman), 30 cm for the ink bone (octopus), each at a single key. I cannot say from frames whether those are visible.
- The GIFs of the three clips show the clip at its natural 30 fps sampling, so they would not reveal the dropped keys even if you watch them.

### 3. Octopus ink: fade or pop?
- [SAW] (`gif_pass/sheets/ink_fadein.png`, `ink_fadeout.png`; frames f15-f26 and f81-f92) **In**: no ink at f15-f17; at f18-f19 a few small purple blobs appear below the octopus; by f21-f26 a growing clump. The first blobs already look solid purple. I see no gradual transparency ramp up; it looks like blobs appearing small and growing in size. **Out**: from f81 to f85 the cloud looks the same strength (see-through purple spheres over the octopus); f86 and f87 show fewer and smaller blobs; f88 has no ink. So it goes away within about 3 frames (0.1 s) by shrinking/disappearing, not by the whole cloud gradually getting fainter.
- [MEASURED] Purple-pixel count (a rough colour test, `gif_pass/data/ink_pixel_counts.json`): 0 up to f15, 10 at f18, 151 at f21, 2679 at f30, about 5600 from f60 to f84, then 1678 at f87 and 0 from f90. That matches the growth in size and the sharp end.
- The ink material is Translucent (round 2) so it is see-through throughout [SAW], but I saw no opacity change over the clip. [INFERRED] consistent with the round-1 result that the animated opacity does not import. I did not examine which mechanism (scale, position, visibility) drives the on/off; **[NOT TESTED]**.

### 4. Dragon flame and sparks
- [SAW] (`gif_pass/sheets/flame_on.png`, `flame_off.png`, frames f36-f47 and f74-f85, plus `dragon_Fire_breath_overview.jpg`) **Appearing**: no flame at f37; at f38 a tiny orange tip at the mouth; f39 a small flame; f40-f42 it grows in length and width; from about f43 it is a large orange blob stretching out in front of the mouth and stays about that size through f76. **Disappearing**: it shrinks back toward the mouth over f79-f85 (f85 only a tiny tip) and is gone after that. So it **grows and shrinks**; it does not pop on, and I see no flicker (the blob's shape is stable from frame to frame).
- [SAW] Sparks: small pale yellow-green dots in front of the flame, first visible around f41-f44, several of them trailing ahead of the flame through f81, gone afterwards. Visible, yes; they are small (a few pixels).
- [SAW] The flame is slightly see-through at its edges (translucent material, [MEASURED] in round 2). Idle shows no flame.
- Timing in seconds: flame starts about 1.27 s, full size about 1.43 s, shrinks from about 2.6 s, gone by about 2.85 s [from frame numbers / 30].

### 5. General motion, clip by clip (frames viewed, not played)
- **c1 / c8** [SAW]: small continuous motion (c8: arm/nose/ball sway), consistent with a two-second loop; wrap clean.
- **goblin Idle** [SAW]: slight body sway; wrap clean. **goblin Attack** [SAW]: stands, raises the weapon arm over the shoulder (f7-f26), then lunges forward into a deep crouch (f33-f46, head down, weapon low), then straightens back up (f52-f72). Reads as an overhead strike. No stretched skin seen in the frames I viewed.
- **knight Idle** [SAW]: slight sway, wrap clean. **knight Scared_jump** [SAW + MEASURED]: arms swing up and out, the knight hops, lands and returns to standing. In frames f20-f26 the feet are off the ground (shadow separated). [MEASURED] foot bones rise from about 10.5 cm (standing) to 50.2 cm at f27, hips from 88 cm to 128 cm at f26. It stays whole in frame throughout. Torso leans/tilts at the top of the hop [SAW, f26].
- **snowman Idle** [SAW]: small sway, wrap clean. **snowman Hop_and_wave** [SAW + MEASURED]: lean, hop (airborne around f26: the whole snowman is higher and its shadow is separate; [MEASURED] Base bone 29 cm -> 69 cm at f26), land, then both arms wave over f35-f87 and return. Matches the name.
- **spiderbot Idle** [SAW]: small leg sway, wrap clean. **spiderbot Walk** [SAW + MEASURED]: legs step in a cycle; the body stays in place [MEASURED: body centroid moves 0.6 cm in x over the clip, Root bone does not move at all, so this is an in-place walk with no root motion]. **Sliding feet [MEASURED]:** every foot bone that is on the ground (z < 3 cm) moves horizontally at a constant 14.6 cm/s (max 15.4) while the body is stationary; that is "feet slide backward on the ground", which is normal for an in-place walk cycle without root motion, and would need root motion or ground speed matching in the game. I did not look at a contact point per frame in the images, so the sliding itself is a number, not something I saw. I did not see limbs passing through the body in the frames I viewed, but the legs are thin and tile images small: **[NOT JUDGED]**.
- **spiderbot Ball** [SAW]: legs fold in, body curls into a compact ball by about f34, stays curled (f45-f90), then unfolds back to the walking stance (f101-f124). Reads as curl up and uncurl. [MEASURED] centroid height goes from 45 cm down to 20 cm.
- **dragon Idle** [SAW]: wings and head sway slightly; wrap clean. **dragon Fire_breath** [SAW]: wings raise (f11-f33), head turns to the front, flame (see 4), then wings lower and the dragon returns to the stance.
- **octopus Idle** [SAW]: slow arm sway, wrap clean. **octopus Jet_and_ink** [SAW]: arms spread (f9-f17), the octopus tilts upright and moves up and to the left in the frame (f26-f35), trailing ink, ends in a lunge back into the starting pose (f87-f96) with the ink gone. In f26-f79 it is held at an angle with the arms trailing the ink cloud. It reads as a jet-and-ink escape. [MEASURED] its body moves up to 69 cm in x over the clip and returns, so this clip has root-type motion.
- Stretching: none seen in the frames I viewed [SAW] but I only looked at ~12 frames per clip plus close strips; **[NOT JUDGED]** for frames I did not view. Limb-through-body: same limit.

### What I could not judge / limits (consolidated)
- Real-time playback (GIF viewers, game timing, the extra duplicate frame at a loop wrap).
- Whether the dropped keys are visible; the knight/snowman/octopus differences were measured but not compared against a rendered source.
- Foot contact by eye (measured only), limb-body intersections, subtle skin stretching.
- What drives the octopus ink and the dragon flame (scale, visibility, position) and whether the octopus opacity ever changes.
- GIF colour: 96-colour palette makes dark floors and gradients look posterised; the flat colours are the encoder's, not Unreal's.

### Files added
- `gifs/` the 15 GIFs.
- `gif_pass/sheets/`: per-clip overview (12 evenly spaced frames) and wrap sheets as decoded from the GIFs (`*_overview.jpg`, `*_wrap.jpg`), `ink_fadein.png`, `ink_fadeout.png`, `flame_on.png`, `flame_off.png`, `resample_worst_bone.png`.
- `gif_pass/data/`: `resample_unreal.json`, `resample_compare.json`, `ink_pixel_counts.json`, `gif_bone_positions_per_frame.json` (world bone positions for every captured frame).
- `gif_pass/logs/`: render log lines, the list of non-test actors found in the play world, the headless resample run.
- `scripts/`: `r2_gif.py` (capture), `r2_makegif.py` (GIF build), `r2_resample_unreal.py`, `r2_resample_compare.py`; `jobs/gif_all.json`.
- The 1,347 PNG frames are not committed (size); they are reproducible with the scripts.
