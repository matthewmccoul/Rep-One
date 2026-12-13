import unreal
_state = {"n": 0}
def _boot(dt):
    _state["n"] += 1
    if _state["n"] < 60:
        return
    w = unreal.EditorLevelLibrary.get_editor_world()
    if w is None:
        return
    unreal.unregister_slate_post_tick_callback(_h)
    try:
        src = open("C:/UnrealCanary/scripts/render_canaries.py", encoding="utf-8-sig").read()
        exec(compile(src, "render_canaries.py", "exec"), {"__name__": "__main__"})
    except Exception:
        import traceback
        unreal.log_error("RENDER boot failed: " + traceback.format_exc())
_h = unreal.register_slate_post_tick_callback(_boot)

