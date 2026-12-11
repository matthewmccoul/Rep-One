# 11 — Engine notes (Unreal first, other engines second)
The exporter writes plain glTF 2.0. This page says what we changed to make the file as safe as we can for **Unreal Engine's Interchange glTF importer**, what that is based on, and what is **still untested**.
Everything below about Unreal comes from forum threads and bug reports (June 2026 search; **nothing here was run in Unreal**): treat each rule as *stated by a report* or *our inference*, as marked.

## What the file looks like (and why)
| Choice | Why | Basis |
|---|---|---|
| One node per bone, which carries both the bone's transform and its animation channels | a Blender export with two nodes per bone (one for the transform, one for the animation) imported **every animation as 1 frame** in UE 5.1-5.5 | stated (forum report) |
| Every node in the skeleton is a joint; no non-joint node inside the joint hierarchy | a mix of joint and non-joint nodes made UE 5.3 create **hundreds of 1-second sequences** (Epic: edge case supported from 5.6) | stated (Epic reply) |
| One skin, one root joint (`skeleton` = node 0), all bones under it | bones outside the root were dropped on one model; a skin with one topmost joint is the repro condition of the other reports | stated for one model + inference |
| One mesh node with one primitive per material, all bound to the skin | UE 5.8's shipped glTF preset (`DoNotCombine`) splits several skinned mesh nodes into several Skeletal Meshes; we have one mesh node | inference (our case was not the reported one) |
| Rigid skinning: one joint, weight 1 per vertex | Interchange kept only 4 bone influences per vertex (bug report); we use 1 | stated (bug) |
| Unique joint names (the exporter raises if two joints share a name) | a skeleton's bone names are unique | inference |
| Metres, Y up, +Z facing, 1 animation per clip | Interchange applies a uniform scale of 100 and a Y-up to Z-up conversion; one glTF animation becomes one Animation Sequence | stated (vendor guide, not verified in Unreal) |
| **Bind pose has scale 1 on every node** (`profile="unreal"`, the default) | a user hit problems with micro-scale joints after Interchange import (fixed there by "Preserve Local Transform"); our hidden parts (flame, ink) used a node scale of 1e-3 | stated (one report) + inference |
| Hidden parts are hidden by a **scale channel in every animation** (constant 1e-3 in the Idle) | follows from the row above: the animation hides what the bind pose no longer hides. **Consequence: in a viewer that plays no animation, or in Unreal's skeletal-mesh preview before an animation is assigned, hidden parts show at full size** (use `profile="gltf"` for those) | our design |
| Opacity animation goes to a **sidecar JSON**, not into the animation | the `KHR_animation_pointer` channels have no target node; Epic said (2025) they were not working on that extension; plain three.js ignores it | stated (Epic reply) + inference that an importer may mishandle node-less channels |
| Static translucency = `alphaMode BLEND` | maps to a blend material in Interchange's default glTF material mapping | stated (third-party guide, not verified) |
| The file validates with the Khronos glTF Validator (0 errors, 0 warnings) | Epic called a GLB that fails the Khronos viewer "wrong" | stated (Epic reply) |

## Import settings to try in Unreal (from the reports; unverified)
Import Skeletal Mesh **on**, Convert to Static Mesh **off**, Animations **on**, Materials/Textures **on**, Skeleton **empty** for the first import (Interchange creates it).
UE 5.8: if it makes several skeletal meshes, set *Skeletal Meshes > Combine Skeletal Meshes* to *Combine All That Use Same Skeleton*. Unreal keeps the mesh and the animation separate: assign the Animation Sequence to the skeletal mesh yourself. Try *Preserve Local Transform* if a bone looks wrong.

## Opacity in the file (`write_rigged_glb(..., opacity=...)`)
- `"sidecar"` (default for the unreal profile): `<name>_rigged_opacity.json` = `{clip: {material: {times, alpha}}}`, alpha absolute. In Unreal: drive a scalar *Opacity* parameter of a dynamic material instance from these curves (or turn them into float curves). Not tested in Unreal.
- `"pointer"` / `"both"`: `KHR_animation_pointer` channels on `baseColorFactor` (valid glTF; read by three.js with the Needle plugin, UnityGLTF and others; **not by Unreal** as far as we know; plain three.js ignores it). `profile="gltf"` defaults to this.
- Static opacity (`alpha < 1` in the material) is always `alphaMode BLEND` in the file.

## Not known / not done
- **No test in Unreal at all.** The canary pack (tiny files, one feature each) is the next step. Unknowns it must settle: do scale channels import, does the hidden-by-scale trick survive, how many frames the Idle gets (our loop's last key equals the first), which way the model faces, whether BLEND becomes a translucent material.
- The checks we have are the Khronos validator, three.js (with and without the pointer plugin) and our own re-skin (`verify_glb.py`, `external_check/`). None of them is Unreal.
- UE versions differ a lot (animation fixes landed in 5.5, 5.6; a regression in 5.8). Test on the version you ship.

Sources: forum.unrealengine.com threads "glTF animation is not being imported correctly" (2296067), "glTF animation import faulty - hundreds of sequences" (2492977), "GLTF some bones are not imported" (1906626), "UE 5.8 glTF skinned splits into several skeletal meshes" (2740512), "Interchange GLTF importer truncates skeletal mesh bone influences to 4" (2745391), "Interchange missing Preserve Local Transform option" (2705343), "gltf exporter plugin update to support Khronos and custom extensions" (2648898); Epic API page UInterchangeGLTFTranslator; Material Import overview of the Blender Interchange docs (third party); bake3d.ai guide (vendor, unverified).
