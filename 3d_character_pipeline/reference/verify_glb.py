#!/usr/bin/env python3
"""verify_glb.py <character.py> <OUT> - re-skin the exported rigged GLB independently and compare with the generator's own posed
meshes, for EVERY animation in the file (Idle + the character's CLIPS). Catches export bugs the generator can't see. Character-agnostic."""
import json, struct, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model_lib as G, rig_lib as R
from PIL import Image

def read_glb(path):
    d = open(path, 'rb').read(); n = struct.unpack('<I', d[12:16])[0]
    return json.loads(d[20:20+n]), d[28+n:]

def main(chpath, OUT, clips=None):
    ch = G.load_character(chpath, clips); name = ch.SPEC["name"]
    j, blob = read_glb(os.path.join(OUT, f'{name}_rigged.glb'))
    def acc(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]
        ct = {5126: '<f4', 5125: '<u4', 5121: 'u1'}[a['componentType']]; nc = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[a['type']]
        return np.frombuffer(blob, ct, a['count']*nc, v['byteOffset']).reshape(a['count'], nc).astype(float)
    def q2m(q):
        x, y, z, w = q; return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
    nodes = j['nodes']; sk = j['skins'][0]; J = sk['joints']; ibm = acc(sk['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
    parent = {c: i for i, nd in enumerate(nodes) for c in nd.get('children', [])}
    clips = {c['name']: c for c in R.get_clips(ch)}
    def sample(t, anim, times):
        loc = {i: (np.array(nd.get('rotation', [0, 0, 0, 1]), float), np.array(nd.get('translation', [0, 0, 0]), float), np.array(nd.get('scale', [1, 1, 1]), float)) for i, nd in enumerate(nodes)}
        k = min(max(int(np.searchsorted(times, t + 1e-9, side='right')) - 1, 0), len(times)-2); f = (t-times[k])/(times[k+1]-times[k])
        for chn in anim['channels']:
            if 'node' not in chn['target']: continue          # material (KHR_animation_pointer) channels are checked separately
            s = anim['samplers'][chn['sampler']]; o = acc(s['output']); tg = chn['target']; v = o[k]*(1-f)+o[k+1]*f
            if tg['path'] == 'rotation': v /= np.linalg.norm(v); loc[tg['node']] = (v,) + loc[tg['node']][1:]
            elif tg['path'] == 'translation': l = loc[tg['node']]; loc[tg['node']] = (l[0], v, l[2])
            else: l = loc[tg['node']]; loc[tg['node']] = (l[0], l[1], v)
        W = {}
        def w(i):
            if i in W: return W[i]
            M = np.eye(4); M[:3, :3] = q2m(loc[i][0]) * loc[i][2][None, :]; M[:3, 3] = loc[i][1]
            W[i] = (w(parent[i]) @ M) if i in parent else M; return W[i]
        return [w(i) for i in J]
    def skinned(t, anim, times):
        Wj = sample(t, anim, times); out = []
        for p in j['meshes'][0]['primitives']:
            a = p['attributes']; P = acc(a['POSITION']); JT = acc(a['JOINTS_0'])[:, 0].astype(int); WT = acc(a['WEIGHTS_0'])[:, 0]
            M = np.array([Wj[i] @ ibm[i] for i in range(len(J))]); Ph = np.c_[P, np.ones(len(P))]
            out.append(np.einsum('nij,nj->ni', M[JT], Ph)[:, :3]*WT[:, None])
        return np.vstack(out)
    root = ch.build(); jt = R.flatten(root); base = [(x.rot, x.pos.copy()) for x, _ in jt]; mat_order = list(G.MATS)
    def ref_sorted(t, fn):   # same primitive ordering as the writer: by material, then joint DFS order
        G.set_materials(ch.SPEC['materials']); fn(jt, base, t, ch); W = R.world_mats(jt); per = {m: [] for m in mat_order}
        for ji, (nd, _) in enumerate(jt):
            for m, mat, fl in nd.parts: per[mat].append(m.v @ W[ji][:3, :3].T + W[ji][:3, 3])
        return np.vstack([v for m in mat_order for v in per[m]])
    sc_path = os.path.join(OUT, f'{name}_rigged_opacity.json'); sidecar = json.load(open(sc_path)) if os.path.exists(sc_path) else {}
    ok = True; names_in_file = [a['name'] for a in j['animations']]
    for want in clips:
        if want not in names_in_file: print(f"clip '{want}' is declared by the character but MISSING from the file"); ok = False
    for anim in j['animations']:
        nm = anim['name']; clip = clips.get(nm)
        if clip is None: print(f"animation '{nm}' is in the file but the character declares no such clip (not verified)"); ok = False; continue
        times = acc(anim['samplers'][0]['input'])[:, 0]; fn = clip['fn']; ex = anim.get('extras', {}); nk = len(times)
        print(f"-- animation '{nm}': {nk} keys, {times.max():.3f} s, {len(anim['channels'])} channels, extras {ex}")
        # Sample ON key times: between keys the file is a linear interpolation of the keys, which differs from the generator's
        # continuous pose by (fast motion x long lever) and is NOT an export error. Never assume 30 fps: times come from the file.
        ks = sorted({0, round(0.25*(nk-1)), round(0.625*(nk-1)), round(0.875*(nk-1)), nk-1})
        for kk in ks:
            t = float(times[kk]); tg = 0.0 if (nm == 'Idle' and t >= clip['T'] - 1e-6) else t     # the periodic idle closes by wrapping T to 0
            err = np.abs(skinned(t, anim, times) - ref_sorted(tg, fn)).max(); ok &= err < 1e-5
            print(f"   key {kk} (t={t:.3f}): max |GLB skinning - generator pose| = {err:.2e} m")
        mnames = [m['name'] for m in j['materials']]
        for chn in anim['channels']:                          # opacity / colour channels: compare the file's baseColorFactor with the generator's material at the same key times
            ptr = chn['target'].get('extensions', {}).get('KHR_animation_pointer', {}).get('pointer')
            if not ptr: continue
            mi = int(ptr.split('/')[2]); out = acc(anim['samplers'][chn['sampler']]['output']); worst_a = 0.0
            for kk in ks:
                t = float(times[kk]); tg = 0.0 if (nm == 'Idle' and t >= clip['T'] - 1e-6) else t
                G.set_materials(ch.SPEC['materials']); fn(jt, base, tg, ch); worst_a = max(worst_a, float(np.abs(np.array(G.MATS[mnames[mi]][0]) - out[kk]).max()))
            ok &= worst_a < 1e-5; print(f"   material '{mnames[mi]}' opacity channel: file vs generator max |rgba diff| = {worst_a:.2e} at {len(ks)} key times, alpha range {out[:, 3].min():.2f}..{out[:, 3].max():.2f}")
        for mname, curve in sidecar.get(nm, {}).items():     # opacity sidecar (<name>_opacity.json): compare with the generator at the same key times
            worst_a = 0.0
            for kk in ks:
                t = float(times[kk]); tg = 0.0 if (nm == 'Idle' and t >= clip['T'] - 1e-6) else t
                G.set_materials(ch.SPEC['materials']); fn(jt, base, tg, ch); worst_a = max(worst_a, abs(G.MATS[mname][0][3] - curve['alpha'][kk]))
            ok &= worst_a < 1e-5 and len(curve['alpha']) == nk; print(f"   material '{mname}' opacity (sidecar json): max |alpha diff| = {worst_a:.2e} at {len(ks)} key times, alpha range {min(curve['alpha']):.2f}..{max(curve['alpha']):.2f}")
        tm = float((times[nk//3] + times[nk//3 + 1]) / 2); em = np.abs(skinned(tm, anim, times) - ref_sorted(tm, fn)).max()
        print(f"   between keys (t={tm:.3f}): {em:.2e} m  [informational: linear interpolation of the keys; grows with lever length x speed; not gated]")
        fl = all(np.allclose(acc(sm['output'])[0], acc(sm['output'])[-1], atol=1e-5) for sm in anim['samplers'])
        if ex.get('loop', True): ok &= fl; print("   loop seam: first==last keys:", fl)
        else: print("   one-shot clip: first==last keys:", fl)
    print("joints", len(J), "animations", names_in_file)
    import glob
    for gp in sorted(glob.glob(os.path.join(OUT, '*.gif'))):          # every GIF in OUT (the idle GIF and any panel GIF): structure only, not content
        g = Image.open(gp); print(f"GIF {os.path.basename(gp)}: frames {g.n_frames} size {g.size} loop {g.info.get('loop')} ms/frame {g.info.get('duration')}  [structure only: look at it too]")
    print("VERIFY", "PASS" if ok else "FAIL"); return ok

if __name__ == "__main__":
    if len(sys.argv) < 3: sys.exit("usage: verify_glb.py <character.py> <OUT> [clips_file.py]   (clips_file: a file that defines CLIPS, if the character file does not)")
    sys.exit(0 if main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None) else 1)
