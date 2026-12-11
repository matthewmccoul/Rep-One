#!/usr/bin/env python3
"""rig_lib.py - character-agnostic rigging / animation / GIF toolkit (no character is named here).

A "character" (see characters/_template.py) is a module with:  build() -> root Node,
pose(t) -> ({joint: (drx,dry,drz)}, pelvis_offset_xyz), and a SPEC dict. Functions here take it as `ch`.
Every function can be used on its own; spec["hooks"]["apply_pose"] replaces apply_pose() entirely
(use it for creatures whose legs are not 3-joint chains).
"""
import json, struct, math, os
import numpy as np
from PIL import Image
import model_lib as G

# ------------------------------------------------------------------ skeleton helpers
def flatten(root):
    """DFS list of (node, parent_index)."""
    out = []
    def rec(n, p):
        i = len(out); out.append((n, p))
        for k in n.kids: rec(k, i)
    rec(root, -1)
    return out

def world_mats(joints):
    W = []
    for n, p in joints:
        M = G.trs(n)
        W.append((W[p] @ M) if p >= 0 else M)
    return W

# ------------------------------------------------------------------ animation
def smoothbump(t, c, w):
    """Gaussian bump centred at c with width w: for accents (an ear flick, a tail whip, a plume gust)."""
    d = (t - c) / w
    return math.exp(-d * d)

def apply_pose(joints, base, t, ch):
    """Set every joint for time t: keyed offsets from ch.pose(t), then 2-bone IK on each contact chain
    (hip, mid, end) so each ground contact stays exactly where (and how) it is in the bind pose.
    Unknowns per chain: hip x-rot, hip z-rot, mid x-rot. Raises RuntimeError if IK cannot converge."""
    spec = ch.SPEC
    hook = spec.get("hooks", {}).get("apply_pose")
    if hook: return hook(joints, base, t, ch)
    idx = {n.name: i for i, (n, _) in enumerate(joints)}
    for (n, _), (br, bp) in zip(joints, base): n.rot, n.pos = br, bp.copy(); n.scale = n.rest_scale.copy()
    chains = [tuple(c["chain"]) for c in spec.get("contacts", [])]
    for c in chains:
        if len(c) != 3: raise NotImplementedError(f"contact chain {c}: built-in IK handles 3-joint chains only; provide spec['hooks']['apply_pose'].")
    W0 = world_mats(joints)
    tgt = {c: (W0[idx[c[2]]][:3, 3].copy(), W0[idx[c[2]]][:3, :3].copy()) for c in chains}
    off, root_off = ch.pose(t)
    bad = [k for k in off if k not in idx]
    if bad: raise KeyError(f"pose(t) returned unknown joint name(s) {bad}: a typo would silently do nothing")
    for (n, _), (br, bp) in zip(joints, base):
        d = off.get(n.name, (0, 0, 0))
        n.rot = tuple(br[i] + d[i] for i in range(3))
        if n.name == spec["pelvis"]: n.pos = bp + np.array(root_off)
    for c in chains:
        th, kn, ft = (joints[idx[k]][0] for k in c)
        bt, bk = th.rot, kn.rot
        def foot_pos(p):
            th.rot = (bt[0] + p[0], bt[1], bt[2] + p[1]); kn.rot = (bk[0] + p[2], bk[1], bk[2])
            return world_mats(joints)[idx[ft.name]][:3, 3]
        p = np.zeros(3)
        for _ in range(12):
            f = foot_pos(p) - tgt[c][0]
            if np.linalg.norm(f) < 1e-6: break
            Jm = np.stack([(foot_pos(p + np.eye(3)[i] * 0.25) - foot_pos(p)) / 0.25 for i in range(3)], 1)
            p = p - np.linalg.solve(Jm, f)
        res = np.linalg.norm(foot_pos(p) - tgt[c][0])
        if res > 1e-3:
            raise RuntimeError(f"IK did not converge for contact chain {c} at t={t:.2f}s: residual {res*1000:.1f} mm. "
                               "The leg is probably too straight for the pelvis motion: check reach ratio (04, check D) "
                               "or reduce the pelvis bob. Fix the stance before animating.")
        Wk = world_mats(joints)[idx[kn.name]]
        ft.rot = G.euler_from_matrix(Wk[:3, :3].T @ tgt[c][1])

# ------------------------------------------------------------------ skinned GLB
def idle_clip(ch):
    """the engine's built-in clip: the looping idle from ch.pose(t) + planted-contact IK"""
    return dict(name="Idle", fn=apply_pose, T=ch.SPEC.get("loop_seconds", 2.4), fps=ch.SPEC.get("fps_keys", 30), loop=True)

def get_clips(ch, clips=None):
    """[Idle] + (clips argument, else the character module's CLIPS list). A clip = dict(name, fn=fn(joints, base, t, ch), T=seconds, fps=30, loop=True).
    fn must set every joint for time t (reset to `base` first, as apply_pose / clip_lib.apply_clip do)."""
    extra = list(clips) if clips is not None else list(getattr(ch, "CLIPS", []))
    out = [idle_clip(ch)] + [dict(dict(fps=30, loop=True), **c) for c in extra if c["name"] != "Idle"]
    names = [c["name"] for c in out]
    if len(set(names)) != len(names): raise ValueError(f"duplicate clip names: {names}")
    return out

def write_rigged_glb(root, path, ch, clips=None, profile="unreal", opacity=None):
    """Skinned GLB with ONE glTF animation per clip (get_clips): `Idle` plus any clips you pass / the character module's CLIPS.
    profile "unreal" (default; valid glTF everywhere, chosen for the Unreal Interchange importer, see 11_engine_notes.md):
        every node keeps scale 1 in the file's bind pose (no micro-scale joints); a part hidden by rest_scale 1e-3 is hidden by a scale channel written in EVERY animation instead.
        opacity animation goes to a sidecar JSON (see `opacity`), not into the animation channels.
    profile "gltf": the node's own scale = rest_scale (hidden parts are hidden in a viewer that plays no animation); opacity as KHR_animation_pointer channels.
    opacity: None = per profile (unreal: "sidecar", gltf: "pointer"); "sidecar" = <path>_opacity.json {clip: {material: {times, alpha}}} (alpha = absolute, authored x per-frame factor);
             "pointer" = KHR_animation_pointer channels on baseColorFactor (valid glTF, but Unreal does not read it, plain three.js ignores it); "both"."""
    unreal = (profile == "unreal"); opacity = opacity or ("sidecar" if unreal else "pointer"); assert opacity in ("sidecar", "pointer", "both") and profile in ("unreal", "gltf")
    spec = ch.SPEC; T_LOOP = spec.get("loop_seconds", 2.4); FPS_KEYS = spec.get("fps_keys", 30)
    G.set_materials(spec["materials"])          # exactly the character's materials (no leftover 'ground' from a Poser), authored opacity
    joints = flatten(root)
    _names = [n.name for n, _ in joints]
    if len(set(_names)) != len(_names): raise ValueError(f"joint names must be unique (a skeleton's bone names are): {sorted({x for x in _names if _names.count(x) > 1})}")
    base = [(n.rot, n.pos.copy()) for n, _ in joints]
    for n, _ in joints: n.scale = np.ones(3)
    W = world_mats(joints)                       # bind geometry and inverse-bind matrices are made at scale 1; rest_scale only affects the node's rest transform
    for n, _ in joints: n.scale = n.rest_scale.copy()
    names = list(G.MATS)
    materials = [{"name": n, "pbrMetallicRoughness": {"baseColorFactor": list(G.MATS[n][0]),
                  "roughnessFactor": G.MATS[n][1], "metallicFactor": G.MATS[n][2]},
                  **({"alphaMode": "BLEND"} if G.MATS[n][0][3] < 1 else {})} for n in names]

    blob = bytearray(); views, accs = [], []
    def add_view(arr, target=None):
        while len(blob) % 4: blob.append(0)
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": arr.nbytes, **({"target": target} if target else {})})
        blob.extend(arr.tobytes()); return len(views) - 1
    def add_acc(arr, ctype, atype, target=None, minmax=False):
        bv = add_view(arr, target)
        a = {"bufferView": bv, "componentType": ctype, "count": len(arr), "type": atype}
        if minmax: a["min"] = arr.min(0).tolist(); a["max"] = arr.max(0).tolist()
        accs.append(a); return len(accs) - 1

    # gather bind-pose geometry per material, rigidly bound (weight 1) to its joint
    per_mat = {m: [] for m in names}
    for ji, (n, _) in enumerate(joints):
        for m, mat, flat in n.parts:
            v = m.v @ W[ji][:3, :3].T + W[ji][:3, 3]
            wm = G.Mesh(v, m.f, m.uv)
            nrm = G.flat_normals(wm) if flat else G.smooth_normals(wm)
            per_mat[mat].append((wm, nrm, ji))
    prims = []
    for mat in names:
        if not per_mat[mat]: continue
        V, N, UV, F, J, off = [], [], [], [], [], 0
        for wm, nrm, ji in per_mat[mat]:
            V.append(wm.v); N.append(nrm); UV.append(wm.uv); F.append(wm.f + off); off += len(wm.v)
            J.append(np.full(len(wm.v), ji))
        V = np.vstack(V).astype("<f4"); N = np.vstack(N).astype("<f4"); UV = np.vstack(UV).astype("<f4")
        F = np.vstack(F).astype("<u4").reshape(-1)
        J = np.concatenate(J); JT = np.zeros((len(J), 4), "u1"); JT[:, 0] = J
        WT = np.zeros((len(J), 4), "<f4"); WT[:, 0] = 1.0
        prims.append({"attributes": {"POSITION": add_acc(V, 5126, "VEC3", 34962, True),
                                     "NORMAL": add_acc(N, 5126, "VEC3", 34962),
                                     "TEXCOORD_0": add_acc(UV, 5126, "VEC2", 34962),
                                     "JOINTS_0": add_acc(JT, 5121, "VEC4", 34962),
                                     "WEIGHTS_0": add_acc(WT, 5126, "VEC4", 34962)},
                      "indices": add_acc(F, 5125, "SCALAR", 34963), "material": names.index(mat), "mode": 4})

    # inverse bind matrices (glTF is column-major -> store M.T row-major)
    ibm = np.array([np.linalg.inv(M).T for M in W], "<f4")
    ibm_acc = add_acc(ibm.reshape(-1, 16), 5126, "MAT4")

    # skeleton nodes
    nodes = []
    for ji, (n, p) in enumerate(joints):
        d = {"name": n.name}
        if np.any(n.pos): d["translation"] = n.pos.tolist()
        if any(n.rot): d["rotation"] = G.quat_from_euler(n.rot)
        if not unreal and np.any(n.rest_scale != 1): d["scale"] = np.asarray(n.rest_scale, float).tolist()
        kids = [k for k, (_, pp) in enumerate(joints) if pp == ji]
        if kids: d["children"] = kids
        nodes.append(d)
    mesh_node = len(nodes)
    nodes.append({"name": spec["name"] + "_Mesh", "mesh": 0, "skin": 0})

    # animations: one per clip, each sampled on its own fps grid; the idle's last key == first so it loops cleanly
    pel = [n.name for n, _ in joints].index(spec["pelvis"]); animations = []; animated_alpha = set(); sidecar = {}
    for clip in get_clips(ch, clips):
        T_C, FPS_C = clip["T"], clip["fps"]; nk = int(round(T_C * FPS_C)) + 1
        times = np.array([min(i / FPS_C, T_C) for i in range(nk)], "<f4")
        rot_keys = {ji: [] for ji in range(len(joints))}; pos_keys = {ji: [] for ji in range(len(joints))}; scl_keys = {ji: [] for ji in range(len(joints))}; alpha_keys = {m: [] for m in names}
        for t in times:
            tt = float(t) if (clip["name"] != "Idle" or t < T_C) else 0.0       # the periodic idle closes by wrapping t=T to 0; other clips are evaluated at T
            for n, _ in joints: n.scale = n.rest_scale.copy()          # a clip sets scale explicitly each frame (clip_lib.set_scale)
            G.set_materials(spec["materials"])               # forget last frame's per-frame opacity (G.set_alpha)
            clip["fn"](joints, base, tt, ch)
            for m_ in names: alpha_keys[m_].append(list(G.MATS[m_][0]))
            for ji, (n, _) in enumerate(joints):
                rot_keys[ji].append(G.quat_from_euler(n.rot)); pos_keys[ji].append(n.pos.tolist()); scl_keys[ji].append(np.asarray(n.scale, float).tolist())
        for (n, _), (r, p_) in zip(joints, base): n.rot, n.pos, n.scale = r, p_.copy(), n.rest_scale.copy()    # restore the bind pose
        time_acc = add_acc(times.reshape(-1), 5126, "SCALAR", minmax=False)
        accs[time_acc]["min"] = [float(times.min())]; accs[time_acc]["max"] = [float(times.max())]
        samplers, channels = [], []
        for ji, (n, _) in enumerate(joints):
            q = np.array(rot_keys[ji], "<f4")
            for i in range(1, len(q)):                # keep quaternion signs continuous so linear interpolation never takes the long way round
                if np.dot(q[i], q[i - 1]) < 0: q[i] = -q[i]
            if np.abs(q - q[0]).max() < 1e-6 and ji != pel: continue
            a = add_acc(q, 5126, "VEC4")
            samplers.append({"input": time_acc, "output": a, "interpolation": "LINEAR"})
            channels.append({"sampler": len(samplers) - 1, "target": {"node": ji, "path": "rotation"}})
        for ji, (n, _) in enumerate(joints):          # translation: the pelvis always; any other joint whose position changes
            pk = np.array(pos_keys[ji], "<f4")
            if ji != pel and np.abs(pk - pk[0]).max() < 1e-7: continue
            a = add_acc(pk, 5126, "VEC3")
            samplers.append({"input": time_acc, "output": a, "interpolation": "LINEAR"})
            channels.append({"sampler": len(samplers) - 1, "target": {"node": ji, "path": "translation"}})
        for ji, (n, _) in enumerate(joints):          # scale: only joints whose scale ever differs from 1
            sk_ = np.array(scl_keys[ji], "<f4")
            if np.abs(sk_ - (np.ones(3) if unreal else np.asarray(n.rest_scale, float))).max() < 1e-7: continue      # unreal profile: node scale is 1, so a hidden part needs its (constant) scale key in every animation
            a = add_acc(sk_, 5126, "VEC3")
            samplers.append({"input": time_acc, "output": a, "interpolation": "LINEAR"})
            channels.append({"sampler": len(samplers) - 1, "target": {"node": ji, "path": "scale"}})
        for mi, m_ in enumerate(names):                # opacity: a material whose rgba changes during the clip -> KHR_animation_pointer channel on its baseColorFactor
            ak = np.array(alpha_keys[m_], "<f4")
            if len(ak) and np.abs(ak - ak[0]).max() > 1e-6:
                animated_alpha.add(m_)
                if opacity in ("sidecar", "both"): sidecar.setdefault(clip["name"], {})[m_] = {"times": [float(x) for x in times], "alpha": [round(float(x), 6) for x in ak[:, 3]]}
                if opacity == "sidecar": continue
                a = add_acc(ak, 5126, "VEC4")
                samplers.append({"input": time_acc, "output": a, "interpolation": "LINEAR"})
                channels.append({"sampler": len(samplers) - 1, "target": {"path": "pointer", "extensions": {"KHR_animation_pointer": {"pointer": f"/materials/{mi}/pbrMetallicRoughness/baseColorFactor"}}}})
        animations.append({"name": clip["name"], "samplers": samplers, "channels": channels, "extras": {"seconds": T_C, "fps": FPS_C, "loop": bool(clip["loop"])}})

    for m_, md in zip(names, materials):          # a material that is translucent at bind OR becomes translucent in a clip must be BLEND
        if G.mat_alpha(m_) < 1 or m_ in animated_alpha: md["alphaMode"] = "BLEND"
    gltf = {"asset": {"version": "2.0", "generator": "procedural-" + spec["name"] + "-rigged"}, "scene": 0,
            **({"extensionsUsed": ["KHR_animation_pointer"]} if animated_alpha and opacity in ("pointer", "both") else {}),
            "scenes": [{"name": spec["name"], "nodes": [0, mesh_node]}], "nodes": nodes,
            "meshes": [{"name": spec["name"], "primitives": prims}], "materials": materials,
            "skins": [{"name": spec["name"] + "Skin", "joints": list(range(len(joints))), "skeleton": 0, "inverseBindMatrices": ibm_acc}],
            "animations": animations,
            "accessors": accs, "bufferViews": views, "buffers": [{"byteLength": len(blob)}]}
    if sidecar:
        with open(os.path.splitext(path)[0] + "_opacity.json", "w") as f: json.dump(sidecar, f)
    js = json.dumps(gltf, separators=(",", ":")).encode(); js += b" " * (-len(js) % 4)
    while len(blob) % 4: blob.append(0)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(blob)))
        f.write(struct.pack("<II", len(js), 0x4E4F534A)); f.write(js)
        f.write(struct.pack("<II", len(blob), 0x004E4942)); f.write(bytes(blob))
    return len(joints), sum(len(a["channels"]) for a in animations), nk

# ------------------------------------------------------------------ GIF renderer
# ------------------------------------------------------------------ GIF renderer
LIGHT = np.array([0.4, 0.7, 0.6]); LIGHT /= np.linalg.norm(LIGHT)

def render_view(wm, el, az, size, ctr, scale, ss=2, shadow=0.42, tmode="union", mask_out=None, tgamma=2.2, checker=0):
    """One shaded view. Materials with alpha < 1 are drawn translucent: they never write the z-buffer; per pixel each translucent MATERIAL keeps its nearest fragment only
    (so one translucent object whose parts overlap is a single layer, not a darker pile), the layers are sorted far -> near and blended over the already shaded background
    in LINEAR light (tgamma). Order of meshes never matters. checker=N draws an N-pixel grey checkerboard instead of the gradient: use it to SEE opacity."""
    S = size * ss; H = S
    yy = np.linspace(0, 1, H)[:, None, None]
    img = ((1 - yy) * np.array([58, 66, 86]) + yy * np.array([26, 29, 38])) * np.ones((H, S, 3))
    if checker:
        yi, xi = np.indices((H, S)); sq = (yi // (checker * ss) + xi // (checker * ss)) % 2
        img = np.where(sq[..., None] == 0, np.array([218, 218, 218.]), np.array([158, 158, 158.])) * np.ones((H, S, 3))
    ca, sa = math.cos(math.radians(az)), math.sin(math.radians(az))
    ce, se = math.cos(math.radians(el)), math.sin(math.radians(el))
    Ry = np.array([[ca, 0, sa], [0, 1, 0], [-sa, 0, ca]]); Rx = np.array([[1, 0, 0], [0, ce, -se], [0, se, ce]])
    sc = scale * ss
    # ground shadow
    g = ((np.zeros(3) - ctr) @ Ry.T) @ Rx.T
    cx, cy = g[0] * sc + S / 2, H / 2 - g[1] * sc
    X, Y = np.meshgrid(np.arange(S) + .5, np.arange(H) + .5)
    d = ((X - cx) / (shadow * sc)) ** 2 + ((Y - cy) / (shadow * sc * max(se, 0.15))) ** 2
    m = np.clip(1 - d, 0, 1)[..., None]; img = img * (1 - 0.55 * m)
    zb = np.full((H, S), -1e9)
    gids = {}; frags = []                                   # transparent fragments: (flat pixel idx, z, rgb, alpha)
    for mesh, mat, nrm in wm:
        alpha = G.mat_alpha(mat) if mat in G.MATS else 1.0; gid = gids.setdefault(mat, len(gids))
        if alpha <= 0.0: continue                          # fully transparent: draws nothing
        P = ((mesh.v - ctr) @ Ry.T) @ Rx.T; Nn = (nrm @ Ry.T) @ Rx.T
        sx = P[:, 0] * sc + S / 2; sy = H / 2 - P[:, 1] * sc; sz = P[:, 2]
        base = np.array(G.MATS[mat][0][:3])
        for t in mesh.f:
            a, b, c2 = t
            x0, x1, x2 = sx[a], sx[b], sx[c2]; y0, y1, y2 = sy[a], sy[b], sy[c2]
            area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
            if area >= 0: continue
            xmin = max(int(min(x0, x1, x2)), 0); xmax = min(int(max(x0, x1, x2)) + 1, S - 1)
            ymin = max(int(min(y0, y1, y2)), 0); ymax = min(int(max(y0, y1, y2)) + 1, H - 1)
            if xmin > xmax or ymin > ymax: continue
            Xs, Ys = np.meshgrid(np.arange(xmin, xmax + 1) + .5, np.arange(ymin, ymax + 1) + .5)
            w0 = ((x1 - Xs) * (y2 - Ys) - (x2 - Xs) * (y1 - Ys)) / area
            w1 = ((x2 - Xs) * (y0 - Ys) - (x0 - Xs) * (y2 - Ys)) / area
            w2 = 1 - w0 - w1
            inside = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
            if not inside.any(): continue
            z = w0 * sz[a] + w1 * sz[b] + w2 * sz[c2]
            sub = zb[ymin:ymax + 1, xmin:xmax + 1]
            if alpha >= 1:
                ok = inside & (z > sub)
                if not ok.any(): continue
            else:
                ok = inside & (z > sub)          # opaque depth so far; transparent surfaces never write zb
                if not ok.any(): continue
            n = w0[..., None] * Nn[a] + w1[..., None] * Nn[b] + w2[..., None] * Nn[c2]
            n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9
            if alpha >= 1:
                lam = np.clip(n @ LIGHT, 0, 1) * 0.75 + 0.30 + 0.12 * np.clip(n[..., 1], 0, 1)
                col = np.clip(base * lam[..., None], 0, 1) * 255
                sub[ok] = z[ok]; img[ymin:ymax + 1, xmin:xmax + 1][ok] = col[ok]
            else:
                lit = np.clip(n @ LIGHT, 0, 1) * 0.75 + 0.30 + 0.12 * np.clip(n[..., 1], 0, 1)          # the opaque shading
                flat = 0.9 + 0.2 * np.clip(n @ LIGHT, 0, 1)                                              # glowing look: nearly unlit, keeps its hue (35% flame)
                w = alpha ** 4; lam = w * lit + (1 - w) * flat      # continuous with opaque at alpha 1 (a fading creature must not change brightness when it starts to fade)
                col = np.clip(base * lam[..., None], 0, 1) * 255
                yy_, xx_ = np.nonzero(ok)
                frags.append(((yy_ + ymin) * S + xx_ + xmin, z[ok], col[ok], np.full(len(yy_), alpha), np.full(len(yy_), gid)))
    # transparent pass (order independent): opaque z-buffer is final, so keep only fragments in front of it (done above, but
    # opaque meshes listed AFTER a transparent one may have raised zb since: re-test), sort per pixel far->near, blend in rank order.
    if frags:
        pix = np.concatenate([f[0] for f in frags]); zz = np.concatenate([f[1] for f in frags])
        cc = np.concatenate([f[2] for f in frags]); aa = np.concatenate([f[3] for f in frags]); gg = np.concatenate([f[4] for f in frags])
        keep = zz > zb.reshape(-1)[pix]; pix, zz, cc, aa, gg = pix[keep], zz[keep], cc[keep], aa[keep], gg[keep]
        if tmode == "union" and len(pix):   # per material keep only the NEAREST fragment of each pixel: self-overlap of one
            key = gg * (S * H) + pix        # translucent object (cone + blobs + tongues) must not double-blend
            o = np.lexsort((zz, key)); key, pix, zz, cc, aa = key[o], pix[o], zz[o], cc[o], aa[o]
            last = np.r_[key[1:] != key[:-1], True]; pix, zz, cc, aa = pix[last], zz[last], cc[last], aa[last]
        o = np.lexsort((zz, pix)); pix, zz, cc, aa = pix[o], zz[o], cc[o], aa[o]       # by pixel, then z ascending (far first)
        first = np.r_[True, pix[1:] != pix[:-1]]; start = np.maximum.accumulate(np.where(first, np.arange(len(pix)), 0))
        rank = np.arange(len(pix)) - start; flat = img.reshape(-1, 3)
        for k in range(rank.max() + 1):
            s_ = rank == k; p_ = pix[s_]; al = aa[s_][:, None]
            if tgamma == 1.0: flat[p_] = flat[p_] * (1 - al) + cc[s_] * al
            else:                                   # blend in linear light (gamma-correct): translucent bright things keep their brightness
                lin = ((flat[p_] / 255) ** tgamma) * (1 - al) + ((cc[s_] / 255) ** tgamma) * al; flat[p_] = 255 * lin ** (1 / tgamma)
        if mask_out is not None:                 # coverage of the transparent layer(s), box-filtered to output size
            mk = np.zeros(S * H); mk[pix] = 1; mask_out.append(mk.reshape(size, ss, size, ss).mean((1, 3)))
    elif mask_out is not None: mask_out.append(np.zeros((size, size)))
    img = img.reshape(size, ss, size, ss, 3).mean((1, 3))      # supersample -> antialias
    return img.astype(np.uint8)

def posed_meshes(joints, W):
    out = []
    for ji, (n, _) in enumerate(joints):
        for m, mat, flat in n.parts:
            v = m.v @ W[ji][:3, :3].T + W[ji][:3, 3]
            wm = G.Mesh(v, m.f, m.uv)
            out.append((wm, mat, G.flat_normals(wm) if flat else G.smooth_normals(wm)))
    return out

def make_gif(root, ch, path, size=420, nframes=48, checker=0):
    """Render the idle loop to a looping GIF (shared 256-colour palette, no dither)."""
    spec = ch.SPEC; T_LOOP = spec.get("loop_seconds", 2.4); views = spec.get("gif_views", ((14, 35), (14, 105)))
    joints = flatten(root); base = [(n.rot, n.pos.copy()) for n, _ in joints]
    apply_pose(joints, base, 0.0, ch)
    allv = np.vstack([m.v for m, *_ in posed_meshes(joints, world_mats(joints))])
    ctr = (allv.max(0) + allv.min(0)) / 2; ctr[0] = 0; height = allv.max(0)[1] - allv.min(0)[1]
    allp = np.vstack([m.v for m, *_ in posed_meshes(joints, world_mats(joints))])
    scale = G.fit_scale(allp, ctr, views, size, 0.47); shadow = spec.get("shadow_radius", 0.33 * height)
    frames = []
    for i in range(nframes):
        G.set_materials(spec["materials"]); apply_pose(joints, base, i * T_LOOP / nframes, ch)     # materials re-registered: per-frame opacity of the last frame is forgotten
        wm = posed_meshes(joints, world_mats(joints))
        frames.append(Image.fromarray(np.hstack([render_view(wm, el, az, size, ctr, scale, shadow=shadow, checker=checker) for el, az in views])))
    sample = Image.new("RGB", (frames[0].width, frames[0].height * 4))
    for k, fi in enumerate((0, nframes // 4, nframes // 2, 3 * nframes // 4)): sample.paste(frames[fi], (0, k * frames[0].height))
    pal = sample.quantize(colors=256, method=Image.Quantize.MEDIANCUT)
    q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    q[0].save(path, save_all=True, append_images=q[1:], duration=int(1000 * T_LOOP / nframes), loop=0, disposal=1, optimize=False)
    return nframes, frames[0].size
