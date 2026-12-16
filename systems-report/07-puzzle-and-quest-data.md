# 7. Puzzle and quest as data-driven state machines

These are smaller than the floor systems, but they show the same pattern and they hang off the same map.

## The pattern

For both, there is:

1. a **data file** (JSON, plus a CSV of text for the quest),
2. an **engine-free C++ core** that loads, validates and runs it,
3. a thin Unreal component that owns an instance, loads on begin play, and fires events,
4. a **cross-check against the map**, so the three files cannot drift apart.

The cores take text, never file paths, and return errors as values (no exceptions). That makes them trivial to test.

## The puzzle

One storeroom puzzle: use three controls in the right order and a locked door opens.

- Data: the controls, the solution order, the clue site and room, the controls site and room, which edge it opens, the other ways through (`magic_key`, `pick_lock`, `break`), and the text strings it can show.
- State: `Idle`, `Partial`, `Solved`, `Bypassed`.
- One player action: **use a control.** The result is one of step ok, wrong (progress resets), solved, inert (the puzzle is already done) or unknown control. Each result also names the text key to show.
- A **bypass** (opening the door another way) is a separate call. It marks the puzzle bypassed, makes the controls inert and awards no puzzle reward.
- Rules written into the design: a wrong order only resets progress, with no penalty. An open door never re-locks.
- Save and load: state serialises to a small JSON object. Loading is **all or nothing**: it validates every field and every combination, and if anything is off the current state is left untouched. The error codes say whether a field was missing, a value was unknown, or the fields contradict each other.

The number of controls and the solution length are not fixed in the code. The demo has three.

## The quest

An NPC quest with dialogue that depends on how the player has been doing.

- Data: quest id, giver node and NPC, destination, the route of nodes and edges, a table of **(state, event) to state** transitions, the allowed text blanks, and groups of string keys.
- States: not offered, declined, active, observed present, observed gone, completed.
- **Strings live in a CSV**: key, speaker, minimum stage, maximum stage, text, blanks. The text can contain blanks like `{name}`, and a blank value starting with `@` pulls in another key's line. Values are never expanded twice.
- **Stage from score**: a 0 to 100 score is cut into five even bands, giving stages -2 to +2, and the line shown is the row whose stage range contains the current stage.
- A reward roll uses a random source passed in by the caller, so tests can fix it.
- It also saves and restores state.

The validator checks the quest against the map: the giver node and destination exist, the route follows real edges, every string key the machine can ask for exists, blanks all have values.

## Why it was built this way

- **Designers edit text and tables, not code.** Dialogue changes are CSV edits.
- **Impossible states are caught early.** A missing string key is a validation error at load, not a blank line in the middle of a conversation.
- **Everything is keyed by map ids.** The puzzle opens an edge by id. The quest walks nodes by id. Because the geometry also comes from the map (docs 01 to 04), the door the puzzle opens is the door the player sees.

## What is verified here

I have read the public headers of both cores and the data files for this report. I have not re-run their tests as part of writing it.

## If you rebuild it

- Return the *text key* from the state machine and let the UI look it up. It keeps the rules free of wording.
- Make save-loading transactional from day one.
- Point every component at the same map file. In this project the quest, puzzle and floor each loaded their own copy, and the demo has to set the same file name on all three.
