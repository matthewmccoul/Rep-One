# Handoff: read this first

This note is for the agent who receives the `systems-report/` folder. Your job is to pass it on to the development crew so they can learn from it. It explains where everything is and what it is for.

## What this is

The folder documents a set of systems built in a side project: an Unreal Engine 5.8 C++ project that generates a dungeon floor from a small JSON file. The systems cover the data format and validator, the grid layout, the floor, wall, ceiling and torch builders, runtime meshes, a procedural stone material, and data-driven puzzle and quest state machines. The docs also cover the measuring grid texture and the room dimensions, the mistakes made along the way, and the working methods used.

It is **reference and inspiration, not a code drop.** It explains how each system works and why it was built that way. The crew is expected to design and build their own version. They may draw on it, as the course allows outside sources.

## What is left out

The Mordor combat system. It is a separate piece and is not documented here.

## Where things are

Everything is in the `systems-report/` folder of the GitHub repo `matthewmccoul/Rep-One`. At the time of writing it is on the branch `claude/explore-map-editor-1Wry9`, which is the repo's default branch, not `main`.

| File | What it covers |
|---|---|
| `00-overview.md` | Start here. The whole idea in a paragraph, a table of the systems, and a mermaid diagram of how they connect. |
| `01-map-data-and-validation.md` | The floor-as-JSON format, an engine-free loader, and a validator with named error codes and reachability rules. |
| `02-squares-grid-layout.md` | The integer grid and how cells become world rectangles: pitch, room size, hall size, and the fixed search order that finds halls. |
| `03-floor-and-halls.md` | The floor builder actor: slabs, halls, tags, and editor buttons to build and clear. |
| `04-walls-ceilings-torches.md` | Wall segments with door openings, the ceiling, and torch placement. |
| `05-runtime-meshes.md` | Boxes built as meshes at play time, with world-distance UVs, and the editor-only static-mesh variant that gives Lumen proper data. |
| `06-procedural-stone-material.md` | A flagstone material made from Voronoi stones with no texture files, built through a Python script. |
| `07-puzzle-and-quest-data.md` | Puzzle and quest state machines in plain C++ that run on data, with transactional save and load. |
| `08-lessons-and-dead-ends.md` | What was tried and abandoned, and why. Read it before repeating any of it. |
| `09-working-methods.md` | How the work was done: working on a copy, live reload, and tuning with hotkeys. |
| `10-grid-texture-and-dimensions.md` | The measuring grid texture (400-unit squares) and every dimension worked out for the rooms. |

## Suggested reading order for the crew

1. `00-overview.md`, for the picture as a whole.
2. `10-grid-texture-and-dimensions.md`, for the numbers every other doc leans on.
3. The system docs `01` to `07`, in order. Each can also stand alone.
4. `08-lessons-and-dead-ends.md`, to avoid the same detours.
5. `09-working-methods.md`, if they want the working practices as well.

## A few things worth knowing before passing it on

- **The numbers are the project's own.** Tile 400 units, pitch 800, room 700, hall 100 long by 200 wide. They are a starting point, not a standard. The crew can pick their own as long as they keep them in one place.
- **The lessons doc matters most.** A lot of time went on lighting problems that were chased as light leaks and turned out to be something else (auto-exposure and height fog). That story is in `08`.
- **Lighting is unfinished.** The dungeon-versus-outdoors lighting balance is paused and is not documented as a solved system. Do not present it as one.
- **The docs were written from the source code and the session history, and the author has not reviewed them for accuracy.** If a detail matters, check it against the code before relying on it. The source is not in this repo. It lives in a private Unreal project on the author's machine.
- **Course rules.** The instructors want the crew to do the building themselves. These docs are meant as an outside source of ideas. Please present them that way and do not hand the crew finished code to paste in.

## If something is unclear

Ask the author, who knows the project and the course rules better than any of these docs do.
