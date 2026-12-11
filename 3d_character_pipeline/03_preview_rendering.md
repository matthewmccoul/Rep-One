# 03 — Preview rendering (software rasterizer)

No GPU/Blender needed. A small numpy renderer draws an orthographic, flat-shaded view of
the model. Use it after **every** change.

## Use it
| Need | Call |
|---|---|
| Quick 3-view PNG of the static model | `render(world_meshes(root), "preview.png")` (in `model_lib.py`; `run_pipeline.py ... model` writes `<name>_preview.png`) |
| One view as an array (for animation frames) | `render_view(wm, el, az, size, ctr, scale, ss=2)` (in `rig_lib.py`) |
| Meshes for the *current* pose | `posed_meshes(joints, world_mats(joints))` after setting joint rotations |

In the front view the character's left (+X) appears on the image's **right**.

Camera: `el` = elevation°, `az` = turntable angle° (0 ≈ front, ~90–110 ≈ side, ~200 ≈ back).
Good defaults: `el 14–20`, `az 35` (front 3/4), `105` (side), `200` (back).
**Fix the camera from the rest-pose bounds** so animation frames don't jitter:
```python
ctr = (allv.max(0) + allv.min(0)) / 2;  scale = size * 0.47 / (height / 2)
```

## What it does (so you can trust or change it)
1. Rotate vertices by turntable then elevation; orthographic projection to pixels.
2. Per triangle: back-face cull, barycentric fill, **z-buffer**.
3. Lambert shading, fixed light `(0.4, 0.7, 0.6)`, ambient 0.30, small sky term;
   colour = material base colour × light.
4. `render_view` renders at **2× and box-downsamples** (antialiasing), draws a soft
   ground-shadow ellipse and a vertical-gradient background.
5. Static `render()` writes the PNG itself with `zlib` (no Pillow needed); the animation
   path returns a uint8 array and Pillow saves it.

Cost: well under a second per view at 420 px; 96 renders ≈ 25 s.

## Look at it — checklist
View all three angles and say in words what you see before touching numbers:
silhouette/proportions, stance, limbs clipping, parts floating or missing, prop orientation,
feet on the ground, ears/tail/appendages sensible. Then run the measurements in 04.

## Limits
Orthographic, untextured, one light, no specular. It is a *shape* check, not a look-dev
render. Palette/encoding artefacts appear only in the GIF stage (07).
