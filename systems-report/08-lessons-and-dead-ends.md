# 8. Lessons and dead ends

This is the most useful doc to read before you start. Most of the time spent in this project went into one problem, lighting, and most of it went into the wrong theory.

## The goal

A bright, sunlit outdoors, and a sealed stone dungeon that is **genuinely dark**, lit by torches only. The darkness had to be a property of the *place*, not a camera effect. The way the owner put it: the dungeon should *be* darker, not the camera put on sunglasses when it goes in. So switching exposure or lights by camera or player position was rejected.

## What the real causes were

### 1. Auto-exposure (eye adaptation)

Symptom: the dungeon looked brighter the deeper you walked in.
Cause: the camera's automatic exposure brightens a dark view. It was undoing the darkness.
Fix: pin exposure in the camera's constructor so it can never adapt: histogram method, minimum and maximum brightness both 1.0. It **must be in code.** A change made live in the running editor was lost every time the game restarted, and the dungeon went bright again.

This was found late, and it should have been the first suspect. If your dark room gets lighter as you enter it, check exposure first.

### 2. Height fog ignores walls

Symptom: a blue haze filled the halls, and got stronger when the sun was turned up.
Cause: exponential height fog is computed by distance from the camera. It has no idea a wall is in the way.
Fix: start the fog far away (3000 units) so it never reaches the dungeon interior.

### 3. Sky light is global

Lumen's sky light cannot be limited to an area. There is no volume for it, and lighting channels are not respected. So one sky-light level lights outdoors and dungeon alike. This is the unresolved problem. See below.

## The dead end: the "light leak" theory

Early on, the interior looked too bright and we assumed sky light was leaking through the walls. We spent hours on:

- checking every wall for gaps,
- growing every piece by 2 units so neighbours overlap,
- making ceilings thicker, and then reverting that (the owner said the slabs looked wrong, and it fixed nothing),
- building the walls as separate static meshes with distance fields (doc 05),
- one mesh per wall segment instead of one per room.

None of it changed the result. The owner said it clearly: it was never a leak. The real causes were exposure and fog. The leak fixes are still in the code and are harmless, but they were not needed, and a crew should not repeat the chase.

**Lesson:** before theorising about geometry, check the cheap global things first: exposure, fog, sky light, post-process settings.

## Where the lighting stands

- With the sky light **off**, the dungeon is dark enough, but the outdoors goes dim and a little orange (the sun alone is warm).
- With the sky light **on**, the outdoors looks right but the dungeon is too bright.
- Two halving and doubling controls exist for the sky light and the sun, so a middle setting can be hunted by eye. That has not been tried in play.

### Options still open

1. Find a middle sky-light level that is acceptable in both places.
2. Drop the sky light and tune the **sun's colour and brightness** to look right outside.
3. Add a second dim, cool, shadow-casting directional light as outdoor fill. A shadowless one would leak into the dungeon.
4. **Rejected:** switching sky light or exposure by where the player is.

A possible fifth, not tried: fake the interior with dim interior lights and keep the sky light off, accepting that outdoor shadows are dark.

## Other lessons

- **A "test" that changes nothing is not a test.** Several times a live tweak was announced when the value already had that setting. Read the current value first.
- **Report what is verified and what is not.** A successful build is not evidence the game looks right.
- **Live changes in a running editor are temporary.** If a fix matters, it belongs in code or in a saved asset.
- **Measure alignment from the layout code, then check by eye.** For UI placement the dimensions came from the HUD's own constants, but the final alignment still needs a look.
