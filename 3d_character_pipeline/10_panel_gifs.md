# 10 — Multi-panel GIFs (idle + action clips, several views)

Implemented by `clip_lib.make_panel_gif(ch, rows, path, views, size, nf)` (use it, or its parts: `fit_camera`, `render_frames`,
`write_panel_gif`). This extends 07: **one GIF showing several clips**, each in several views, e.g. a **4-panel** GIF = idle (2 views)
on the top row + action (2 views) below. A 6-panel GIF = three clips × 2 views.

## Steps
1. **One poser per clip:** `P = clip_lib.Poser(ch, pose_at)` where `pose_at(joints, base, t, ch)` poses the character (the idle:
   `rig_lib.apply_pose`; clips: 08/09). Make every row the **same length in frames**: `nf = 48` over 2.4 s (50 ms) is the default; if the
   idle's period is half the GIF, repeat it (the loop seam stays closed because its period divides the GIF's). If the clip is longer than the idle,
   give the idle the same loop length (`SPEC["loop_seconds"]`) or tile the shorter list yourself. `duration` is in centiseconds (07): choose `nf = 20·T`.
2. **One fixed camera for the whole GIF** (not per clip, not per frame). `make_panel_gif` fits it over **every frame of every row**, including
   `extra_meshes` (a flame; meshes with material `ground`, i.e. treadmill strips, are deliberately **left out** of the fit so they don't shrink the character), from the true projected extents in every view, so tails, wing spans and leaps are not cropped. Check the
   extremes on a contact sheet anyway: weapon tips, hands over the head, the jump apex, the widest frame of a walk.
3. **Views:** `views=((14, 35), (8, 90))` = front-3/4 and side `(el, az)`; az 90 shows the character's right side facing right (its left is +X). Long
   creatures: `crop=True` trims every view to the union of everything that differs from the empty background (+8 px) over all frames, so a long low
   creature does not waste half a square panel.
4. **Frames:** `render_frames` samples `t = i·T/nf`, never `T`. Materials are **global** (`model_lib.set_materials`): `Poser` re-registers them on every
   call. For treadmill walks pass `extra_meshes` (ground strips; 09). `workers=4` renders in parallel with forked processes (identical pixels, ~3× on 4 cores);
   run long jobs in the background (a 6-panel, 96-frame GIF is minutes).
5. **Palette (important):** one shared 256-colour palette from every 3rd frame with **vivid pixels repeated** so tiny features survive. `vivid=` is the minimum
   RGB spread that counts as vivid: the first default (90) turned small cyan eyes dark grey *and* brown twigs black until it was lowered to 40. Lower it if a small
   dark/muted feature goes black or grey; raise it if light desaturated colours (ivory horns, teeth) shift towards yellow. **Check small features on a 3× crop of
   a GIF frame**, not just the contact sheet.
6. **Labels:** each row gets a small text label in the corner (`idle`, `attack`...).
7. **Save:** `duration=50, loop=0, disposal=1, optimize=False`.

## A complete 4-panel script (idle row + action row, two views)
```python
import sys; sys.path.insert(0, "reference")
import model_lib as G, clip_lib as K
ch = G.load_character("characters/frog.py")                          # defines CLIPS (or: load_character(path, clips="my_clips.py"))
action = ch.CLIPS[0]; T = action["T"]
idle   = K.Poser(ch, K.idle_pose); act = K.Poser(ch, action["fn"])
K.check_clip(act, ch, T)
K.make_panel_gif(ch, [("idle", idle, T, None), (action["name"], act, T, None)], "out/frog_4panel.gif", size=360, nf=int(20 * T), workers=4, crop=True)
K.contact_sheet(act, [0, 0.3, 0.7, 1.2, 1.8, 2.3], "out/frog_sheet.png")     # look at it
# translucent materials (opacity, 08 R7): add checker=16 to make_panel_gif / contact_sheet to see what shows through; the default background is a gradient
```
The idle row is sampled over the *action's* T: that is right when T is a whole multiple of `loop_seconds` (`pose(t)` is periodic, e.g. a 4.0 s action over a 2.0 s idle shows two idle loops), otherwise the idle jumps at the GIF's loop point.
`run_pipeline.py ... gif` makes only the 48-frame idle GIF; `verify` checks that GIF and prints frames/size/loop/ms of every GIF in OUT (structure only, not content). A GIF size is `size*views` wide and `size*rows` tall (2 views, 2 rows, size 360 -> 720x720).

## Verify
- Pillow: frame count, size, `loop == 0`, `duration`.
- **Contact sheet** (07): frames from each row at the clip's key beats, not just 0/12/24/36. Check: nothing cropped, small bright features still
  coloured, feet planted in the idle row, the action reads, frame NF-1 → 0 is smooth.
- File size 2–8 MB is normal for 640×640..660×990; shrink with `size` or `nf`.

## Deliver
`SendUserFile(files=[gif], display="render")`; then report what each clip is, the numbers from `check_clip`, and what is **untested** (08 step 8).
