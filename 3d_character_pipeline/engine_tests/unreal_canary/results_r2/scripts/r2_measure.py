"""Round 2 measurement pass (headless: UnrealEditor-Cmd -nullrhi -ExecutePythonScript=this_file).

Env:  R2_ROOT  = .../3d_character_pipeline/engine_tests/unreal_canary   (input glb folders)
      R2_OUT   = results_r2 folder (measure_r2.json is written here)
      R2_ONLY  = optional comma list of target names to run
Everything it writes is a measurement; nothing is inferred except where a key says "derived".
"""
import unreal, os, json, struct, math, traceback

ROOT = os.environ["R2_ROOT"].replace("\\", "/")
OUT = os.environ["R2_OUT"].replace("\\", "/")
ONLY = [s for s in os.environ.get("R2_ONLY", "").split(",") if s]
os.makedirs(OUT, exist_ok=True)

TARGETS = [
    ("c1_one_animation_rotation", "glb/c1_one_animation_rotation.glb"),
    ("c8_facing_nose_on_plus_z", "glb/c8_facing_nose_on_plus_z.glb"),
    ("goblin_rigged", "characters_glb/goblin/goblin_rigged.glb"),
    ("knight_rigged", "characters_glb/knight/knight_rigged.glb"),
    ("snowman_rigged", "characters_glb/snowman/snowman_rigged.glb"),
    ("spiderbot_rigged", "characters_glb/spiderbot/spiderbot_rigged.glb"),
    ("dragon_rigged", "characters_glb/dragon/dragon_rigged.glb"),
    ("octopus_rigged", "characters_glb/octopus/octopus_rigged.glb"),
]


def r5(x):
    return round(float(x), 5)


def vec(x):
    return [r5(x.x), r5(x.y), r5(x.z)]


def quat(x):
    return [r5(x.x), r5(x.y), r5(x.z), r5(x.w)]


def read_gltf(path):
    """Parse the JSON chunk of a .glb and pull out what we compare against."""
    with open(path, "rb") as f:
        data = f.read()
    magic, ver, total = struct.unpack("<4sII", data[:12])
    clen, ctype = struct.unpack("<I4s", data[12:20])
    js = json.loads(data[20:20 + clen].decode("utf-8"))
    nodes = js.get("nodes", [])
    parent = {}
    for i, n in enumerate(nodes):
        for c in n.get("children", []):
            parent[c] = i
    info = {"num_nodes": len(nodes), "num_skins": len(js.get("skins", []))}
    if js.get("skins"):
        joints = js["skins"][0]["joints"]
        info["joint_count"] = len(joints)
        jn = {j: nodes[j].get("name", f"node{j}") for j in joints}
        jset = set(joints)
        info["joints"] = {jn[j]: (jn[parent[j]] if parent.get(j) in jset else None) for j in joints}
    acc = js.get("accessors", [])
    anims = []
    for a in js.get("animations", []):
        tmax = 0.0
        nkeys = {}
        for s in a.get("samplers", []):
            ac = acc[s["input"]]
            tmax = max(tmax, (ac.get("max") or [0])[0])
            nkeys[ac["count"]] = nkeys.get(ac["count"], 0) + 1
        anims.append({"name": a.get("name"), "duration_s": tmax, "channels": len(a.get("channels", [])), "sampler_key_counts": nkeys})
    info["animations"] = anims
    info["materials"] = [{"name": m.get("name"), "alphaMode": m.get("alphaMode", "OPAQUE"),
                          "baseColorFactor": (m.get("pbrMetallicRoughness", {}) or {}).get("baseColorFactor")} for m in js.get("materials", [])]
    info["extensions_used"] = js.get("extensionsUsed", [])
    info["meshes"] = [m.get("name") for m in js.get("meshes", [])]
    return info


def blend_chain(obj):
    chain = []
    cur = obj
    try:
        for _ in range(6):
            if cur is None or not cur.get_class().get_name().startswith("MaterialInstance"):
                break
            bpo = cur.get_editor_property("base_property_overrides")
            chain.append({"asset": cur.get_path_name(),
                          "override_blend_mode": bool(bpo.get_editor_property("override_blend_mode")),
                          "blend_mode": str(bpo.get_editor_property("blend_mode")),
                          "override_two_sided": bool(bpo.get_editor_property("override_two_sided")),
                          "two_sided": bool(bpo.get_editor_property("two_sided"))})
            cur = cur.get_editor_property("parent")
        if cur is not None:
            chain.append({"asset": cur.get_path_name(), "root_blend_mode": str(cur.get_editor_property("blend_mode"))})
    except Exception:
        chain.append({"err": traceback.format_exc()[-300:]})
    effective = None
    for c in chain:
        if c.get("override_blend_mode"):
            effective = c["blend_mode"]; break
    if effective is None:
        for c in chain:
            if "root_blend_mode" in c:
                effective = c["root_blend_mode"]
    return chain, effective


def pose_local(anim, bones, t):
    out = {}
    for b in bones:
        try:
            tr = unreal.AnimationLibrary.get_bone_pose_for_time(anim, b, t, False)
            out[b] = tr
        except Exception:
            out[b] = None
    return out


def comp_space(local, parents, bones):
    """Compose local transforms down the hierarchy -> component space translation per bone."""
    cache = {}
    def get(b):
        if b in cache:
            return cache[b]
        l = local.get(b)
        if l is None:
            cache[b] = None; return None
        p = parents.get(b)
        if not p or p == "None":
            cache[b] = l
        else:
            pc = get(p)
            cache[b] = unreal.MathLibrary.compose_transforms(l, pc) if pc is not None else l
        return cache[b]
    return {b: get(b) for b in bones}


def loop_report(anim, bones, parents, length, num_frames, num_keys):
    rep = {}
    dt = length / num_frames if num_frames else 1.0 / 30
    times = {"t_first": 0.0, "t_last_len": length, "t_len_minus_1_interval": max(0.0, length - dt)}
    poses = {k: pose_local(anim, bones, t) for k, t in times.items()}
    comps = {k: comp_space(poses[k], parents, bones) for k in times}

    def maxdiff(a, b, kind):
        worst = (0.0, None)
        for bn in bones:
            ta, tb = a.get(bn), b.get(bn)
            if ta is None or tb is None:
                continue
            if kind == "loc":
                d = (ta.translation - tb.translation).length()
            elif kind == "scale":
                d = (ta.scale3d - tb.scale3d).length()
            else:  # rotation angle in degrees between the two quaternions
                dot = abs(ta.rotation.x * tb.rotation.x + ta.rotation.y * tb.rotation.y + ta.rotation.z * tb.rotation.z + ta.rotation.w * tb.rotation.w)
                d = math.degrees(2 * math.acos(min(1.0, dot)))
            if d > worst[0]:
                worst = (d, bn)
        return {"max": r5(worst[0]), "bone": worst[1]}

    rep["times_s"] = {k: r5(v) for k, v in times.items()}
    for pair in (("t_last_len", "t_first"), ("t_len_minus_1_interval", "t_first"), ("t_last_len", "t_len_minus_1_interval")):
        a, b = pair
        rep[f"{a}_vs_{b}"] = {
            "local_loc_cm": maxdiff(poses[a], poses[b], "loc"),
            "local_rot_deg": maxdiff(poses[a], poses[b], "rot"),
            "local_scale": maxdiff(poses[a], poses[b], "scale"),
            "component_space_loc_cm": maxdiff(comps[a], comps[b], "loc"),
        }
    return rep


def survey(name, rel):
    glb = f"{ROOT}/{rel}"
    rec = {"target": name, "glb": rel, "gltf": read_gltf(glb)}
    dest = f"/Game/R2/{name}"
    unreal.log(f"R2_BEGIN {name}")
    im = unreal.InterchangeManager.get_interchange_manager_scripted()
    sd = im.create_source_data(glb)
    p = unreal.ImportAssetParameters()
    p.is_automated = True
    p.replace_existing = True
    try:
        im.import_asset(dest, sd, p)
    except Exception:
        rec["import_exception"] = traceback.format_exc()
    unreal.log(f"R2_END {name}")
    assets = unreal.EditorAssetLibrary.list_assets(dest, recursive=True, include_folder=False)
    rec["assets"] = []
    meshes, anims = [], []
    for a in assets:
        o = unreal.EditorAssetLibrary.load_asset(a)
        if o is None:
            continue
        cn = o.get_class().get_name()
        rec["assets"].append({"path": a, "class": cn})
        if cn == "SkeletalMesh": meshes.append(o)
        elif cn == "AnimSequence": anims.append(o)
    rec["counts"] = {"skeletal_meshes": len(meshes), "anim_sequences": len(anims)}
    bones, parents = [], {}
    for m in meshes:
        mi = {"name": m.get_name()}
        try:
            b = m.get_bounds()
            mi["bounds_origin_cm"] = vec(b.origin); mi["bounds_extent_cm"] = vec(b.box_extent); mi["bounds_sphere_radius_cm"] = r5(b.sphere_radius)
        except Exception as e:
            mi["bounds_err"] = str(e)
        mats = []
        try:
            for sm in m.get_editor_property("materials"):
                mat = sm.material_interface
                ch, eff = blend_chain(mat) if mat else ([], None)
                mats.append({"slot": str(sm.material_slot_name), "material": mat.get_path_name() if mat else None, "effective_blend_mode": eff, "chain": ch})
        except Exception:
            mats = [{"err": traceback.format_exc()[-300:]}]
        mi["material_slots"] = mats
        try:
            mod = unreal.SkeletonModifier()
            mod.set_skeletal_mesh(m)
            names = [str(n) for n in mod.get_all_bone_names()]
            hier = []
            for n in names:
                par = str(mod.get_parent_name(n))
                parents[n] = par if par not in ("None", "") else None
                xf = mod.get_bone_transform(n, False)
                hier.append({"bone": n, "parent": parents[n], "ref_local_loc_cm": vec(xf.translation), "ref_local_scale": vec(xf.scale3d)})
            mi["bone_count"] = len(names)
            mi["bones"] = hier
            bones = names
        except Exception:
            mi["bones_err"] = traceback.format_exc()[-500:]
        rec.setdefault("meshes", []).append(mi)
    # compare with the glTF joint tree
    gj = rec["gltf"].get("joints")
    if gj and bones:
        ue_set, g_set = set(bones), set(gj)
        mism = []
        for b in bones:
            if b in gj and gj[b] != parents.get(b):
                mism.append({"bone": b, "gltf_parent": gj[b], "unreal_parent": parents.get(b)})
        rec["hierarchy_compare"] = {
            "gltf_joint_count": len(gj), "unreal_bone_count": len(bones),
            "only_in_gltf": sorted(g_set - ue_set)[:20], "only_in_unreal": sorted(ue_set - g_set)[:20],
            "parent_mismatches": mism[:20], "parent_mismatch_count": len(mism)}
    rec["animations"] = []
    for a in anims:
        d = {"asset": a.get_name()}
        try: d["length_s"] = r5(a.get_editor_property("sequence_length"))
        except Exception:
            try: d["length_s"] = r5(a.get_play_length())
            except Exception as e: d["length_err"] = str(e)
        try: d["num_frames"] = int(unreal.AnimationLibrary.get_num_frames(a))
        except Exception as e: d["num_frames_err"] = str(e)
        try: d["num_keys"] = int(unreal.AnimationLibrary.get_num_keys(a))
        except Exception as e: d["num_keys_err"] = str(e)
        try: d["rate_scale"] = r5(unreal.AnimationLibrary.get_rate_scale(a))
        except Exception: pass
        for prop in ("target_frame_rate", "import_file_framerate"):
            try: d[prop] = str(a.get_editor_property(prop))
            except Exception: pass
        try: d["track_count"] = len(unreal.AnimationLibrary.get_animation_track_names(a))
        except Exception: pass
        try:
            d["float_curve_count"] = len(unreal.AnimationLibrary.get_animation_curve_names(a, unreal.RawCurveTrackTypes.RCT_FLOAT))
        except Exception: pass
        if d.get("length_s") and d.get("num_frames") and bones and (a.get_name().endswith("Idle") or a.get_name().endswith("_Anim")):
            try:
                d["loop"] = loop_report(a, bones, parents, d["length_s"], d["num_frames"], d.get("num_keys"))
            except Exception:
                d["loop_err"] = traceback.format_exc()[-500:]
        rec["animations"].append(d)
    return rec


results = []
for name, rel in TARGETS:
    if ONLY and name not in ONLY:
        continue
    try:
        r = survey(name, rel)
    except Exception:
        r = {"target": name, "script_exception": traceback.format_exc()}
    results.append(r)
    with open(f"{OUT}/measure_r2.json", "w") as f:
        json.dump(results, f, indent=1)
unreal.log("R2_MEASURE_DONE")
