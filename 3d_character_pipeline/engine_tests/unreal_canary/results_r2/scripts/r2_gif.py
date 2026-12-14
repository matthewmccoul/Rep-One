"""Round 2 GIF pass: play every imported clip in the play-in-editor world, one captured frame per 1/30 s,
fixed camera per clip (framed from the bone extents over the whole clip), PNG frames out.
Started through init_unreal.py (UNREAL_CANARY_SCRIPT). Env: R2_ROOT, R2_OUT, R2_JOBS, R2_TAG, R2_WARMUP_S,
R2_ACTOR_YAW, R2_W, R2_H, R2_VIEW (default iso), R2_SETTLE (ticks between set_position and capture, default 3),
R2_ONLY (comma list of substrings; only clips whose '<name>|<anim>' contains one of them).
Output: <R2_OUT>/<TAG>/<name>__<anim>/f000.png ... , <R2_OUT>/gifposes_<TAG>.json, <R2_OUT>/<TAG>/_gif_log.txt
"""
import unreal, os, json, math, time, traceback

ROOT = os.environ["R2_ROOT"].replace("\\", "/")
OUT = os.environ["R2_OUT"].replace("\\", "/")
TAG = os.environ.get("R2_TAG", "gif")
IMG = f"{OUT}/{TAG}"
os.makedirs(IMG, exist_ok=True)
JOBS = json.load(open(os.environ["R2_JOBS"], encoding="utf-8-sig"))["items"]
W, H = int(os.environ.get("R2_W", "480")), int(os.environ.get("R2_H", "360"))
WARMUP_S = float(os.environ.get("R2_WARMUP_S", "40"))
ACTOR_YAW = float(os.environ.get("R2_ACTOR_YAW", "0"))
VIEW = os.environ.get("R2_VIEW", "iso")
SETTLE = int(os.environ.get("R2_SETTLE", "3"))
PAD = float(os.environ.get("R2_PAD", "0.45"))
PROBE_STEP = int(os.environ.get("R2_PROBE_STEP", "1"))
ONLY = [s for s in os.environ.get("R2_ONLY", "").split(",") if s]
FPS = 30.0
FOV = 50.0

log = []
def L(m):
    unreal.log("R2GIF " + str(m)); log.append(str(m))

els = unreal.EditorLevelLibrary
world = els.get_editor_world()

def R(roll=0.0, pitch=0.0, yaw=0.0):
    return unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw)
def spawn(cls, loc, rot=None):
    return els.spawn_actor_from_class(cls, unreal.Vector(*loc), rot or R())
def tag(actor, t):
    actor.set_editor_property("tags", [unreal.Name(t)])
def movable(actor):
    root = actor.get_editor_property("root_component")
    root.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
    for c in actor.get_components_by_class(unreal.SceneComponent):
        try: c.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        except Exception: pass

# ---- list what the default level contains and remove stray static-mesh actors (the grey sphere) from this editor world copy
for a in els.get_all_level_actors():
    L(f"level actor at start: {a.get_class().get_name()} {a.get_name()} at {a.get_actor_location()}")
for a in els.get_all_level_actors():
    if isinstance(a, unreal.StaticMeshActor):
        L(f"destroying stray StaticMeshActor {a.get_name()}")
        a.destroy_actor()

cube = unreal.load_asset("/Engine/BasicShapes/Cube.Cube")
def block(loc, scale, t):
    a = spawn(unreal.StaticMeshActor, loc)
    a.static_mesh_component.set_static_mesh(cube)
    a.set_actor_scale3d(unreal.Vector(*scale))
    tag(a, t); movable(a)
    return a
block((0, 0, -5), (80, 80, 0.1), "R2|floor")
block((0, 0, -3000), (40, 0.2, 20), "R2|backdrop")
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

VIEW_DIRS = {"front": (1, 0, 0), "side": (0, 1, 0), "iso": (0.85, 0.55, 0.38), "iso2": (0.6, -0.8, 0.38), "top": (0, 0, 1)}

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

st = {"phase": "import", "ci": 0, "k": 0, "wait": 0, "t0": 0, "clips": [], "assets": {}, "done": False,
      "poses": {}, "bbmin": None, "bbmax": None, "entered": False, "hashes": []}

def build():
    for it in JOBS:
        name = it["name"]
        mesh, anims = import_one(name, it["glb"])
        if not mesh:
            L(f"IMPORT FAILED {name}"); continue
        b = mesh.get_bounds()
        for a in sorted(anims, key=lambda x: x.get_name()):
            if ONLY and not any(o in f"{name}|{a.get_name()}" for o in ONLY): continue
            length = float(a.get_editor_property("sequence_length"))
            n = int(round(length * FPS))
            actor = spawn(unreal.SkeletalMeshActor, (0, 0, 0), R(yaw=ACTOR_YAW))
            comp = actor.skeletal_mesh_component
            comp.set_editor_property("skeletal_mesh_asset", mesh)
            comp.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
            comp.override_animation_data(a, False, False, 0.0, 0.0)
            tag(actor, f"CAN|{name}|{a.get_name()}")
            st["assets"][(name, a.get_name())] = a
            st["clips"].append({"name": name, "anim": a.get_name(), "length": length, "n": n,
                                "rest_radius": b.sphere_radius})
            L(f"clip {name} {a.get_name()} length={length:.4f}s frames={n+1} (t=0..{n}/30)")

def by_tag(gw, cls, prefix):
    return [(str(tg), a) for a in unreal.GameplayStatics.get_all_actors_of_class(gw, cls) for tg in a.tags if str(tg).startswith(prefix)]

def finish():
    if st["done"]: return
    st["done"] = True
    json.dump(st["poses"], open(f"{OUT}/gifposes_{TAG}.json", "w"))
    open(f"{IMG}/_gif_log.txt", "w").write("\n".join(log))
    unreal.log("R2GIF_DONE")
    try: unreal.unregister_slate_post_tick_callback(handle)
    except Exception: pass
    unreal.SystemLibrary.execute_console_command(world, "QUIT_EDITOR")

def bones(comp):
    bp = {}
    for bi in range(comp.get_num_bones()):
        bn = str(comp.get_bone_name(bi))
        v = comp.get_socket_location(bn)
        bp[bn] = [round(v.x, 3), round(v.y, 3), round(v.z, 3)]
    return bp

def aim(gw, clip):
    """Fixed camera + lights + backdrop from the bone extents measured over the whole clip."""
    lo, hi = st["bbmin"], st["bbmax"]
    pad = clip["rest_radius"] * PAD
    lo = [x - pad for x in lo]; hi = [x + pad for x in hi]
    center = [(a + b) / 2 for a, b in zip(lo, hi)]
    r = 0.5 * math.sqrt(sum((b - a) ** 2 for a, b in zip(lo, hi)))
    dirv = VIEW_DIRS[VIEW]
    n = math.sqrt(sum(x * x for x in dirv)); d = tuple(x / n for x in dirv)
    dist = r / math.tan(math.radians(FOV / 2)) * 1.05
    cl = tuple(center[i] + d[i] * dist for i in range(3))
    cam = by_tag(gw, unreal.SceneCapture2D, "R2|cam")[0][1]
    cam.set_actor_location(unreal.Vector(*cl), False, False)
    cvec = unreal.Vector(*center)
    cam.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(unreal.Vector(*cl), cvec), False)
    yaw = math.degrees(math.atan2(d[1], d[0]))
    for pref, off in (("R2|key", 35.0), ("R2|fill", -70.0)):
        a = by_tag(gw, unreal.DirectionalLight, pref)[0][1]
        ly = math.radians(yaw + off)
        lp = (center[0] + math.cos(ly) * 600, center[1] + math.sin(ly) * 600, center[2] + 450)
        a.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(unreal.Vector(*lp), cvec), False)
    bd = by_tag(gw, unreal.StaticMeshActor, "R2|backdrop")[0][1]
    bl = (center[0] - d[0] * r * 3.0, center[1] - d[1] * r * 3.0, r * 2.0)
    bd.set_actor_location(unreal.Vector(*bl), False, False)
    bd.set_actor_rotation(R(yaw=yaw), False)
    bd.set_actor_scale3d(unreal.Vector(0.2, r / 10, r / 15))
    L(f"  camera for {clip['name']} {clip['anim']}: centre={[round(x,1) for x in center]} r={r:.1f} dist={dist:.1f}")

def on_tick(dt):
    try:
        if st["phase"] == "import":
            build(); st["phase"] = "warmup"; st["t0"] = time.time(); return
        if st["phase"] == "warmup":
            if time.time() - st["t0"] < WARMUP_S: return
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
            st["phase"] = "wait_pie"; st["n"] = 0; return
        if st["phase"] == "wait_pie":
            gw = unreal.EditorLevelLibrary.get_game_world()
            if gw is None: return
            st["n"] += 1
            if st["n"] < 40: return
            st["gw"] = gw; st["phase"] = "enter"; L(f"PIE world ready {gw.get_name()}")
            for a in unreal.GameplayStatics.get_all_actors_of_class(gw, unreal.Actor):
                tgs = [str(x) for x in a.tags]
                if any(x.startswith("R2|") or x.startswith("CAN|") for x in tgs): continue
                hasm = len(a.get_components_by_class(unreal.StaticMeshComponent)) > 0
                L(f"PIE other actor: {a.get_class().get_name()} {a.get_name()} at {a.get_actor_location()} static_mesh={hasm}")
                if hasm:
                    a.set_actor_hidden_in_game(True); L("   -> hidden in game")
            return
        gw = st["gw"]
        if st["ci"] >= len(st["clips"]):
            finish(); return
        clip = st["clips"][st["ci"]]
        key = (clip["name"], clip["anim"])
        acts = {}
        for tg, a in by_tag(gw, unreal.SkeletalMeshActor, "CAN|"):
            _, nm, an = tg.split("|"); acts[(nm, an)] = a
        if key not in acts:
            L(f"MISSING in PIE: {key}"); st["ci"] += 1; st["phase"] = "enter"; return
        comp = acts[key].skeletal_mesh_component
        if st["phase"] == "enter":
            for k_, a in acts.items():
                a.set_actor_location(unreal.Vector(0, 0, 0) if k_ == key else unreal.Vector(0, 0, -100000), False, False)
            comp.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
            comp.set_visibility(True, True)
            comp.play_animation(st["assets"][key], False)
            comp.set_play_rate(0.0)
            st["k"] = 0; st["wait"] = -1; st["bbmin"] = None; st["bbmax"] = None
            st["phase"] = "probe"; st["frames"] = {}
            os.makedirs(f"{IMG}/{key[0]}__{key[1]}", exist_ok=True)
            return
        t = min(st["k"] / FPS, clip["length"])
        if st["wait"] < 0:
            comp.set_position(t, False); st["wait"] = SETTLE; return
        if st["wait"] > 0:
            st["wait"] -= 1; return
        # pose is settled for frame k
        bp = bones(comp)
        if st["phase"] == "probe":
            for v in bp.values():
                if st["bbmin"] is None: st["bbmin"] = list(v); st["bbmax"] = list(v)
                for i in range(3):
                    st["bbmin"][i] = min(st["bbmin"][i], v[i]); st["bbmax"][i] = max(st["bbmax"][i], v[i])
            st["frames"][st["k"]] = bp
            last = st["k"] >= clip["n"]
            st["k"] = min(st["k"] + PROBE_STEP, clip["n"]) if not last else clip["n"] + 1
            st["wait"] = -1
            if st["k"] > clip["n"]:
                aim(gw, clip); st["phase"] = "cap"; st["k"] = 0
            return
        if st["phase"] == "cap":
            # set the position again before capture (aim() moved only the camera), then capture
            c2 = by_tag(gw, unreal.SceneCapture2D, "R2|cam")[0][1].get_component_by_class(unreal.SceneCaptureComponent2D)
            c2.capture_scene()
            rt_pie = c2.get_editor_property("texture_target")
            fn = f"f{st['k']:03d}.png"
            unreal.RenderingLibrary.export_render_target(gw, rt_pie if rt_pie else rt, f"{IMG}/{key[0]}__{key[1]}", fn)
            st["poses"][f"{key[0]}|{key[1]}|{st['k']}"] = {"t": t, "b": bp}
            st["k"] += 1; st["wait"] = -1
            if st["k"] > clip["n"]:
                L(f"done {key}: {clip['n']+1} frames"); st["ci"] += 1; st["phase"] = "enter"
            return
    except Exception:
        L("EXC tick: " + traceback.format_exc()[-900:])
        st["ci"] += 1; st["phase"] = "enter"

handle = unreal.register_slate_post_tick_callback(on_tick)
L("tick callback registered")
