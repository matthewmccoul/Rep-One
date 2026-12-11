"""clip_lib.py — extra animation clips on top of the engine (model_lib / rig_lib). Character-agnostic.

Nothing here names a creature. A *clip* is a function  pose_at(joints, base, t)  that sets every joint's
rot/pos for time t. This file gives you the pieces to write one:
  keyframes   smooth, sample, ramp, hold, overlay          (timing / envelopes / oscillations)
  contacts    apply_clip (3-joint chains, with lift + extra foot offsets), ik_solve (any chain, any DOFs)
  grounding   lowest_vertex, ground_by_lowest              (shape-change clips: keep it on the floor)
  measuring   motion_vs_normal, check_clip                 (is the blade edge-on? do planted feet stay put?)
  output      fit_camera, render_frames, ground_strips, write_panel_gif
Docs: 08_clips.md, 09_gait_and_shape_change.md, 10_panel_gifs.md.
Export: declare CLIPS in the character module; rig_lib.write_rigged_glb writes each as a glTF animation (see 08 step 13).
(also: set_alpha, contact_sheet, lowest_vertex_of, aim_rotation, blend_rotations, aim_chain, anchor_world, reach_chain, set_scale, idle_pose)
"""
import math
import numpy as np
from PIL import Image, ImageDraw
import model_lib as G, rig_lib as R

# ------------------------------------------------------------------ timing helpers
def smooth(x):
    """smoothstep on [0,1] (clamped): zero velocity at both ends"""
    x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)

def ramp(t, t0, t1):
    """0 before t0, smoothstep to 1 at t1, 1 after"""
    return smooth((t - t0) / (t1 - t0)) if t1 > t0 else float(t >= t0)

def hold(t, up0, up1, down0, down1):
    """envelope: 0 → 1 over [up0,up1], 1 until down0, → 0 over [down0,down1]"""
    return ramp(t, up0, up1) * (1.0 - ramp(t, down0, down1))

def sample(keys, t):
    """keys = [(time, {joint: (drx,dry,drz)}, (root_dx,root_dy,root_dz)), ...] sorted by time, first at 0, last at T.
    Smoothstep-interpolates between neighbouring keys. A joint missing from a key counts as (0,0,0) there.
    Returns (offsets dict, root offset)."""
    ts = [k[0] for k in keys]
    i = max(j for j in range(len(keys)) if ts[j] <= t) if t < ts[-1] else len(keys) - 2
    a, b = keys[i], keys[i + 1]; u = smooth((t - a[0]) / (b[0] - a[0]))
    off = {}
    for n in set(a[1]) | set(b[1]):
        pa = np.array(a[1].get(n, (0, 0, 0)), float); pb = np.array(b[1].get(n, (0, 0, 0)), float); off[n] = tuple(pa + u * (pb - pa))
    ra = np.array(a[2], float); rb = np.array(b[2], float)
    return off, tuple(ra + u * (rb - ra))

def add_offset(off, joint, d):
    """add a (drx,dry,drz) delta onto whatever is already in off[joint]"""
    b = off.get(joint, (0, 0, 0)); off[joint] = tuple(b[i] + d[i] for i in range(3))

def overlay(off, joint, amp, freq, t, amp_deg=(0, 0, 0), phase=0.0):
    """add a sine oscillation (waving, shaking, trembling) to off[joint]: amp = envelope 0..1, freq in Hz,
    amp_deg = degrees per axis. Fade `amp` in/out with hold()/ramp() so it is zero at the clip's ends."""
    s = amp * math.sin(2 * math.pi * freq * t + phase)
    add_offset(off, joint, tuple(a * s for a in amp_deg))

# ------------------------------------------------------------------ pose application with contacts
def reset(joints, base):
    for (n, _), (r, p) in zip(joints, base): n.rot, n.pos = r, p.copy(); n.scale = n.rest_scale.copy()

set_alpha = G.set_alpha     # set_alpha(material_name, a): this frame's opacity of a material = authored alpha x a (see model_lib.set_alpha)

def set_scale(joints, name, s):
    """Scale joint `name` by s (a number, or (sx,sy,sz)) about the joint origin, in the joint's own axes. Call after reset(); it is exported as a glTF scale channel.
    The scale is inherited by child joints (their positions AND their meshes): put squash/stretch/appear-disappear on a joint with no children (or counter-scale), see 09."""
    s = np.full(3, float(s)) if np.isscalar(s) else np.array(s, float)
    for n, _ in joints:
        if n.name == name: n.scale = s; return
    raise KeyError(f"set_scale: no joint named {name!r}")

def apply_clip(joints, base, t, ch, off, root_off, foot_gain=1.15, extra=None):
    """Like rig_lib.apply_pose, but for a keyed clip whose pelvis can leave the bind height.
      off      {joint: (drx,dry,drz)} added to the bind rotations;  root_off (dx,dy,dz) added to the pelvis position
      foot_gain  when the pelvis is raised by dy>0 each contact's target is lifted by foot_gain*dy (>1 tucks the legs);
                 when dy<=0 the feet stay exactly where they were in the bind pose (planted, whatever the crouch)
      extra    {end_joint_name: (dx,dy,dz)} world-space offsets added to that contact's target (kicking, pedalling).
               Multiply by an envelope that is 0 whenever the foot should be on the ground.
    Contact chains are SPEC["contacts"][i]["chain"] = (hip, mid, end): 3 unknowns (hip rx, hip rz, mid rx), Gauss-Newton.
    Returns the worst residual (m); raises RuntimeError above 1 mm (target out of reach)."""
    spec = ch.SPEC; idx = {n.name: i for i, (n, _) in enumerate(joints)}
    unknown = [k for k in off if k not in idx] + [k for k in (extra or {}) if k not in idx]
    if unknown: raise KeyError(f"apply_clip: unknown joint name(s) {unknown} (a typo would silently do nothing); joints: {sorted(idx)[:8]}...")
    reset(joints, base)
    chains = [tuple(c["chain"]) for c in spec.get("contacts", [])]
    W0 = R.world_mats(joints)
    tgt = {c: (W0[idx[c[2]]][:3, 3].copy(), W0[idx[c[2]]][:3, :3].copy()) for c in chains}
    for (n, _), (br, bp) in zip(joints, base):
        d = off.get(n.name, (0, 0, 0)); n.rot = tuple(br[i] + d[i] for i in range(3))
        if n.name == spec["pelvis"]: n.pos = bp + np.array(root_off)
    lift = foot_gain * max(0.0, root_off[1]); worst = 0.0
    for c in chains:
        th, kn, ft = (joints[idx[k]][0] for k in c); bt, bk = th.rot, kn.rot
        goal = (np.array(extra.get(c[2], (0, 0, 0)), float) if extra else 0) + tgt[c][0] + np.array([0, lift, 0]) \
               + np.array(root_off) * np.array([1, 0, 1]) * (1.0 if lift > 0 else 0.0)
        def foot_pos(p):
            th.rot = (bt[0] + p[0], bt[1], bt[2] + p[1]); kn.rot = (bk[0] + p[2], bk[1], bk[2])
            return R.world_mats(joints)[idx[ft.name]][:3, 3]
        p = np.zeros(3)
        for _ in range(30):
            f = foot_pos(p) - goal
            if np.linalg.norm(f) < 1e-6: break
            Jm = np.stack([(foot_pos(p + np.eye(3)[i] * 0.25) - foot_pos(p)) / 0.25 for i in range(3)], 1)
            step = np.linalg.solve(Jm, f); m = np.abs(step).max()
            if m > 20: step *= 20 / m
            p = p - step
        res = float(np.linalg.norm(foot_pos(p) - goal)); worst = max(worst, res)
        if res > 1e-3: raise RuntimeError(f"IK failed for {c} at t={t:.2f}s: residual {res*1000:.1f} mm (target out of reach?)")
        Wk = R.world_mats(joints)[idx[kn.name]]; ft.rot = G.euler_from_matrix(Wk[:3, :3].T @ tgt[c][1])
    return worst

def ik_solve(nodes, parent_world, target, dofs, iters=60, max_step=15.0):
    """Generic chain IK. nodes = [n0, n1, ..., end] in parent→child order (the chain's joints; `end` is the point to place:
    its origin). dofs = [(node, axis), ...] with axis 0/1/2 = rx/ry/rz: the 3 angles to solve, added to the nodes' CURRENT rot.
    Several dofs may sit on the SAME node (hip pitch + hip roll = (hip,0),(hip,2)): they accumulate.
    parent_world = world matrix of nodes[0]'s parent. Gauss-Newton with a finite-difference Jacobian (0.25 deg) and a least-squares
    step (so a near-singular pose, e.g. a leg fully straight, degrades gracefully instead of raising). Leaves the angles on the nodes;
    returns the residual (m) — check it (< 1 mm)."""
    if len(dofs) != 3: raise ValueError("ik_solve places a point (3 equations): pass exactly 3 dofs")
    base = {id(n): tuple(n.rot) for n, _ in dofs}
    def foot(p):
        acc = {k: list(v) for k, v in base.items()}
        for (n, ax), a in zip(dofs, p): acc[id(n)][ax] += a
        for n, _ in dofs: n.rot = tuple(acc[id(n)])
        M = parent_world
        for n in nodes: M = M @ G.trs(n)
        return M[:3, 3]
    p = np.zeros(3)
    for _ in range(iters):
        f = foot(p) - target
        if np.linalg.norm(f) < 1e-7: break
        J = np.stack([(foot(p + np.eye(3)[i] * 0.25) - foot(p)) / 0.25 for i in range(3)], 1)
        step = np.linalg.lstsq(J, f, rcond=1e-6)[0]; m = np.abs(step).max()
        if m > max_step: step *= max_step / m
        p = p - step
    return float(np.linalg.norm(foot(p) - target))

# ------------------------------------------------------------------ grounding for shape-change clips
def all_world_points(joints, W=None):
    W = R.world_mats(joints) if W is None else W
    return np.vstack([m.v @ W[j][:3, :3].T + W[j][:3, 3] for j, (n, _) in enumerate(joints) for m, *_ in n.parts])

def lowest_vertex(joints, W=None):
    return float(all_world_points(joints, W)[:, 1].min())

def ground_by_lowest(joints, root_node):
    """shift root_node down/up so the lowest vertex of the whole model sits at y=0 (call after posing everything else)"""
    lo = lowest_vertex(joints); root_node.pos = root_node.pos - np.array([0, lo, 0]); return lo

def lowest_vertex_of(joints, names, W=None):
    """lowest world y over the parts owned by the joints in `names` (a tail, a wing, a weapon): ground checks for NON-contact parts"""
    W = R.world_mats(joints) if W is None else W; ys = []
    for j, (n, _) in enumerate(joints):
        if n.name in names:
            for m, *_ in n.parts: ys.append((m.v @ W[j][:3, :3].T + W[j][:3, 3])[:, 1].min())
    return float(min(ys)) if ys else float("inf")

def blend_rotations(e0, e1, u):
    """Euler (degrees) halfway between two joint rotations by quaternion SLERP (u in 0..1). Use it to blend two authored poses (wing folded →
    spread); linearly blending Euler angles takes odd paths for large rotations. Returns Euler angles in the engine's convention."""
    q0 = np.array(G.quat_from_euler(e0), float); q1 = np.array(G.quat_from_euler(e1), float)
    if q0 @ q1 < 0: q1 = -q1
    d = min(1.0, float(q0 @ q1)); th = math.acos(d)
    q = (1 - u) * q0 + u * q1 if th < 1e-6 else (math.sin((1 - u) * th) * q0 + math.sin(u * th) * q1) / math.sin(th)
    x, y, z, w = q / np.linalg.norm(q)
    Rm = np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
    return G.euler_from_matrix(Rm)

def _parent_world(joints, name):
    idx = {n.name: i for i, (n, _) in enumerate(joints)}; p = joints[idx[name]][1]
    return R.world_mats(joints)[p] if p >= 0 else np.eye(4)

def aim_chain(joints, names, world_dirs, local_axis=(0, -1, 0)):
    """Pose a CHAIN of bones (tentacle, tail, neck, finger) from world directions: names = joints in parent->child order, world_dirs = one direction per
    bone (the way that bone's `local_axis` should point in the world). Walks the chain accumulating the parent's world matrix, so each direction is
    absolute (not relative to the bone above). Sets rot only (call after reset). local_axis: the axis the bone is built along ((0,-1,0) hanging, (0,0,1) along +Z)."""
    by = {n.name: n for n, _ in joints}; Mp = _parent_world(joints, names[0])
    for nm, d in zip(names, world_dirs):
        n = by[nm]; n.rot = aim_rotation(Mp, local_axis, d); Mp = Mp @ G.trs(n)

def anchor_world(joints, name, world_point):
    """Put joint `name`'s origin at a fixed WORLD point (ink, smoke, a dropped item, a footprint left behind) whatever its parent does:
    sets its local position to inverse(parent_world) @ point. Exported as a translation channel on that joint. Call after the parent chain is posed.
    Keep a part that is hidden (scale 1e-3) at its bind position while hidden, so first key == last key."""
    n = next(x for x, _ in joints if x.name == name); Pw = _parent_world(joints, name)
    n.pos = (np.linalg.inv(Pw) @ np.append(np.asarray(world_point, float), 1.0))[:3]

def reach_chain(joints, chain, target, end_world_rot=None, dofs=None, clamp=0.985):
    """Put the end joint of a 3-joint chain (hip, mid, end) at a world `target` by IK, never asking for more than `clamp` x the chain's length
    (a foot asked to reach too far lands at 98.5% of the limb; the returned residual is for the CLAMPED target, so it stays ~0: compare the end joint's world position with your own target if you need the shortfall). Works for limbs that are planted AND
    leave the ground: blend the target yourself (planted_point*(1-e) + stretched_point*e), then call this each frame after reset().
    end_world_rot: optional 3x3 world rotation for the end joint (sole flat, toes down). Returns the residual in metres (check it)."""
    by = {n.name: n for n, _ in joints}; idx = {n.name: i for i, (n, _) in enumerate(joints)}
    na, nb, nc = (by[c] for c in chain); Pw = _parent_world(joints, chain[0])
    h = (Pw @ G.trs(na))[:3, 3]; L = np.linalg.norm(nb.pos) + np.linalg.norm(nc.pos)
    tgt = np.asarray(target, float); dv = tgt - h; dn = np.linalg.norm(dv)
    if dn > clamp * L: tgt = h + dv / dn * clamp * L
    r = ik_solve([na, nb, nc], Pw, tgt, dofs or [(na, 0), (na, 2), (nb, 0)])
    if end_world_rot is not None:
        Wb = R.world_mats(joints)[idx[chain[1]]]; nc.rot = G.euler_from_matrix(Wb[:3, :3].T @ np.asarray(end_world_rot, float))
    return r

def idle_pose(joints, base, t, ch):
    """the engine's idle as a clip function (use it for the idle rows of a panel GIF): Poser(ch, K.idle_pose)"""
    R.apply_pose(joints, base, t, ch); return 0.0

def aim_rotation(parent_world, local_axis, world_dir, roll_deg=0.0):
    """Euler (rx,ry,rz) degrees for a joint so that its own `local_axis` (e.g. (0,0,1) for a tail/neck/wing bone built along +Z, (0,-1,0) for a
    hanging limb) points along `world_dir` in the world, given the joint's parent world matrix. Minimal rotation, then an optional roll about
    the bone's axis. Use it to pose bones from DIRECTIONS (wing spread, tail aim, neck reach) instead of hand-tuning Euler angles."""
    a = np.array(local_axis, float); a /= np.linalg.norm(a)
    b = parent_world[:3, :3].T @ (np.array(world_dir, float) / np.linalg.norm(world_dir))
    v = np.cross(a, b); c = float(a @ b)
    if np.linalg.norm(v) < 1e-9:
        if c > 0: Rm = np.eye(3)
        else:
            perp = np.cross(a, [1, 0, 0] if abs(a[0]) < 0.9 else [0, 1, 0]); perp /= np.linalg.norm(perp)
            Rm = 2 * np.outer(perp, perp) - np.eye(3)
    else:
        K_ = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); Rm = np.eye(3) + K_ + K_ @ K_ * (1 / (1 + c))
    if roll_deg:
        t = math.radians(roll_deg); k = b; Kb = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
        Rm = (np.eye(3) + math.sin(t) * Kb + (1 - math.cos(t)) * Kb @ Kb) @ Rm
    return G.euler_from_matrix(Rm)

# ------------------------------------------------------------------ measuring
def motion_vs_normal(poser, joint, tip_local, normal_local, times, dt=0.005):
    """For a held object (blade, club): at each time, |cos| between the tip's world velocity and the object's flat-face normal.
    ~1 = the flat is travelling along its own normal (a smack); ~0 = the edge leads (a cut).
    poser(t) must pose the character; joint = joint name; tip_local / normal_local in that joint's local frame.
    Returns [(t, |n·v|)]; poser is called via poser(t) and must expose (joints) as poser.joints."""
    idx = {n.name: i for i, (n, _) in enumerate(poser.joints)}; out = []
    def tip(t):
        poser(t); W = R.world_mats(poser.joints)[idx[joint]]
        return W[:3, :3] @ np.array(tip_local, float) + W[:3, 3], W[:3, :3] @ np.array(normal_local, float)
    for t in times:
        p1, n = tip(t); p0, _ = tip(t - dt); v = p1 - p0; nv = np.linalg.norm(v)
        out.append((float(t), float(abs(n @ (v / nv))) if nv > 1e-9 else 0.0))
    return out

def check_clip(poser, ch, T, nf=None, planted_when=None, spec_fn=None, ground_parts=None):
    """Whole-clip numbers (do not judge a clip from one frame). poser(t) poses the character and may return a float IK residual.
    Reports: worst IK residual, lowest vertex over the clip, planted-foot drift, seam error (frame 0 vs frame T joint rotations),
    body-penetration frames (check_lib.penetration).
      planted_when   None (default: feet are checked when the pelvis is not raised), a function t -> bool (all feet), or a dict
                     {foot_joint_name: function t -> bool} for MIXED clips (hind feet planted all clip, front feet lifted during a rear-up).
                     Feet absent from the dict are checked at every t.
      spec_fn        function t -> SPEC for the penetration test. REQUIRED for squash/stretch clips: the static SPEC body volumes are wrong
                     once you scale the body (a squashing snowman showed 0 penetration frames while the real one had 12 cm in 12 frames).
      ground_parts   joint names of NON-contact parts that must stay above ground (a tail tip, a wing): reports their lowest y."""
    import check_lib as C
    nf = nf or int(T * 30); joints = poser.joints; idx = {n.name: i for i, (n, _) in enumerate(joints)}
    feet = [c["chain"][2] for c in ch.SPEC.get("contacts", [])]
    poser(0.0); W0 = R.world_mats(joints); bind = {f: W0[idx[f]][:3, 3].copy() for f in feet}; rot0 = [tuple(n.rot) for n, _ in joints]
    worst = 0.0; lo = 9.0; drift = {f: 0.0 for f in feet}; pen = 0; glo = 9.0; pen_worst = {}
    def gate(f, t):
        if planted_when is None: return True
        if callable(planted_when): return planted_when(t)
        g = planted_when.get(f); return True if g is None else g(t)
    for i in range(nf):
        t = i * T / nf; r = poser(t); W = R.world_mats(joints)
        if isinstance(r, (int, float)): worst = max(worst, float(r))
        lo = min(lo, lowest_vertex(joints, W))
        if ground_parts: glo = min(glo, lowest_vertex_of(joints, set(ground_parts), W))
        for f in feet:
            if gate(f, t): drift[f] = max(drift[f], float(np.linalg.norm(W[idx[f]][:3, 3] - bind[f])))
        sp = spec_fn(t) if spec_fn else ch.SPEC
        if sp.get("body_volumes"):
            pn = C.penetration(joints, W, sp)
            if pn:
                pen += 1
                for k_, v_ in pn.items(): pen_worst[k_] = max(pen_worst.get(k_, 0), v_)
    poser(T); seam = max(abs(a - b) for (n, _), r0 in zip(joints, rot0) for a, b in zip(n.rot, r0))
    dmax = max(drift.values()) if drift else 0.0
    pw = (" (worst " + ", ".join(f"{k} {v} cm" for k, v in sorted(pen_worst.items(), key=lambda kv: -kv[1])[:4]) + ")") if pen_worst else ""
    print(f"clip check: " + (f"IK worst {worst*1000:.4f} mm | " if feet or worst else "IK/planted feet: n/a (SPEC declares no contacts; a limb you plant yourself is NOT measured here) | ")
          + f"lowest vertex {lo:+.4f} m" + (f" | planted-foot drift {dmax*1000:.3f} mm" + (f" (worst {max(drift, key=drift.get)})" if drift else "") if feet else "")
          + f" | seam {seam:.4f} deg | penetration frames {pen}/{nf}{pw}"
          + (f" | ground_parts lowest {glo:+.4f} m" if ground_parts else ""))
    return dict(ik=worst, lowest=lo, drift=dmax, drift_by_foot=drift, seam=seam, pen=pen, pen_worst=pen_worst, ground_parts_lowest=glo)

# ------------------------------------------------------------------ rendering
class Poser:
    """Wraps a character + a pose function so every helper can call poser(t) and read poser.joints.
    fn(joints, base, t, ch) sets all joints for time t and may return a float (IK residual, m) or a dict with 'ik_worst'/'scroll'."""
    def __init__(self, ch, fn):
        self.ch, self.fn = ch, fn; self.root = ch.build(); self.joints = R.flatten(self.root)
        self.base = [(n.rot, n.pos.copy()) for n, _ in self.joints]; self.by = {n.name: n for n, _ in self.joints}
    def __call__(self, t):
        for n, _ in self.joints: n.scale = n.rest_scale.copy()
        G.set_materials(self.ch.SPEC["materials"]); G.MATS.setdefault("ground", ((0.30, 0.36, 0.48, 1), 0.9, 0.0)); r = self.fn(self.joints, self.base, t, self.ch)
        return r["ik_worst"] if isinstance(r, dict) and "ik_worst" in r else r

def scene_points(poser, t, extra_meshes=None):
    """all world points of the posed character at t (+ extra meshes such as a flame or ground marks)"""
    poser(t); v = all_world_points(poser.joints)
    if extra_meshes:
        for m, mat, *_ in extra_meshes(t):
            if mat != "ground": v = np.vstack([v, m.v])      # ground marks (treadmill strips) are meant to run past the frame: not part of the camera fit
    return v

def fit_camera(poser, times, views=((14, 35), (8, 90)), size=320, margin=0.86, extra_meshes=None):
    """ONE fixed camera for every frame of every clip that will share a GIF. Bounds over ALL `times` (pass every frame, not every 2nd:
    a fast apex can fall between samples) including `extra_meshes(t)`; scale from the true projected extents in every view (a long tail or
    a wide wing span is not cropped). Returns (ctr, scale, (lo, hi)) for render_view."""
    lo = np.array([1e9] * 3); hi = -lo; pts = []
    for t in times:
        v = scene_points(poser, t, extra_meshes); lo = np.minimum(lo, v.min(0)); hi = np.maximum(hi, v.max(0)); pts += [v.min(0), v.max(0)]
    ctr = (lo + hi) / 2; ctr[0] = 0
    return ctr, G.fit_scale(np.array(pts), ctr, views, size, 0.47 * margin), (lo, hi)

_JOB = {}
def _render_one(i):
    j = _JOB; t = i * j["T"] / j["nf"]; j["poser"](t)
    wm = R.posed_meshes(j["poser"].joints, R.world_mats(j["poser"].joints)) + (j["extra"](t) if j["extra"] else [])
    return i, [R.render_view(wm, el, az, j["size"], j["ctr"], j["scale"], shadow=j["shadow"], checker=j["checker"]) for el, az in j["views"]]

def render_frames(poser, T, nf, views, size, ctr, scale, shadow=0.4, extra_meshes=None, workers=1, crop=False, pad=8, checker=0):
    """Render nf frames at t = i*T/nf (never t=T). Returns a list of uint8 arrays: the views side by side, (size, size*len(views), 3).
    extra_meshes(t) may return additional (mesh, material, normals) tuples (scrolling ground marks, a flame).
    workers > 1 renders frames in parallel with forked processes (the posers, materials and closures are inherited; ~3x on 4 cores).
    crop=True trims every view to the union bounding box of everything that differs from the empty background across ALL frames (+pad px),
    so a long, low creature does not waste half of a square panel; the result is then (h_crop, sum of cropped view widths, 3).
    Materials are global (model_lib.set_materials): Poser re-registers them on every call."""
    global _JOB
    _JOB = dict(poser=poser, T=T, nf=nf, views=views, size=size, ctr=ctr, scale=scale, shadow=shadow, extra=extra_meshes, checker=checker)
    if workers > 1:
        import multiprocessing as mp
        with mp.get_context("fork").Pool(workers) as pool: res = dict(pool.map(_render_one, range(nf), chunksize=max(1, nf // (workers * 4))))
    else: res = dict(_render_one(i) for i in range(nf))
    per = [res[i] for i in range(nf)]
    if not crop: return [np.hstack(v) for v in per]
    G.set_materials(poser.ch.SPEC["materials"]); bg = [R.render_view([], el, az, size, ctr, scale, shadow=shadow, checker=checker) for el, az in views]
    boxes = []
    for k in range(len(views)):
        m = np.zeros((size, size), bool)
        for v in per: m |= (np.abs(v[k].astype(int) - bg[k].astype(int)).sum(-1) > 24)
        ys, xs = np.where(m); boxes.append((max(ys.min() - pad, 0), min(ys.max() + pad + 1, size), max(xs.min() - pad, 0), min(xs.max() + pad + 1, size)) if len(ys) else (0, size, 0, size))
    y0 = min(b[0] for b in boxes); y1 = max(b[1] for b in boxes)
    return [np.hstack([v[k][y0:y1, boxes[k][2]:boxes[k][3]] for k in range(len(views))]) for v in per]

def ground_strips(spacing, scroll=0.0, n=14, width=1.8):
    """thin ground marks every `spacing` m along z, scrolled by `scroll` m (treadmill view: the body stays put, the world moves).
    Register a 'ground' material first: model_lib.MATS['ground'] = ((0.30,0.36,0.48,1), 0.9, 0.0) (Poser does it for you).
    For a seamless loop, scroll over one cycle must equal `spacing`."""
    out = []
    for k in range(-n, n + 1):
        m = G.T(G.box(width, 0.004, 0.03), (0, 0.002, k * spacing - (scroll % spacing))); out.append((m, "ground", G.flat_normals(m)))
    return out

# ------------------------------------------------------------------ GIF output
def contact_sheet(poser, times, path, views=((14, 35), (8, 90)), size=240, extra_meshes=None, checker=0):
    """PNG contact sheet: one row per view, one column per time in `times` (pick the clip's KEY BEATS, not evenly spaced), one shared camera,
    each cell labelled with t. Look at it (Read the PNG / SendUserFile) before you trust a number: it is the cheapest way to see that the action reads."""
    ctr, scale, (lo, hi) = fit_camera(poser, times, views, size, extra_meshes=extra_meshes); shadow = 0.4 * (hi[1] - lo[1]) * 0.45; cols = []
    for t in times:
        poser(t); W = R.world_mats(poser.joints); wm = R.posed_meshes(poser.joints, W)
        if extra_meshes: wm = wm + list(extra_meshes(t))
        cols.append(np.vstack([label_frame(R.render_view(wm, el, az, size, ctr, scale, shadow=shadow, checker=checker), f"t={t:.2f}") for el, az in views]))
    Image.fromarray(np.hstack(cols)).save(path); return path

def label_frame(img, text):
    im = Image.fromarray(img); ImageDraw.Draw(im).text((8, 6), text, fill=(230, 230, 230)); return np.array(im)

def write_panel_gif(rows, path, duration_ms=50, vivid=40):
    """rows = [(label, [frame arrays]), ...], each list the same length and width. Rows are stacked top to bottom (one row = one clip,
    its views already side by side) → a looping GIF. A clip shorter than the GIF: repeat its list yourself (idle ×2).
    Palette: ONE shared 256-colour palette built from every 3rd frame, with 'vivid' pixels repeated so tiny features (eyes, lights, a plume,
    brown twigs) keep their colour. vivid = minimum (max−min of RGB) spread that counts as vivid: 90 (the first default) lost brown twigs
    (spread ~74) to black; 40 keeps them. LOWER it if a dark or muted small feature goes black/grey; RAISE it if light desaturated colours
    (ivory horns, teeth) shift hue. Check small features on a 3x crop of a frame."""
    n = len(rows[0][1]); assert all(len(r[1]) == n for r in rows), "all rows must have the same number of frames"
    frames = [np.vstack([label_frame(f[i], lab) for lab, f in rows]) for i in range(n)]
    px = np.concatenate([f.reshape(-1, 3) for f in frames[::3]]); a = px.astype(int)
    vivid_px = px[(a.max(1) - a.min(1)) > vivid]
    rep = max(1, int(len(px) * 0.2 / max(1, len(vivid_px)))); src = np.concatenate([px] + [vivid_px] * rep)
    k = int(np.ceil(len(src) / 1024)); src = np.concatenate([src, src[:k * 1024 - len(src)]]).reshape(k, 1024, 3).astype(np.uint8)
    pal = Image.fromarray(src).quantize(colors=256, method=Image.Quantize.MEDIANCUT)
    q = [Image.fromarray(f).quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    q[0].save(path, save_all=True, append_images=q[1:], duration=duration_ms, loop=0, disposal=1, optimize=False)
    return n, frames[0].shape

def make_panel_gif(ch, rows, path, views=((14, 35), (8, 90)), size=320, nf=48, duration_ms=50, workers=1, crop=False, vivid=40, checker=0):
    """The whole 'N-panel GIF' recipe. rows = [(label, poser, T_seconds, extra_meshes_fn_or_None), ...]; each row is one clip shown
    in len(views) views; ALL rows share one fixed camera (fitted over EVERY frame of every row, extra meshes included); every row is rendered
    at nf frames over its own T (a 2.4 s idle and a 2.4 s clip both give 48 frames at 50 ms). All rows must give the same frame count:
    use the same T, or build rows yourself with render_frames and repeat the shorter clip's list. workers>1 renders in parallel; crop=True
    trims empty space (wide/long creatures). checker=N: N-pixel grey checkerboard background (shows opacity). Returns [(label, frames)]."""
    lo = np.array([1e9] * 3); hi = -lo; pts = []
    for _, p, T, ex in rows:
        for i in range(nf):
            v = scene_points(p, i * T / nf, ex); pts += [v.min(0), v.max(0)]
    pts = np.array(pts); lo = pts.min(0); hi = pts.max(0); ctr = (lo + hi) / 2; ctr[0] = 0; hh = hi[1] - lo[1]
    scale = G.fit_scale(pts, ctr, views, size, 0.47 * 0.86); shadow = 0.4 * hh * 0.45
    out = [(lab, render_frames(p, T, nf, views, size, ctr, scale, shadow=shadow, extra_meshes=ex, workers=workers, crop=crop, checker=checker)) for lab, p, T, ex in rows]
    if crop:                                              # rows were cropped independently: pad to a common size before stacking
        W = max(f[0].shape[1] for _, f in out); Hh = max(f[0].shape[0] for _, f in out)
        def padf(a): o = np.zeros((Hh, W, 3), np.uint8); o[:] = a[0, 0]; o[:a.shape[0], :a.shape[1]] = a; return o
        out = [(lab, [padf(a) for a in f]) for lab, f in out]
    write_panel_gif(out, path, duration_ms, vivid); return out
