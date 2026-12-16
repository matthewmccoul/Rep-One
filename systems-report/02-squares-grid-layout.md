# 2. The squares grid layout

## What it is

A tiny header-only module that turns **integer grid cells** into **world-space rectangles**. Every other geometry system (the floor, the walls, the doors, the player's "which room am I in" test) asks this module, so they cannot disagree.

It has no engine includes. Pure C++17.

## The numbers

World units are Unreal units (centimetres). Cell `(cx, cy)` is centred at `(cx * 800, cy * 800)`.

| Constant | Value | Meaning |
|----------|-------|---------|
| Pitch | 800 | distance between cell centres |
| Room | 700 | a room's side length |
| HallLen | 100 | length of a hall (the gap between rooms) |
| HallWid | 200 | width of a hall |

Rooms are 700 wide on an 800 pitch, so there is a **100-unit gap** between neighbouring rooms. That gap is the hall.

```mermaid
flowchart LR
    subgraph row[One row of cells, side by side in X]
    A["Room A<br/>700 wide"] --- H["Hall<br/>100 long x 200 wide"] --- B["Room B<br/>700 wide"]
    end
```

## The three functions

**`RoomRect(x, y, spanX, spanY)`** returns the rectangle of a room anchored at a cell and covering `spanX x spanY` cells. A spanning room is **one** rectangle from the first cell's near edge to the last cell's far edge, so there is no internal wall.

**`FindHallCells(a..., b...)`** picks which pair of cells carries the hall for an edge between two rooms. If rooms span several cells, more than one pair could work. The function searches in a **fixed order** (room A's cells, then room B's cells, each row by row) and takes the first orthogonally adjacent pair. The comment on it is blunt about why: every consumer must use the same order, otherwise a spanning room could get its hall on one side in one system and on another side in another, and quest logic keyed by edge id would disagree with the geometry.

**`HallRect(cellA, cellB)`** returns the hall rectangle centred on the midpoint of the two cell centres (which is the wall between them). If the cells share a `y`, the hall is long in X and narrow in Y, and the other way round otherwise.

## Example

Two rooms at cells (0,0) and (1,0):

- Room A covers x from -350 to 350. Room B covers 450 to 1150.
- The hall is centred at x = 400, and is 100 long in X and 200 wide in Y, so it spans x 350 to 450.
- It lies exactly in the gap, and fits fully inside both rooms' wall spans (rooms are 700 wide, the hall only 200).

## Why it was built this way

- **One geometry authority.** The first floor system used circles and rotated strips and had no shared rectangles. Every piece of code had its own guess at where things were. Putting the rectangles in one module removed a whole class of "off by a bit" bugs.
- **Integer input.** Because the input is integer cells, a map is easy to reason about, to diff, and to validate (the cell-clash and orthogonal-neighbour rules in doc 01).
- **Deterministic.** Same data gives the same rectangles on every run and on every machine.
- **Testable without the engine.** It is in a plain header, so it can be checked offline.

## What uses it

- The floor builder uses it to size room slabs and hall strips (doc 03).
- The wall builder uses it to find each room's rectangle and where its door openings are (doc 04).
- The demo director uses it for "which room is the player in" and for placing the storeroom door in its hall.
- The validator uses it to reject edges that cannot become halls (doc 01).

## If you rebuild it

- Keep the search order of `FindHallCells` fixed and shared. This is the one bug it is easy to reintroduce.
- A different pitch or room size is only a change to the constants, as long as the hall still fits inside the wall span of both rooms.
