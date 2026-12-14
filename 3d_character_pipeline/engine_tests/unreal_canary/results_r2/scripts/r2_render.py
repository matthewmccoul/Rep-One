"""Round 2 render pass: offscreen play-in-editor world + scene capture, driven by a JSON job file.

Started through the project's init_unreal.py hook:
    UNREAL_CANARY_SCRIPT=<this file>  UnrealEditor.exe CanaryProj.uproject -RenderOffScreen ...
Env:
    R2_ROOT   unreal_canary folder (input glbs)           R2_OUT   results_r2 folder
    R2_JOBS   path to a jobs .json                        R2_TAG   name of this run (output sub-folder + pose json)
    R2_WARMUP_S  seconds to wait for shaders (default 40) R2_ACTOR_YAW  yaw (deg) applied to every character actor
    R2_W/R2_H image size (default 640x480)
jobs.json: {"items":[{"name":..,"glb":"rel/path.glb","clips":"*" | ["Idle",..],
                       "fracs":[0,.25,..] | "times":[..], "views":["iso",..], "markers":false}]}
All status lines are logged with the prefix "R2 ".
"""
import unreal, os, json, math, time, traceback

ROOT = os.environ["R2_ROOT"].replace("\\", "/")
OUT = os.environ["R2_OUT"].replace("\\", "/")
TAG = os.environ.get("R2_TAG", "run")
IMG = f"{OUT}/{TAG}"
os.makedirs(IMG, exist_ok=True)
JOBS = json.load(open(os.environ["R2_JOBS"], encoding="utf-8-sig"))["items"]
W, H = int(os.environ.get("R2_W", "640")), int(os.environ.get("R2_H", "480"))
WARMUP_S = float(os.environ.get("R2_WARMUP_S", "40"))
ACTOR_YAW = float(os.environ.get("R2_ACTOR_YAW", "0"))
FOV = 50.0
SETTLE = 12

log = []
def L(m):
    unreal.log("R2 " + str(m)); log.append(str(m))

els = unreal.EditorLevelLibrary
world = els.get_editor_world()

def R(roll=0.0, pitch=0.0, yaw=0.0):
    return unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw)

def spawn(cls, loc, rot=None):
    return els.spawn_actor_from_class(cls, unreal.Vector(*loc), rot or R())

def tag(actor, t):
    actor.set_editor_property("tags", [unreal.Name(t)])

def movable(actor):
    """Stationary/static actors do not move or re-aim once the play world is running -> force Movable."""
    root = actor.get_editor_property("root_component")
    root.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
    for c in actor.get_components_by_class(unreal.SceneComponent):
        try: c.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        except Exception: pass

# ---------------------------------------------------------------- scene (editor world, duplicated into PIE)
cube = unreal.load_asset("/Engine/BasicShapes/Cube.Cube")
def block(loc, scale, t):
    a = spawn(unreal.StaticMeshActor, loc)
    a.static_mesh_component.set_static_mesh(cube)
    a.set_actor_scale3d(unreal.Vector(*scale))
    tag(a, t)
    movable(a)
    return a

block((0, 0, -5), (80, 80, 0.1), "R2|floor")
block((0, 0, -3000), (40, 0.2, 20), "R2|backdrop")   # NOT -100000: actors spawned that far out do not survive into the play world
key = spawn(unreal.DirectionalLight, (0, 0, 400)); tag(key, "R2|key"); movable(key)
key.get_component_by_class(unreal.DirectionalLightComponent).set_editor_property("intensity", 10.0)
fill = spawn(unreal.DirectionalLight, (0, 0, 400)); tag(fill, "R2|fill"); movable(fill)
fill.get_component_by_class(unreal.DirectionalLightComponent).set_editor_property("intensity", 3.0)
sky = spawn(unreal.SkyLight, (0, 0, 300))
sky.get_component_by_class(unreal.SkyLightComponent).set_editor_property("intensity", 1.5)

rt = unreal.RenderingLibrary.create_render_target2d(world, W, H, unreal.TextureRenderTargetFormat.RTF_RGBA8)
cam_actor = spawn(unreal.SceneCapture2D, (-300, 0, 100)); tag(cam_actor, "R2|cam")
cap = cam_actor.get_component_by_class(unreal.SceneCaptureComponent2D)
cap.set_editor_property("texture_target", rt)
cap.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
cap.set_editor_property("capture_every_frame", False)
cap.set_editor_property("capture_on_movement", False)
cap.set_editor_property("fov_angle", FOV)
pps = cap.get_editor_property("post_process_settings")
pps.set_editor_property("override_auto_exposure_method", True)
pps.set_editor_property("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL)
pps.set_editor_property("override_auto_exposure_bias", True)
pps.set_editor_property("auto_exposure_bias", 12.0)
cap.set_editor_property("post_process_settings", pps)
cap.set_editor_property("post_process_blend_weight", 1.0)

# axis labels for the facing test (flat on the floor): placed only when a job asks for markers
markers = []
for txt, loc in (("+X", (170, 0, 2)), ("-X", (-170, 0, 2)), ("+Y", (0, 170, 2)), ("-Y", (0, -170, 2))):
    try:
        a = spawn(unreal.TextRenderActor, (loc[0], loc[1], -3000), R(pitch=90.0, yaw=0.0))
        a.text_render.set_editor_property("text", txt)
        a.text_render.set_editor_property("world_size", 40.0)
        a.text_render.set_editor_property("horizontal_alignment", unreal.HorizTextAligment.EHTA_CENTER)
        tag(a, f"R2|marker|{txt}|{loc[0]}|{loc[1]}"); movable(a)
        markers.append(a)
    except Exception:
        L("marker spawn failed: " + traceback.format_exc()[-200:]); break

# ---------------------------------------------------------------- import + job expansion
def import_one(name, glb):
    im = unreal.InterchangeManager.get_interchange_manager_scripted()
    sd = im.create_source_data(f"{ROOT}/{glb}")
    p = unreal.ImportAssetParameters(); p.is_automated = True; p.replace_existing = True
    dest = f"/Game/R2/{name}"
    im.import_asset(dest, sd, p)
    mesh, anims = None, []
    for a in unreal.EditorAssetLibrary.list_assets(dest, recursive=True, include_folder=False):
        o = unreal.EditorAssetLibrary.load_asset(a)
        cn = o.get_class().get_name()
        if cn == "SkeletalMesh": mesh = o
        elif cn == "AnimSequence": anims.append(o)
    return mesh, anims

def rot_z(v, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return (v[0] * c - v[1] * s, v[0] * s + v[1] * c, v[2])

VIEW_DIRS = {  # direction from subject centre to camera (Unreal axes)
    "front": (1, 0, 0), "back": (-1, 0, 0), "side": (0, 1, 0), "left": (0, -1, 0),
    "top": (0, 0, 1), "iso": (0.85, 0.55, 0.38), "iso2": (0.6, -0.8, 0.38),
}

st = {"phase": "import", "i": 0, "t0": 0, "settle": 0, "pie_ticks": 0, "posed": None, "done": False,
      "shots": [], "assets": {}, "bounds": {}, "markers_for": {}, "poses": {}}

def build_actors():
    for it in JOBS:
        name = it["name"]
        mesh, anims = import_one(name, it["glb"])
        if not mesh:
            L(f"IMPORT FAILED (no mesh): {name}"); continue
        b = mesh.get_bounds()
        c = rot_z((b.origin.x, b.origin.y, b.origin.z), ACTOR_YAW)
        st["bounds"][name] = (c, b.sphere_radius)
        want = it.get("clips", "*")
        chosen = [a for a in anims if want == "*" or any(a.get_name().endswith(w) for w in want)]
        L(f"{name}: mesh={mesh.get_name()} anims={[a.get_name() for a in anims]} chosen={len(chosen)} centre={tuple(round(x,1) for x in c)} radius={b.sphere_radius:.1f}")
        for a in chosen:
            actor = spawn(unreal.SkeletalMeshActor, (0, 0, 0), R(yaw=ACTOR_YAW))
            comp = actor.skeletal_mesh_component
            comp.set_editor_property("skeletal_mesh_asset", mesh)
            comp.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
            comp.override_animation_data(a, False, False, 0.0, 0.0)
            tag(actor, f"CAN|{name}|{a.get_name()}")
            st["assets"][(name, a.get_name())] = a
            length = float(a.get_editor_property("sequence_length"))
            fr = it.get("fracs", [0.0])
            for clip_suffix, f2 in it.get("fracs_by_clip", {}).items():
                if a.get_name().endswith(clip_suffix): fr = f2
            if "times" in it: times = [(t, f"t{t:.3f}") for t in it["times"]]
            else: times = [(f * length, f"f{int(round(f * 100)):03d}") for f in fr]
            for t, lab in times:
                for v in it.get("views", ["iso"]):
                    st["shots"].append({"name": name, "anim": a.get_name(), "t": t, "label": lab, "view": v, "markers": bool(it.get("markers"))})
            for ex in it.get("extra", []):          # additional shots on a clip, no new actor needed
                if a.get_name().endswith(ex["clip"]):
                    for f in ex.get("fracs", [0.0]):
                        for v in ex["views"]:
                            st["shots"].append({"name": name, "anim": a.get_name(), "t": f * length, "label": f"f{int(round(f * 100)):03d}", "view": v, "markers": False})
    L(f"built {len(st['assets'])} actors, {len(st['shots'])} shots")

def by_tag(gw, cls, prefix):
    out = []
    for a in unreal.GameplayStatics.get_all_actors_of_class(gw, cls):
        for tg in a.tags:
            if str(tg).startswith(prefix):
                out.append((str(tg), a))
    return out

def skeletal_actors(gw):
    out = {}
    for tg, a in by_tag(gw, unreal.SkeletalMeshActor, "CAN|"):
        _, n, k = tg.split("|"); out[(n, k)] = a
    return out

def finish():
    if st["done"]: return
    st["done"] = True
    json.dump(st["poses"], open(f"{OUT}/poses_{TAG}.json", "w"), indent=1)
    open(f"{IMG}/_render_log.txt", "w").write("\n".join(log))
    unreal.log("R2_RENDER_DONE")
    try: unreal.unregister_slate_post_tick_callback(handle)
    except Exception: pass
    unreal.SystemLibrary.execute_console_command(world, "QUIT_EDITOR")

def setup_shot(gw, sh, ga):
    name = sh["name"]
    center, radius = st["bounds"][name]
    dirv = VIEW_DIRS.get(sh["view"], VIEW_DIRS["iso"])
    n = math.sqrt(sum(x * x for x in dirv)); d = tuple(x / n for x in dirv)
    dist = radius / math.tan(math.radians(FOV / 2)) * 1.25
    cl = (center[0] + d[0] * dist, center[1] + d[1] * dist, center[2] + d[2] * dist)
    cam = by_tag(gw, unreal.SceneCapture2D, "R2|cam")[0][1]
    cam.set_actor_location(unreal.Vector(*cl), False, False)
    cvec = unreal.Vector(*center)
    if sh["view"] == "top":
        cam.set_actor_rotation(R(pitch=-90.0, yaw=0.0), False)
    else:
        cam.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(unreal.Vector(*cl), cvec), False)
    # lights: key from above-right of the camera, fill from above-left
    yaw = math.degrees(math.atan2(d[1], d[0]))
    for pref, off in (("R2|key", 35.0), ("R2|fill", -70.0)):
        a = by_tag(gw, unreal.DirectionalLight, pref)[0][1]
        ly = math.radians(yaw + off)
        lp = (center[0] + math.cos(ly) * 600, center[1] + math.sin(ly) * 600, center[2] + 450)
        a.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(unreal.Vector(*lp), cvec), False)
    # backdrop wall behind the subject (not for top view)
    bd = by_tag(gw, unreal.StaticMeshActor, "R2|backdrop")[0][1]
    if sh["view"] == "top":
        bd.set_actor_location(unreal.Vector(0, 0, -100000), False, False)
    else:
        bl = (center[0] - d[0] * radius * 3.0, center[1] - d[1] * radius * 3.0, radius * 2.0)
        bd.set_actor_location(unreal.Vector(*bl), False, False)
        bd.set_actor_rotation(R(yaw=yaw), False)
        bd.set_actor_scale3d(unreal.Vector(0.2, radius / 10, radius / 15))
    # axis markers on/off
    for tg, a in by_tag(gw, unreal.TextRenderActor, "R2|marker"):
        _, _, _, x, y = tg.split("|")
        if sh["markers"]:
            a.set_actor_location(unreal.Vector(float(x), float(y), 2.0), False, False)
        else:
            a.set_actor_location(unreal.Vector(float(x), float(y), -100000.0), False, False)

def on_tick(dt):
    try:
        if st["phase"] == "import":
            build_actors()
            st["phase"] = "warmup"; st["t0"] = time.time(); return
        if st["phase"] == "warmup":
            if time.time() - st["t0"] < WARMUP_S: return
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
            L("requested PIE"); st["phase"] = "wait_pie"; st["pie_ticks"] = 0; return
        if st["phase"] == "wait_pie":
            gw = unreal.EditorLevelLibrary.get_game_world()
            if gw is None: return
            st["pie_ticks"] += 1
            if st["pie_ticks"] < 40: return
            st["gw"] = gw; st["phase"] = "run"; L(f"PIE world ready: {gw.get_name()}"); return
        if st["phase"] != "run": return
        gw = st["gw"]
        if st["i"] >= len(st["shots"]):
            finish(); return
        sh = st["shots"][st["i"]]
        key_ = (sh["name"], sh["anim"], round(sh["t"], 5), sh["view"])
        ga = skeletal_actors(gw)
        if (sh["name"], sh["anim"]) not in ga:
            L(f"MISSING in PIE: {sh['name']} {sh['anim']}"); st["i"] += 1; return
        if st["posed"] != key_:
            for k, a in ga.items():
                a.set_actor_location(unreal.Vector(0, 0, 0) if k == (sh["name"], sh["anim"]) else unreal.Vector(0, 0, -100000), False, False)
            comp = ga[(sh["name"], sh["anim"])].skeletal_mesh_component
            comp.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
            comp.set_visibility(True, True)
            comp.play_animation(st["assets"][(sh["name"], sh["anim"])], False)
            comp.set_play_rate(0.0)
            comp.set_position(sh["t"], False)
            setup_shot(gw, sh, ga)
            st["posed"] = key_; st["settle"] = SETTLE; return
        if st["settle"] > 0:
            st["settle"] -= 1; return
        comp = ga[(sh["name"], sh["anim"])].skeletal_mesh_component
        bp = {}
        try:
            for bi in range(comp.get_num_bones()):
                bn = str(comp.get_bone_name(bi))
                v = comp.get_socket_location(bn)
                bp[bn] = [round(v.x, 3), round(v.y, 3), round(v.z, 3)]
        except Exception:
            L("bone dump failed: " + traceback.format_exc()[-200:])
        st["poses"][f"{sh['name']}|{sh['anim']}|{sh['label']}|{sh['view']}"] = {"t": sh["t"], "bones_world_cm": bp}
        c2 = by_tag(gw, unreal.SceneCapture2D, "R2|cam")[0][1].get_component_by_class(unreal.SceneCaptureComponent2D)
        c2.capture_scene()
        rt_pie = c2.get_editor_property("texture_target")
        fn = f"{sh['name']}__{sh['anim']}__{sh['view']}__{sh['label']}.png"
        unreal.RenderingLibrary.export_render_target(gw, rt_pie if rt_pie else rt, IMG, fn)
        L(f"saved {fn}")
        st["i"] += 1
    except Exception:
        L("EXC tick: " + traceback.format_exc()[-700:])
        st["i"] += 1

handle = unreal.register_slate_post_tick_callback(on_tick)
L("tick callback registered")
