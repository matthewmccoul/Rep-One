# 08 — Action clips (keyed animation with planted or airborne feet)

Goal: a second animation for the same rig — an attack, a cheer, a flinch, a roar — that reads at a glance and never breaks
the solved stance. Implemented by `reference/clip_lib.py` (`sample`, `hold`, `overlay`, `apply_clip`, `check_clip`).
Optional worked examples in `reference/clips/`: `goblin_attack.py` (feet planted), `knight_scared_jump.py` (feet leave the ground), `dragon_firebreath.py` (a quadruped; a flame that appears, by joint scale), `snowman_hop_wave.py` (squash and stretch, no contacts). Each runs with `python3 clips/<file>.py OUTDIR`.
The idle (06) is a *loop around the rest pose*. A clip is a *story with a beginning, a peak and a recovery* that starts and
ends at the rest pose.

## Principle
`rotation(joint, t) = rest_rotation + offset(t)`, offsets come from a few **key poses**; contacts are **IK-solved every frame**
(never hand-keyed); anything repetitive (waving, trembling, a tail wag) is a sine **overlay** under an envelope.

## Steps
1. **Write the beats in one sentence each, with times.** Example (attack, 2.4 s): *0.55 s wind-up · 0.95 s coil · 1.12 s strike
   (fast: 0.17 s) · 1.40 s hold · 2.10 s recovering · 2.40 s rest.* Anticipation (move the opposite way first), a **fast** peak
   and a slow recovery are what make it read. Peak segments should be ≤ 0.2 s; wind-ups 0.4–0.6 s.
2. **Choose what the clip needs to be physically true** and name it before coding: which feet stay planted, which leave the
   ground, where the weapon/hand must end up, what must never intersect.
3. **Key poses as offsets** (degrees, added to the bind rotation) and a pelvis offset in metres:
   `KEYS = [(t, {"Joint": (drx, dry, drz)}, (root_dx, root_dy, root_dz)), ...]`, first key at 0 and last at `T`, both **empty
   (= rest)** so the clip loops cleanly. `clip_lib.sample(KEYS, t)` smoothstep-interpolates between keys; a joint absent from
   a key counts as 0 there, so list a joint in *every* key it moves in. Pick signs from your probe table (01) — `Rx(+)` swings a hanging
   limb back, `Rz(+)` toward +X — and **measure with the first still** before authoring more.
4. **Contacts.** `clip_lib.apply_clip(joints, base, t, ch, off, root_off, foot_gain, extra)` re-solves every
   `SPEC["contacts"]` chain (3 unknowns: hip pitch, hip roll, mid pitch):
   - pelvis **down or level** (`root_dy ≤ 0`): feet stay exactly at their bind positions, whatever the crouch;
   - pelvis **up** (a jump): each target is lifted by `foot_gain · root_dy` (1.15 tucks the legs a little);
   - `extra={"Foot_L": (dx,dy,dz), ...}` adds world-space offsets to a contact's target: kick, pedal, skid, toe-tap. Multiply by an
     envelope that is **0 on the ground**, or the foot will not land where it started;
   - it raises if a target is out of reach (> 1 mm): shorten the offset, don't hide the error;
   - an unknown joint name in `off`/`extra` raises `KeyError` (a typo used to silently do nothing);
   - pelvis x/z offsets move the pelvis; a planted foot stays at its **bind world position** regardless. The pelvis may also **rotate** (`off["Hips"]` pitch).
   **Mixed planted and lifted feet (a rear-up, a limp, a paw raised):** no special call. Keep the pelvis at or below bind height, pitch it with
   `off["Hips"]`, and lift only the feet that should leave the ground with `extra` (`{"Foot_L": (0, 0.20·e, 0.12·e)}`, `e` = an envelope that is 0 when
   that foot is down). The other feet stay planted. Tested on the goblin: right foot drift 0.001 mm while the left rose 0.20 m with the hips pitched −18°.
   Gate the check per foot (below). Creatures with other leg structures: 09.
5. **Overlays.** `clip_lib.overlay(off, joint, amp, freq_hz, t, (rx,ry,rz) degrees, phase)` adds `amp·sin(2π·f·t+φ)`;
   give each joint a **different phase and a non-integer ratio** or it looks mechanical. `amp = hold(t, up0, up1, down0, down1)`
   fades the motion in and out; it must be 0 at both ends.
6. **Held objects (blade, club, staff): measure the edge.** A chop with the flat leading looks like a slap. Use
   `clip_lib.motion_vs_normal(poser, joint, tip_local, normal_local, times)`: |cos| between the tip's velocity and the flat-face normal.
   **~1 = smack, ~0 = cut.** Fix by **rolling the hand about its own long axis** (for the engine's Euler order that is the hand's
   `ry`): turn it in *early* (start of the wind-up, ~0.3 s), hold through the strike, un-roll in the recovery. Keep that roll as its own curve
   (`90 * hold(t, ...)`) added with `add_offset`, not in the main keys.
7. **Look at stills at the key times** (6 columns × 2 views: `render_view` at each beat) *before* rendering the GIF; fix poses there.
8. **Creatures with no contacts / no feet** (a snowman, a ball, a ghost): `apply_clip` is not needed. Write your own `pose_at(joints, base, t, ch)` (reset to `base`,
   add offsets, move the root) and ground by a formula: `pelvis_y = rest + h(t)` with `h` ballistic (`h = 4·H·u·(1−u)`) in the air, and
   `lowest_vertex == 0` on the ground. The airborne check is `lowest_vertex − h(t) = 0`.
9. **Squash and stretch** (joint scale, 02): give each squashing part its own leaf joint (origin at its contact point) and call
   `set_scale(joints, name, (1/√s, s, 1/√s))` (volume-preserving) each frame, moving the leaf positions so spheres stay stacked and the base stays on the ground. Re-register the **scaled** body volumes for penetration (`check_clip(..., spec_fn=lambda t: spec_at(t))`):
   the static `SPEC` volumes are wrong once the body squashes (a squashing snowman showed 0 penetration frames against the static ones; the true value was 12 cm in 12 frames).
10. **Chains that are not contacts (tail, wing, horn) must still stay above ground.** Do not tune the keys until the tip clears: *measure* with
    `check_clip(..., ground_parts=["Tail1", ..., "Tail7"])` (or `clip_lib.lowest_vertex_of(joints, names)`), then solve: reduce the one key angle that drives the dip
    (bisect it until the lowest tip y = 0), or add a floor term to the keyed pose. Earlier agents saw a tail tip 3 cm below ground in a crouching strike.
11. **Lagged / travelling motion** (a whip: each tail joint delayed by `k·Δ`): evaluate each joint at `t − k·Δ`, and end every channel's key **before** `T − k·Δ`, or the loop seam is
    off (one agent measured 0.82° until the tail keys ended earlier).
12. **Pose from directions, not Euler angles** (wings, tails, necks): `K.aim_rotation(parent_world, local_axis, world_dir, roll_deg)` returns the Euler angles that point a bone's
    own axis along a world direction (error 3e-14 in 300 random tests). Pose a wing's spread/fold as directions, then blend the two poses with `K.blend_rotations(e0, e1, u)` (quaternion slerp; additive Euler offsets
    break down for large wing rotations).
13. **Export the clip into the `.glb`:** declare in the character module (or import into it)
    `CLIPS = [dict(name="Attack", fn=pose_at, T=2.4, fps=30, loop=False)]` and call `R.write_rigged_glb(root, path, ch)` (or pass `clips=`).
    The file then holds `Idle` plus one glTF animation per clip (names must be unique; `extras` = seconds/fps/loop). Use `fps=60` for fast motion
    (the file stores linear keys; 30 fps gave up to 1.5 cm between-key error on the knight's jump, 60 fps 0.4 cm). Clips play **in place** (no root motion);
    a clip that moves the root writes a translation channel.
    Then run `verify_glb.py characters/<name>.py OUT [clips_file.py]` (checks every animation against `pose_at`; give the clips file if the character file does not define `CLIPS`; `run_pipeline.py ... --clips clips_file.py` does the same) **and** the independent check in `reference/external_check/` (README there).
    **Honest scope:** tested on goblin (Idle+Attack), knight (Idle+Scared_jump), spider (Idle+Walk+Ball): Khronos glTF-Validator 0 errors/0 warnings,
    three.js playback within 3e-7 m of the generator. **Not tested:** Unity/Unreal/Godot/Blender import. **Still not exportable:** per-frame mesh scaling
    scaling done by replacing meshes per frame (the old snowman method): use joint scale instead (step 9). Joint scale itself was tested on the goblin
    (scaled parent with children, a leaf shrinking to 0, a rotated non-uniform hand): verify, validator and three.js all pass. **Also tested** end to end on a dragon's fire breath (flame puffs as leaf joints with `rest_scale` 1e-3, scaled up during the clip) and a snowman's hop-and-wave (a leaf joint per sphere): 0 validator errors, three.js within 4e-7 m. **Opacity:** see R7; exported as `KHR_animation_pointer` channels.

## Verify — `clip_lib.check_clip(poser, ch, T, planted_when=..., spec_fn=..., ground_parts=...)`  (it prints the worst penetrating limbs and depths; with no SPEC contacts, IK/planted-foot figures read `n/a`)
| Check | Pass if |
|---|---|
| IK worst residual | < 1 mm |
| planted-foot drift (only while `planted_when` is true: a function `t -> bool` for all feet, or `{foot: function}` per foot, e.g. hind feet planted all clip, front feet lifted in a rear-up) | < 1 mm |
| `ground_parts` lowest y (tail, wing) | ≥ 0 |
| lowest vertex over the clip | ≈ 0 (no sinking; floating only in the air beats) |
| seam (frame 0 vs frame T joint angles) | 0 |
| penetration frames (uses `spec_fn(t)` volumes if given) | 0, or each hit explained (an arm *wound up* behind the head may pass a thin accessory); **not fixed is not acceptable for a flare-up of 5 cm in a third of the frames** |
Then view the contact sheet (07/10); a number cannot tell you whether it reads as the intended action.

## Recipes (all use `clip_lib`; the snippets are from clips that were built and verified, see `reference/clips/`)
**R1. Alternating steps in place (waddle, march on the spot, trot): feet planted, one lifts at a time.** One sine over a two-step period; each foot lifts
on its own half; hips shift over the planted foot; give `apply_clip` the lift as `extra` and set `foot_gain=0`:
```python
sw  = math.sin(2*math.pi*(t - W0) / (2*STEP))            # +: left foot lifting, -: right foot lifting;  STEP = seconds per step
env = K.hold(t, W0, W0+0.25, WE-0.25, WE)                # 0 before/after the steps, so the clip starts and ends at rest
eL, eR = max(0, sw), max(0, -sw)
extra = {"Foot_L": (0, 0.08*eL, 0.04*eL), "Foot_R": (0, 0.08*eR, 0.04*eR)}   # (dx, dy, dz) metres: an 8 cm lift, a little forward
sway  = -0.025 * sw * env                                 # pelvis x moves over the planted foot (about 1/3 of the lift)
K.add_offset(off, "Hips", (0, 7*sw*env, -7*sw*env))       # twist + roll toward the stance leg; same idea for Spine/Head/Tail/flippers
K.apply_clip(joints, base, t, ch, off, (sway, -0.012*env, 0), foot_gain=0.0, extra=extra)
```
Slack: a leg with reach ~0.84 of its length took an 8 cm lift and 2.5 cm sway at 0.001 mm IK residual. If you get `out of reach`, lower the lift or sway,
or lower the pelvis a little (`-0.012*env`). Check with `check_clip(..., planted_when={"Foot_L": left_is_planted, "Foot_R": right_is_planted})` (functions `t -> bool`, true while that foot's lift is 0) so each foot is judged only while planted.

**R2. Limbs that are planted AND leave the ground (a frog, a cat, a dog jumping): your own IK per frame, `reach_chain`.** `contacts=[]` in `SPEC`
(the built-in contact IK assumes feet that only lift), and every frame, after `K.reset(joints, base)`:
```python
e   = ...                                                  # 0 = planted ... 1 = stretched, per limb group, from your timing curves
tgt = planted_point * (1 - e) + stretched_point * e        # world points; planted_point = the foot's bind position
K.reach_chain(joints, ("Thigh_L", "Knee_L", "Foot_L"), tgt, end_world_rot=sole_flat_or_toes_down_rotation)   # clamps to 98.5% of the limb
```
`ik_solve` *adds* to the current angles, so always `reset` first. Lift before you move out (`tgt.y` leads `tgt.x/z`), or the foot drags through the floor.
The end joint can be turned by `end_world_rot` to any pitch (a trailing foot may reach 147 degrees: every frame is solved on its own and the exporter keeps quaternion signs
continuous, so this is fine). **`check_clip` measures planted feet only for SPEC contacts**: with `contacts=[]` it prints that nothing was measured. Measure your own
planted points (`world_mats` of the end joints vs. their bind positions) and the lowest vertex per joint (`lowest_vertex_of(joints, {"Knee_L"})`): a crouching body sinks into the floor first at a knee or a belly.

**R3. A chain posed from directions (tentacle, tail, neck, finger, tail whip): `aim_chain`.**
```python
K.reset(joints, base)
for k in range(8):                                          # 8 tentacles x 6 segments, joints named Arm{k}_{j}
    dirs = [segment_direction(k, j, t) for j in range(6)]   # world unit vectors: the way each segment's hanging axis should point
    K.aim_chain(joints, [f"Arm{k}_{j}" for j in range(6)], dirs, local_axis=(0, -1, 0))   # (0,0,1) for a bone built along +Z
```
Directions are absolute (world), so a streaming tentacle is `lerp(rest_dir, stream_dir, envelope)` per segment with a per-segment lag (`ramp(t, t0 + 0.04*j, ...)`);
normalise after blending. Pose the body (pelvis, rotation, **no scale**) before the chain: the chain uses the parent's current world matrix. Do not scale a joint inside a chain.

**R4. Something left behind (ink, smoke, a dropped item): `anchor_world`.** Keep the world point yourself (e.g. where the body was at time `te`), and every frame after posing the parent:
`K.anchor_world(joints, "Ink0", point)`, then `K.set_scale(joints, "Ink0", s)` (grow with `ramp`, shrink at the end). It is a leaf joint with `rest_scale = np.full(3, 1e-3)`.
While it is hidden (before `te`, after the shrink) do **not** move it: leave `pos` at the bind value so the first and last keys are identical (`verify_glb` prints "first==last keys: False" otherwise).

**R5. Clips that end somewhere else (a jet, a hop forward).** The exporter writes root translation, so the file can hold a clip that travels. Decide: (a) *return to the start*
at the end (the GIF loops; the model plays in place and the game moves it; recommended), or (b) end displaced (then the GIF jumps back at the loop point: say so). Either way
`fit_camera` spans the whole travel, so a long jet makes the creature small in the panel: raise `size`, or use `crop=True`.

**R6. Hidden parts in the static model.** `node.rest_scale = np.full(3, 1e-3)` also applies at build, so the static GLB, OBJ and preview show the part hidden. The part's mesh is built at its full size.

**Penetration of chains (tentacles, tails) into the body:** list only the segments that can reach it in `SPEC["limbs"]` (usually index >= 1, not the root segment), read the limb name and depth that
`check_clip` prints, then tune the *direction* of those segments (a small downward or outward term in their stream direction fixed 43 of 96 bad frames to 0 on an octopus), not the keys.

**R7. Opacity: a fade, a translucent flame or ink.** Authored alpha lives in the material (`"ink": ((r, g, b, 0.55), rough, metal)`; see 02). A clip changes it **per frame** with
`K.set_alpha("ink", a)`: this frame's opacity = authored alpha x `a` (0 = invisible, 1 = authored). Every frame must call it again (the materials are re-registered before each frame, in the GIF poser, the idle GIF and the exporter, so a frame that
does not call it is back to the authored value). The idle may do it too, from `SPEC["hooks"]["apply_pose"]`. A creature that fades out: `for name in ch.SPEC["materials"]: K.set_alpha(name, 1 - K.ramp(t, 0.6, 3.6))` on top of its ordinary pose
(`clips/spiderbot_fade.py`). A cloud that appears and fades: scale it up from `rest_scale` (R4) and fade it with `set_alpha` (`characters/octopus.py`). Look at it with `checker=16` in `make_panel_gif` / `contact_sheet` (a grey checkerboard
background shows what is behind the translucent parts). **Export:** a material that is translucent at bind or in any clip is `alphaMode BLEND`. The animated part goes to a **sidecar JSON** (`<name>_rigged_opacity.json`, `{clip: {material: {times, alpha}}}`), not into the glTF animation,
because Unreal's importer does not read glTF opacity animation (11). `write_rigged_glb(..., opacity="pointer")` or `"both"` also writes `KHR_animation_pointer` channels on `/materials/<i>/pbrMetallicRoughness/baseColorFactor` (valid glTF; three.js with the Needle plugin plays it; plain three.js and, as far as we know, Unreal ignore it).
Tested: `verify_glb.py` compares the sidecar (and pointer channels, if any) with the generator at the key times; the Khronos validator reports 0 errors (INCOMPLETE_EXTENSION_SUPPORT infos for the pointer channels); three.js with the plugin matches the pointer channels
(`external_check/compare_alpha_three.mjs`, needs `opacity="both"`). **No game engine has been tested.** Not supported: opacity gradients, soft edges, translucent shadows, glow.

## Pitfalls
- Overlays under no envelope → motion at t=0 and a visible loop seam. Always `hold()`/`ramp()` them.
- `extra` offsets applied to a foot that should be planted → it slides. Gate them with the airborne envelope.
- A key that lists a joint only some of the time makes it drift toward 0 in the other keys. List it everywhere or accept the blend.
- Don't tune geometry by eye (foot height, grounding): solve it (IK / lowest vertex).
