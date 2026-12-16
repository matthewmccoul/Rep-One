# 3. Floor and halls

## What it is

An actor (`ADDFloorMapActor`) that reads the map file and spawns the floor: one flat slab per room, one marker per site, small markers for encounter, trap and loot slots, and one strip per door (the hall). It can build in the editor with a button, and the demo calls it at play time.

## What it does, step by step

1. Load the named data file (the file name is a property on the actor).
2. Parse and validate it. **Problems are reported, not fatal**: each validation issue is logged and shown as an editor notification, and building carries on where it can.
3. Branch on layout:
   - **squares**: a room is one flat cube scaled to its rectangle. A site is a sphere above its host room's centre. A door is a flat strip over the hall rectangle from the grid module (doc 02).
   - **classic**: slabs at `cell * CellSize`, doors as rotated strips between node centres. Kept for old data.
4. Tag every spawned piece with names like `DDId:storeroom`, `DDType:room`, `DDDoor:locked`, and attach it to the actor so the whole floor can be cleared and rebuilt.
5. Colour each piece from a hash of its type or door name, so no list of types has to exist in code.
6. In the editor, move the viewport camera to frame the new floor.

## The tag trick

Nothing in the floor knows what a "room" is except the tags. Anything that later needs to find a piece, such as theming a slab, finding a door or checking what kind of place it is, reads `DDType:` and `DDDoor:` tags. This kept the builder generic and let later systems add to the floor without changing it.

## What the director does afterwards

The plain cubes the floor spawns are just placeholders with collision. The demo director then walks the spawned pieces and, for each room slab and hall:

- builds a proper box mesh with world-distance texture coordinates over it (doc 05),
- hides the original cube but leaves it in place, so the collision stays exactly as it was,
- registers the new mesh for material theming (checker or stone, doc 06).

This "keep the simple thing for collision, draw a better thing over it" pattern avoided touching physics while the visuals were changing underneath.

Floor slabs are 20 units thick, centred on z = 0, so the walking surface is at z = +10. The walls (doc 04) are measured from that.

## Demo scaffolding built alongside

Not reusable systems, but useful as ideas:

- A big flat **start platform** sized from the bounding rectangle of all room rectangles, set a gap away from the entrance. The player spawns on it.
- **Stepping stones** across that gap, spaced so each jump is an equal length that is clearable with the character's jump but not walkable.
- A fall below the floor sends the player back to the start platform.

## Lessons from this system

- Resolve a site's position from its **host room**, never from its own cell. A site on cell (0,2) inside a room that spans several cells would otherwise land in the wrong place.
- Build into one parent actor and clear by attached actors. It made "rebuild the floor" a one-click, safe operation.
- Report problems as data (a code and a detail) through one function used by both the log and the editor UI.
