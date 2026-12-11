# 09 — Gaits, many-bone legs, and shape-change clips

For creatures the engine's 3-joint contact IK does not cover: 4+ bone legs (spiders, insects, birds), walk
cycles, wings, tails, and clips that **change the silhouette** (curling into a ball, inflating, folding). Uses
`clip_lib.ik_solve`, `ground_strips`, `lowest_vertex`/`ground_by_lowest`. Optional worked example:
`reference/clips/spiderbot_walk_curl.py` with `reference/characters/spiderbot.py` (an 8-legged robot).
Needs no engine edits: write your own `pose_at(joints, base, t, ch)` and wrap it with `clip_lib.Poser`.

## Steps — a walk (any number of legs)
1. **Decide the gait from the leg count.** 2 legs: alternate. 4 legs: diagonal pairs (walk/trot) or one at a time (slow walk).
   6/8 legs: **alternating groups** (tripod / tetrapod): half the legs swing while the other half stand; groups half a cycle apart.
   Alternate by body side *and* by neighbour (L1,R2,L3,R4 | R1,L2,R3,L4) so no two adjacent feet lift together.
2. **Per-leg phase:** `u = (t/Tc + offset) % 1`. Planted for `u < STANCE` (≈ 0.55 slow, 0.65 steady), swing after.
   Planted: the foot moves **backward relative to the body** at constant speed, `rel = S·(STANCE/2 − u)` (it runs from +S·STANCE/2 down to −S·STANCE/2); swing: forward over the remaining (1 − STANCE) of the cycle, back to +S·STANCE/2, with a smoothstep and a lift `LIFT·sin(π·sw)`. `S` = body travel per cycle (stride). The swing covers the same distance the stance
   lost, so the loop closes.
3. **Targets, then IK:** `target = bind_foot + (0, lift, rel)` in the body frame; solve the whole leg to it
   (`ik_solve(nodes, parent_world, target, dofs=[(coxa,1),(femur,0),(tibia,0)])` = yaw the hip, pitch two joints; extra segments
   (tarsus) stay at their bind angles, then re-flatten the foot so its sole stays level). Check the residual; raise above 1 mm.
   Choose the 3 DOFs that move the foot in all three directions (a yaw + two pitches is typical); **probe** the signs (01).
4. **Body motion:** a small bob at 2× the step frequency, a roll at 1× (a few degrees), head and tail counter-moves with different phases.
5. **Treadmill view:** the model stays at the origin; ground marks scroll toward the tail by `S·(t/Tc)` (`ground_strips(S, scroll)`).
   Spacing = `S` makes the loop seamless. Without ground marks a walking-in-place GIF looks like sliding.
   Loop length = a whole number of cycles (e.g. `T_loop = 3·Tc`).

## Steps — a shape change (curl, fold, inflate, unfold wings)
1. **Design the end shape on paper in geometry, not in angles:** where each part ends up (e.g. legs sweep *under* the body in a
   half-circle of radius ≈ 0.3 m; head tucks down; tail lies on the back). Do the arithmetic for segment lengths; guessing angles
   produced (in order) a cage over the body, a flat jackknife, and stilts.
2. **One scalar `c(t) ∈ [0,1]`:** `c = hold(t, up0, up1, down0, down1)` (e.g. 0.4→1.8 s up, hold, 3.2→4.5 s down).
3. **Blend** every moving joint: `rot = lerp(rest, end, c)` per axis (angles) and `pos = lerp(rest, end, c)` for parts that must move
   (head, tail root). Keep one dict `END = {...}` of the end-pose numbers so you tune in one place.
4. **Ground it:** after posing everything, `ground_by_lowest(joints, root_node)` shifts the root so the lowest vertex sits at y = 0 — the
   body drops as the legs fold, with no hand-keyed height.
5. **Extras:** a small rock/wobble while curled (`overlay`) keeps it alive; hide nothing — check that no part ends outside the intended shape.
6. **Look from below and the side** at c = 0, 0.5, 1; fix the geometry, not the timing.

## Steps — other appendages
Wings: pose spread and folded states from **directions** (`clip_lib.aim_rotation`, 08 step 12) and blend with `clip_lib.blend_rotations` (quaternion slerp); a flap = shoulder swing + a trailing elbow/wrist at ~90° phase lag; the membrane
needs one panel per bone (02) or it detaches from the flank under large shoulder rotation. Tails/neck chains: bone-by-bone with a travelling phase delay (`phase = base − k·i`) gives a wave along the chain; a wing fold = shape change (above). Contacts are only for feet that touch the ground.

## Verify
`check_clip` (08) with the *right* `planted_when`: for a walk, feet are planted only while `u < STANCE`, so measure the planted ones by
leg (per-leg drift), not "all feet". Plus: **lowest vertex ≈ 0 for the whole walk** (the body doesn't sink), **no foot sliding in the
treadmill frame** (planted foot z advances exactly with the ground scroll), leg-leg clearance if legs cross, loop seam. For a shape change: lowest
vertex = 0 at every frame, penetration only where the design intends contact.

## Pitfalls
- Gaits fail from stride > reach (IK raises). Shorten `S` or lower the body.
- Opposite legs sharing a z-height collide while swinging: lift enough (`LIFT` ≥ ~⅓ leg length for spiders).
- The engine's `apply_pose` handles only 3-joint contact chains: use your own `pose_at`.
- Shape changes through the *body volume* look wrong: either keep the volumes in the penetration check or make the clip hide them by design.
