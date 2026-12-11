# 01 — Setup and conventions

## Check your tools (30 seconds)
(Python writes `__pycache__` next to the scripts; set `PYTHONDONTWRITEBYTECODE=1` if the folder is read-only.)
```bash
python3 -c "import numpy, PIL; print('numpy', numpy.__version__, 'Pillow', PIL.__version__)"
which blender ffmpeg convert
```
In the environment this was built in: numpy and Pillow were present; **no Blender, trimesh or
matplotlib**; ffmpeg and ImageMagick existed but were not needed. Nothing was installed.
Everything below uses only numpy + Pillow + the standard library. If a tool is missing,
check before assuming you must install it.

## Seeing your work
- The **Read tool on a PNG** shows you the image. Do this after every render.
- Read on a **GIF is assumed to show only one frame** (not tested). To inspect motion, extract frames with Pillow
  (`img.seek(i)`) and paste 4–6 into one PNG contact sheet, then Read that (07).
- Deliver finished images/GIFs to the user with **SendUserFile** (`display: "render"`).
- Write outputs to the project folder; temporary files to the session scratchpad.

## Coordinate system and units (glTF 2.0)
- Metres, **Y up**, character **faces +Z**, right-handed. Ground is `y = 0`.
- The character's **left is +X**. Use a side multiplier `s = +1` (left) / `-1` (right).
- Quaternions are `(x, y, z, w)`.

## Rotation convention used everywhere (degrees)
`R = Rx(a) · Ry(b) · Rz(c)` — a vector is rotated by **Z first, then Y, then X**.
Facts you will need (derived by hand; not scripted. Probe to confirm):
- `Rx(+a)` maps a hanging vector `(0,-1,0)` to `(0,-cos a,-sin a)`: positive pitch swings a
  hanging limb **backward** (-Z). Negative pitch swings it forward.
- `Rz(+a)` maps `(0,-1,0)` to `(+sin a,-cos a,0)`: positive roll swings it toward **+X**.
  So outward splay is `rz = s * angle` (inward if you write `-s`).
- **Non-hanging parts** (reported by test agents; probe to confirm for your rig): a part built *upward* along +Y (neck, torso, head): `Rx(+a)`
  tips it **forward** (+Z), `Rz(+a)` tips it toward +X. A part built **forward** along +Z (head, snout, foot, a bone along +Z): `Rx(+a)` tips it **down** (nose/toes down), `Rx(−a)` raises it. A part built **backward** along −Z (tail): `Rx(+a)` **raises** it. A part built
  **sideways** along ±X (wing): `Rx` is its roll (no swing); the swing is `Rz`/`Ry`, and mirrored sides need a sign flip on the axes that
  reverse (`(rx, s·ry, s·rz)`). A jaw hinged at the front of the head opens with `+rx`. **Or avoid hand-tuned Euler angles**: aim the bone at a
  world direction with `clip_lib.aim_rotation` (08/09).
- Always **probe** a new rig: apply +10° to each axis of each joint type, print the tip's
  world position, write the result down.

## Joint = Node
`Node(name, pos, rot_deg)`: `pos`/`rot` are relative to the parent; the node's origin is
the joint pivot; its mesh parts are authored in that local frame (a limb hangs along -Y
from its joint). World transform = parent_world @ local, computed by `trs()`/`world_mats()`.

## Reference code map (what you write vs what you reuse)
| File | Contents | Per character? |
|---|---|---|
| `model_lib.py` | primitives, `T`, `Node`, `trs`, `euler_from_matrix`, `settle(root, spec)`, `write_glb`, `write_obj`, `render`, `load_character` | no |
| `rig_lib.py` | `flatten`, `world_mats`, `apply_pose` (keys + planted-contact IK), `write_rigged_glb`, `render_view`, `posed_meshes`, `make_gif` | no |
| `clip_lib.py` | keyframe `sample`/`hold`/`overlay`, `apply_clip`, `ik_solve`, `check_clip`, `Poser`, `make_panel_gif` (08–10) | no |
| `check_lib.py` | checks A–H, J: `penetration`, `rest_checks`, `balance`, `anim_checks`, `run_checks` | no |
| `verify_glb.py` | independent re-skin of the exported GLB + GIF check | no |
| `run_pipeline.py` | runs the steps `model check rig gif verify` for one character file | no |
| `characters/<name>.py` | `build()`, `pose(t)`, `SPEC` (see `characters/_template.py`) | **yes: the only file you write** |

**Engine limits (by design; use `SPEC["hooks"]` or your own script past them):** built-in `settle()`/IK treat
each ground contact as a 3-joint chain `(hip, mid, end)`; the `mid` joint bends about x; the `end` joint's local
+Y is the sole normal. `settle()` raises `RuntimeError` if the authored stance can't be levelled, instead of
silently diverging.
