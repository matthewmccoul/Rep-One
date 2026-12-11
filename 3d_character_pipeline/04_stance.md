# 04 — Stance: Assess → Plan → Execute

*Step 4 of the pipeline (README.md). Applies to any articulated character: biped, quadruped,
many-legged robot, tentacled or winged creature. Run it on the rest pose before rigging; run
the whole-loop checks (3.6) again on the animation (06).*

**Legend:** ✔ = exercised (worked example or blind test; see `A_worked_example.md`);
○ = recommended, not yet exercised. Thresholds are suggested defaults; tune per character.

**Core rule: measure, don't eyeball.** Renders find what numbers can't (a floating
accessory, a wrong prop angle); numbers find what eyes can't (a 5 cm interpenetration,
sub-millimetre foot drift). Use both on every pass.

```
 ASSESS  ──►  PLAN  ──►  EXECUTE  ──►  (back to ASSESS until every check passes)
 measure     targets +     author pose, solve constraints,
 + look      solvers       verify the whole animation
```

---

## Inputs: name these four things first

| Concept | Meaning | Examples |
|---|---|---|
| **Body volumes** | Solid masses appendages must not enter | torso, pelvis, belly, carapace, barrel |
| **Appendages** | Chains hanging off the body | arms, legs, ears, tail, wings, tentacles |
| **Contacts** | Points that touch the ground/world | feet, paws, hooves, tentacle tips |
| **Intent** | One sentence of personality in posture | "wary", "proud", "exhausted", "predatory" |

You also need the joint hierarchy with rest rotations, the rotation convention (Euler
order, axes, units; see 01), a renderer (03), and world-space transforms per joint.

---

## Phase 1 — ASSESS (read-only; change nothing)

### 1.1 ○ Probe the conventions
For each joint type, apply +10° on each axis and print where the limb's tip goes in
**world space**. Record per axis: "+X pitch moves the tip toward ___". Repeat for left and
right. Mirrored sides usually need a sign flip; a wrong sign silently puts a limb through the
body. Never assume a sign.

### 1.2 ✔ Render at least three views and describe what you see
Front 3/4, side, back. (In the renderer's front view the character's left, +X, is on the image's right.) Write the symptoms down in words first (e.g. "limbs touch or enter
the body", "pose looks rigid", "left and right identical").

### 1.3 Run the numeric checks
Print one table (all but I are scripted in `reference/check_lib.py`, run with `run_pipeline.py characters/<name>.py OUT check`; each is cheap):

| # | Used | Check | How | Flag if |
|---|---|---|---|---|
| A | ✔ | **Penetration** | Transform each appendage vertex into a body volume's local frame. For an ellipsoid: `q = sqrt(Σ((p-c)/r)²)`, inside if `q<1`, depth ≈ `(1-q)·mean(r)`. Skip parts meant to overlap (joint balls, limb roots). For other shapes use a signed-distance or winding-number test. | any depth > 0.5 cm |
| B | ✔ | **Limb direction** | World direction of each limb's axis vs. "outward from body centre" | splay points toward the body, or a mirrored pair is not mirrored |
| C | ✔ | **Joint angles** | Print every joint's rest Euler angles | key joints at ~0° (nothing bent) |
| D | ✔ | **Reach ratio** | `distance(chain root → tip) / (sum of bone lengths)` per leg/arm | legs > ~0.95 (locked straight) |
| E | ✔ | **Contact height** | World height of each contact; lowest vertex of the whole mesh | contacts differ in height; lowest vertex ≠ ground |
| F | ✔ | **Contact orientation** | World normal of each sole/pad vs. up | tilted (pitched/rolled) when it should be flat |
| G | ✔ | **Lean** | World pitch of pelvis, spine, head (`atan2(up.z, up.y)`) | spine ~0° (stiff), or head behind the pelvis |
| H | ✔ | **Left/right symmetry** | Compare mirrored joints | identical to the degree (lifeless) |
| I | ○ | **Geometry sanity** | Taper direction of limb tubes (thick at the root, thin at the tip), proportions | reversed taper, implausible lengths |
| J | ✔ | **Balance** (crude) | COM = mean of part centroids weighted by mesh volume; support polygon = convex hull of contact vertices within 2 cm of the ground; margin = signed distance from the COM's ground projection to the nearest hull edge (`balance()` in `check_lib.py`) | margin < ~2–3 cm or negative |

**Reach ratio and IK slack (links D to animation):** reach applies to legs (and to arms only if they are meant to be planted). A leg with reach `r` and length `L` has slack `L·(1−r)`; planting contacts while the hips move needs slack larger than the largest hips excursion (`r ≤ 1 − bob/L`). A stance with reach ≈ 0.85–0.90 worked for ~1 cm hip bob in two independent fixes of the same character; treat as a starting range, not a rule.

### 1.4 ○ Write the findings table (the hand-off to Phase 2)
`symptom | check | measured value | suspected cause`, one row per symptom. Do not start
fixing until every symptom has a measured value **and** a cause hypothesis.

---

## Phase 2 — PLAN (decide targets and solvers before touching angles)

### 2.1 ○ Turn the intent into world-space targets, not raw angles
Raw angles are fragile (see 3.2). State targets a checker can verify:
- **Height:** pelvis (or body) at X% of straight-standing height.
- **Base:** contacts apart by Y × shoulder width; deliberately **asymmetric**.
- **Spine:** total forward/backward pitch Z°, split across segments; neck counter-rotates
  so the head sits where the intent wants it.
- **Clearance:** every appendage ≥ N cm from every body volume, at rest and in motion.
- **Gesture:** one appendage "does something"; the others relax. Don't mirror.

### 2.2 ✔ Decide what is *authored* and what is *solved*
| Authored (artistic angles) | Solved (numerical) |
|---|---|
| spine curve, neck, head, appendage gesture, crouch amount | contact levelling, contact orientation, grounding, contact planting during animation |

Anything with an exact geometric requirement (touching the ground, staying put) is solved,
never hand-tuned. Hand-tuned values drift as soon as anything upstream changes.

### 2.3 ✔ Plan the order of operations
1. Fix convention/geometry bugs (signs, taper, scale).
2. Author the upper-chain posture, root → spine → head → appendages.
3. Solve contacts: level them → set their orientation → ground the whole body.
4. Re-assess; iterate (budget ~3–5 passes).
5. Animation: small offsets from the *solved* rest pose + IK for planted contacts.

### 2.4 ○ Pick acceptance criteria now
Write the pass/fail numbers before you start (checklist below). Deciding afterwards invites
rationalising.

### 2.5 ○ Adapt the inputs to the creature (suggestions)
| Creature | Contacts | Body volumes | Special care |
|---|---|---|---|
| Biped | 2 feet | torso, pelvis, head | arms hang *relative to a leaning torso*: counter-rotate shoulders by the lean |
| Quadruped | 4 feet (+ tail for balance) | barrel, chest, haunch | all four contacts level; spine curves, not flat |
| Spider / many-legged robot | 6–8 feet | carapace/core | gait-phase asymmetry; each leg a 2–3 bone IK chain; feet on a ring |
| Tentacled alien | tentacle tips or none (floating) | head mass | check tentacle-vs-tentacle penetration; a few "anchor" tentacles are contacts |
| Winged | 4 paws (+ wing tips if folded) | torso, haunches, wing roots | wings vs. flank clearance when folded; tail counterweight |

---

## Phase 3 — EXECUTE

### 3.1 ✔ Fix bugs found in 1.1/1.3 first
Flip a wrong sign; swap reversed radii. Re-run A, B, I at once. Some "pose problems" vanish here.

### 3.2 ✔ Author the posture in dependency order
Chained rotations **accumulate**: a limb's world direction is the sum of every ancestor's
rotation. Example: if pelvis + spine lean 26° forward, an arm that should hang vertically
needs roughly −26° of compensating shoulder pitch; any angle beyond that is the gesture.
Compute cumulative world pitch per joint (`Σ rx` down the chain) when choosing angles.

### 3.3 ✔ Run the solvers
- **Level the contacts:** secant method on the height difference; adjust one leg's
  mid-joint until all contact joints match.
- **Orient the contacts:** set each contact's *world* rotation to the target (e.g. flat,
  yawed outward) and back-solve its local Euler from the parent's world rotation:
  `local = euler_from_matrix(parent_worldᵀ · target_world)`.
  For `R = Rx(a)·Ry(b)·Rz(c)`: `b=asin(R02)`, `a=atan2(-R12,R22)`, `c=atan2(-R01,R00)`.
- **Ground:** subtract the lowest vertex's height from the root's height.

### 3.4 ✔ Re-assess the rest pose
Re-run Phase 1 (A–J and the renders). Fix what fails; repeat. Common second-pass catches:
a prop pointing the wrong way, an accessory floating off the body, one side still mirrored.

### 3.5 ✔ Animate from the solved pose (see 06)
- Small, periodic offsets on the rest rotations; integer harmonics of the loop length.
- **Plant the contacts with IK every frame** (Gauss-Newton on 3 unknowns per leg with a
  finite-difference Jacobian drives the contact joint back to its rest world position;
  then re-solve contact orientation as in 3.3). Don't hand-key legs that touch the world.
- First key == last key; ≥ 30 fps keys; keep quaternion signs continuous.

### 3.6 ✔ Verify the *whole loop* and the *exported file*
Run the checks over every key frame, not just the rest pose:

| Check | Pass if |
|---|---|
| contact drift from planted position | < 1 mm (unless a step is intended) |
| contact orientation deviation | ~0 |
| lowest vertex over the loop | ≈ 0 (no sinking/floating) |
| frames with body penetration | 0 |
| mid-joint (knee/elbow) range | moves, gently (not thousands of degrees) |
| first key == last key | true |

Then **re-skin the exported file independently** — parse the GLB, apply its own joints,
inverse-bind matrices and animation samplers, compare to the generator's pose (expect
~1e-7 m). This catches export bugs the generator can't see. Finally render the animation
and **watch it** (contact sheet of 4–6 frames at least).

---

## Acceptance checklist (all must pass)

- [ ] Conventions probed; mirrored sides verified (1.1)
- [ ] No appendage–body penetration > 0.5 cm, at rest **and** in every animation frame
- [ ] Contacts level, flat (or as intended), lowest vertex at ground ±1 mm
- [ ] Contacts planted during animation (drift < 1 mm unless a step is intended)
- [ ] Posture is not rigid: bent joints, reach ratio < ~0.9, spine/head lean visible
- [ ] Left/right deliberately asymmetric; one clear gesture
- [ ] Balance plausible (check J)
- [ ] Loop closes; exported file re-skins to the generator's pose
- [ ] Rendered from ≥ 3 angles and the motion actually watched

## Quadrupeds and other multi-leg creatures (found by test agents)
- **Reach ratio:** a natural, nearly straight lion/dragon leg is ~0.97 of full reach: no IK slack. Author the stance crouched to a ratio ≤ ~0.9
  (the checks print it), or accept a smaller bob.
- **`settle()` levels only by bending each non-reference contact's `mid` joint.** Front and hind legs of different length can leave a residual it cannot
  fix (it raises `RuntimeError` with a hint): pre-match the leg lengths (thigh/shin) before settling.
- **Claws/pads must have the same depth on every foot**; `toe_out_deg` applies equally to all feet.
- **Check A only tests the limbs you list against the volumes you list.** Add head, tail and wing-root volumes, or those collisions go unseen. Thin
  membranes inside a body volume count as penetration: attach them above the surface.

## Common pitfalls
1. **Mirrored-side sign errors** hide in `side * angle` expressions. Probe, don't assume.
2. **Absolute vs. cumulative angles:** a hanging arm on a leaning body is *not* 0°.
3. **Hand-keyed contacts** in a bent-leg pose can slide; use IK for anything touching the world.
4. **IK needs slack:** if the legs are nearly straight and the body moves, IK can fail to
   converge and produce huge joint angles. `apply_pose()` now raises with the residual instead
   of failing silently; fix the stance (bend the legs, check D) before animating.
5. **Reversed limb taper / swapped radii:** cheap to check (check I), easy to miss.
6. **Trusting a metric alone:** numbers can say "no penetration" while an accessory floats.
7. **Stale outputs:** after regenerating, check file timestamps; a truncated script run
   (e.g. piped through `head`) can leave an old preview.

## Reference implementation (`reference/`, a worked example on one character)
Generic tools: `check_lib.py` (checks A–H and J on the rest pose, plus the whole loop; I is not scripted),
`settle(root, spec)` in `model_lib.py` (3.3), `apply_pose()` in `rig_lib.py` (3.5), `verify_glb.py` (3.6).
All read the creature's facts (contacts, body volumes, limbs, allowed overlaps) from the character file's `SPEC`;
none names a creature. Past their limits (see `01_setup_and_conventions.md`), use `SPEC["hooks"]` or write your own;
the checks are the method.
