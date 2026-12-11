#!/usr/bin/env python3
"""model_lib.py - character-agnostic modelling toolkit (no character is named in this file).

Units: metres, Y-up, character faces +Z (glTF). Each body part is a glTF node pivoted at its
joint, so the hierarchy is both the model and the skeleton. Only numpy is required.

What is here:   primitives (ellipsoid, frustum, cone, box), T(), Node, settle(), euler/quaternion
                helpers, write_glb / write_obj, a 3-view preview renderer.
What is NOT:    anything about a particular creature. Character facts live in the character file's
                SPEC dict (see characters/_template.py). Every function can be used on its own.
"""
import json, struct, zlib, math
import numpy as np

# ------------------------------------------------------------------ materials
# name -> (rgba, roughness, metallic). A character file registers its own with set_materials().
MATS = {"default": ((0.7, 0.7, 0.7, 1), 0.8, 0.0)}

def mat_alpha(name):
    """Opacity (0..1) of a material = 4th component of its rgba. < 1 means 'transparent' (render_view blends it; glTF gets alphaMode BLEND)."""
    c = MATS[name][0]; return float(c[3]) if len(c) > 3 else 1.0

_BASE_MATS = {}
def set_materials(d):
    """Register the character's materials {name: ((r,g,b,a), roughness, metallic)}. Also forgets any per-frame set_alpha() of the previous frame."""
    MATS.clear(); MATS.update(d); _BASE_MATS.clear(); _BASE_MATS.update(d)

def set_alpha(name, a):
    """Opacity of material `name` for the CURRENT frame = its authored alpha x a (a in 0..1; 0 = invisible). A clip calls this every frame (clip_lib.set_alpha);
    clip_lib.Poser and the exporter re-register the authored materials before each frame, so a frame that does not call it is back to normal."""
    (r, g, b, a0), rough, met = _BASE_MATS[name]; MATS[name] = ((r, g, b, a0 * min(1.0, max(0.0, float(a)))), rough, met)

# ------------------------------------------------------------------ geometry
# ------------------------------------------------------------------ geometry
class Mesh:
    def __init__(self, v, f, uv=None):
        self.v = np.asarray(v, float); self.f = np.asarray(f, int)
        self.uv = np.zeros((len(self.v), 2)) if uv is None else np.asarray(uv, float)

def grid_faces(nu, nv):
    f = []
    for j in range(nv):
        for i in range(nu):
            a = j * (nu + 1) + i; b = a + 1; c = a + nu + 1; d = c + 1
            f += [[a, c, b], [b, c, d]]
    return f

def ellipsoid(rx, ry, rz, nu=12, nv=8):
    vs, uvs = [], []
    for j in range(nv + 1):
        th = math.pi * j / nv
        for i in range(nu + 1):
            ph = 2 * math.pi * i / nu
            vs.append([rx * math.sin(th) * math.sin(ph), ry * math.cos(th), rz * math.sin(th) * math.cos(ph)])
            uvs.append([i / nu, 1 - j / nv])
    return Mesh(vs, grid_faces(nu, nv), uvs)

def frustum(r0, r1, h, nu=10, cap0=True, cap1=True, sx=1.0, sz=1.0):
    """Tapered cylinder along +Y, base at y=0 (radius r0) to top y=h (radius r1)."""
    vs, uvs = [], []
    for j in range(2):
        r = r0 if j == 0 else r1
        for i in range(nu + 1):
            a = 2 * math.pi * i / nu
            vs.append([r * sx * math.sin(a), j * h, r * sz * math.cos(a)]); uvs.append([i / nu, j])
    f = grid_faces(nu, 1)
    f = [[t[0], t[2], t[1]] for t in f]  # outward winding
    m = Mesh(vs, f, uvs)
    for cap, y, r in ((cap0, 0, r0), (cap1, h, r1)):
        if not cap or r == 0: continue
        c = len(m.v)
        m.v = np.vstack([m.v, [[0, y, 0]] + [[r * sx * math.sin(2 * math.pi * i / nu), y, r * sz * math.cos(2 * math.pi * i / nu)] for i in range(nu)]])
        m.uv = np.vstack([m.uv, [[.5, .5]] + [[.5 + .5 * math.sin(2 * math.pi * i / nu), .5 + .5 * math.cos(2 * math.pi * i / nu)] for i in range(nu)]])
        for i in range(nu):
            a, b = c + 1 + i, c + 1 + (i + 1) % nu
            m.f = np.vstack([m.f, [c, b, a] if y == 0 else [c, a, b]])
    return m

def cone(r, h, nu=8, sx=1.0, sz=1.0):
    return frustum(r, 0.0, h, nu, cap0=True, cap1=False, sx=sx, sz=sz)

def box(sx, sy, sz):
    x, y, z = sx / 2, sy / 2, sz / 2
    P = np.array([[-x,-y,-z],[x,-y,-z],[x,y,-z],[-x,y,-z],[-x,-y,z],[x,-y,z],[x,y,z],[-x,y,z]])
    quads = [(4,5,6,7),(1,0,3,2),(5,1,2,6),(0,4,7,3),(7,6,2,3),(0,1,5,4)]
    v, f, uv = [], [], []
    for q in quads:
        b = len(v); v += [P[i] for i in q]; uv += [[0,0],[1,0],[1,1],[0,1]]
        f += [[b, b+1, b+2], [b, b+2, b+3]]
    return Mesh(v, f, uv)

def rot(rx=0, ry=0, rz=0):
    """Euler XYZ (degrees) -> 3x3 matrix, applied Z then Y then X."""
    a, b, c = map(math.radians, (rx, ry, rz))
    X = np.array([[1,0,0],[0,math.cos(a),-math.sin(a)],[0,math.sin(a),math.cos(a)]])
    Y = np.array([[math.cos(b),0,math.sin(b)],[0,1,0],[-math.sin(b),0,math.cos(b)]])
    Z = np.array([[math.cos(c),-math.sin(c),0],[math.sin(c),math.cos(c),0],[0,0,1]])
    return X @ Y @ Z

def T(m, pos=(0,0,0), r=(0,0,0), s=(1,1,1)):
    R = rot(*r)
    return Mesh((m.v * np.array(s)) @ R.T + np.array(pos), m.f.copy(), m.uv)

def smooth_normals(m):
    tri = m.v[m.f]
    fn = np.cross(tri[:,1]-tri[:,0], tri[:,2]-tri[:,0])
    acc = {}
    key = lambda p: tuple(np.round(p, 5))
    for n, f in zip(fn, m.f):
        for i in f: acc[key(m.v[i])] = acc.get(key(m.v[i]), 0) + n
    N = np.array([acc[key(p)] for p in m.v])
    L = np.linalg.norm(N, axis=1, keepdims=True)
    bad = (L[:, 0] < 1e-12)                      # degenerate vertices (cancelling or zero-area faces, e.g. a tube's point tip) get an outward direction, never a zero normal (glTF requires unit normals)
    if bad.any():
        out = m.v[bad] - m.v.mean(0); lo = np.linalg.norm(out, axis=1, keepdims=True)
        out = np.where(lo > 1e-12, out / np.where(lo > 1e-12, lo, 1), np.array([0.0, 1.0, 0.0])); N[bad] = out; L[bad] = 1
    return N / L

def flat_normals(m):
    tri = m.v[m.f]
    fn = np.cross(tri[:,1]-tri[:,0], tri[:,2]-tri[:,0])
    N = np.zeros_like(m.v)
    for n, f in zip(fn, m.f): N[f] += n
    L = np.linalg.norm(N, axis=1, keepdims=True)
    bad = (L[:, 0] < 1e-12)                      # zero-area faces / cancelling: outward fallback, never a zero normal
    if bad.any():
        out = m.v[bad] - m.v.mean(0); lo = np.linalg.norm(out, axis=1, keepdims=True)
        N[bad] = np.where(lo > 1e-12, out / np.where(lo > 1e-12, lo, 1), np.array([0.0, 1.0, 0.0])); L[bad] = 1
    return N / L

class Node:
    """A joint with optional mesh parts and child joints. parts: (Mesh, material_name, flat_shaded?)"""
    def __init__(self, name, pos=(0,0,0), rot_deg=(0,0,0)):
        self.name, self.pos, self.rot = name, np.array(pos, float), rot_deg
        self.scale = np.ones(3)      # joint scale (x,y,z), applied before rotation: local = T R S. Every pose function resets it to rest_scale.
        self._rest = np.ones(3)
        self.parts, self.kids = [], []
    @property
    def rest_scale(self): return self._rest
    @rest_scale.setter
    def rest_scale(self, v):
        """scale when no clip sets it (also applied now, so the static model/preview/OBJ show it). A part hidden unless a clip shows it (flame, ink): 1e-3 (not 0)"""
        self._rest = np.asarray(v, float).copy(); self.scale = self._rest.copy()
    def add(self, mesh, mat, flat=False): self.parts.append((mesh, mat, flat)); return self
    def child(self, n): self.kids.append(n); return n

def euler_from_matrix(R):
    """Inverse of rot(): R = Rx(a) Ry(b) Rz(c), degrees."""
    b = math.asin(max(-1, min(1, R[0, 2])))
    a = math.atan2(-R[1, 2], R[2, 2]); c = math.atan2(-R[0, 1], R[0, 0])
    return tuple(math.degrees(x) for x in (a, b, c))

def _walk(root):
    out = {}
    def rec(n, P):
        W = P @ trs(n); out[n.name] = (n, W)
        for k in n.kids: rec(k, W)
    rec(root, np.eye(4)); return out

def settle(root, spec):
    """Make the bind pose physically sensible. Driven by spec; nothing here knows a creature.
      spec["pelvis"]   joint that carries the whole body (gets lowered/raised so the feet touch y=0)
      spec["contacts"] list of {"chain": (hip, mid, end)}: ground-contact legs. The FIRST is the
                       reference. For every other one the `mid` joint's x-rotation is solved (secant)
                       so its `end` joint sits at the same height as the reference's. Then every `end`
                       joint is oriented so its sole is flat, yawed outward by spec["toe_out_deg"].
      spec["hooks"]["settle"]  optional function(root, spec) that replaces all of this.
    With no contacts only the grounding step runs. Raises RuntimeError (never silently diverges)."""
    hook = spec.get("hooks", {}).get("settle")
    if hook: return hook(root, spec)
    by = {k: v[0] for k, v in _walk(root).items()}
    cs = [tuple(c["chain"]) for c in spec.get("contacts", [])]
    max_delta = spec.get("level_max_delta_deg", 60)
    if len(cs) >= 2:
        ref_end = cs[0][2]
        for hip, mid, end in cs[1:]:
            kn = by[mid]; authored = kn.rot[0]
            def err():
                w = _walk(root); return w[end][1][1, 3] - w[ref_end][1][1, 3]
            k0, k1 = authored, authored + 5
            kn.rot = (k0,) + tuple(kn.rot[1:]); e0 = err(); kn.rot = (k1,) + tuple(kn.rot[1:]); e1 = err()
            for _ in range(12):
                if abs(e1) < 1e-6 or e1 == e0: break
                k2 = k1 - e1 * (k1 - k0) / (e1 - e0); k0, e0 = k1, e1; k1 = k2
                kn.rot = (k1,) + tuple(kn.rot[1:]); e1 = err()
            if abs(e1) > 1e-4 or abs(kn.rot[0] - authored) > max_delta:
                raise RuntimeError(
                    f"settle(): could not level contact '{end}' with '{ref_end}' by bending '{mid}' "
                    f"(authored {authored:.1f} deg, solver reached {kn.rot[0]:.1f} deg, height error {e1*1000:.1f} mm). "
                    f"The authored stance asks for a height difference this joint cannot make. Reduce the front/back "
                    f"stagger or the hip/thigh pitch difference, or give spec['hooks']['settle'] your own solver.")
    # soles flat: end-joint world rotation = pure yaw (toes turned out); sign from which side of the body it is on
    w = _walk(root)
    for hip, mid, end in cs:
        side = spec.get("toe_out_sign", {}).get(end)
        if side is None: side = 1 if w[end][1][0, 3] >= 0 else -1
        Rp = w[mid][1][:3, :3]
        by[end].rot = euler_from_matrix(Rp.T @ rot(0, side * spec.get("toe_out_deg", 12), 0))
    # ground: lowest vertex of any part -> y = 0, by moving the pelvis
    lo = min((m.v @ W[:3, :3].T + W[:3, 3])[:, 1].min() for n, W in _walk(root).values() for m, *_ in n.parts)
    by[spec["pelvis"]].pos = by[spec["pelvis"]].pos - np.array([0, lo, 0])

# ------------------------------------------------------------------ flatten / write
# ------------------------------------------------------------------ flatten for OBJ/preview
def trs(node):
    R = rot(*node.rot) * np.asarray(node.scale, float)[None, :]; M = np.eye(4); M[:3, :3] = R; M[:3, 3] = node.pos   # R @ diag(scale)
    return M

def world_meshes(node, parent=np.eye(4), out=None):
    out = [] if out is None else out
    W = parent @ trs(node)
    for m, mat, flat in node.parts:
        v = m.v @ W[:3, :3].T + W[:3, 3]
        mm = Mesh(v, m.f, m.uv)
        out.append((mm, mat, flat, flat_normals(mm) if flat else smooth_normals(mm)))
    for k in node.kids: world_meshes(k, W, out)
    return out
# ------------------------------------------------------------------ GLB writer
def quat_from_euler(r):
    R = rot(*r)
    t = np.trace(R)
    if t > 0:
        s = math.sqrt(t + 1) * 2; q = [(R[2,1]-R[1,2])/s, (R[0,2]-R[2,0])/s, (R[1,0]-R[0,1])/s, 0.25*s]
    elif R[0,0] > R[1,1] and R[0,0] > R[2,2]:
        s = math.sqrt(1 + R[0,0] - R[1,1] - R[2,2]) * 2; q = [0.25*s, (R[0,1]+R[1,0])/s, (R[0,2]+R[2,0])/s, (R[2,1]-R[1,2])/s]
    elif R[1,1] > R[2,2]:
        s = math.sqrt(1 + R[1,1] - R[0,0] - R[2,2]) * 2; q = [(R[0,1]+R[1,0])/s, 0.25*s, (R[1,2]+R[2,1])/s, (R[0,2]-R[2,0])/s]
    else:
        s = math.sqrt(1 + R[2,2] - R[0,0] - R[1,1]) * 2; q = [(R[0,2]+R[2,0])/s, (R[1,2]+R[2,1])/s, 0.25*s, (R[1,0]-R[0,1])/s]
    q = np.array(q); return (q / np.linalg.norm(q)).tolist()

def write_glb(root, path, name="character"):
    names = list(MATS)
    materials = [{"name": n, "pbrMetallicRoughness": {"baseColorFactor": list(MATS[n][0]), "roughnessFactor": MATS[n][1], "metallicFactor": MATS[n][2]}, "doubleSided": False, **({"alphaMode": "BLEND"} if MATS[n][0][3] < 1 else {})} for n in names]
    blob = bytearray(); views, accs, nodes, meshes = [], [], [], []

    def add_view(arr, target=None):
        while len(blob) % 4: blob.append(0)
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": arr.nbytes, **({"target": target} if target else {})})
        blob.extend(arr.tobytes()); return len(views) - 1

    def add_acc(arr, ctype, atype, target=None, minmax=False):
        bv = add_view(arr, target)
        a = {"bufferView": bv, "componentType": ctype, "count": len(arr), "type": atype}
        if minmax: a["min"] = arr.min(0).tolist(); a["max"] = arr.max(0).tolist()
        accs.append(a); return len(accs) - 1

    def walk(node):
        idx = len(nodes); nodes.append(None)
        d = {"name": node.name}
        if np.any(node.pos): d["translation"] = node.pos.tolist()
        if any(node.rot): d["rotation"] = quat_from_euler(node.rot)
        if node.parts:
            prims = []
            for mat in names:
                parts = [(m, fl) for m, mt, fl in node.parts if mt == mat]
                if not parts: continue
                V, N, UV, F = [], [], [], []
                for m, fl in parts:
                    n = flat_normals(m) if fl else smooth_normals(m)
                    F.append(m.f + sum(len(x) for x in V)); V.append(m.v); N.append(n); UV.append(m.uv)
                V = np.vstack(V).astype("<f4"); N = np.vstack(N).astype("<f4"); UV = np.vstack(UV).astype("<f4"); F = np.vstack(F).astype("<u4").reshape(-1)
                prims.append({"attributes": {"POSITION": add_acc(V, 5126, "VEC3", 34962, True),
                                             "NORMAL": add_acc(N, 5126, "VEC3", 34962),
                                             "TEXCOORD_0": add_acc(UV, 5126, "VEC2", 34962)},
                              "indices": add_acc(F, 5125, "SCALAR", 34963), "material": names.index(mat), "mode": 4})
            meshes.append({"name": node.name + "_mesh", "primitives": prims}); d["mesh"] = len(meshes) - 1
        kids = [walk(k) for k in node.kids]
        if kids: d["children"] = kids
        nodes[idx] = d; return idx

    r = walk(root)
    gltf = {"asset": {"version": "2.0", "generator": "procedural-" + name}, "scene": 0, "scenes": [{"name": name, "nodes": [r]}],
            "nodes": nodes, "meshes": meshes, "materials": materials, "accessors": accs, "bufferViews": views,
            "buffers": [{"byteLength": len(blob)}]}
    js = json.dumps(gltf, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    while len(blob) % 4: blob.append(0)
    total = 12 + 8 + len(js) + 8 + len(blob)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, total))
        f.write(struct.pack("<II", len(js), 0x4E4F534A)); f.write(js)
        f.write(struct.pack("<II", len(blob), 0x004E4942)); f.write(bytes(blob))

def write_obj(wm, path, name="character"):
    with open(path, "w") as f, open(path.replace(".obj", ".mtl"), "w") as g:
        f.write(f"mtllib {name}.mtl\n")
        for n, (c, *_ ) in MATS.items(): g.write(f"newmtl {n}\nKd {c[0]} {c[1]} {c[2]}\nKa 0 0 0\nKs 0.1 0.1 0.1\nd {c[3]}\n\n")
        off = 1; k = 0
        for m, mat, fl, N in wm:
            f.write(f"o part{k}\nusemtl {mat}\n"); k += 1
            for v in m.v: f.write("v %.5f %.5f %.5f\n" % tuple(v))
            for u in m.uv: f.write("vt %.5f %.5f\n" % tuple(u))
            for n in N: f.write("vn %.4f %.4f %.4f\n" % tuple(n))
            for t in m.f + off: f.write("f %d/%d/%d %d/%d/%d %d/%d/%d\n" % (t[0],t[0],t[0],t[1],t[1],t[1],t[2],t[2],t[2]))
            off += len(m.v)

# ------------------------------------------------------------------ preview renderer
def fit_scale(allv, ctr, views, size, margin=0.46):
    """Pixels per metre so that `allv` (N,3 world points), centred on ctr, fits inside `size` px in EVERY view (el, az):
    uses the true projected half-extents (x and y), so long or wide creatures are not cropped (a height-only fit cropped
    a 4 m tail)."""
    best = 1e9
    for el, az in views:
        ca, sa, ce, se = math.cos(math.radians(az)), math.sin(math.radians(az)), math.cos(math.radians(el)), math.sin(math.radians(el))
        Ry = np.array([[ca, 0, sa], [0, 1, 0], [-sa, 0, ca]]); Rx = np.array([[1, 0, 0], [0, ce, -se], [0, se, ce]])
        P = ((allv - ctr) @ Ry.T) @ Rx.T; ext = max(np.abs(P[:, 0]).max(), np.abs(P[:, 1]).max(), 1e-6)
        best = min(best, size * margin / ext)
    return best

def render(wm, path, views=((20, 20), (20, 110), (20, 200)), size=520):
    W = size * len(views); H = size
    img = np.full((H, W, 3), (38, 42, 52), np.uint8)
    allv = np.vstack([m.v for m, *_ in wm]); ctr = (allv.max(0) + allv.min(0)) / 2; scale = fit_scale(allv, ctr, views, size, 0.46)
    for vi, (el, az) in enumerate(views):
        ca, sa, ce, se = math.cos(math.radians(az)), math.sin(math.radians(az)), math.cos(math.radians(el)), math.sin(math.radians(el))
        Ry = np.array([[ca, 0, sa], [0, 1, 0], [-sa, 0, ca]]); Rx = np.array([[1, 0, 0], [0, ce, -se], [0, se, ce]])
        zb = np.full((H, size), -1e9); ox = vi * size
        light = np.array([0.4, 0.7, 0.6]); light /= np.linalg.norm(light)
        for m, mat, fl, N in wm:
            P = ((m.v - ctr) @ Ry.T) @ Rx.T; Nn = (N @ Ry.T) @ Rx.T
            sx = P[:, 0] * scale + size / 2; sy = H / 2 - P[:, 1] * scale; sz = P[:, 2]
            base = np.array(MATS[mat][0][:3]);
            for t in m.f:
                a, b, c = t
                x0, x1, x2 = sx[a], sx[b], sx[c]; y0, y1, y2 = sy[a], sy[b], sy[c]
                area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
                if area >= 0: continue          # back-face cull (screen-space CW)
                xmin = max(int(min(x0, x1, x2)), 0); xmax = min(int(max(x0, x1, x2)) + 1, size - 1)
                ymin = max(int(min(y0, y1, y2)), 0); ymax = min(int(max(y0, y1, y2)) + 1, H - 1)
                if xmin > xmax or ymin > ymax: continue
                X, Y = np.meshgrid(np.arange(xmin, xmax + 1) + .5, np.arange(ymin, ymax + 1) + .5)
                w0 = ((x1 - X) * (y2 - Y) - (x2 - X) * (y1 - Y)) / area
                w1 = ((x2 - X) * (y0 - Y) - (x0 - X) * (y2 - Y)) / area
                w2 = 1 - w0 - w1
                inside = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
                if not inside.any(): continue
                z = w0 * sz[a] + w1 * sz[b] + w2 * sz[c]
                sub = zb[ymin:ymax + 1, xmin:xmax + 1]; ok = inside & (z > sub)
                if not ok.any(): continue
                n = w0[..., None] * Nn[a] + w1[..., None] * Nn[b] + w2[..., None] * Nn[c]
                n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9
                lam = np.clip(n @ light, 0, 1) * 0.75 + 0.30 + 0.12 * np.clip(n[..., 1], 0, 1)
                col = np.clip(base * lam[..., None], 0, 1) * 255
                sub[ok] = z[ok]; region = img[ymin:ymax + 1, ox + xmin:ox + xmax + 1]; region[ok] = col[ok].astype(np.uint8)
    # PNG
    raw = b"".join(b"\x00" + img[y].tobytes() for y in range(H))
    def chunk(t, d): c = struct.pack(">I", len(d)) + t + d; return c + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


# ------------------------------------------------------------------ character loader
def load_character(path, clips=None):
    """Import a character file (build(), pose(t), SPEC) and register its materials. Returns the module.
    clips: optional path of a clip file that defines CLIPS (e.g. clips/goblin_attack.py); it is attached as module.CLIPS."""
    import importlib.util, os, sys
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path: sys.path.insert(0, here)
    sp = importlib.util.spec_from_file_location("character_" + os.path.splitext(os.path.basename(path))[0], path)
    mod = importlib.util.module_from_spec(sp); sp.loader.exec_module(mod)
    for need in ("build", "SPEC"):
        if not hasattr(mod, need): raise AttributeError(f"{path} must define {need} (see characters/_template.py)")
    if not hasattr(mod, "pose"):
        if mod.SPEC.get("hooks", {}).get("apply_pose"): mod.pose = lambda t: ({}, (0, 0, 0))     # the hook replaces it
        else: raise AttributeError(f"{path} must define pose(t) (or SPEC['hooks']['apply_pose'])")
    set_materials(mod.SPEC["materials"])
    if clips:
        cp = importlib.util.spec_from_file_location("clips_" + os.path.splitext(os.path.basename(clips))[0], clips)
        cm = importlib.util.module_from_spec(cp); cp.loader.exec_module(cm); mod.CLIPS = cm.CLIPS
    return mod
