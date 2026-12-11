# Appendix A — Worked example (one goblin). Optional reading.

The step documents (01–07) are character-agnostic. Everything specific to the one
character the method was developed on lives here. Use it to calibrate expectations, not as
a recipe: another creature will need different numbers.

## The character
A procedural goblin, ~1.23 m tall after the fix, 75 parts, ~4,000 triangles, 3,100 vertices,
19 joints, 9 flat-colour materials. Code: `reference/characters/goblin.py` (`build()`); originals in `archive/goblin_oriented_bak/`.

## What actually happened (order of work)
1. Built the static model and a 3-view preview.
2. Rigged it, wrote an idle animation (hand-keyed legs), made the GIF.
3. The stance was then flagged as stiff with arms clipping into the torso (the user saw it
   in the preview and GIF). **Stance was a retrofit; the docs recommend doing it before
   rigging.**
4. Assessed → fixed the bind pose → added foot-planting IK → regenerated GLB and GIF.

## Phase 1 findings on the original pose
| Symptom | Check | Measured | Cause |
|---|---|---|---|
| arms inside torso | A | up to 5.5 cm (shoulders, elbows, hands) | shoulder Z-rotation sign inverted: splay went inward (worked out by hand, not probed) |
| rigid, upright "plank" | C | thigh −8°, knee 22°, pelvis 6°, spine 14° | legs almost straight, little lean |
| standing on toes | C | foot joint pitched 14° toe-down | foot orientation never solved |
| limb tubes thick at the tip | I (read from code) | — | radii passed in the wrong order (`r0` is the distal end) |
| mirror-identical sides | H (read from the angle table) | — | symmetric authoring |

Checks A, C, E, G were scripted; the rest were identified by reading the angle dump, the code
and the renders. Check J (balance) was not run.
When the later foot-planting IK was run on the original straight-leg pose (during a blind
test of the methodology), it diverged: foot drift 867 mm, knee angles up to thousands of
degrees — hence pitfall 4 in `04_stance.md`.

## What was changed (authored) and solved
- **Authored (angles, by judgment, then measured):** pelvis 8° + spine 18° forward lean,
  neck −14°, head +2° (head world pitch 14°); shoulders splayed outward with elbows bent
  (right arm held forward with a dagger, left relaxed), thighs −33°/−46° with knees 56°/76°
  (right foot forward = deliberate asymmetry), thigh splay 8°; skirt cylinder replaced by
  front/back flaps; limb taper fixed.
- **Solved:** right knee secant-solved so both foot joints are level; feet set flat with
  12° toe-out from the parent's world rotation; body grounded at y = 0.
- **Not set as targets beforehand:** pelvis height came out at ~87% of the old height
  (0.491 m vs 0.566 m) and leg reach ratios 0.86–0.88 — measured afterwards.
- About three assess/tweak passes, the last two driven by renders (flap angle, arm angles).

## Results
| Check | Result |
|---|---|
| penetration at rest / frames with penetration over the loop | none / 0 of 73 |
| foot drift from planted position | 0.001 mm |
| foot orientation deviation | ~4e-16 |
| lowest vertex over the loop | 0.0000 m |
| knee flex range (L / R) | 48.3–62.5° / 53.8–68.4° |
| first key == last key | true |
| GLB re-skin vs generator | ≈1e-7 m at 4 sampled times |

## Idle animation values used (starting points, tune by eye)
Loop 2.4 s, 30 fps keys (73 keys). Spine ±2°, neck ±1.5°, head yaw ±9° (+ small nod/tilt),
shoulders ±3°, hands ±6–8°, pelvis/spine counter-sway ±2–3°, hips sway ±1.2 cm and bob
±1.1 cm, ear flick ±16° as a Gaussian bump (width 0.1 s) once per loop. Legs not keyed:
IK-planted feet.

## GIF values
48 frames at 20 fps (50 ms), two views side by side, 840×420, ≈1.8 MB. A first attempt used
a 128-colour palette from frame 0 only: visible banding and darkened small bright features
(the eyes). A shared 256-colour palette from four frames removed the banding; the eyes,
~10 px wide at this size, still look dim.

## Not verified
Import into Unity/Unreal/Godot, an external glTF validator, a non-crude balance check, smooth skin
weights, accessory-vs-appendage penetration (e.g. cloth vs legs), and the creature-specific rows in `04_stance.md` §2.5. The docs were written from
the code and from this one run; items marked ○ in `04_stance.md` are recommendations, not
things that were done.

## Blind test of the methodology (one run)
**Setup.** A fresh agent got only a sandbox: these docs (goblin-specific diagnoses and
targets removed) plus the reference scripts, whose `build()` was reverted to the original
stiff pose. It was told only that the rest pose "needs review" and to follow the method,
keep a log, and report friction. It still had the generic solvers (`settle()`, IK) and the
A–J check list, so this tests *can an agent follow the method*, not *can it discover problems
unaided*. n = 1; same model family as the author.

**Outcome (re-measured independently with an unmodified copy of the checker; all matched).**
| Check | Original | Agent's fix | Author's fix |
|---|---|---|---|
| penetration at rest / frames over loop | up to 5.5 cm / 73 of 73 | none / 0 of 73 | none / 0 of 73 |
| leg reach ratio L / R | 0.982 / 0.982 | 0.867 / 0.879 | 0.884 / 0.859 |
| sole tilt | 14.5° | 0° | 0° |
| foot drift in the loop | 867 / 612 mm (IK diverged) | 0.001 mm | 0.001 mm |
| knee range in the loop | −3220…10671° | 50–67° | 48–68° |
| GLB re-skin error | not applicable | 1.1e-7 m | ~1e-7 m |
| spine / head world pitch | 20° / 20° | 20° / 12° | 26° / 14° |

The agent found the same root cause (inverted shoulder roll) and also: a knock-kneed thigh
roll sign, a head that was not counter-rotated, and the IK divergence (leg slack 0.8 cm vs a
1.1 cm hip bob). It did **not** replace the cylinder skirt, which none of the numeric checks
test (cloth vs legs); by eye it reads as a barrel hiding the legs, where the author's version
uses flaps. Both fixes are measurably equivalent on the checks that exist.

**Workflow.** 2 assess + 2 fix passes, ~24–28 tool calls, ~4 minutes. Not comparable to the
author's own run, which began only after the problem was pointed out and took ~3 tweak passes
plus a re-animation.

**Friction log: 13 items.** 3 were artifacts of the test setup (the sandbox reference had the
original `build()`, so a docs table of results and "build() calls settle()" didn't match):
not defects. The real ones, and what was done:
- `pose_check.py` ran its whole-loop check at import → guarded (fixed).
- Body volumes hard-coded in `pose_check.py` → single source `make_goblin.BODY_VOLUMES` (fixed).
- Only checks A, C, E, G were scripted → B, D, F, H, J added (I still not scripted).
- IK failed silently → now raises with the residual and a hint (fixed; verified on the original pose).
- GIF camera z hard-coded, cropping a forward prop; scratch PNGs written to the output folder → both fixed.
- No balance formula, no left/right-in-render note, no numeric defaults → added (reach ratio range, IK slack rule, balance definition, L/R note).
- **Not done:** no check for accessories vs appendages; stance-width defaults not given (no basis beyond one character).
  (`settle()`'s hard-coded joint names were removed later by the engine rebuild, below.)

## Later work: engine rebuild and two more blind runs (all n = 1, same model family as the author)
**Second stance run, on the rewritten agnostic `04_stance.md`.** A fresh agent got the folder (this appendix removed)
and the original stiff goblin. Result, re-measured with an unmodified checker: no penetration (rest or loop), leg reach
0.90/0.92, soles flat, drift 0.001 mm, balance +2.8 cm. Its look was more upright than the author's fix. Of its friction
items, 3 were real (two `__main__` blocks in `pose_check.py`; no guidance on trading lean against balance; `settle()`
overwrote the authored right knee), 2 were test-setup artifacts (reverted `build()` didn't call `settle()`; this appendix
was removed).

**Knight built from the docs by a fresh agent** (plate armor, full helm, visor, blue plume). Outputs verified: rigged-GLB
skinning error ~1.7e-7 m, closed loop seam, 48-frame GIF, no goblin remnants. The agent edited the scripts to remove
goblin-specific names, hit a solver divergence in `settle()` (knee at 432 degrees) and a one-part shoulder exemption
that failed for multi-plate pauldrons. Its stance numbers (reach 0.95, balance +8.9 cm, drift 0.001 mm) were reproduced
later by the rebuilt engine but were not independently re-measured with a pristine checker at the time.

**Engine rebuild (this folder's current `reference/`).** Cause: character facts were written into the scripts. Fix: each
character is one file (`build()`, `pose(t)`, `SPEC`); the engine reads `SPEC` and names no creature; `settle()` now raises
a `RuntimeError` with a hint when a stance can't be levelled; hooks let a character replace `settle`, `apply_pose` or the
checks. Checked: the goblin through the new engine matches the old scripts' check numbers and its rigged mesh and all
animation keys bit-for-bit (max difference 0.0); the knight reproduces its agent's reported numbers; the template runs
end to end; a no-contact creature runs; an over-staggered stance raises the new error.
**Not yet tested:** a fresh agent using the engine on a creature whose legs don't fit the built-in 3-joint IK (the
escape-hatch path; the planned test is an 8-legged robot), and any engine import.
The goblin-oriented originals are archived in `archive/goblin_oriented_bak/` as `.bak` files.
