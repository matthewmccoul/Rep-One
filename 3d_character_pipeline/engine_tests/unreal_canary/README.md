# Unreal canary test (engine_tests/unreal_canary)

Separate from the pipeline itself: nothing in `reference/` or the docs depends on this folder.

- `glb/` – the nine canary files (+ opacity sidecars), already built with the current exporter (`profile="unreal"` default).
- `make_canaries.py` – regenerates them: `python3 make_canaries.py glb` (uses `../../reference`).
- `CHECKLIST.md` – what each canary tests and what to expect.
- `HANDOFF_FOR_LOCAL_AGENT.md` – START HERE for a local session: repo/branch to use, reading order, what each result decides, rules.
- `LOCAL_SESSION_INSTRUCTIONS.md` – instructions for a local Claude session that has access to Unreal (no Computer Use).
- Put results in `results/` (report + logs) when the test has been run.

Status: built and validated (Khronos validator 0 errors/0 warnings, three.js check). **Not yet imported into Unreal.**


Round 2 (facing canary c8 in `glb/`, six exported characters in `characters_glb/`): see `ROUND2_FOR_LOCAL_AGENT.md`.
