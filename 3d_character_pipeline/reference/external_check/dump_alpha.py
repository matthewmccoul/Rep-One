import sys, json; import os; sys.path.insert(0, os.environ.get("PIPELINE_REFERENCE", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))
import model_lib as G, rig_lib as R
chp, clips, out = sys.argv[1], (sys.argv[2] if sys.argv[2] != "-" else None), sys.argv[3]
ch = G.load_character(chp, clips); root = ch.build(); jt = R.flatten(root); base = [(x.rot, x.pos.copy()) for x, _ in jt]
res = {}
for c in R.get_clips(ch):
    nk = int(round(c["T"] * c["fps"])) + 1; ks = sorted({0, nk // 4, nk // 2, (3 * nk) // 4, nk - 2}); res[c["name"]] = []
    for k in ks:
        G.set_materials(ch.SPEC["materials"]); c["fn"](jt, base, k / c["fps"], ch); res[c["name"]].append({"t": k / c["fps"], "mats": {m: list(G.MATS[m][0]) for m in G.MATS}})
json.dump(res, open(out, "w"))
