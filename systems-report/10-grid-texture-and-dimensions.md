# 10. The measuring grid texture and the dimensions reference

Two things that belong together: the grid texture that makes the world measurable by eye, and the full set of dimensions worked out for the procedural rooms.

## The grid texture

### What it is

A plain two-tone **checker grid** on every surface, where **one square is 400 world units**. It is the project's own copy of the engine's built-in world-grid material (`M_TintedGrid`), with exactly one addition: a `Tint` colour that is multiplied into its colour so a surface can be shaded without changing the pattern.

It is the debugging and mapping surface. The procedural stone (doc 06) is what the game looks like. The checker is what you use to *measure* it.

### Why it works for measuring

The pattern comes from the mesh's UVs, and doc 05 sets those from **world position**, one UV unit per 400 units. So:

- squares are square, however long or wide the piece is,
- the same square size appears on every floor, wall and ceiling,
- squares line up across neighbouring pieces, because the pattern is a function of world position and not of the mesh,
- you can **count squares to read a distance**.

The squares are anchored to the world origin, so grid lines fall on multiples of 400.

### Reading the rooms off the grid

With a 400 square, the layout numbers become easy counts:

| Thing | Size in units | Size in squares |
|-------|---------------|-----------------|
| Cell pitch (room centre to next room centre) | 800 | 2 |
| Room side | 700 | 1.75 |
| Hall length (the gap between rooms) | 100 | 0.25 |
| Hall width | 200 | 0.5 |
| Wall height (floor top to ceiling underside) | 400 | 1 |
| Wall thickness | 50 | 0.125 |

A wall is one square tall, which is why a wall reads at a glance: one checker row from floor to ceiling.

Floor tinting, for the record: the engine grid's light squares average 0.1421875 in brightness (it is half of a lerp between 0.295 and 0.66 at 0.75). A slab that should keep its old colour gets a tint of that colour divided by 0.1421875, so the checker's light squares average the colour the slab had.

### How it is used in the code

Every themed surface is registered with two materials, the grid copy and the stone, and one key (T) swaps all of them. Use the grid whenever you need to check scale, alignment, a gap between pieces, or whether a wall really meets a floor. Switch to stone for the real look.

Surfaces that stay on the plain grid in the demo: the big start platform and the stepping stones.

## The dimensions

All values are Unreal units (centimetres). Z is up. The floor's walking surface is the reference: z = +10.

### Grid and layout

| Name | Value | Notes |
|------|-------|-------|
| Tile (texture square) | 400 | one UV unit |
| Cell pitch | 800 | centre to centre |
| Room | 700 x 700 | per cell; a room spanning n cells is `(n-1) x 800 + 700` long on that axis |
| Hall length | 100 | along the walk, equals the gap between rooms |
| Hall width | 200 | across the walk; fits inside both rooms' wall spans |

A room spanning two cells in one direction is 700 by 1500, one open space.

### Vertical stack

```mermaid
flowchart BT
    A["z = -10: bottom of floor slab and wall"] --> B["z = +10: walking surface (top of 20-thick floor)"]
    B --> C["z = 410: top of wall = underside of ceiling<br/>(wall is 400 above the walking surface)"]
    C --> D["z = 430: top of ceiling slab (20 thick)"]
```

| Part | Value |
|------|-------|
| Floor slab thickness | 20 (z -10 to +10) |
| Wall bottom / top | z = -10 / 410 |
| Wall thickness | 50 |
| Ceiling thickness | 20 (z 410 to 430) |
| Ceiling footprint | the room plus the wall thickness on every side, so it also roofs the hall mouths |
| Piece overlap | every wall piece and ceiling grows 2 on every side (see docs 04 and 08) |

### Walls, doors and gaps

| Part | Value |
|------|-------|
| Wall segments | run from the room edge out by the wall thickness at each end on the two X sides, closing the corners |
| Door opening | the hall's width (200), cut out of the wall on both rooms it joins |
| Storeroom door (the puzzle door) | a slab 15 thick across the hall, the hall's full width, 200 tall, placed at the hall's centre |
| Storeroom seal | fills the room's own square, 20 inside each wall, at the same height |

### Torches

| Part | Value |
|------|-------|
| Per wall side | 2, at one third and two thirds of the side's length |
| Clearance from a doorway | at least 25 either side; a torch that cannot get clear is dropped |
| Bracket | a thin pyramid, point down, base half-width 7; its top is about 200 above the floor surface, leaning out about 15 degrees |
| Glow | three crossed star planes, radius 30, 8 spikes |
| Light | point light, 0.6 candelas, warm orange (1.0, 0.62, 0.22), attenuation radius 800, no shadows |

### Start area (demo scaffolding)

| Part | Value |
|------|-------|
| Gap between start platform and the floor | 1200 |
| Platform thickness | 20, same height as the floor |
| Stepping stones | 2, each 400 x 400, same thickness |
| Spacing | the gap is split evenly: (1200 - 2 x 400) / 3 = about 133 between platform, stones and floor |
| Character jump | 520 up speed at 450 along: clears a 133 gap easily but cannot be walked across |
| Interaction range | 280 |

### Atmosphere settings that matter for the rooms

| Setting | Value | Why |
|---------|-------|-----|
| Height fog start distance | 3000 | keeps fog from filling interiors (doc 08) |
| Exposure | fixed at 1.0 (min = max) | stops the camera brightening dark rooms |

## If you rebuild it

- Pick the tile size first and derive the rest from it. Here 800 pitch = two tiles and 400 wall height = one tile, which is why the numbers feel tidy.
- Keep the checker around permanently, behind a toggle. It will save time on every geometry bug.
- Keep one constants block for the layout (the grid module's constants) and read it everywhere.
