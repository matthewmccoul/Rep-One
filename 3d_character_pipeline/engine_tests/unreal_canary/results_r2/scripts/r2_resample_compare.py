"""Normal Python: evaluate the SOURCE glTF animation at each source key time, convert to Unreal axes (cm), compare
with the Unreal-side dump (resample_unreal.json). Usage: r2_resample_compare.py <root> <unreal_json> <out_json>"""
import sys, json, struct, math
import numpy as np
root, uj, outj = sys.argv[1:4]
U = json.load(open(uj))
def load(path):
    d = open(path, "rb").read()
    clen, _ = struct.unpack("<I4s", d[12:20]); js = json.loads(d[20:20 + clen]); bo = 20 + clen + 8
    return js, d, bo
def acc(js, d, bo, i):
    a = js["accessors"][i]; bv = js["bufferViews"][a["bufferView"]]
    nc = {"SCALAR": 1, "VEC3": 3, "VEC4": 4}[a["type"]]
    off = bo + bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    return np.frombuffer(d, dtype="<f4", count=a["count"] * nc, offset=off).reshape(a["count"], nc)
def qmat(q):
    x, y, z, w = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
def slerp(a, b, t):
    d = float(np.dot(a, b))
    if d < 0: b = -b; d = -d
    if d > 0.9995:
        r = a + t * (b - a); return r / np.linalg.norm(r)
    th = math.acos(d); return (math.sin((1-t)*th) * a + math.sin(t*th) * b) / math.sin(th)
def sample(times, vals, t, rot):
    if t <= times[0]: return vals[0]
    if t >= times[-1]: return vals[-1]
    i = int(np.searchsorted(times, t, side="right")) - 1
    f = (t - times[i]) / (times[i+1] - times[i])
    return slerp(vals[i], vals[i+1], f) if rot else vals[i] * (1 - f) + vals[i+1] * f
res = {}
for name, v in U.items():
    glb = {"knight_rigged": "characters_glb/knight/knight_rigged.glb", "snowman_rigged": "characters_glb/snowman/snowman_rigged.glb", "octopus_rigged": "characters_glb/octopus/octopus_rigged.glb"}[name]
    js, d, bo = load(f"{root}/{glb}")
    nodes = js["nodes"]; par = {c: i for i, n in enumerate(nodes) for c in n.get("children", [])}
    clip = v["anim_asset"].replace(name, "")
    anim = [a for a in js["animations"] if a["name"] == clip][0]
    ch = {}
    for c in anim["channels"]:
        s = anim["samplers"][c["sampler"]]
        ch[(c["target"]["node"], c["target"]["path"])] = (acc(js, d, bo, s["input"])[:, 0], acc(js, d, bo, s["output"]), s.get("interpolation", "LINEAR"))
    interps = sorted({x[2] for x in ch.values()})
    nid = {n.get("name"): i for i, n in enumerate(nodes)}
    skin_joints = js["skins"][0]["joints"]
    def local(i, t):
        n = nodes[i]
        T = np.array(n.get("translation", [0, 0, 0]), float); Q = np.array(n.get("rotation", [0, 0, 0, 1]), float); S = np.array(n.get("scale", [1, 1, 1]), float)
        if (i, "translation") in ch: tt, vv, _ = ch[(i, "translation")]; T = sample(tt, vv, t, False)
        if (i, "rotation") in ch: tt, vv, _ = ch[(i, "rotation")]; Q = sample(tt, vv, t, True)
        if (i, "scale") in ch: tt, vv, _ = ch[(i, "scale")]; S = sample(tt, vv, t, False)
        M = np.eye(4); M[:3, :3] = qmat(Q) * S; M[:3, 3] = T; return M
    def world(i, t):
        M = local(i, t)
        while i in par: i = par[i]; M = local(i, t) @ M
        return M
    # relative to the root joint's parent (skeleton/armature space), no ancestors above the first joint's parent
    rootj = [j for j in skin_joints if par.get(j) not in skin_joints][0]
    def pos_src(bn, t, mode):
        j = nid[bn]
        M = world(j, t)
        if mode == "rel_root_parent" and rootj in par:
            M = np.linalg.inv(world(par[rootj], t)) @ M
        p = M[:3, 3]
        return np.array([p[0], p[2], p[1]]) * 100.0      # glTF (x,y,z) -> Unreal (x, z, y) cm, found in round 2 (c8)
    out = {}
    for mode in ("world", "rel_root_parent"):
        rows = []
        for ti, t in enumerate(v["src_times"]):
            diffs = {}
            for bn in v["bones"]:
                a = pos_src(bn, t, mode); b = np.array(v["pos"][ti][bn])
                diffs[bn] = float(np.linalg.norm(a - b))
            rows.append(diffs)
        even = [max(r.values()) for k, r in enumerate(rows) if k % 2 == 0]
        odd = [max(r.values()) for k, r in enumerate(rows) if k % 2 == 1]
        worst = {"t": None, "bone": None, "cm": -1}
        for k, r in enumerate(rows):
            for bn, x in r.items():
                if x > worst["cm"]: worst = {"t": v["src_times"][k], "k": k, "bone": bn, "cm": x}
        out[mode] = {"max_even_key_cm": max(even), "max_odd_key_cm": max(odd) if odd else None,
                     "mean_even_max_cm": float(np.mean(even)), "mean_odd_max_cm": float(np.mean(odd)) if odd else None,
                     "worst": worst, "per_key_max_cm": [round(max(r.values()), 4) for r in rows]}
    wb = out["world"]["worst"]["bone"]
    series = {"bone": wb, "t": v["src_times"], "src": [pos_src(wb, t, "world").round(3).tolist() for t in v["src_times"]], "unreal": [v["pos"][i][wb] for i in range(len(v["src_times"]))]}
    res[name] = {"worst_bone_series": series, "clip": clip, "unreal_asset": v["anim_asset"], "src_keys": len(v["src_times"]), "unreal_keys": v["num_keys_unreal"],
                 "length_s": v["length"], "interpolation_in_source": interps, "bones": len(v["bones"]), "modes": out}
    print(name, clip, "src keys", len(v["src_times"]), "UE keys", v["num_keys_unreal"], interps)
    for mode, o in out.items():
        print("  ", mode, "even-key max %.4f cm" % o["max_even_key_cm"], "odd-key max %.4f cm" % o["max_odd_key_cm"], "worst", o["worst"])
json.dump(res, open(outj, "w"), indent=1)
