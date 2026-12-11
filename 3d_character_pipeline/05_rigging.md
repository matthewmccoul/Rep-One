# 05 — Rigging and GLB export

The node tree you built *is* the skeleton. Rigging = write it as a glTF **skin** and bind
every mesh part to its joint. Implemented by `write_rigged_glb(root, path, ch)` in
`rig_lib.py` (generic; works on any `Node` tree; `ch` is your character module).

## Steps
1. **Finish the stance first (04).** The bind pose is whatever the tree is at export time.
2. **Flatten the tree** depth-first: `joints = flatten(root)` → list of `(node, parent_index)`.
   Joint order = this list; the root is joint 0. (uint8 joint indices allow ≤ 256 joints;
   use uint16 beyond that **[untested]**.)
3. **Bind-pose world matrices:** `W = world_mats(joints)`.
4. **Bake geometry into world space** (bind pose) per part:
   `v_world = v_local @ W[j][:3,:3].T + W[j][:3,3]`, recompute normals there.
5. **Rigid skinning:** every vertex gets `JOINTS_0 = [j,0,0,0]`, `WEIGHTS_0 = [1,0,0,0]`
   where `j` is the part's owner joint. Merge parts per material → one glTF primitive each.
6. **Inverse bind matrices:** `ibm[j] = inverse(W[j])`, stored **column-major**:
   `np.linalg.inv(W[j]).T` flattened row-major, float32.
7. **glTF layout:**
   - `nodes`: one per joint (`translation`, `rotation` quaternion from Euler, `children`),
     plus a final mesh node (named after the character) with `"mesh": 0, "skin": 0` and **no transform**.
   - `scenes[0].nodes = [root_joint, mesh_node]`.
   - `skins[0] = {joints: [0..n-1], skeleton: 0, inverseBindMatrices: accessor}`.
   - Required details: POSITION accessors carry `min`/`max`; buffer views 4-byte aligned;
     targets `34962` (vertex) / `34963` (index); GLB = 12-byte header + JSON chunk padded
     with spaces + BIN chunk padded with zeros.
8. Animation goes into the same file (06). Rotation channels are written for every joint that moves; **translation channels** for the pelvis (always)
   and for any other joint whose position changes over the loop. **Scale channels** are written for any joint whose scale ever differs from 1 (02, 08 step 9); the bind pose has scale 1.

## Weights: what this gives you
Rigid weights bend hard at joints. Overlapping spheres at elbows/knees hide the seam.
For smoother joints, blend weights between parent and child bones near each joint
(distance-based, ≤ 4 influences) **[untested]**, or weight-paint in Blender.

`write_rigged_glb(root, path, ch, clips=None, profile="unreal", opacity=None)`: `profile="unreal"` (default) keeps every node's bind scale at 1 and hides hidden parts with scale channels, opacity animation goes to a sidecar JSON; `profile="gltf"` is the older layout (node scale = rest_scale, KHR_animation_pointer). Why, and what is untested: `11_engine_notes.md`.

## Verify (do not skip) — `python3 verify_glb.py characters/<name>.py OUT [clips_file.py]`
It re-parses the GLB, samples the file's own animation **on key times** (nearest keys to 0, ¼, ⅝, ⅞ of the loop; the key rate is
`SPEC["fps_keys"]`, not an assumed 30), applies skinning (`Σ w · (jointWorld · ibm) · v`) and compares with the generator's pose. Expect ~1e-7 m on keys.
Between keys the file is a *linear interpolation* of the keys, so a long lever (a 3 m tail, a wing) moving fast differs from the generator's continuous
pose by up to ~1e-4–1e-3 m: that is printed as "between keys" for information and is **not** an export error (earlier versions sampled off-key and printed a
false FAIL for any loop length that was not a multiple of 2.4 s). It also checks the loop seam and the GIF
(frames, size, loop flag, frame time). Any larger error means an export bug (matrix
order, quaternion sign, wrong accessor) — fix before animating further.

This checks the file against your own generator only. An external glTF validator and engine
import (Unity needs a glTF package; Unreal/Godot have importers) are **[untested]**.
