import unreal, os, json, traceback, math

SRC = "C:/UnrealCanary/canary_copy"
IMG = "C:/UnrealCanary/Rep-One/3d_character_pipeline/engine_tests/unreal_canary/results/renders_pie"
os.makedirs(IMG, exist_ok=True)
ONLY = [s for s in os.environ.get("CANARY_ONLY", "").split(",") if s]
W, H = 640, 480

# (canary, clip-name-suffix match, [(time_seconds, label)])
PLAN = [
    ("c1_one_animation_rotation", "_Anim", [(0.0, "t0.00"), (0.5, "t0.50"), (1.5, "t1.50")]),
    ("c2_three_animations", "Idle", [(0.5, "t0.50")]),
    ("c2_three_animations", "Wave", [(0.0, "t0.00"), (0.75, "t0.75")]),
    ("c2_three_animations", "Spin", [(0.0, "t0.00"), (0.375, "t0.375"), (0.75, "t0.75")]),
    ("c3_scale_channel", "Pulse", [(0.0, "t0.00"), (0.375, "t0.375"), (1.125, "t1.125")]),
    ("c4a_hidden_by_scale_keys_unreal_profile", "Idle", [(0.0, "t0.00")]),
    ("c4a_hidden_by_scale_keys_unreal_profile", "Appear", [(0.0, "t0.00"), (0.375, "t0.375"), (0.75, "t0.75"), (1.125, "t1.125")]),
    ("c4b_hidden_by_node_scale_gltf_profile", "Idle", [(0.0, "t0.00")]),
    ("c4b_hidden_by_node_scale_gltf_profile", "Appear", [(0.0, "t0.00"), (0.375, "t0.375"), (0.75, "t0.75"), (1.125, "t1.125")]),
    ("c5_static_translucent_material", "_Anim", [(0.0, "t0.00")]),
    ("c6a_animated_opacity_sidecar_only", "Idle", [(0.0, "t0.00")]),
    ("c6a_animated_opacity_sidecar_only", "Fade", [(0.0, "t0.00"), (0.75, "t0.75")]),
    ("c6b_animated_opacity_pointer", "Idle", [(0.0, "t0.00")]),
    ("c6b_animated_opacity_pointer", "Fade", [(0.0, "t0.00"), (0.75, "t0.75")]),
    ("c7_translation_channel_non_root", "Slide", [(0.0, "t0.00"), (0.375, "t0.375"), (1.125, "t1.125")]),
]

log = []
def L(m):
    unreal.log("RENDER " + str(m)); log.append(str(m))

def import_one(name):
    im = unreal.InterchangeManager.get_interchange_manager_scripted()
    sd = im.create_source_data(f"{SRC}/{name}.glb")
    p = unreal.ImportAssetParameters()
    p.is_automated = True
    p.replace_existing = True
    dest = f"/Game/Render/{name}"
    im.import_asset(dest, sd, p)
    mesh, anims = None, []
    for a in unreal.EditorAssetLibrary.list_assets(dest, recursive=True, include_folder=False):
        o = unreal.EditorAssetLibrary.load_asset(a)
        cn = o.get_class().get_name()
        if cn == "SkeletalMesh": mesh = o
        elif cn == "AnimSequence": anims.append(o)
    return mesh, anims

world = unreal.EditorLevelLibrary.get_editor_world()
L(f"editor world: {world}")
els = unreal.EditorLevelLibrary

def spawn(cls, loc, rot=(0, 0, 0)):
    return els.spawn_actor_from_class(cls, unreal.Vector(*loc), unreal.Rotator(rot[0], rot[1], rot[2]))

# scene: floor, back walls, lights (built once)
cube = unreal.load_asset("/Engine/BasicShapes/Cube.Cube")
def block(loc, scale, color=None):
    a = spawn(unreal.StaticMeshActor, loc)
    a.static_mesh_component.set_static_mesh(cube)
    a.set_actor_scale3d(unreal.Vector(*scale))
    return a
block((0, 0, -5), (12, 12, 0.1))            # floor 12m x 12m
block((260, 0, 150), (0.1, 12, 3))            # wall behind (+X)
block((0, 260, 150), (12, 0.1, 3))            # wall behind (+Y)
sun = spawn(unreal.DirectionalLight, (0, 0, 400), (-50, -35, 0))
sun.get_component_by_class(unreal.DirectionalLightComponent).set_editor_property("intensity", 10.0)
fill = spawn(unreal.DirectionalLight, (0, 0, 400), (-30, 140, 0))
fill.get_component_by_class(unreal.DirectionalLightComponent).set_editor_property("intensity", 2.5)
sky = spawn(unreal.SkyLight, (0, 0, 300))
sky.get_component_by_class(unreal.SkyLightComponent).set_editor_property("intensity", 1.5)

rt = unreal.RenderingLibrary.create_render_target2d(world, W, H, unreal.TextureRenderTargetFormat.RTF_RGBA8)
cam_actor = spawn(unreal.SceneCapture2D, (-150, -140, 90))
cap = cam_actor.get_component_by_class(unreal.SceneCaptureComponent2D)
cap.set_editor_property("texture_target", rt)
cap.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
cap.set_editor_property("capture_every_frame", False)
cap.set_editor_property("capture_on_movement", False)
cap.set_editor_property("fov_angle", 55.0)
pps = cap.get_editor_property("post_process_settings")
pps.set_editor_property("override_auto_exposure_method", True)
pps.set_editor_property("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL)
pps.set_editor_property("override_auto_exposure_bias", True)
pps.set_editor_property("auto_exposure_bias", 12.0)
cap.set_editor_property("post_process_settings", pps)
cap.set_editor_property("post_process_blend_weight", 1.0)
target = unreal.Vector(-11, 0, 25)
look = unreal.MathLibrary.find_look_at_rotation(cam_actor.get_actor_location(), target)
cam_actor.set_actor_rotation(look, False)


import time
jobs = []
for name, key, times in PLAN:
    if ONLY and not any(name.startswith(o) for o in ONLY): continue
    for t, label in times:
        jobs.append((name, key, t, label))
L(f"jobs: {len(jobs)}")
WARMUP_S = float(os.environ.get("WARMUP_S", "60"))
SETTLE = 12
st = {"phase": "import", "i": 0, "t0": time.time(), "settle": 0, "pie_ticks": 0, "posed": None, "assets": {}, "done": False}

def finish():
    if st["done"]: return
    st["done"] = True
    open(IMG + "/_render_log.txt", "w").write("\n".join(log))
    unreal.log("RENDER_ALL_DONE")
    try: unreal.unregister_slate_post_tick_callback(handle)
    except Exception: pass
    unreal.SystemLibrary.execute_console_command(world, "QUIT_EDITOR")

def build_actors():
    keys = []
    for name, key, t, label in jobs:
        if (name, key) not in keys: keys.append((name, key))
    imported = {}
    for name, key in keys:
        if name not in imported: imported[name] = import_one(name)
        mesh, anims = imported[name]
        anim = [a for a in anims if a.get_name().endswith(key)]
        if not mesh or not anim:
            L(f"MISSING {name} {key}"); continue
        actor = spawn(unreal.SkeletalMeshActor, (0, 0, 0))
        comp = actor.skeletal_mesh_component
        comp.set_skeletal_mesh_asset(mesh) if hasattr(comp, "set_skeletal_mesh_asset") else comp.set_editor_property("skeletal_mesh_asset", mesh)
        comp.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
        comp.override_animation_data(anim[0], False, False, 0.0, 0.0)
        actor.set_editor_property("tags", [unreal.Name(f"CAN|{name}|{key}")])
        L(f"tags set: {[str(x) for x in actor.get_editor_property('tags')]}")
        st["assets"][(name, key)] = anim[0]
    L(f"built {len(st['assets'])} actors")

def game_actors(gw):
    out = {}
    for a in unreal.GameplayStatics.get_all_actors_of_class(gw, unreal.SkeletalMeshActor):
        for tg in a.tags:
            tg = str(tg)
            if tg.startswith("CAN|"):
                _, n, k = tg.split("|"); out[(n, k)] = a
    return out

def on_tick(dt):
    try:
        if st["phase"] == "import":
            build_actors()
            st["phase"] = "warmup"; st["t0"] = time.time(); return
        if st["phase"] == "warmup":
            if time.time() - st["t0"] < WARMUP_S: return
            sub = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
            sub.editor_request_begin_play()
            L("requested PIE"); st["phase"] = "wait_pie"; st["pie_ticks"] = 0; return
        if st["phase"] == "wait_pie":
            gw = unreal.EditorLevelLibrary.get_game_world()
            if gw is None: return
            st["pie_ticks"] += 1
            if st["pie_ticks"] < 40: return
            st["gw"] = gw; st["phase"] = "run"
            L(f"PIE world ready: {gw.get_name()}"); return
        if st["phase"] != "run": return
        gw = st["gw"]
        if st["i"] >= len(jobs):
            finish(); return
        name, key, t, label = jobs[st["i"]]
        ga = game_actors(gw)
        if (name, key) not in ga:
            allsm = unreal.GameplayStatics.get_all_actors_of_class(gw, unreal.SkeletalMeshActor)
            alla = unreal.GameplayStatics.get_all_actors_of_class(gw, unreal.Actor)
            from collections import Counter
            L(f"MISSING in PIE: {name} {key} (have {list(ga)}); SkeletalMeshActors={len(allsm)}")
            L("PIE classes: " + ", ".join(sorted(set(a.get_class().get_name() for a in alla))))
            L("PIE labels: " + ", ".join(sorted(a.get_actor_label() for a in alla if a.get_class().get_name() in ('SkeletalMeshActor','SceneCapture2D','Actor'))))
            ed = unreal.EditorLevelLibrary.get_all_level_actors()
            L(f"editor-world actors by class={dict(Counter(a.get_class().get_name() for a in ed))}")
            st["i"] += 1; return
        if st["posed"] != (name, key, t):
            for k, a in ga.items():
                a.set_actor_location(unreal.Vector(0, 0, 0) if k == (name, key) else unreal.Vector(0, 0, -100000), False, False)
            comp = ga[(name, key)].skeletal_mesh_component
            an = st["assets"][(name, key)]
            try:
                comp.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
                comp.set_visibility(True, True)
                comp.play_animation(an, False)
                comp.set_play_rate(0.0)
                comp.set_position(t, False)
            except Exception as e:
                L(f"pose setup error: {e}")
            try:
                ai = comp.get_anim_instance()
                L(f"anim_instance={ai.get_class().get_name() if ai else None} mode={comp.get_editor_property('animation_mode')}")
            except Exception as e:
                L(f"anim_instance query error: {e}")
            st["posed"] = (name, key, t); st["settle"] = SETTLE; return
        if st["settle"] > 0:
            st["settle"] -= 1; return
        try:
            ac = ga[(name, key)]; cm = ac.skeletal_mesh_component
            ma = cm.get_editor_property("skeletal_mesh_asset")
            def sk(n):
                try:
                    v = cm.get_socket_location(n); return [round(v.x,2), round(v.y,2), round(v.z,2)]
                except Exception as e: return str(e)[:60]
            L(f"DIAG {label}: actor_loc={ac.get_actor_location()} hidden={ac.is_hidden_ed() if hasattr(ac,'is_hidden_ed') else 'n/a'} mesh={ma.get_name() if ma else None} visible={cm.is_visible()} hidden_in_game={cm.get_editor_property('hidden_in_game')} Hips={sk('Hips')} Arm={sk('Arm')} Puff={sk('Puff')}")
        except Exception:
            L("DIAG failed: " + traceback.format_exc()[-400:])
        caps = unreal.GameplayStatics.get_all_actors_of_class(gw, unreal.SceneCapture2D)
        c2 = caps[0].get_component_by_class(unreal.SceneCaptureComponent2D)
        c2.capture_scene()
        rt_pie = c2.get_editor_property("texture_target")
        L(f"capture target: same_as_editor_rt={rt_pie == rt} name={rt_pie.get_path_name() if rt_pie else None}")
        fn = f"{name}__{key.strip('_')}__{label}.png".replace(" ", "")
        unreal.RenderingLibrary.export_render_target(gw, rt_pie if rt_pie else rt, IMG, fn)
        L(f"saved {fn}")
        st["i"] += 1
    except Exception:
        L("EXC tick: " + traceback.format_exc()[-700:])
        st["i"] += 1

handle = unreal.register_slate_post_tick_callback(on_tick)
L("tick callback registered")
