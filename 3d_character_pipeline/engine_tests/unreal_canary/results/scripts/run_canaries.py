import unreal, json, os, sys, traceback

SRC = "C:/UnrealCanary/canary_copy"
OUT = "C:/UnrealCanary/Rep-One/3d_character_pipeline/engine_tests/unreal_canary/results"
ORDER = [
    "c1_one_animation_rotation",
    "c2_three_animations",
    "c7_translation_channel_non_root",
    "c4a_hidden_by_scale_keys_unreal_profile",
    "c4b_hidden_by_node_scale_gltf_profile",
    "c3_scale_channel",
    "c5_static_translucent_material",
    "c6a_animated_opacity_sidecar_only",
    "c6b_animated_opacity_pointer",
]
TAG = os.environ.get("CANARY_TAG", "default")   # name of this settings pass
ONLY = [s for s in os.environ.get("CANARY_ONLY", "").split(",") if s]

def v(x):
    try:
        return [round(x.x, 5), round(x.y, 5), round(x.z, 5)]
    except Exception:
        return str(x)

def q(x):
    try:
        return [round(x.x, 5), round(x.y, 5), round(x.z, 5), round(x.w, 5)]
    except Exception:
        return str(x)

def rot(qt):
    try:
        r = qt.rotator()
        return [round(r.pitch,3), round(r.yaw,3), round(r.roll,3)]
    except Exception as e:
        return str(e)

def measure_anim(anim, bones):
    d = {"name": anim.get_name(), "class": anim.get_class().get_name()}
    for key, fn in (("length_s", lambda: anim.get_editor_property("sequence_length")),
                    ("num_frames", lambda: unreal.AnimationLibrary.get_num_frames(anim)),
                    ("track_names", lambda: [str(n) for n in unreal.AnimationLibrary.get_animation_track_names(anim)])):
        try: d[key] = fn()
        except Exception as e:
            try:
                if key == "length_s": d[key] = anim.get_play_length()
                else: d[key + "_err"] = str(e)
            except Exception as e2: d[key + "_err"] = str(e2)
    try:
        if d.get("num_frames") and d.get("length_s"):
            d["fps_derived_if_frames_are_intervals"] = round(d["num_frames"] / d["length_s"], 3)
    except Exception: pass
    try:
        d["raw_key_counts"] = {}
        for tn in d.get("track_names", []):
            d["raw_key_counts"][tn] = {"pos": len(unreal.AnimationLibrary.get_raw_track_position_data(anim, tn)), "rot": len(unreal.AnimationLibrary.get_raw_track_rotation_data(anim, tn)), "scale": len(unreal.AnimationLibrary.get_raw_track_scale_data(anim, tn))}
        for tn in d["raw_key_counts"]:
            pass
    except Exception as e:
        d["raw_key_counts_err"] = str(e)
    try:
        d["float_curve_names"] = [str(n) for n in unreal.AnimationLibrary.get_animation_curve_names(anim, unreal.RawCurveTrackTypes.RCT_FLOAT)]
    except Exception as e:
        d["float_curve_names_err"] = str(e)
    try:
        d["transform_curve_names"] = [str(n) for n in unreal.AnimationLibrary.get_animation_curve_names(anim, unreal.RawCurveTrackTypes.RCT_TRANSFORM)]
    except Exception as e:
        d["transform_curve_names_err"] = str(e)
    L = d.get("length_s") or 0
    samples = {}
    for b in bones:
        rows = []
        for f in (0, 0.25, 0.5, 0.75, 1.0):
            t = L * f
            try:
                tr = unreal.AnimationLibrary.get_bone_pose_for_time(anim, b, t, False)
                rows.append({"t": round(t, 4), "loc": v(tr.translation), "rotq": q(tr.rotation), "rot_pry_deg": rot(tr.rotation), "scale": v(tr.scale3d)})
            except Exception as e:
                rows.append({"t": round(t, 4), "err": str(e)})
        samples[b] = rows
    d["samples"] = samples
    return d

def import_one(name, tag, pipeline_overrides=None):
    rec = {"file": name, "tag": tag}
    dest = f"/Game/Canary_{tag}/{name}"
    unreal.log(f"CANARY_BEGIN {name} {tag}")
    im = unreal.InterchangeManager.get_interchange_manager_scripted()
    sd = im.create_source_data(f"{SRC}/{name}.glb")
    p = unreal.ImportAssetParameters()
    p.is_automated = True
    p.replace_existing = True
    try:
        res = im.import_asset(dest, sd, p)
    except Exception as e:
        rec["import_exception"] = traceback.format_exc()
        unreal.log_error(f"CANARY_END {name} exception")
        return rec
    unreal.log(f"CANARY_END {name}")
    rec["returned"] = [str(o.get_path_name()) for o in (res or [])]
    return rec

def survey(name, tag, rec):
    dest = f"/Game/Canary_{tag}/{name}"
    assets = unreal.EditorAssetLibrary.list_assets(dest, recursive=True, include_folder=False)
    rec["assets"] = []
    meshes, anims, mats, skels = [], [], [], []
    for a in assets:
        obj = unreal.EditorAssetLibrary.load_asset(a)
        if obj is None: continue
        cn = obj.get_class().get_name()
        rec["assets"].append({"path": a, "class": cn})
        if cn == "SkeletalMesh": meshes.append(obj)
        elif cn == "Skeleton": skels.append(obj)
        elif cn == "AnimSequence": anims.append(obj)
        elif "Material" in cn: mats.append((a, cn, obj))
    rec["num_skeletal_meshes"] = len(meshes)
    rec["num_animsequences"] = len(anims)
    bones = []
    for m in meshes:
        mi = {"name": m.get_name()}
        try:
            b = m.get_bounds()
            mi["bounds_origin_cm"] = v(b.origin); mi["bounds_extent_cm"] = v(b.box_extent)
        except Exception as e: mi["bounds_err"] = str(e)
        try:
            sk = m.get_editor_property("skeleton")
            mi["skeleton"] = sk.get_name() if sk else None
        except Exception as e: mi["skeleton_err"] = str(e)
        try:
            mi["materials"] = [str(sm.material_interface.get_path_name()) if sm.material_interface else None for sm in m.get_editor_property("materials")]
        except Exception as e: mi["materials_err"] = str(e)
        try:
            mod = unreal.SkeletonModifier()
            mod.set_skeletal_mesh(m)
            names = [str(n) for n in mod.get_all_bone_names()]
            hier = []
            for n in names:
                try: par = str(mod.get_parent_bone_name(n))
                except Exception as e: par = "err:" + str(e)
                try:
                    xf = mod.get_bone_transform(n, False)
                    hier.append({"bone": n, "parent": par, "local_loc": v(xf.translation), "local_rotq": q(xf.rotation), "local_scale": v(xf.scale3d)})
                except Exception as e:
                    hier.append({"bone": n, "parent": par, "xf_err": str(e)})
            mi["bones"] = hier
            bones = names
        except Exception as e:
            mi["bones_err"] = traceback.format_exc()
        rec.setdefault("meshes", []).append(mi)
    # bones from animation track names (these are the animated bones); also try skeleton APIs
    for s in skels:
        try:
            names = [str(n) for n in unreal.AnimationLibrary.get_skeleton_bone_names(s)] if hasattr(unreal.AnimationLibrary, "get_skeleton_bone_names") else None
        except Exception: names = None
        rec.setdefault("skeletons", []).append({"name": s.get_name(), "bone_names": names})
        if names: bones = names
    if not bones and anims:
        try: bones = [str(n) for n in unreal.AnimationLibrary.get_animation_track_names(anims[0])]
        except Exception: bones = []
    rec["bones_used_for_sampling"] = bones
    rec["animations"] = [measure_anim(a, bones) for a in anims]
    rec["materials"] = []
    for a, cn, obj in mats:
        mr = {"path": a, "class": cn}
        for prop in ("blend_mode", "shading_model", "two_sided"):
            try: mr[prop] = str(obj.get_editor_property(prop))
            except Exception: pass
        try:
            base = obj.get_base_material() if hasattr(obj, "get_base_material") else None
            if base: mr["base_material"] = base.get_path_name(); mr["base_blend_mode"] = str(base.get_editor_property("blend_mode"))
        except Exception as e: mr["base_err"] = str(e)
        chain = []
        try:
            cur = obj
            for _ in range(6):
                if cur is None or not cur.get_class().get_name().startswith("MaterialInstance"): break
                bpo = cur.get_editor_property("base_property_overrides")
                chain.append({"asset": cur.get_path_name(), "override_blend_mode": bool(bpo.get_editor_property("override_blend_mode")), "blend_mode": str(bpo.get_editor_property("blend_mode")), "override_two_sided": bool(bpo.get_editor_property("override_two_sided")), "two_sided": bool(bpo.get_editor_property("two_sided"))})
                cur = cur.get_editor_property("parent")
            if cur is not None:
                chain.append({"asset": cur.get_path_name(), "root_blend_mode": str(cur.get_editor_property("blend_mode")), "root_shading_model": str(cur.get_editor_property("shading_model"))})
        except Exception as e:
            chain.append({"err": traceback.format_exc()[-400:]})
        mr["blend_chain"] = chain
        try:
            par = obj.get_editor_property("parent")
            mr["parent"] = par.get_path_name() if par else None
        except Exception as e: mr["parent_err"] = str(e)
        try:
            mr["vector_params"] = {str(n): str(unreal.MaterialEditingLibrary.get_material_instance_vector_parameter_value(obj, n)) for n in unreal.MaterialEditingLibrary.get_vector_parameter_names(obj)} if cn.startswith("MaterialInstance") else None
        except Exception as e: mr["vec_err"] = str(e)
        try:
            mr["static_switches"] = {str(n): unreal.MaterialEditingLibrary.get_material_instance_static_switch_parameter_value(obj, n) for n in unreal.MaterialEditingLibrary.get_static_switch_parameter_names(obj)} if cn.startswith("MaterialInstance") else None
        except Exception as e: mr["switch_err"] = str(e)
        try:
            mr["scalar_params"] = {str(n): unreal.MaterialEditingLibrary.get_material_instance_scalar_parameter_value(obj, n) for n in unreal.MaterialEditingLibrary.get_scalar_parameter_names(obj)} if cn.startswith("MaterialInstance") else None
        except Exception as e: mr["params_err"] = str(e)
        rec["materials"].append(mr)
    return rec

results = []
for n in ORDER:
    if ONLY and not any(n.startswith(o) for o in ONLY): continue
    try:
        r = import_one(n, TAG)
        r = survey(n, TAG, r)
    except Exception:
        r = {"file": n, "tag": TAG, "script_exception": traceback.format_exc()}
    results.append(r)
    with open(f"{OUT}/measured_{TAG}.json", "w") as f:
        json.dump(results, f, indent=2)
eng = {}
try:
    ar = unreal.AssetRegistryHelpers.get_asset_registry()
    for ad in ar.get_assets_by_path("/InterchangeAssets/gltf", recursive=True):
        o = ad.get_asset()
        e = {"class": o.get_class().get_name()}
        try: e["blend_mode"] = str(o.get_editor_property("blend_mode"))
        except Exception: pass
        eng[str(ad.package_name) + "/" + str(ad.asset_name)] = e
except Exception:
    eng["err"] = traceback.format_exc()
with open(f"{OUT}/engine_gltf_materials_{TAG}.json", "w") as f:
    json.dump(eng, f, indent=2)
pd = {}
def dump(cls):
    out = {}
    try:
        o = unreal.get_default_object(cls)
        for n in dir(o):
            if n.startswith("_"): continue
            try:
                val = o.get_editor_property(n)
            except Exception:
                continue
            sv = str(val)
            out[n] = sv if len(sv) < 200 else sv[:200] + "..."
    except Exception:
        out["err"] = traceback.format_exc()[-300:]
    return out
for nm in ("InterchangeGLTFPipeline", "InterchangeGenericAssetsPipeline", "InterchangeGenericMeshPipeline", "InterchangeGenericAnimationPipeline", "InterchangeGenericMaterialPipeline", "InterchangeProjectSettings"):
    if hasattr(unreal, nm): pd[nm] = dump(getattr(unreal, nm))
    else: pd[nm] = "class not exposed to python"
with open(f"{OUT}/pipeline_defaults_{TAG}.json", "w") as f:
    json.dump(pd, f, indent=2)
unreal.log("CANARY_ALL_DONE")
