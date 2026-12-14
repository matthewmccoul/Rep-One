"""Headless (UnrealEditor-Cmd -nullrhi -ExecutePythonScript): Unreal-side bone positions of the three resampled clips,
sampled at every SOURCE key time (k/60 s). Component-space translation in cm, Unreal axes, bones composed down the hierarchy.
Env: R2_ROOT, R2_OUT. Writes <R2_OUT>/resample_unreal.json
"""
import unreal, os, json, struct, traceback

ROOT = os.environ["R2_ROOT"].replace("\\", "/")
OUT = os.environ["R2_OUT"].replace("\\", "/")
TARGETS = [("knight_rigged", "characters_glb/knight/knight_rigged.glb", "Scared_jump"),
           ("snowman_rigged", "characters_glb/snowman/snowman_rigged.glb", "Hop_and_wave"),
           ("octopus_rigged", "characters_glb/octopus/octopus_rigged.glb", "Jet_and_ink")]
res = {}

def src_times(path, clip):
    d = open(path, "rb").read()
    clen, _ = struct.unpack("<I4s", d[12:20])
    js = json.loads(d[20:20 + clen].decode("utf-8"))
    bin_off = 20 + clen + 8
    for a in js["animations"]:
        if a.get("name") == clip:
            s = a["samplers"][0]
            ac = js["accessors"][s["input"]]
            bv = js["bufferViews"][ac["bufferView"]]
            off = bin_off + bv.get("byteOffset", 0) + ac.get("byteOffset", 0)
            import array
            arr = array.array("f"); arr.frombytes(d[off:off + 4 * ac["count"]])
            return list(arr)
    raise RuntimeError("clip not found " + clip)

for name, glb, clip in TARGETS:
    try:
        im = unreal.InterchangeManager.get_interchange_manager_scripted()
        sd = im.create_source_data(f"{ROOT}/{glb}")
        p = unreal.ImportAssetParameters(); p.is_automated = True; p.replace_existing = True
        dest = f"/Game/R2/{name}"
        im.import_asset(dest, sd, p)
        mesh, anim = None, None
        for a in unreal.EditorAssetLibrary.list_assets(dest, recursive=True, include_folder=False):
            o = unreal.EditorAssetLibrary.load_asset(a)
            cn = o.get_class().get_name()
            if cn == "SkeletalMesh": mesh = o
            elif cn == "AnimSequence" and a.split(".")[-1].endswith(clip): anim = o
        mod = unreal.SkeletonModifier(); mod.set_skeletal_mesh(mesh)
        names = [str(n) for n in mod.get_all_bone_names()]
        parents = {}
        for n in names:
            pr = str(mod.get_parent_name(n)); parents[n] = pr if pr not in ("None", "") else None
        times = src_times(f"{ROOT}/{glb}", clip)
        out = {"anim_asset": anim.get_name(), "length": float(anim.get_editor_property("sequence_length")),
               "num_keys_unreal": int(unreal.AnimationLibrary.get_num_keys(anim)), "bones": names, "parents": parents,
               "src_times": times, "pos": []}
        for t in times:
            local = {b: unreal.AnimationLibrary.get_bone_pose_for_time(anim, b, t, False) for b in names}
            cache = {}
            def get(b):
                if b in cache: return cache[b]
                l = local[b]; pr = parents[b]
                cache[b] = l if pr is None else unreal.MathLibrary.compose_transforms(l, get(pr))
                return cache[b]
            out["pos"].append({b: [round(get(b).translation.x, 4), round(get(b).translation.y, 4), round(get(b).translation.z, 4)] for b in names})
        res[name] = out
        unreal.log(f"R2RS done {name} {clip}: {len(times)} source times, {len(names)} bones")
    except Exception:
        unreal.log_error("R2RS failed " + name + traceback.format_exc()[-600:])
json.dump(res, open(f"{OUT}/resample_unreal.json", "w"))
unreal.log("R2RS_DONE")
