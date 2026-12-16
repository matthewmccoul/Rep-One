# Systems overview: a data-driven dungeon floor in Unreal Engine 5

This folder describes a set of systems built in a side project (an Unreal Engine 5.8 C++ project, a fork of a small dungeon-crawler demo). It is written as inspiration for a development crew: it explains **what each system does, how it works, why it was built that way, and what went wrong along the way.** It is not a code drop. The ideas are meant to be rebuilt, not pasted.

The combat system built in the same project is deliberately left out. It is a separate piece.

## The idea in one paragraph

A whole dungeon floor is described in a small JSON file: rooms, the doors between them, and what sits in each room, all placed on an integer grid. A validator checks the file against design rules before anything is built. Then a layout module turns grid cells into world rectangles, a floor builder spawns slabs and halls from them, and a wall builder cuts wall segments around the doors, roofs everything, and hangs torches on the walls. Walls, floors and ceilings are generated as real meshes at play time and covered in a procedural stone material that needs no texture files. A puzzle and a quest run on the same map data through small state machines.

Change the JSON and the dungeon changes. No level editing is involved.

## The systems

| # | Doc | What it is |
|---|-----|------------|
| 1 | [01-map-data-and-validation.md](01-map-data-and-validation.md) | The floor-as-data format, its loader, and a validator that enforces design rules |
| 2 | [02-squares-grid-layout.md](02-squares-grid-layout.md) | The grid math: cells to room rectangles, and which cells a hall connects |
| 3 | [03-floor-and-halls.md](03-floor-and-halls.md) | Spawning room slabs and hall strips from the map |
| 4 | [04-walls-ceilings-torches.md](04-walls-ceilings-torches.md) | Cutting walls around doorways, roofing, and placing torches |
| 5 | [05-runtime-meshes.md](05-runtime-meshes.md) | Building solid meshes at run time, with world-distance texture coordinates |
| 6 | [06-procedural-stone-material.md](06-procedural-stone-material.md) | A flagstone material made entirely from shader maths |
| 7 | [07-puzzle-and-quest-data.md](07-puzzle-and-quest-data.md) | Data-driven puzzle and quest state machines on the same map |
| 8 | [08-lessons-and-dead-ends.md](08-lessons-and-dead-ends.md) | What we got wrong, especially about lighting, so you can skip it |
| 9 | [09-working-methods.md](09-working-methods.md) | How we iterated quickly on a running editor |
| 10 | [10-grid-texture-and-dimensions.md](10-grid-texture-and-dimensions.md) | The 400-unit measuring grid texture, and every dimension of the procedural rooms in one place |

## How the pieces connect

```mermaid
flowchart TD
    J[floor map JSON<br/>rooms, doors, slots] --> L[Loader + validator<br/>pure C++, no engine]
    L -->|rejects bad data<br/>with named error codes| X[stop and report]
    L --> G[Grid layout math<br/>cells to rectangles]
    G --> F[Floor builder<br/>room slabs + hall strips]
    G --> W[Wall builder<br/>segments, door gaps, ceilings, torches]
    F --> M[Runtime box meshes<br/>world-distance UVs]
    W --> M
    M --> S[Procedural stone material]
    L --> P[Puzzle + quest state machines<br/>read the same map]
    P --> D[Demo director<br/>routes player actions]
    F --> D
    W --> D
```

The key design choice: **the data and the rules live in engine-free C++**, and Unreal only draws and plays what the data says. The map loader, validator, grid math, puzzle and quest are plain C++17 with no Unreal includes. They compile on their own and can be tested outside the editor. The Unreal side is a thin layer on top.

## What is in the project

- A plugin holds the reusable parts: the map model and validator, the grid math, the puzzle and quest cores, a floor-building actor, and small wrappers that expose them to Unreal.
- A game module holds the demo: a director actor that builds the walls and ceilings, places interactables, runs the lighting controls and hosts the game loop.
- Data files (JSON and CSV) hold the dungeon, the puzzle and the quest text.

## Honest status

- The floor, wall, ceiling, torch and material systems all run in the editor and have been looked at by eye in play. There is no automated visual test for them.
- The map validator and the puzzle and quest cores were built with a reference implementation to compare against, per comments in the code. The earlier test results are not re-verified in this report.
- Run-time static-mesh generation needs the editor. A packaged game falls back to simpler procedural meshes, and Lumen cannot see those. See doc 05.
- Lighting is **not finished.** Doc 08 explains where it stands and what is still open.
