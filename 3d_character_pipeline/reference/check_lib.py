#!/usr/bin/env python3
"""check_lib.py - character-agnostic stance checks (04_stance.md checks A-J). No character is named here.

Everything is driven by the character's SPEC dict (see characters/_template.py):
  body_volumes   [(joint, centre, radii)]   solid masses appendages must not enter
  limbs          [joint, ...]               joints whose parts are tested against the volumes
  overlap_ok     [(limb_joint, skip_first_n_parts|None, volume_joint|None)]  allowed overlaps
                 (None = all parts / all volumes). e.g. ("Shoulder_L", 1, None): first part of the shoulder is a ball
  contacts       [{"chain": (hip, mid, end)}]  ground contacts; `end` joint's local +Y must be the sole normal
  reach_chains   [(label, (a, b, c))]       check D
  outward_joints [joint, ...]               check B (-Y axis must point away from the body centre line)
  mirror_pairs   [(left, right), ...]       check H (asymmetry)
  report_joints, lean_joints                angle dump / check G
  balance_skip_mats   materials left out of the centre-of-mass estimate
All functions are usable on their own. spec["hooks"]["checks"], if present, is called by run_checks() too.
"""
import math, io, contextlib
import numpy as np
import rig_lib as R


def penetration(joints, W, spec):
    """Check A. Returns {limb_joint: deepest penetration in ~cm}. Empty dict = no penetration."""
    idx = {n.name: i for i, (n, _) in enumerate(joints)}
    ok = spec.get("overlap_ok", [])
    worst = {}
    for vj, c, r in spec.get("body_volumes", []):
        inv = np.linalg.inv(W[idx[vj]])
        for ln in spec.get("limbs", []):
            ji = idx[ln]; n = joints[ji][0]
            for k, (m, mat, fl) in enumerate(n.parts):
                if any(ln == j and (skip is None or k < skip) and (v is None or v == vj) for j, skip, v in ok): continue
                v = m.v @ W[ji][:3, :3].T + W[ji][:3, 3]
                loc = (v @ inv[:3, :3].T + inv[:3, 3] - np.array(c)) / np.array(r)
                q = np.sqrt((loc ** 2).sum(1)); inside = q < 1
                if inside.any():
                    worst[ln] = max(worst.get(ln, 0), float((1 - q[inside]).max() * np.mean(r) * 100))
    return {k: round(v, 1) for k, v in worst.items()}


def report_angles(root, spec):
    for n, _ in R.flatten(root):
        if n.name in spec.get("report_joints", ()):
            print(f"   {n.name:14s} rot(deg) x={n.rot[0]:6.1f} y={n.rot[1]:6.1f} z={n.rot[2]:6.1f}")


def _hull(pts):
    P = sorted(map(tuple, pts)); cr = lambda o, a, b: (a[0]-o[0])*(b[1]-o[1]) - (a[1]-o[1])*(b[0]-o[0])
    lo, up = [], []
    for p in P:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(P):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return np.array(lo[:-1] + up[:-1]), cr


def balance(joints, W, spec):
    """Check J (CRUDE): COM = part centroids weighted by |signed mesh volume|; support polygon = convex hull of
    contact-joint vertices within 2 cm of the ground. Returns (com, margin_m); margin > 0 = COM inside polygon."""
    idx = {n.name: i for i, (n, _) in enumerate(joints)}; M = 0.0; C = np.zeros(3)
    skip = spec.get("balance_skip_mats", ())
    for ji, (n, _) in enumerate(joints):
        for m, mat, fl in n.parts:
            if mat in skip: continue
            t = (m.v @ W[ji][:3, :3].T + W[ji][:3, 3])[m.f]
            vol = abs(np.einsum('ij,ij->i', t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6); M += vol; C += vol * t.mean((0, 1))
    com = C / M; pts = []
    for c in spec.get("contacts", []):
        ji = idx[c["chain"][2]]
        for m, *_ in joints[ji][0].parts:
            v = m.v @ W[ji][:3, :3].T + W[ji][:3, 3]; pts.append(v[v[:, 1] < 0.02][:, [0, 2]])
    hull, cr = _hull(np.vstack(pts))
    marg = min(cr(hull[i], hull[(i + 1) % len(hull)], com[[0, 2]]) / np.linalg.norm(hull[(i + 1) % len(hull)] - hull[i]) for i in range(len(hull)))
    return com, marg


def rest_checks(joints, W, spec):
    """Checks B, D, F, H, J on the rest pose, printed."""
    idx = {n.name: i for i, (n, _) in enumerate(joints)}; pos = lambda nm: W[idx[nm]][:3, 3]
    for label, (a, b, c) in spec.get("reach_chains", []):
        pa, pb, pc = pos(a), pos(b), pos(c)
        print(f"   D reach {label}: {np.linalg.norm(pa-pc) / (np.linalg.norm(pa-pb) + np.linalg.norm(pb-pc)):.3f}")
    for nm in spec.get("outward_joints", []):
        d = W[idx[nm]][:3, :3] @ np.array([0, -1, 0]); side = 1 if W[idx[nm]][0, 3] >= 0 else -1
        print(f"   B {nm} axis world dir {d.round(2)}  outward component {d[0]*side:+.2f}  (negative = points toward the body)")
    for c in spec.get("contacts", []):
        e = c["chain"][2]; n = W[idx[e]][:3, :3] @ np.array([0, 1, 0])
        print(f"   F sole tilt {e}: {math.degrees(math.acos(max(-1, min(1, n[1])))):.1f} deg")
    for l, r in spec.get("mirror_pairs", []):
        a = tuple(float(x) for x in joints[idx[l]][0].rot); b = tuple(float(x) for x in joints[idx[r]][0].rot)
        mirror = all(abs(a[i] - m * b[i]) < 1e-6 for i, m in enumerate((1, -1, -1)))
        print(f"   H {l}/{r}: {tuple(round(x, 1) for x in a)} | {tuple(round(x, 1) for x in b)}  {'MIRROR-IDENTICAL' if mirror else 'differs'}")
    if spec.get("contacts"):
        com, marg = balance(joints, W, spec)
        print(f"   J balance (crude): COM (x,z) = ({com[0]:.3f}, {com[2]:.3f}); margin inside support polygon {marg*100:+.1f} cm")
    else:
        print("   J balance: skipped (no contacts in SPEC)")


def rest_report(ch):
    spec = ch.SPEC; root = ch.build(); joints = R.flatten(root)
    W = R.world_mats(joints); idx = {n.name: i for i, (n, _) in enumerate(joints)}
    print("== rest pose =="); report_angles(root, spec)
    pen = penetration(joints, W, spec); print("[bind] penetration (approx cm, deepest vertex):", pen if pen else "none")
    allv = np.vstack([m.v @ W[ji][:3, :3].T + W[ji][:3, 3] for ji, (n, _) in enumerate(joints) for m, *_ in n.parts])
    print("   height:", round(allv[:, 1].max() - allv[:, 1].min(), 3), " min y:", round(allv[:, 1].min(), 3))
    for nm in spec.get("lean_joints", ()):
        up = W[idx[nm]][:3, 1]; print(f"   {nm} world pitch from vertical: {math.degrees(math.atan2(up[2], up[1])):.1f} deg")
    rest_checks(joints, W, spec)


def anim_checks(ch, nkeys=73):
    """Whole-loop checks: contact drift (planted), orientation drift, lowest vertex, penetration frames, mid-joint range."""
    spec = ch.SPEC; T_LOOP = spec.get("loop_seconds", 2.4)
    root = ch.build(); joints = R.flatten(root); base = [(n.rot, n.pos.copy()) for n, _ in joints]
    idx = {n.name: i for i, (n, _) in enumerate(joints)}
    ends = [c["chain"][2] for c in spec.get("contacts", [])]; mids = [c["chain"][1] for c in spec.get("contacts", [])]
    bind = {e: R.world_mats(joints)[idx[e]] for e in ends}
    slide = {e: 0.0 for e in ends}; rotdev = 0.0; pen = 0; miny = 9.0; pen_worst = {}
    lo = {m: 999 for m in mids}; hi = {m: -999 for m in mids}
    for t in np.linspace(0, T_LOOP, nkeys):
        R.apply_pose(joints, base, t % T_LOOP, ch); W = R.world_mats(joints)
        for e in ends:
            slide[e] = max(slide[e], np.linalg.norm(W[idx[e]][:3, 3] - bind[e][:3, 3]))
            rotdev = max(rotdev, np.abs(W[idx[e]][:3, :3] - bind[e][:3, :3]).max())
        for m in mids:
            k = joints[idx[m]][0].rot[0]; lo[m] = min(lo[m], k); hi[m] = max(hi[m], k)
        pts = np.vstack([m.v @ W[ji][:3, :3].T + W[ji][:3, 3] for ji, (n, _) in enumerate(joints) for m, *_ in n.parts])
        miny = min(miny, pts[:, 1].min())
        pn = penetration(joints, W, spec)
        if pn:
            pen += 1
            for k_, v_ in pn.items(): pen_worst[k_] = max(pen_worst.get(k_, 0), v_)
    print(f"== whole loop ({nkeys} keys) ==")
    if ends:
        print("   contact drift from planted position: " + ", ".join(f"{e} {slide[e]*1000:.3f} mm" for e in ends))
        print(f"   contact orientation deviation (max matrix element): {rotdev:.2e}")
    else: print("   contact drift / orientation: n/a (SPEC declares no contacts, nothing was measured)")
    print(f"   lowest vertex over loop: {miny:+.4f} m   (frames with penetration: {pen}" + (", worst " + ", ".join(f"{k} {v} cm" for k, v in sorted(pen_worst.items(), key=lambda kv: -kv[1])[:4]) if pen_worst else "") + ")")
    if mids: print("   mid-joint x-rotation range: " + ", ".join(f"{m} {lo[m]:.1f}..{hi[m]:.1f}" for m in mids) + " deg")
    else: print("   mid-joint x-rotation range: n/a (no contacts)")


def run_checks(ch):
    hook = ch.SPEC.get("hooks", {}).get("checks")
    rest_report(ch); anim_checks(ch)
    if hook: hook(ch)
