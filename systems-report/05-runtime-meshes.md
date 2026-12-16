# 5. Runtime meshes with world-distance texture coordinates

## What it is

Two small functions that build closed boxes as meshes at play time, with texture coordinates computed **from world distance**, not from the box's own faces.

- one builds a **procedural mesh** (works everywhere, no collision tricks),
- one builds a real **static mesh** (editor only), which the engine can give a distance field and Lumen cards.

Both take a box (min and max corner) and a "grid unit" and produce six quads.

## The UV idea

Normally a cube's texture coordinates run 0 to 1 across each face. Stretch the cube to a long wall and the pattern stretches with it, so one square of a checker becomes a long rectangle.

Here the coordinates come from position instead:

```cpp
auto UVxy   = [&](float X, float Y) { return FVector2D(X / GridUnit, Y / GridUnit); };
auto UVside = [&](float A, float Z) { return FVector2D(A / GridUnit, Z / GridUnit); };
```

One UV unit equals `GridUnit` world units (400, the same as a tile) on both axes. So the pattern is the same size on every piece, and neighbouring pieces line up. A floor and a wall of any size show the same square or the same stone size.

Top and bottom faces map from (X, Y). Side faces map from (distance along the edge, Z).

## Winding without tears

A tiny helper takes four corners in any order plus the face normal, checks whether the triangles would face the wrong way (a cross product against the normal), and swaps two corners if so. That meant the face code never had to be hand-tuned for orientation.

## Collision

Both versions give each box exact collision:

- procedural: one convex collision body per box,
- static mesh: a box collision element per box, flagged "use simple as complex".

## Why a static mesh at all

A procedural mesh component is fine to look at, but it has **no distance field and no Lumen mesh cards**. Lumen is Unreal's real-time global illumination, and it can only "see" geometry that has those. A procedural-mesh wall is invisible to it, so light passes through the world as if the wall were not there.

The static-mesh builder fixes that by building a real static mesh asset in memory, setting `bGenerateMeshDistanceField` and building it through the editor's mesh pipeline. A distance-field resolution scale is raised because the ceiling is thin (20 units).

The catch: **that build path only exists in the editor.** A packaged game cannot build static meshes at run time this way, so the code falls back to procedural meshes under `#if WITH_EDITOR`. In a packaged build Lumen will not see these walls. If you need that, bake the meshes in the editor and ship them as assets.

## One mesh per box

Early on, every room was a single mesh holding all its boxes. Large merged meshes were suspected of having poor distance fields, so the code now builds **one static mesh per wall segment or ceiling**, each centred on its own origin. At last count that is 143 small meshes for the demo floor. (Whether this was ever necessary is not proven. See doc 08.)

## If you rebuild it

- Keep the UV mapping world-driven. It is the whole reason the stone material (doc 06) looks continuous across rooms.
- Build collision from the same boxes, not from the mesh.
- Decide up front whether the game must run packaged. If yes, plan to bake these meshes in the editor.
