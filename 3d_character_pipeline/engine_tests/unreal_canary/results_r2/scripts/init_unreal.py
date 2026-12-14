"""Project startup hook for the throwaway canary project.

Round 1 problem: this file used to run a full render on EVERY editor launch and then quit the editor.
Now it does nothing unless the environment variable UNREAL_CANARY_SCRIPT is set to the path of a
Python file. No paths are hard-coded here. The script it runs reads its own settings from the
environment (see scripts/README_r2.md).

Why a startup hook at all: with -ExecutePythonScript the editor queued QUIT_EDITOR right after the
script returned, so a script that needs many editor frames (shader warm-up, play-in-editor, captures)
could not finish. A startup hook that registers a per-frame callback does not trigger that quit.
"""
import os
import unreal

_script = os.environ.get("UNREAL_CANARY_SCRIPT", "").strip()

if _script:
    _state = {"n": 0}

    def _boot(dt):
        _state["n"] += 1
        if _state["n"] < 60:          # let the editor finish loading its world
            return
        if unreal.EditorLevelLibrary.get_editor_world() is None:
            return
        unreal.unregister_slate_post_tick_callback(_handle)
        try:
            with open(_script, encoding="utf-8-sig") as f:
                src = f.read()
            exec(compile(src, os.path.basename(_script), "exec"), {"__name__": "__main__"})
        except Exception:
            import traceback
            unreal.log_error("CANARY boot failed: " + traceback.format_exc())

    _handle = unreal.register_slate_post_tick_callback(_boot)
    unreal.log("CANARY startup hook armed for: " + _script)
else:
    unreal.log("CANARY startup hook idle (UNREAL_CANARY_SCRIPT not set)")
