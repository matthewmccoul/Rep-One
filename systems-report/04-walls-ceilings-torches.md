# 4. Walls, ceilings and torches

## What it is

The wall builder takes the room rectangles and the door list and produces, for every room: four walls with **gaps cut where doors are**, a ceiling slab, and torches on the walls. Nothing is hand-placed. It is one function, `BuildWalls`, in the demo director.

## The numbers

(All dimensions are collected in [10-grid-texture-and-dimensions.md](10-grid-texture-and-dimensions.md).)

| Part | Size |
|------|------|
| Floor slab | 20 thick, top face at z = +10 |
| Wall thickness | 50 |
| Wall height | 400 above the floor's top face (z from -10 to 410) |
| Ceiling slab | 20 thick, sitting on top of the walls |
| Torches | 2 per wall side, at one third and two thirds of its length |

## Step 1: find each room's openings

For every edge in the map, the builder resolves both ends to their host rooms, asks the grid module which cells form the hall (doc 02), and gets the hall rectangle. Then, for each of the two rooms, it decides which **side** of the room the hall is on by comparing the hall's centre to the room's rectangle:

```
hall above the room  -> opening on the +Y side, spanning the hall's X range
hall below the room  -> opening on the -Y side
hall to the right    -> opening on the +X side, spanning the hall's Y range
hall to the left     -> opening on the -X side
```

Each room ends up with four lists, one per side, of `(low, high)` spans where the wall must not exist.

## Step 2: cut the walls around the gaps

A small helper walks along one side from its start to its end, sorts that side's openings, and emits a wall segment for every stretch **between** openings:

```cpp
// emit wall for [Lo..Hi] except where Open spans are
Open.Sort(by start);
float Cur = Lo;
for (O : Open) {
    if (O.Start > Cur) Emit(Cur, min(O.Start, Hi));
    Cur = max(Cur, O.End);
}
if (Cur < Hi) Emit(Cur, Hi);
```

A side with no door becomes one solid wall. A side with one door becomes two segments. Two doors on a side (a big spanning room) becomes three. The two sides along X run out by the wall thickness at each end so the corners close.

## Step 3: ceiling

One slab per room covering the room **and the thickness of its walls**. Because hall openings sit inside that wall thickness, the same slab roofs the hall mouths too, so there are no skylit gaps at doorways.

## Step 4: torches

Each wall side gets two torches. A torch that would land in front of a doorway is slid clear of it, and if it cannot be placed clear it is simply left out. A torch is three things:

- a thin brown **bracket** (a small procedural pyramid, point down, leaning out from the wall),
- a **glow** (a translucent star made of three crossed planes), with a material the code flickers each frame,
- a **point light** in warm orange. Shadows are off on purpose: shadow casting from many lights was the expensive part.

The light's brightness, colour and the glow's flicker are driven every frame from a small list of torches kept by the director. That list is what made it easy to add player controls that turn them all off, scale their brightness, or shift their colour warmer or cooler.

## One special case

The entrance room's wall on the side the stepping stones arrive at is left out entirely, with no torches, so the player can step in from outside.

## Why it was built this way

- **Walls come from doors, not from hand placement.** Add an edge to the JSON and the opening appears on both rooms, because each room asks "which halls touch me?" instead of being told.
- **Segments, not boolean cuts.** Cutting holes in a solid mesh at run time is fragile. Emitting only the pieces that exist is trivial and robust.
- **Everything is a box.** Every wall segment and ceiling is an axis-aligned box. That keeps collision exact (box colliders) and the mesh code tiny (doc 05).
- **Small overlaps.** Wall pieces and ceilings are grown by 2 units on every side so neighbours overlap and leave no hairline seam. (This was added while chasing a light leak that turned out not to be the cause. See doc 08. It is harmless, and you may or may not want it.)

## If you rebuild it

- Write the opening finder and the segment emitter as separate, testable functions. The "which side is the hall on" test is the part most likely to go wrong for rooms that span cells.
- Keep torch placement a function of side length and openings, not of room id.
- Store torches in a list you can iterate from the start. You will want controls over them.
