# 06 — Animation (looping idle with planted contacts)

Implemented in `rig_lib.py`: `apply_pose()` (keys + planted-contact IK) and the animation block of
`write_rigged_glb`. Character-specific: your file's `pose(t)` and `SPEC["contacts"]`.

## Principle
`rotation(joint, t) = rest_rotation + small_offset(t)`. Rest pose = the solved stance (04).
Anything touching the world is **IK-solved every frame**, never hand-keyed.

## Steps
1. **Pick the loop:** `SPEC["loop_seconds"]` seconds (2–3 s is typical for an idle), keys at 30 fps, `n = T*30 + 1`
   keys with **last key == first key**.
2. **Author `pose(t)` → `({joint: (drx, dry, drz)}, hips_translation_offset)`** using
   periodic functions of `phase = 2π·t/T`: `sin(phase·k + φ)` with **integer k** so it
   closes. Give joints **different phases/harmonics** so nothing moves in lockstep.
   Starting ranges (tune by eye; Appendix A has one set): spine/shoulders ≈ ±2–3°,
   head ≈ ±10°, hands ≈ ±6–8°, hips sway and bob ≈ ±1–2 cm, pelvis/spine counter-sway ≈ ±2–3°.
   Accents (an ear or tail flick) use a Gaussian bump `exp(-((t-c)/w)²)` with small `w`, so it is
   ~0 at the loop seam.
3. **Plant contacts with IK** inside `apply_pose(joints, base, t)`:
   1. reset all joints to rest; record each contact joint's world position and
      orientation (the targets);
   2. apply the keyed offsets, move the hips;
   3. per leg: unknowns = thigh pitch, thigh roll, knee pitch. Gauss-Newton: residual
      `foot_world − target`, 3×3 Jacobian by finite differences (0.25°), `p -= solve(J, r)`,
      ≤ 12 iterations (convergence speed not measured: check the residual);
   4. foot orientation: `local = euler_from_matrix(parent_worldᵀ · target_world)`.
   Many-legged creatures: repeat per leg; chains with 3+ bones need more unknowns or a
   pole target **[untested]**. Joint limits are not enforced.
4. **Sample and export:** evaluate `apply_pose` at every key; store per-joint quaternions
   (make signs continuous: negate when `dot(q[i], q[i-1]) < 0`), skip joints that never
   change, plus a `translation` channel for the hips. `LINEAR` samplers; the shared time
   accessor needs `min`/`max`.
5. **More clips:** see 08 (action clips), 09 (walks, many-bone legs, shape changes), 10 (multi-panel GIFs).

**An idle that uses joint scale (breathing, a throat pulse, a blink)** cannot come from `pose(t)`: it returns rotations only and the engine resets scale to `rest_scale`. Put your own function in
`SPEC["hooks"]["apply_pose"] = fn(joints, base, t, ch)` (reset joints to `base`, set rotations, call `clip_lib.set_scale(...)`, return 0.0); it replaces the engine's `apply_pose` everywhere (GLB, GIF, checks).
`pose(t)` may then be a stub (`def pose(t): return {}, (0, 0, 0)`; the loader accepts a character without it). `SPEC["hooks"]["settle"]` is called by `settle(root, SPEC)` automatically: still end `build()` with `settle(root, SPEC)`.

## Verify the whole loop (not just frame 0) — `check_lib.anim_checks()` (`run_pipeline.py ... check`)
| Check | Pass if |
|---|---|
| contact drift from planted position | < 1 mm (unless stepping) |
| contact orientation deviation | ~0 |
| lowest vertex over loop | ≈ 0 (no sinking/floating) |
| frames with body penetration | 0 |
| mid-joint (knee) range | moves, gently |
| first key == last key | true |

Then re-run `verify_glb.py` (05) and **watch the motion** via the GIF contact sheet (07).

## Pitfalls
- Hand-keyed legs that touch the world may slide the feet in a bent-leg pose (expected, not tested). Use IK.
- A hips bob larger than the leg's slack breaks IK convergence; keep bob ≪ leg slack.
- Everything in phase looks robotic; offset phases.
