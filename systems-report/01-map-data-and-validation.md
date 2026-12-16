# 1. Map data and validation

## What it is

The dungeon floor is a **graph written as JSON**: nodes (places) and edges (doors between them), each node sitting on an integer grid. There is no level file to open and drag things around in. The JSON is the level.

A node can be a room, a corridor, an entrance, or a *site*. A site is a spot inside a room (a carved wall panel, a set of controls, an NPC's drain grate). It is its own node with its own id, so puzzles and quests can point at it, but it shares its host room's space.

## The shape of the file

A trimmed example of the idea (not the full schema):

```json
{
  "layout": "squares",
  "legal_door_types": ["plain", "secret", "locked", "stuck"],
  "areas": { "area_upper": "encounter-rate area" },
  "monster_types": ["mon_type_1", "mon_type_2", "mon_type_3"],
  "nodes": [
    {"id": "entry_hall",  "type": "room", "area": "area_upper", "x": 2, "y": 1, "span_x": 1, "span_y": 2},
    {"id": "foreman_office", "type": "room", "area": "area_upper", "x": 0, "y": 2},
    {"id": "puzzle_clue_site", "type": "puzzle_clue", "area": "area_upper",
     "x": 0, "y": 2, "inside_room": "foreman_office"}
  ],
  "edges": [
    {"id": "e08", "from": "smelter_hall", "to": "storeroom", "door": "locked",
     "solutions": ["puzzle", "magic_key", "pick_lock", "break"]}
  ]
}
```

Things worth noticing:

- `span_x` / `span_y` let one room cover several grid cells. A room two cells tall is one open room, not two rooms with a wall between them. They default to 1.
- Slots for encounters, traps and loot are declared on the node. The slot ids are unique across the whole map and checked for it.
- `layout` selects the geometry mode. `"squares"` is the grid system in doc 02. Absence means an older "classic" layout of circles joined by strips, which is kept only so old data still loads.
- Door types are a fixed rule of the design: plain, secret, locked, stuck.

## The loader

One function turns text into a model, and it fails with a named code, not a crash:

- It parses JSON with its own small strict parser (the codes start with `JSON_`).
- It then checks the *shape* (required fields, right types, spans of at least 1) and reports `SCHEMA` with a message naming the exact node or edge.

Loading only checks shape. Rules come next.

## The validator

`validate(map)` returns **every** rule violation in a fixed order, with the first being the primary one. Each has a short code and a detail string. A few of the rules, to show the flavour:

- ids are unique (`DUP_ID`); every node's area exists; every edge's endpoints exist
- a locked door must list `break`, plus `magic_key` and `pick_lock`, as ways through; a stuck door allows only `break`; a secret door needs a base type and a `search` or `magic` route
- exactly one node each of types entrance, boss room, descent, puzzle clue
- every node is reachable from the entrance; the descent is **not** reachable without passing the boss room
- the puzzle's clue and controls are reachable **while the puzzle door is still closed** (otherwise the player can never solve it)
- a route made only of plain doors reaches the clue, the controls, every quest destination, the boss and the descent, so the game can never soft-lock behind a hidden door
- no two nodes claim the same grid cell, except a site inside its host room
- in squares layout, every edge needs two orthogonally touching cells so a hall can physically exist (`EDGE_NOT_ORTHOGONAL`)

The graph checks use a small reachability function with options (blocked nodes, blocked edges, plain doors only), which is where the "reachable while door is closed" style rules come from.

## The Unreal side

A thin Blueprint function library wraps the core: read a data file, load nodes and edges, validate (returning every problem as a string), and ask what is reachable from a node with chosen doors or rooms blocked. The floor actor exposes **Build Floor** and **Clear Floor** as editor buttons and fires events for every problem and for build completion.

## Why it was built this way

- **Rules in code, not in someone's head.** A designer can edit the JSON freely, and a bad edit fails loudly with a specific reason, before anything is spawned.
- **No engine dependency.** The loader and validator are standard-library C++. They can be built and run in a plain console project, which made it possible to test them against a separate reference implementation.
- **One source of truth.** The plugin's copies of these files are marked as *generated* and are synced from a source folder by a script, so nobody edits the copy by mistake.
- **Same map for everything.** The floor builder, the puzzle component and the quest component each load the map themselves. In the demo they are all pointed at the *same file name*, because an early version had them reading different files and disagreeing about doors.

## Things to know if you rebuild it

- Keep the error codes stable. The codes are the interface between the data and everything that reports problems.
- Validate cross-file references too (puzzle data against the map, quest data against the map). See doc 07.
- Decide early whether sites are nodes. Treating them as nodes with an `inside_room` link made quests and puzzles simple, but every place that finds a room's rectangle has to resolve the host first. Both the floor builder and the wall builder carry a small "host of" helper for exactly this.
