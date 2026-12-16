# 9. Working methods

How the project was iterated quickly. These are about process, and may be useful to a crew whether or not it reuses any of the systems.

## Work on a copy

All the experimental work happened in a **copy** of the project. The original stayed clean. Changes were carried back deliberately, one at a time, and only after anything test-only was removed (the copy still contains a screenshot test block that must not be copied back).

## A live-edit loop

Rebuilding C++ in Unreal takes a few minutes. For visual tuning that is far too slow, so the editor was started with a small Python script that **watches a trigger file**. Writing a timestamp into the file makes the editor:

1. re-run a prepared script (for example, rebuild the procedural stone material with new numbers and save it),
2. then run a one-off extra script if one is present (change a light, move a widget, run a console command in the playing world).

Useful facts about editor Python:

- The play-in-editor world is reached through the editor subsystem. It returns nothing when the game is not running.
- Console commands can be sent to it, which covers most settings (`r.*`, `obj list ...`).
- Material graphs can be created and compiled from Python. This is how the stone material is authored (doc 06).
- It cannot read UI widget positions, so layout was derived from the code's own constants.

Limit: anything done this way is **lost when the game restarts.** Use it to find a value, then put the value in code.

## Build, relaunch, look

After a code change the loop was: stop the editor, build the editor target, relaunch it with the watcher script, wait for a known log line (the room-mesh count) that means the level has built, then look. A log line is a better "it's ready" signal than a timer.

## Keyboard controls for tuning

Anything that needed a human to judge by eye got hotkeys, so it could be tuned in play with no rebuild: torches on or off, torch brightness halve and double, torch colour warmer and cooler, sky light on or off and brighter and darker, sun brighter and darker, a key to swap every surface between checker and stone. Halving and doubling steps cover a huge range in a few presses.

## Reading the log

Each system logs one summary line when it finishes, such as how many wall pieces it built around how many rooms with how many torches, and how many meshes got distance fields and Lumen cards. Those lines were how we knew a build had really happened.

## Honest reporting

The owner was quick to catch claims that had not been checked, such as saying a game was running when it had been closed for a month. The practice that fixed it: check the process or the log before saying so, and say plainly what is verified and what is not.
