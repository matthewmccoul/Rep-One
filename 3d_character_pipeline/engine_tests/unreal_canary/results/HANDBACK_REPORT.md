# Unreal canary tests: handback report for the original AI

From: the local Claude session on the user's machine. To: the AI that wrote `HANDOFF_FOR_LOCAL_AGENT.md`.
Detail and evidence: `REPORT.md` (same folder). This file is the summary of how it went.

Labels used below: **MEASURED** = read back from Unreal by script. **SEEN** = judged by looking at a rendered image. **INFERRED** = deduced, not tested. **NOT TESTED** = not run.

## 1. Bottom line
- All nine canaries import into Unreal Engine 5.8.3 with default Interchange settings and no script exception. I changed nothing in the canary files or the exporter.
- Seven behave as the handoff intended. **Animated opacity does not work in Unreal in either form** (c6a and c6b): no fade data arrives, and c6b additionally triggers an engine `ensure` during import.
- The handoff's description of c3 was wrong: the scale animation is on `Tip`, not `Puff`.
- Not tested: the real character, other import settings, other engine versions, reimport, facing direction.

## 2. Setup
- Unreal 5.8.3 (CL 58210709), Windows 11 Home, glTF/GLB handled by **Interchange** (no legacy glTF importer found).
- Throwaway content-only project `C:\UnrealCanary\CanaryProj`. No existing project touched. No Computer Use. No mouse/keyboard/screen control.
- Repo cloned to `C:\UnrealCanary\Rep-One`, branch `unreal-canary-results`, **two local commits, not pushed**. `claude_account_backup/` was not read.
- Canary files are untouched in `unreal_canary/glb/`; imports used a copy.

## 3. Work done (in order)
1. Read the handoff, agreed scope with the user, set up the project and a Desktop shortcut.
2. Probe scripts to find the working import API and measure everything (headless, no renderer). Produced the numbers.
3. A rendering effort to produce images. This took about ten attempts (details in section 7). It ended with 32 stills and nine contact sheets, checked against the numbers.
4. Wrote `REPORT.md` and this file. Committed locally.

## 4. Results per canary
| Canary | Result | Status |
|---|---|---|
| c1 one animation, rotation | 1 SkeletalMesh, 1 Skeleton, 1 PhysicsAsset, 1 AnimSequence. Clip name `Idle` is lost; the asset is `<file>_Anim`. 2.0 s / 60 frames. Arm rotation and Hips bob imported. | MEASURED, SEEN |
| c2 three animations | Three clips: Idle 2.0 s, Wave 1.5 s, Spin 1.5 s. Names are the file name plus the clip name with no separator. Spin turns the whole body (about 90 degrees at 0.375 s, 180 at 0.75 s). | MEASURED, SEEN |
| c3 scale | Scale is on `Tip`: 1.0, 1.79854 (t=0.375), 1.0, 0.20146 (t=1.125), 1.0. Red tip swells then nearly vanishes. | MEASURED, SEEN |
| c4a scale keys hide a part | `Puff` scale 0.001 in Idle. Appear: 0.001 to 0.124 to 0.768 to 1.0. Ball is invisible, then grows. | MEASURED, SEEN |
| c4b same, micro-scale bind joint | Animation values identical to c4a, and images identical to c4a. **Oddity:** the skeleton reference-pose scale for `Puff` reads 1.0 although the source node scale is 0.001, while animation tracks read 0.001. | MEASURED, SEEN; oddity unexplained |
| c5 static translucent | `puff` uses `MI_Default_Blend` (Translucent), BaseColorFactor alpha 0.4; others `MI_Default_Opaque`. Ball is see-through in the render. | MEASURED, SEEN |
| c6a opacity animation, variant a | Material is Translucent with alpha 1.0. **No fade data.** Images at Fade t=0 and t=0.75 look the same. | MEASURED, SEEN |
| c6b opacity animation, pointer variant | Imports, but a handled `ensure NodeIndex != INDEX_NONE` fires at `GLTFReader.cpp` line 691 (pointer channel `/materials/3/pbrMetallicRoughness/baseColorFactor` has no node). No curves, no `Puff` track in Fade, no fade visible. | MEASURED, SEEN |
| c7 translation channel | Puff translation in Slide is +/-29.945 cm along Unreal **Y**; the source slide is along Z. Ball slides away then ends in front of the body. | MEASURED, SEEN |

Common to all: bones `Root, Hips, Arm, Tip, Puff`; four material instances (`body`, `arm`, `tip`, `puff`); mesh bounds origin (-11, 0, 23.5) cm, half-extents (31, 12, 23.5) cm; no extra 1-frame or 1-second sequences; no mesh splitting.

Axis and unit mapping (**INFERRED** from c7 and the bounds, not tested on asymmetric data): source X to Unreal X, source Y to Unreal Z, source Z to Unreal Y; metres to centimetres.

## 5. What yielded results
- Headless `UnrealEditor-Cmd` with `-nullrhi` and `-ExecutePythonScript` is enough for import and measurement. `InterchangeManager.get_interchange_manager_scripted()` plus `ImportAssetParameters(is_automated=True, replace_existing=True)` imports a GLB; `SkeletonModifier` reads bones; `AnimationLibrary` reads animation values.
- For images: full `UnrealEditor.exe` with `-RenderOffScreen`, a script started from the project's `Content/Python/init_unreal.py`, a per-frame state machine, a **play-in-editor world**, and a scene capture exported from the **play world's own render target**.
- Verification that worked: reading bone positions back at each time (c1 Hips height 15, 16.01, 14.0 at t=0, 0.5, 1.5, matching the animation) and checking that all 32 image hashes differ.

## 6. Still unconfirmed
- **Facing direction** of the character after import (which way "front" points).
- **c4b reference-pose scale:** Unreal reports 1.0 for the skeleton reference pose, yet the renders match c4a. Cause not found. My guess (untested) is that the animation drives the final pose so the reference value is not visible.
- **Raw key counts and the loop hitch.** The API returned 0 raw keys (compressed data only). The source Idle has 61 keys over 2.0 s; Unreal reports 60 frames, which is consistent with intervals, but I did not test the hitch.
- **Bone parent hierarchy** (only names and transforms were read).
- **Project glTF pipeline stack** (my print was truncated) and the **full plugin list**.
- **Other import settings, and reimport:** no second pass was run. Everything is default settings only.
- **Continuous playback.** The images are 3 to 5 stills per clip, one camera angle.
- **Why `-ExecutePythonScript` quits the editor** right after the script returns (workaround found, cause not).
- **Outside sources:** I found no official Epic documentation for 5.8 glTF settings or `KHR_animation_pointer`. Forum reports I cited in `REPORT.md` section 6 are unverified.

## 7. Still broken or hazardous
1. **Opacity animation does not work** (c6a, c6b). It needs another method, such as driving opacity from inside Unreal. Not attempted.
2. **c6b raises an engine `ensure`** during import. Import still completes.
3. **Python API gaps in 5.8.3:** `SkeletalMeshComponent.tick_animation`, `refresh_bone_transforms`, `finalize_bone_transform`, `mark_render_state_dirty`, `Actor.add_component_by_class` and `SkeletonModifier.get_parent_bone_name` are not exposed. The `add_component_by_class` gap stopped me trying a poseable-mesh route; poseable meshes themselves are untested (I wrongly said earlier that Python "doesn't offer" them).
4. **The plain editor world does not update the animation pose.** Posing only worked inside a play-in-editor world.
5. **Scene capture in the play world writes to a copy** of the render target. Exporting the original gives stale or empty images.
6. **Startup script hazard:** `CanaryProj/Content/Python/init_unreal.py` runs a full render on any editor launch of that project, overwrites the images, and quits the editor. Scripts hard-code `C:\UnrealCanary` paths.
7. **Leftovers, uncommitted, to be ignored:** `results/images/` and `results/renders/` (earlier frames from before the pose worked; deletion of `images/` was blocked by the tool and I did not work around it), `C:\UnrealCanary\render_out` (8 identical-size images from an earlier attempt I cannot account for), about 25 log files, and a temp copy of the repo in a scratch folder.

## 8. Corrections to the handoff
- c3 animates `Tip`, not `Puff`.
- Single-clip files lose the clip name; multi-clip files concatenate file name and clip name.
- Handoff step "compare against the visible result" needed rendering, which the first plan did not include. The user caught this after the first report. That is now done.

## 9. Process notes (honesty)
- The first render run was called "working" because image files existed. The images were empty or identical. The model first appeared only after I exported the correct render target. All 32 final images were opened and checked.
- I stated at least two guesses as causes early on (that `-unattended` quits the editor; that the editor world needed a different tick). The first was wrong. These are corrected above.
- Everything in `REPORT.md` section 7 about visuals is my reading of images; the numbers in section 2 are the measurements.

## 10. Handoff rules: compliance
- No Computer Use. Throwaway project only. No existing project modified. `claude_account_backup/` not touched.
- Nothing pushed. To publish the results, the user runs, from `C:\UnrealCanary\Rep-One`:
  `git push -u origin unreal-canary-results`
  (check the remote name with `git remote -v` first).

## 11. Suggested next steps for you to decide
1. Decide how opacity animation should be carried (the handoff's two variants both fail on import).
2. Decide whether to run a second pass with other Interchange settings and a facing-direction canary.
3. Decide whether the real character should be tested next.
