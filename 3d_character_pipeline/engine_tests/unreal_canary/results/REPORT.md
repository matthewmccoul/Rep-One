# Unreal canary import report (UE 5.8.3, Interchange, headless)

Everything under "Measured" was read back from the imported assets by script in the same process that imported them. "Inferred" means I reasoned from measured values or from the source files. "Not tested" means I did not run it.

## 1. Environment (measured)
- Unreal Engine **5.8.3**, changelist 58210709, branch `++UE5+Release-5.8`, from `C:\Program Files\Epic Games\UE_5.8` (`Build.version`, and `SystemLibrary.get_engine_version()` in-editor).
- Windows 11 Home 10.0.26300. Python 3.11.8 (the editor's own).
- **Importer that handled `.glb`: Interchange.** `InterchangeManager.get_supported_formats` lists `gltf` and `glb` for both the Assets and Scenes translator types, and a `InterchangeGLTFPipeline` class exists. The only other glTF-named plugin found under `Engine/Plugins` (searched to depth 3) was `GLTFExporter`; no separate legacy glTF *importer* plugin turned up. (The full plugin-enabled list was not enumerated; the throwaway project explicitly enables PythonScriptPlugin, Interchange, InterchangeEditor, EditorScriptingUtilities.)
- How it was driven: `UnrealEditor-Cmd.exe <project> -ExecutePythonScript=<file> -unattended -nullrhi -nosplash -nosound -stdout -FullStdOutLogOutput`. No Computer Use, no GUI, no existing editor touched (none was running). Import call: `InterchangeManager.import_asset(dest, create_source_data(file), ImportAssetParameters(is_automated=True, replace_existing=True))` with **no pipeline override**, so whatever the project's default pipeline stack does.
- Throwaway project: `C:\UnrealCanary\CanaryProj` (content-only). Canaries were copied to `C:\UnrealCanary\canary_copy` and imported from there; the originals in `glb/` were not edited.
- Assets were imported in memory in each headless run and **not saved to disk** (I did not call save), so nothing persists in the project between runs. Each run re-imports all nine files.
- Default pipeline values read from the class defaults (`pipeline_defaults_default.json`): `combine_skeletal_meshes_behavior = BY_SKELETON`, `combine_static_meshes_behavior = DO_NOT_COMBINE`, `build_scale3d = (1,1,1)`, `import_offset_translation/rotation = 0`, `import_offset_uniform_scale = 1.0`, `create_physics_asset = True`, `import_bone_tracks = True`, `animation_range = TIMELINE`, `use30_hz_to_bake_bone_animation = False`, `custom_bone_animation_sample_rate = 0`. The project's pipeline-stack setting for glTF was **not fully read** (the value printed was truncated); the stack's first entry is `DefaultAssetsPipeline`. Whether the glTF pipeline was also applied is not confirmed.
- Web check (Epic docs, per the handoff): I found **no official Epic documentation** for 5.8's glTF import settings or for `KHR_animation_pointer` import. Only forum/bug-tracker reports, which I have not verified. See section 6.

## 2. Result table (all measured, default settings, one pass)

All nine imported with no script exception and produced exactly **1 Skeletal Mesh, 1 Skeleton, 1 PhysicsAsset, N AnimSequences, 4 MaterialInstanceConstants** (`body`, `arm`, `tip`, `puff`). No extra 1-frame or 1-second sequences. No mesh splitting.
Skeleton bones in every file: `Root, Hips, Arm, Tip, Puff` (parent links not measured, the API I used had no parent call).
Mesh bounds (cm), every file: origin (-11, 0, 23.5), half-extents (31, 12, 23.5).

| canary | imported? | animations (UE asset suffix, length, frames) | the specific question | answer |
|---|---|---|---|---|
| c1 | yes | 1: `c1_one_animation_rotation_Anim`, 2.0 s, 60 frames | basic skin + rotation | **Yes.** `Arm` quaternion changes over time (e.g. (0, .707, 0, .707) at t=0, (0, .656, 0, .755) at 0.5, (0, -.755, 0, -.656) at 1.5). `Hips` Z bobs 15, 16, 15, 14, 15 cm. |
| c2 | yes | 3: `...Idle` 2.0 s/60, `...Wave` 1.5 s/45, `...Spin` 1.5 s/45 | three clips with right names | **Yes.** All three clips, names preserved (prefixed by the file name). |
| c3 | yes | `...Idle` 2.0 s, `...Pulse` 1.5 s/45 | scale channel imports | **Yes, but on `Tip`, not `Puff`.** In the source GLB the Pulse clip targets node `Tip` scale (not `Puff` as the handoff said). UE `Tip` scale: 1.0, 1.79854 (t=.375), 1.0, 0.20146 (t=1.125), 1.0. Matches ~1.8x. |
| c4a | yes | `...Idle` 2.0 s, `...Appear` 1.5 s/45 | do scale keys hide/grow the part | **Yes.** `Puff` scale 0.001 for all of Idle; in Appear 0.001, 0.12403 (t=.375), 0.76781 (t=.75), 1.0, 1.0. |
| c4b | yes | same two clips | micro-scale bind joint | **Imports and plays, no warning.** Idle `Puff` scale 0.001 throughout; Appear grows identically to c4a. **Oddity:** the skeleton's reference-pose scale for `Puff` reads 1.0 (source node scale is 0.001), while the animation tracks read 0.001. See 4. |
| c5 | yes | 1: `..._Anim` 2.0 s/60 | alphaMode BLEND becomes translucent | **Yes.** `puff` material instance parent is `MI_Default_Blend` with Blend Mode override = **Translucent**, `BaseColorFactor` alpha = **0.4**. The other three materials use `MI_Default_Opaque` (Opaque). |
| c6a | yes | `...Idle`, `...Fade` 1.5 s/45 (Fade has only a `hips` track) | mesh/clips import, no fade expected | **As expected.** `puff` is Translucent (`MI_Default_Blend`), alpha 1.0; no fade data in the file or asset. |
| c6b | yes, **with an engine ensure** | `...Idle`, `...Fade` 1.5 s/45 (only `hips`) | does pointer-channel import survive, does anything fade | **Imports and finishes; a handled ensure fires; nothing fades.** No float or transform curves on any clip, no `puff` track in Fade. See 3. |
| c7 | yes | `...Idle`, `...Slide` 1.5 s/45 (tracks `hips`, `puff`) | child-bone translation | **Yes.** `Puff` loc in Slide: (-30, 0, 20), (-30, **+29.945**, 20) at t=.375, back to (-30, 0, 20), (-30, **-29.945**, 20) at 1.125. About ±30 cm, but on UE **Y**, not Z. |

Naming (measured): in single-clip files (c1, c5) the clip is named `<file>_Anim`, so the source name `Idle` is lost. In multi-clip files the name is `<file><ClipName>` with no separator. Long names get truncated: the c4a `Appear` clip is named `c4a_hidden_by_scale_ke_s_unreal_profileAppear`.

## 3. Verbatim warnings and errors
Only c6b produced any. In its log slice (`logs/c6b_animated_opacity_pointer.log`), right after `Interchange start importing source`:

```
LogOutputDevice: Warning:
Script Stack (1 frames) :
/Script/InterchangeEngine.InterchangeManager.ImportAsset
...
LogOutputDevice: Error: === Handled ensure: ===
LogOutputDevice: Error: Ensure condition failed: NodeIndex != INDEX_NONE  [File:D:\build\++UE5\Sync\Engine\Plugins\Interchange\Runtime\Source\Parsers\GLTFCore\Private\GLTF\GLTFReader.cpp] [Line: 691]
```
followed by a native call stack. The import then completed (`Interchange import completed`). The source file's pointer channel is `/materials/3/pbrMetallicRoughness/baseColorFactor` (no `node` on the target), which is consistent with the ensure being about a channel with no node index (**inferred**; I did not read the engine source). The other eight files produced no warnings or errors from the importer (the log also has unrelated noise, e.g. missing profiler DLLs). In a shipping/non-development editor build an ensure like this may behave differently (**not tested**).

## 4. What this means
Measured and likely to hold for these files:
- **Scale-key hiding (c4a default) works**: scale tracks import and evaluate correctly. Keep it.
- **c3**: scale channels on a bone import correctly (verified on `Tip`).
- **Translation and rotation channels on child bones import** (c1, c7).
- **Static translucency works** through the glTF material path: `alphaMode BLEND` selects the engine's `MI_Default_Blend` instance, Translucent, with the alpha carried in `BaseColorFactor`.
- **Animated opacity**: neither the sidecar (c6a) nor the pointer channel (c6b) produces any animation data in UE 5.8.3 here; c6b additionally trips an ensure. The pointer opt-in should stay off by default (it was not harmful to the import, but it is noisy and gives nothing).
- c4b: micro-scale bind joints import without errors and play correctly, but the skeleton reference pose reported scale 1.0 (see below), so the c4a approach is still the safer one.

Inferred, not directly measured:
- Axis mapping from source to UE (from Hips/Arm/Puff values): source X -> UE X, source Y (up) -> UE Z, source Z -> UE Y; units metres -> centimetres (x100). I did not read the sign of the source Z keys, so the direction of "front" (+Z in source) in UE is **not established**; only that the c7 slide lies on UE Y.
- The source `Idle` clip has 61 keys over 2.0 s; UE reports 60 frames over 2.0 s, which is consistent with UE counting intervals (30 fps, keeping the final key). I could not confirm via raw track data (see not tested).

## 5. Not tested / limits
- c4b reference pose: read through `SkeletonModifier.get_bone_transform(bone, False)` (I took False to mean local; not confirmed in docs). It returned scale 1.0 for `Puff` while the animation tracks return 0.001. I did **not** run the second pass (alternative import settings) on c4b, and I did not check whether a different query (e.g. component space or the Skeleton asset's reference pose) disagrees.
- No second pass on any file (none failed). I did not try other pipeline settings ("Combine" variants, import scale, import offsets).
- Raw track key counts: `get_raw_track_*_data` returned 0 keys for every track (compressed data only), so the per-key frame counts and the "last key equals first key" loop-hitch question are **not measured**; only the frame count and length above.
- Facing direction and the sign of the Z mapping: not measured (see 4).
- Visuals: the numeric run above was `-nullrhi`, so it had no images. A second, rendered pass was added afterwards; see section 7.
- Bone parent hierarchy: not read.
- glTF pipeline per-translator stack in project settings: not fully read.
- Did not enumerate every enabled plugin; did not test GPU/RHI-dependent behavior; did not test reimport, or import into an already-open editor.
- Blender, the Khronos validator, and `make_canaries.py` regeneration were not run (optional in the handoff).

## 6. Web sources (forum/bug-tracker reports; unverified; not official docs)
- [UE 5.8: skinned glTF splits into several skeletal meshes; shipped glTF pipeline preset is "do not combine" (reported regression from 5.7)](https://forums.unrealengine.com/t/ue-5-8-gltf-skinned-gltf-splits-into-several-skeletal-meshes-the-shipped-gltf-pipeline-preset-ships-do-not-combine-regression-from-5-7/2740512). **Our canaries did not split** (one mesh node each); the default measured above is `BY_SKELETON`, not "do not combine", so this report was not reproduced for these files.
- [Interchange glTF: skinned mesh gets Import Offset applied twice (bones only once)](https://forums.unrealengine.com/t/interchange-gltf-skinned-mesh-gets-import-offset-applied-twice-bones-only-once/2875623). Our offsets were all zero, so not exercised.
- [Interchange glTF importer truncates bone influences to 4 per vertex](https://forums.unrealengine.com/t/interchange-gltf-importer-truncates-skeletal-mesh-bone-influences-to-4-per-vertex/2745391). Not exercised.
- [GLTF Exporter Plugin Update to Support Khronos and Custom Extensions](https://forums.unrealengine.com/t/gltf-exporter-plugin-update-to-support-khronos-and-custom-extensions/2648898). A thread that, per the search summary, said `KHR_animation_pointer` was not planned for import/export (date unclear; not verified here).

## 7. Visual check (rendered afterwards)
32 stills, one contact sheet per canary. Images: `renders_pie/` (full size, 640x480); sheets: `contact_sheets/<canary>_sheet.png`. The observations below are from me looking at the images (qualitative); the numbers in section 2 are the measurements.

How they were made: real rendering (D3D12, offscreen, no window; no Computer Use) in UE 5.8.3. A startup script in the throwaway project builds a small room (floor, two walls, two directional lights, a sky light), spawns one skeletal-mesh actor per canary clip, starts a **play-in-editor world** (the plain editor world did not update the animation pose in this mode), freezes each clip at a chosen time, and saves a scene-capture frame (final colour). Two things went wrong on the way, and are worth knowing: (1) the play world's capture camera writes to its own copy of the render target, so exporting the original gave stale/empty images; (2) the first captures showed Unreal's placeholder checker material until shaders had finished compiling, so a 20-40 s warm-up is used. Verified before trusting the frames: bone positions read back at each time (c1 Hips height 15, 16.01, 14.0 at t=0, 0.5, 1.5, matching the animation) and all 32 images have different hashes.

What the images show:
- **c1, c2:** the body and arm move between times; c2 `Spin` turns the whole body (about 90 degrees at 0.375 s, 180 at 0.75 s).
- **c3:** the **red tip** ball (not the green one) swells at 0.375 s and nearly vanishes at 1.125 s. Matches the measured `Tip` scale (1.8 and 0.2).
- **c4a, c4b:** the green ball is invisible in `Idle` and at t=0 of `Appear`, a speck at 0.375 s, then grows (0.75 s, 1.125 s). **The two files look the same in every frame**, including c4b (micro-scale bind joint), even though Unreal reported its skeleton reference-pose scale as 1.0.
- **c5:** the green ball is see-through (floor and wall visible through it), consistent with Translucent / alpha 0.4.
- **c6a, c6b:** the green ball looks the same at `Fade` t=0 and t=0.75 s: **no fade in either file**, as measured. (Their material is Translucent with alpha 1.0, so it looks opaque.)
- **c7:** the green ball slides sideways away from the body at 0.375 s and ends up in front of the body at 1.125 s (about +/-30 cm, along Unreal Y).

Limits: still frames only (no video); three to five times per clip, not a continuous playback; one camera angle; I did not check that the facing direction of "front" is correct (still open from section 5).

Not committed: `images/` and `renders/` hold earlier test frames from before the pose worked (their poses are identical or wrong). They are leftovers on disk and should be ignored. I could not delete `images/` (the tool blocked removal of that path).

## 8. Files
- `measured_default.json`: all per-file measurements (assets, bones, animation samples, materials with parent/blend chain).
- `pipeline_defaults_default.json`, `engine_gltf_materials_default.json`.
- `logs/<canary>.log`: verbatim per-file log slices; `logs/_full_headless_run.log`: the whole run.
- `scripts/run_canaries.py` and the probe scripts: how it was done (`CANARY_TAG`, `CANARY_ONLY` env vars). To re-run: see section 1 command line.
