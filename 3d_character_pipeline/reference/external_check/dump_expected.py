"""dump_expected.py <character.py> <OUT_DIR_with_rigged_glb> <dump_dir> [clips_file.py]: the generator's skinned vertex positions at several times, per animation,
in the exact order of the GLB primitives (by material, then joint DFS) -> .bin (float32) + meta.json, for compare_three.js"""
import sys, os, json, numpy as np
sys.path.insert(0, os.environ.get("PIPELINE_REFERENCE", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))   # set PIPELINE_REFERENCE=<the reference/ folder your character imports> if you copied it
import model_lib as G, rig_lib as R
chp, outd, dump = sys.argv[1:4]; os.makedirs(dump, exist_ok=True)
ch = G.load_character(chp, sys.argv[4] if len(sys.argv) > 4 else None); root = ch.build(); jt = R.flatten(root); base = [(x.rot, x.pos.copy()) for x, _ in jt]; mat_order = list(G.MATS)
meta = {"name": ch.SPEC["name"], "anims": {}}
def ref(t, fn):
    fn(jt, base, t, ch); W = R.world_mats(jt); per = {m: [] for m in mat_order}
    for ji, (nd, _) in enumerate(jt):
        for m, mat, fl in nd.parts: per[mat].append(m.v @ W[ji][:3, :3].T + W[ji][:3, 3])
    return np.vstack([v for m in mat_order for v in per[m]]).astype("<f4")
for c in R.get_clips(ch):
    T, fps = c["T"], c["fps"]; nk = int(round(T * fps)) + 1; ks = sorted({0, nk // 4, nk // 2, (3 * nk) // 4, nk - 2})
    meta["anims"][c["name"]] = []
    for k in ks:
        t = k / fps; arr = ref(t, c["fn"]); fn_ = f"{c['name']}_{k}.bin"; arr.tofile(os.path.join(dump, fn_)); meta["anims"][c["name"]].append({"t": t, "file": fn_, "n": len(arr)})
json.dump(meta, open(os.path.join(dump, "meta.json"), "w"))
print("dumped", {k: len(v) for k, v in meta["anims"].items()})
