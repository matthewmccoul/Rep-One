# 02 — Modeling from primitives

Goal: a low-poly mesh organised as a **tree of joints**, each owning its own mesh parts.
(A few thousand triangles is a sensible size for a game NPC; Appendix A gives one example.)

## Steps
1. **Plan on paper first.** Height in metres, silhouette, the list of joints, which parts
   belong to which joint, and the *intent* in one sentence ("wary, hunched"). Note body
   volumes (masses limbs must not enter) and contacts (what touches the ground).
2. **Use the primitive kit** (all return `Mesh(v, f, uv)`; all have UVs):
   | Call | Shape / convention |
   |---|---|
   | `ellipsoid(rx, ry, rz, nu=12, nv=8)` | centred at origin |
   | `frustum(r0, r1, h, nu=10, cap0, cap1, sx, sz)` | along **+Y** from y=0 (radius `r0`) to y=h (`r1`) |
   | `cone(r, h, nu=8, sx, sz)` | tip at +Y; `sx/sz` flatten it (ears, blades) |
   | `box(sx, sy, sz)` | centred; separate verts per face (hard edges) |
   | `T(mesh, pos, r=(rx,ry,rz), s=(sx,sy,sz))` | scale → rotate → translate, returns a new mesh |
3. **Build the tree** with `Node(name, pos, rot)`; `node.add(mesh, "material", flat=False)`;
   `parent.child(node)`. Place each joint at its pivot (shoulder, knee…), geometry in its
   local frame. Mirror sides with the multiplier `s` (see 01).
4. **Limbs:** a tube hanging from its joint is `T(frustum(r_distal, r_proximal, L), (0,-L,0))`.
   `r0` is the radius at y=0, which ends up at the **far** end — pass the *thin* end first.
   (Passing them in the other order gives tubes that are thick at the tip: check taper.)
5. **Materials:** one dict `name -> (rgba, roughness, metallic)`, flat colours; the exporter
   makes one glTF primitive per material per joint.
6. **Normals:** smooth by default (`smooth_normals`, welds vertices by position);
   pass `flat=True` for boxes, blades, flaps.
7. **Call `settle(root, SPEC)`** at the end of `build()` (04): levels contacts, flattens soles,
   grounds the model at y=0. It reads the contacts from `SPEC` (`characters/_template.py`).
8. **Export static:** `write_glb(root, path, name)`, `write_obj(world_meshes(root), path, name)`
   (or `run_pipeline.py characters/<name>.py OUT model`).
9. **Fill in `SPEC`** while you model: body volumes (build the torso meshes *from* them), the limb joints to
   test, ground contacts, allowed overlaps. These are the character facts the checks and IK use.

## Beyond limbs (things earlier test creatures needed)
- **Joint scale.** A `Node` has `scale` (sx,sy,sz; default 1) besides position and rotation; a clip sets it per frame with `clip_lib.set_scale(joints, name, s)`
  and the exporter writes a glTF scale channel for any joint whose scale ever differs from 1. Scale is about the joint's origin, in its own axes,
  and **is inherited by every child joint (positions and meshes)**. So put anything that squashes, stretches or appears/disappears on a joint **with no
  children**; to squash a stack (snowman), give each sphere its own leaf joint under an unscaled parent, origin at the sphere's contact point, and set their
  positions per frame. Do not scale a joint inside an IK chain (IK ignores scale). Re-register body volumes per frame for penetration checks (08).
- **Thin double-sided surfaces (wing membranes, flags, capes).** The renderer culls back faces and `smooth_normals` welds vertices by position, so
  a two-sided panel with shared vertices gets cancelling (zero) normals. Build the front and back with **separate vertices** and pass `flat=True`.
  Rigid skinning also means one panel per bone (a panel per finger + one on the elbow); a membrane on one joint cannot follow a bending wing.
- **A shell inside a body of another colour** (a white belly patch in a black body) shows jagged stair-stepped edges in the software renderer where the two surfaces nearly coincide: put the patch 2 cm or more proud of the body, or build it as separate patches.
- **Opacity (translucent materials).** A material's colour is `(r, g, b, a)`; `a < 1` makes every part that uses it translucent (a flame at 0.35, an ink cloud at 0.55). Rules:
  translucency is per **material**, not per part: do not share a translucent material with opaque parts; give each translucent thing its own material (fire needs one per colour). Parts of one translucent material that
  overlap do **not** double up (the renderer keeps the nearest surface of each material per pixel, then blends the materials far to near in linear light), so a cloud of blobs reads as one layer. Only front faces are drawn:
  a translucent shell seen from inside shows nothing. A translucent thing casts no shadow, and the ground shadow does not fade with a fading creature. The static `.glb`/`.obj` carry it as `alphaMode BLEND` / `d`.
  Animated opacity (a clip fading a material in or out) is in 08 (R7).
- **Bones built outward** (tail, neck, wing, tentacle): build the chain along its own axis (+Z or ±X) with one node per segment, thick end
  first on the *parent* side; thin the radius toward the tip. Pose it from directions (09), not hand-tuned Euler angles.
- **Bent legs on quadrupeds:** a baked bend in the thigh mesh (a fixed hock) is fine; only the hip and mid joint need to articulate for the 3-joint IK.
- **Parts that appear only during an action** (a flame): there is no visibility flag. Build the part on its own **leaf joint** and scale that joint
  from 0 to 1 (`set_scale(joints, "Flame", s)`; scale 0 hides it, and it exports as a scale channel). Give the leaf `node.rest_scale = np.full(3, 1e-3)` so it is hidden whenever no clip scales it (the idle too); the mesh is built at its *full* size and the bind geometry is made at scale 1. Use 1e-3, not 0 (a zero scale is a singular matrix; some engines turn it into NaN normals). For a see-through look (fire, ink, smoke, glass, a ghost) give the material an alpha < 1 (next bullet).

## Verify
- Print vertex/triangle counts and world bounds (`world_meshes(root)`); lowest `y` ≈ 0.
- Render three views (03). Holes or "inside-out" parts mean inconsistent winding: the
  renderer culls back faces, so wrong winding shows up as missing surfaces.

## Pitfalls
- Reversed taper (above). Cones point +Y: rotate them with `T` to aim ears, tusks, spikes.
- Accessories (flaps, props) bound to the wrong joint clip later; put them under the joint
  that should move them, and check at the extreme poses.
- Keep body-volume numbers (centres/radii) in **one** place; the stance checker (04) needs
  them (duplicating them across scripts invites drift).
