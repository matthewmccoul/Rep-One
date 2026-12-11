# 07 — GIF generation and delivery

Implemented by `make_gif()` in `rig_lib.py` (`run_pipeline.py ... gif`). Generic apart from your `pose()`;
camera views come from `SPEC["gif_views"]`.

## Steps
1. **Frame count:** `NF = 48` frames over `T_LOOP` → `duration_ms = int(1000*T/NF)` = 50 ms
   (20 fps). Sample `t = i*T/NF` for `i in 0..NF-1` — **do not** include `t = T` (it
   duplicates frame 0 and stutters the loop).
2. **Fix the camera** from the rest-pose bounds once (03), then per frame:
   `apply_pose(joints, base, t)` → `posed_meshes(...)` → `render_view(...)` for each view.
   Example: two views side by side (front-3/4 `az 35`, side `az 105`, `el 14`,
   420 px each → 840×420) via `np.hstack`; wrap with `Image.fromarray`.
3. **Palette (important):** build **one shared 256-colour palette from several frames**:
   stack frames 0, NF/4, NF/2, 3NF/4 into one image,
   `pal = sample.quantize(colors=256, method=MEDIANCUT)`, then
   `f.quantize(palette=pal, dither=Image.Dither.NONE)` for every frame.
   (A single-frame 128-colour palette gave visible banding and dulled small bright features.
   A shared 256-colour palette removed the banding; very small bright features can still
   look dull at low resolution. Less frame-to-frame colour flicker is expected, not measured.)
4. **Save:**
   ```python
   q[0].save(path, save_all=True, append_images=q[1:],
             duration=int(1000*T/NF), loop=0, disposal=1, optimize=False)
   ```
   Size: ≈1–2 MB for 48 frames at 840×420. `duration` is stored in centiseconds: 66 ms/frame (3.2 s / 48) reads back as 60 ms; pick `NF` so `1000·T/NF` is a multiple of 10 (50 ms: NF = 20·T). Shrink with fewer frames, 1 view, or smaller `size`.
   (ffmpeg and ImageMagick exist in the environment; not used.)

## Verify
- Pillow: `n_frames == NF`, `size`, `info['loop'] == 0`, `info['duration'] == 50`
  (`verify_glb.py` prints these).
- **Look at it:** `img.seek(i)` for i in 0, 12, 24, 36 → `convert('RGB')` → paste into a
  contact sheet PNG → Read it. Check: banding, lost colours, feet planted, ears/props
  moving as intended, no jump between frame 47 and frame 0.
- Delete scratch frames and contact sheets from the project folder when done.

## Deliver
`SendUserFile(files=[gif, preview.png], display="render")` (if you have that tool; otherwise give the user the absolute paths), then report:
what changed, which checks passed with numbers, and what is **untested** (engine import,
skin smoothness, anything marked **[untested]** here). Name the output files and where
they are. After regenerating, re-check file timestamps; a truncated script run (e.g.
piped through `head`) can leave a stale preview.
