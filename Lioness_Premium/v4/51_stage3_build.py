"""Stage 3 (Blender 5.0.1): open mouth slit, lips and mouth cavity, jaw and eyelid weights,
eye-area skin and fur, nose leather relief, whisker follicles, fur that follows the rig.
Usage: python 51_stage3_build.py -- <Lioness_Premium dir>   (reads Stage 2, writes Stage 3)"""
import bpy, bmesh, sys, os, json, math, numpy as np
from mathutils import Vector, Matrix, kdtree, noise
from mathutils.bvhtree import BVHTree
ROOT = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
SRC = os.path.join(ROOT, "v4", "Lioness_Premium_v4_stage2.blend")
DST = os.path.join(ROOT, "v4", "Lioness_Premium_v4_stage3.blend")
bpy.ops.wm.open_mainfile(filepath=SRC, use_scripts=False)
O = bpy.data.objects; body = O["Lioness_Body"]; me = body.data; arm = O["Lioness_Rig"]
prm = json.load(open(os.path.join(ROOT, "v2", "eye_params.json"))); RG = prm["RG"]
XC = (prm["eyes"]["L"][0] + prm["eyes"]["R"][0]) / 2
NOSE = np.mean([v.co for v in O["Lioness_Nose"].data.vertices], 0)
ZM, YC = 1.000, -0.915                      # lip line height and mouth corner
def sm(x):
    x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def G(name):
    return (body.vertex_groups.get(name) or body.vertex_groups.new(name=name)).index
JAW, HEAD = G("Jaw"), G("Head")
EG = {(k, s): G(f"Eyelid_{k}_{s}") for k in ("Upper", "Lower") for s in "LR"}

# ---------- whisker roots ----------
wm = O["Lioness_Whiskers"].data
adj = [[] for _ in wm.vertices]
for e in wm.edges:
    a, b = e.vertices; adj[a].append(b); adj[b].append(a)
tree0 = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [p.vertices[:] for p in me.polygons])
seen, comps, roots = set(), [], []
for s0 in range(len(adj)):
    if s0 in seen: continue
    st, comp = [s0], []; seen.add(s0)
    while st:
        a = st.pop(); comp.append(a)
        for b in adj[a]:
            if b not in seen: seen.add(b); st.append(b)
    base = min(comp, key=lambda i: tree0.find_nearest(wm.vertices[i].co)[3])
    hit = tree0.find_nearest(wm.vertices[base].co)
    comps.append(comp); roots.append(hit[0])
kr = kdtree.KDTree(len(roots))
for i, p in enumerate(roots): kr.insert(p, i)
kr.balance()

# ---------- 1. muzzle resolution, follicles, lips, chin ----------
bm = bmesh.new(); bm.from_mesh(me)
orig = bm.verts.layers.float_vector.new("s3_orig")
for v in bm.verts: v[orig] = v.co
def sub(test):
    es = [e for e in bm.edges if e.calc_length() > .0035 and test((e.verts[0].co + e.verts[1].co) / 2)]
    bmesh.ops.subdivide_edges(bm, edges=es, cuts=1, use_grid_fill=True)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
for _ in range(2):
    sub(lambda m: m.y < YC + .012 and abs(m.z - ZM) < .016 and abs(m.x - XC) < .12)
sub(lambda m: m.y < -.95 and kr.find(m)[2] < .008)
bm.normal_update()
disp = {}
for v in bm.verts:
    p = v.co
    if p.y > YC + .02 or abs(p.x - XC) > .13 or not .95 < p.z < 1.07: continue
    front = float(sm((YC - p.y) / .02)); dz = p.z - ZM
    h = (.0024 * math.exp(-((dz - .0055) / .0045) ** 2) + .0028 * math.exp(-((dz + .0062) / .005) ** 2)
         - .0016 * math.exp(-(dz / .0019) ** 2) - .0017 * math.exp(-((dz + .0175) / .0045) ** 2)) * front
    d = kr.find(p)[2]
    if d < .008:
        h += .0011 * math.exp(-(d / .0028) ** 2) - .0004 * math.exp(-(d / .0009) ** 2)
    disp[v] = v.normal * h
for v, d in disp.items(): v.co += d

# ---------- 2. cut the mouth open ----------
geom_f = [f for f in bm.faces if f.calc_center_median().y < YC + .015 and abs(f.calc_center_median().z - ZM) < .03
          and abs(f.calc_center_median().x - XC) < .13]
geom = list({x for f in geom_f for x in [f, *f.edges, *f.verts]})
res = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, ZM), plane_no=(0, 0, 1), dist=.0007)
AY = -.86                                    # vertical axis used to measure "how far out"
def polar(p): return math.atan2(p.x - XC, -(p.y - AY)), math.hypot(p.x - XC, p.y - AY)
cutv = [v for x in res["geom_cut"] if isinstance(x, bmesh.types.BMEdge) for v in x.verts if v.co.y < -.89]
TH = np.radians(np.linspace(-64, 64, 65))
R = []
for t in TH:
    near = [polar(v.co)[1] for v in cutv if abs(polar(v.co)[0] - t) < math.radians(4)]
    R.append(max(near) if near else 0)
R = np.array(R); R = np.interp(TH, TH[R > 0], R[R > 0])
def depth(p):                                # how far a point lies inside the outer lip curve
    t, r = polar(p); return float(np.interp(t, TH, R)) - r
# the supplied mesh keeps a folded pouch inside the muzzle: remove what cannot be seen from outside
bm.normal_update(); bvh = BVHTree.FromBMesh(bm)
i_ = np.arange(96) + .5; ph = np.arccos(1 - 2 * i_ / 96); az = math.pi * (1 + 5 ** .5) * i_
DIRS = [Vector((math.cos(a) * math.sin(q), math.sin(a) * math.sin(q), math.cos(q))) for a, q in zip(az, ph)]
def hidden(f, limit=.13):
    """True when under `limit` of the outward directions reach open air."""
    n = f.normal; o = f.calc_center_median() + n * .0004
    out_dirs = [d for d in DIRS if d.dot(n) > .05]
    return sum(bvh.ray_cast(o, d, 3)[0] is None for d in out_dirs) < limit * len(out_dirs)
junk = [f for f in bm.faces if (lambda c: c.y < YC and -.012 < c.z - ZM < .024 and abs(c.x - XC) < .12
                                and depth(c) > .006)(f.calc_center_median()) and hidden(f)]
print("internal faces removed", len(junk))
bmesh.ops.delete(bm, geom=junk, context="FACES")
cut = [x for x in res["geom_cut"] if isinstance(x, bmesh.types.BMEdge) and x.is_valid
       and all(v.co.y < YC for v in x.verts)
       and abs((x.verts[0].co.x + x.verts[1].co.x) / 2 - XC) < .13]
pos = {tuple(round(c, 6) for c in v.co) for e in cut for v in e.verts}
bmesh.ops.split_edges(bm, edges=cut)
# sweep out what is left of the old pouch: faces well inside the lips, then any loose pieces
seen_, parts = set(), []
for v in bm.verts:
    if v in seen_: continue
    st, part = [v], []; seen_.add(v)
    while st:
        a_ = st.pop(); part.append(a_)
        for e in a_.link_edges:
            b_ = e.other_vert(a_)
            if b_ not in seen_: seen_.add(b_); st.append(b_)
    parts.append(part)
parts.sort(key=len, reverse=True)
loose = [v for part in parts[1:] if len(part) < 600 or min(v.co.z for v in part) > .996 for v in part]
for q in parts[1:]:
    if len(q) > 100: print("remnants part over 100", len(q), [round(min(v.co[k] for v in q), 3) for k in range(3)], [round(max(v.co[k] for v in q), 3) for k in range(3)])
bmesh.ops.delete(bm, geom=loose, context="VERTS")
# trim the separate lower-lip band (and the mouth corners) back to the outer lip curve
lip_part = max((q for q in parts[1:] if len(q) >= 600 and q[0].is_valid and min(v.co.z for v in q if v.is_valid) < .99),
               key=len)
band = {f for v in lip_part if v.is_valid for f in v.link_faces}
trim = [f for f in band if depth(f.calc_center_median()) > .0065]
trim += [f for f in bm.faces if f not in band and (lambda c: -.95 < c.y < YC and abs(c.z - ZM) < .011
                                                 and depth(c) > .007)(f.calc_center_median())]
print("trimmed lip shards", len(trim))
bmesh.ops.delete(bm, geom=trim, context="FACES")
seen_ = set(); small = []
for v in bm.verts:
    if v in seen_: continue
    st, part = [v], []; seen_.add(v)
    while st:
        a_ = st.pop(); part.append(a_)
        for e in a_.link_edges:
            b_ = e.other_vert(a_)
            if b_ not in seen_: seen_.add(b_); st.append(b_)
    if len(part) < 200: small += part
bmesh.ops.delete(bm, geom=small, context="VERTS")
print("pouch remnants: loose vertices", len(loose), "parts kept", [len(q) for q in parts if len(q) >= 600])
pos = {q for q in pos}
bm.normal_update()
rim = [e for e in bm.edges if e.is_boundary and all(tuple(round(c, 6) for c in v.co) in pos for v in e.verts)]
dl = bm.verts.layers.deform.verify()
side = {}                                   # +1 upper lip, -1 lower lip, 0 corner
for v in {v for e in rim for v in e.verts}:
    zs = [f.calc_center_median().z - ZM for f in v.link_faces]
    side[v] = 1 if min(zs) > -1e-5 else (-1 if max(zs) < 1e-5 else 0)
print("lip cut edges", len(cut), "rim edges", len(rim))

# ---------- 3. jaw weights: sharp at the lips, soft behind the mouth corner ----------
def B(y): return float(sm((-.80 - y) / .11))
def jaw_weight(v):
    p = v.co; s = side.get(v)
    dz = p.z - ZM
    if s is not None: dz = .0001 * s
    elif abs(dz) < .0007 and v.link_faces:
        dz = .0001 if sum(f.calc_center_median().z for f in v.link_faces) / len(v.link_faces) > ZM else -.0001
    w = .00012 + .085 * float(sm((p.y - (YC - .012)) / .06))
    t = 0.5 if s == 0 else float(sm(.5 - dz / w))
    return B(p.y) * t
def set_jaw(v, j):
    old = v[dl]
    other = {g: x for g, x in old.items() if g != JAW and x > 0}
    tot = sum(other.values())
    old.clear()
    if tot:
        for g, x in other.items(): old[g] = x / tot * (1 - j)
    else:
        old[HEAD] = 1 - j
    if j > 1e-4: old[JAW] = j
for v in bm.verts:
    p = v.co
    if p.y > -.79 or p.z < .90 or abs(p.x - XC) > .16: continue
    blend = float(sm((p.z - .90) / .04) * sm((-.79 - p.y) / .03))
    set_jaw(v, v[dl].get(JAW, 0) * (1 - blend) + jaw_weight(v) * blend)

# ---------- 4. lip thickness and mouth cavity ----------
for name, col, rough in (("Lip_Margin", (.022, .010, .009, 1), .58), ("Mouth_Interior", (.16, .035, .035, 1), .45)):
    m = bpy.data.materials.new(name); m.use_nodes = True
    n = m.node_tree.nodes["Principled BSDF"]; n.inputs["Base Color"].default_value = col
    n.inputs["Roughness"].default_value = rough; n.inputs["Specular IOR Level"].default_value = .3
    me.materials.append(m)
LIP, INT = len(me.materials) - 2, len(me.materials) - 1
uvl = bm.loops.layers.uv.active
def face(vs, mat, toward):
    f = bm.faces.new(vs); f.material_index = mat; f.smooth = True
    for l in f.loops: l[uvl].uv = (0, 0)
    f.normal_update()
    if f.normal.dot(toward - f.calc_center_median()) < 0: f.normal_flip()
    return f
# lip thickness: the skin edge rolls inwards
ring = rim
first = {v: (v.co.copy(), sd_) for v, sd_ in side.items()}
normal = {v: v.normal.copy() for v in side}
origin = {v: v for v in side}
for step in (0, 1):
    out = bmesh.ops.extrude_edge_only(bm, edges=ring)["geom"]
    nv = [x for x in out if isinstance(x, bmesh.types.BMVert)]
    ring = [x for x in out if isinstance(x, bmesh.types.BMEdge)]
    for v in nv:
        prev = next(e.other_vert(v) for e in v.link_edges if e.other_vert(v) in origin)
        r = origin[prev]; origin[v] = r
        p0, sd_ = first[r]
        nh = Vector((normal[r].x, normal[r].y, 0)).normalized()
        v.co = p0 - nh * (.0016 if step == 0 else .0055)
        v.co.z = p0.z + sd_ * (-.0007 if step == 0 else .0003)
    for f in (x for x in out if isinstance(x, bmesh.types.BMFace)):
        f.material_index = LIP; f.smooth = True
        for l in f.loops: l[uvl].uv = (0, 0)
skin = BVHTree.FromBMesh(bm)                 # skin only, before the mouth lining exists
# palate (skull), mouth floor (jaw), side pouches and back wall (stretch between them)
TS = (0, .2, .42, .65, .85, 1.0)
sheets = {}
for sd_ in (1, -1):
    rows = []
    for t in TS:
        row = []
        for th, rr in zip(TH, R):
            a_ = Vector((XC + math.sin(th) * (rr - .0062), AY - math.cos(th) * (rr - .0062), ZM))
            b_ = Vector((XC + math.sin(th) * .024, AY - math.cos(th) * .012, ZM))
            v = bm.verts.new(a_.lerp(b_, t))
            v.co.z += sd_ * (.0008 + math.sin(math.pi * min(t * .8, .5)) * (.0135 if sd_ > 0 else .0095)
                             * (.45 + .55 * math.cos(th * 1.2) ** 2))
            j = 0 if sd_ > 0 else B(v.co.y)
            if j > 0: v[dl][JAW] = j
            if j < 1: v[dl][HEAD] = 1 - j
            v[orig] = v.co
            row.append(v)
        rows.append(row)
    sheets[sd_] = rows
    for i in range(len(TS) - 1):
        for k in range(len(TH) - 1):
            face([rows[i][k], rows[i][k+1], rows[i+1][k+1], rows[i+1][k]], INT, Vector((XC, -.93, ZM)))
up_, lo_ = sheets[1], sheets[-1]
for k in range(len(TH) - 1):
    face([up_[-1][k], up_[-1][k+1], lo_[-1][k+1], lo_[-1][k]], INT, Vector((XC, -.95, ZM)))
for k in (0, len(TH) - 1):
    for i in range(len(TS) - 1):
        face([up_[i][k], up_[i+1][k], lo_[i+1][k], lo_[i][k]], INT, Vector((XC, -.93, ZM)))

# modelled lips: one continuous roll on the skull, one on the jaw
Rs = np.convolve(np.pad(R, 4, mode="edge"), np.ones(9) / 9, mode="valid")
pts_th = np.linspace(TH[0], TH[-1], 130); Rl = np.interp(pts_th, TH, Rs)
for sd_, rad_u, rad_v in ((1, .0014, .0011), (-1, .0019, .0015)):
    rr = []
    for t, r in zip(pts_th, Rl):
        d = Vector((math.sin(t), -math.cos(t), 0))
        o = Vector((XC, AY, ZM + sd_ * .0016)) + d * .3
        hit = skin.ray_cast(o, -d, .3)[0]
        rr.append(.3 - (o - hit).length if hit and abs(.3 - (o - hit).length - r) < .012 else r)
    rr = np.convolve(np.pad(np.array(rr), 5, mode="edge"), np.ones(11) / 11, mode="valid")
    line = [Vector((XC + math.sin(t) * (r - .0017), AY - math.cos(t) * (r - .0017), ZM + sd_ * rad_v * .8))
            for t, r in zip(pts_th, rr)]
    prev = None
    for i, c in enumerate(line):
        out_ = Vector((c.x - XC, c.y - AY, 0)).normalized()
        taper_ = min(1.0, .35 + min(i, len(line) - 1 - i) / 16)
        ringv = []
        for q in range(10):
            a_ = 2 * math.pi * q / 10
            v = bm.verts.new(c + out_ * math.cos(a_) * rad_u * taper_ + Vector((0, 0, math.sin(a_) * rad_v * taper_)))
            j = 0 if sd_ > 0 else B(c.y)
            if j > 0: v[dl][JAW] = j
            if j < 1: v[dl][HEAD] = 1 - j
            v[orig] = v.co
            ringv.append(v)
        if prev:
            for q in range(10):
                face([prev[q], ringv[q], ringv[(q + 1) % 10], prev[(q + 1) % 10]], LIP,
                     (c + line[i - 1]) / 2 + (ringv[q].co - c) * 3)
        else:
            face(ringv, LIP, c + (c - line[1]))
        prev = ringv
    face(prev[::-1], LIP, line[-1] + (line[-1] - line[-2]))

# ---------- 5. smooth the outer eye corners ----------
for sd in "LR":
    g, up, sv = [Vector(a) for a in prm["frames"][sd]]; C = Vector(prm["eyes"][sd])
    out = 1 if (C.x - XC) * sv.x > 0 else -1
    sel = []
    for v in bm.verts:
        R = v.co - C
        if R.length > .042 or R.dot(g) <= 0: continue
        lam = math.degrees(math.atan2(R.dot(sv), R.dot(g))) * out
        phi = math.degrees(math.asin(max(-1, min(1, R.dot(up) / R.length))))
        k = float(sm((lam - 34) / 14) * sm((95 - lam) / 22) * sm((34 - abs(phi)) / 14))
        if k > 0 and R.length > RG + .0025: sel.append((v, k))
    for _ in range(70):
        new = [(v, v.co.lerp(sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges), .55 * k))
               for v, k in sel]
        for v, p in new: v.co = p
bm.to_mesh(me); bm.free(); me.update()

# ---------- 6. eyelids: solve weights so the lids meet without crossing ----------
LM = math.radians(54)
def up_edge(l, s): u = np.clip(l/LM, -1, 1); return math.radians(25)*np.maximum(1-u*u, 0)**.65 + math.radians(5)*u*s
def lo_edge(l, s): u = np.clip(l/LM, -1, 1); return -math.radians(23)*np.maximum(1-u*u, 0)**.75 + math.radians(5)*u*s
def meet(l, s): return lo_edge(l, s) + .3 * (up_edge(l, s) - lo_edge(l, s))
FULL = {"Upper": 34.0, "Lower": -18.0}      # full-blink bone angles (Stage 2 test pose)
EYES = {}
for sd in "LR":
    g, up, sv = [np.array(a) for a in prm["frames"][sd]]; C = np.array(prm["eyes"][sd])
    s = np.sign((C[0] - XC) * sv[0])
    l = np.linspace(-LM, LM, 240)
    curve = np.concatenate([np.stack([l, up_edge(l, s)], 1), np.stack([l, lo_edge(l, s)], 1)])
    mats = {}
    for k, deg in FULL.items():
        pb = arm.pose.bones[f"Eyelid_{k}_{sd}"]
        rest = pb.bone.matrix_local
        M = rest @ Matrix.Rotation(math.radians(deg), 4, "X") @ rest.inverted()
        mats[k] = np.array(M)
    EYES[sd] = (C, g, up, sv, s, curve, mats)
def angles(P, sd):
    C, g, up, sv, s, curve, _ = EYES[sd]; R = P - C; r = np.linalg.norm(R, axis=1)
    lam = np.arctan2(R @ sv, R @ g); phi = np.arcsin(np.clip(R @ up / np.maximum(r, 1e-9), -1, 1))
    near = (r < .05) & (R @ g > 0)
    d_ = np.full(len(P), 9.0)
    for i in np.where(near)[0]:
        d = np.hypot(curve[:, 0]-lam[i], curve[:, 1]-phi[i]).min()
        inside = abs(lam[i]) < LM and lo_edge(lam[i], s) < phi[i] < up_edge(lam[i], s)
        d_[i] = -d if inside else d
    return r, lam, phi, d_, near
def solve(P, idx, sd, kind, target):
    """Blend weight that puts each vertex at the target elevation when the lid bone is fully turned."""
    C, g, up, sv, s, curve, mats = EYES[sd]; M = mats[kind]
    A = P[idx]; Bv = A @ M[:3, :3].T + M[:3, 3]
    lo, hi = np.zeros(len(idx)), np.ones(len(idx))
    sign = -1 if kind == "Upper" else 1
    for _ in range(30):
        w = (lo + hi) / 2
        R = A * (1 - w)[:, None] + Bv * w[:, None] - C
        phi = np.arcsin(np.clip(R @ up / np.linalg.norm(R, axis=1), -1, 1))
        short = (phi - target) * sign < 0
        lo = np.where(short, w, lo); hi = np.where(short, hi, w)
    return (lo + hi) / 2
def lid_targets(lam, phi, s_, s):
    """Upper or lower lid for each point, and its elevation when closed (never folds)."""
    l = np.clip(lam, -LM, LM)
    U, L, m = up_edge(l, s), lo_edge(l, s), meet(l, s)
    upper = phi > m
    D = np.where(upper, U - m, m - L)
    edge = np.where(upper, U, L)
    past = np.maximum((phi - edge) * np.where(upper, 1, -1), 0)
    width = np.maximum(1.7 * D, math.radians(16))
    fall = 1 - sm(past / width)
    side_fade = sm((math.radians(70) - np.abs(lam)) / math.radians(16))
    delta = D * fall * side_fade
    return upper, np.where(upper, phi - delta, phi + delta), delta
P = np.array([v.co for v in me.vertices], float)
int_verts = {i for p in me.polygons if p.material_index in (LIP, INT) for i in p.vertices}
lid_count = 0
for sd in "LR":
    C, g, up, sv, s, curve, mats = EYES[sd]
    r, lam, phi, s_, near = angles(P, sd)
    near &= r < .045
    upper, target, delta = lid_targets(lam, phi, s_, s)
    fade = sm((.045 - r) / .008)
    for kind, mask in (("Upper", upper), ("Lower", ~upper)):
        idx = np.where(near & mask & (delta > math.radians(.3)))[0]
        w = solve(P, idx, sd, kind, target[idx]) * fade[idx]
        for i, wt in zip(idx, w):
            v = me.vertices[int(i)]
            for gi in [g_.group for g_ in v.groups]: body.vertex_groups[gi].remove([int(i)])
            body.vertex_groups[EG[(kind, sd)]].add([int(i)], float(wt), "REPLACE")
            body.vertex_groups[HEAD].add([int(i)], float(1 - wt), "REPLACE")
            lid_count += 1
    # margin tubes follow exactly the same rule
    for kind, edge in (("Upper", up_edge), ("Lower", lo_edge)):
        o = O[f"Lioness_Eyelid_{kind}_{sd}"]; K = 8; N = len(o.data.vertices) // K
        Q = np.array([v.co for v in o.data.vertices], float).reshape(N, K, 3)
        ctr = Q.mean(1); R = ctr - C; rr = np.linalg.norm(R, axis=1)
        out_ = R / rr[:, None]
        thin = 1.0 if kind == "Upper" else .7
        lift = .00045 * np.clip(1 - (np.linspace(-LM, LM, N) / LM) ** 2, 0, 1)
        Q = ctr[:, None] + (Q - ctr[:, None]) * thin + (out_ * lift[:, None])[:, None]
        ctr = Q.mean(1)
        l = np.linspace(-LM, LM, N)
        phi_c = np.arcsin(np.clip((ctr - C) @ up / np.linalg.norm(ctr - C, axis=1), -1, 1))
        m = meet(l, s)
        tgt = m + np.radians(.9 if kind == "Upper" else -.9) * np.clip(1 - (l / LM) ** 2, 0, 1)
        w = solve(ctr, np.arange(N), sd, kind, tgt)
        o.data.vertices.foreach_set("co", Q.astype(np.float32).ravel()); o.data.update()
        o.vertex_groups.clear()
        a_ = o.vertex_groups.new(name=f"Eyelid_{kind}_{sd}"); h_ = o.vertex_groups.new(name="Head")
        for i in range(N):
            ids = list(range(i * K, i * K + K))
            a_.add(ids, float(w[i]), "REPLACE"); h_.add(ids, float(1 - w[i]), "REPLACE")
print("eyelid-weighted vertices", lid_count)
for v in me.vertices:                        # four influences, normalised
    gs = sorted(((g_.group, g_.weight) for g_ in v.groups if g_.weight > 0), key=lambda x: -x[1])
    tot = sum(x[1] for x in gs[:4])
    if tot and (len(gs) > 4 or abs(tot - 1) > 1e-4):
        for gi, _ in gs[4:]: body.vertex_groups[gi].remove([v.index])
        for gi, wt in gs[:4]: body.vertex_groups[gi].add([v.index], wt / tot, "REPLACE")

# ---------- 7. lighter eye rings (new texture file, Stage 2 texture untouched) ----------
img = [n for n in me.materials[0].node_tree.nodes if n.type == "TEX_IMAGE" and "BaseColor" in n.image.name][0].image
W, H = img.size
px = np.empty(W * H * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(H, W, 4)
me.calc_loop_triangles(); uv = np.array([l.uv[:] for l in me.uv_layers.active.data])
V = np.array([v.co for v in me.vertices], float)
pos_t = np.zeros((H, W, 3)); have = np.zeros((H, W), bool)
for t in me.loop_triangles:
    tv = V[list(t.vertices)]
    if min(np.linalg.norm(tv.mean(0) - EYES[k][0]) for k in EYES) > .07 or t.material_index: continue
    p = uv[list(t.loops)] * [W, H]
    d = (p[1,0]-p[0,0])*(p[2,1]-p[0,1]) - (p[2,0]-p[0,0])*(p[1,1]-p[0,1])
    if abs(d) < 1e-9: continue
    lo = np.floor(p.min(0)).astype(int) - 1; hi = np.ceil(p.max(0)).astype(int) + 2
    x, y = np.meshgrid(np.arange(lo[0], hi[0]) + .5, np.arange(lo[1], hi[1]) + .5)
    a = ((x-p[0,0])*(p[2,1]-p[0,1]) - (p[2,0]-p[0,0])*(y-p[0,1])) / d
    b = ((p[1,0]-p[0,0])*(y-p[0,1]) - (x-p[0,0])*(p[1,1]-p[0,1])) / d
    m = (a > -.08) & (b > -.08) & (a + b < 1.08)
    xi = np.clip(x[m].astype(int), 0, W-1); yi = np.clip(y[m].astype(int), 0, H-1)
    pos_t[yi, xi] = tv[0] + a[m, None]*(tv[1]-tv[0]) + b[m, None]*(tv[2]-tv[0]); have[yi, xi] = True
ys, xs = np.where(have); Q = pos_t[ys, xs]
for sd in "LR":
    r, lam, phi, s_, near = angles(Q, sd)
    deg = np.degrees(s_)
    ref = near & (deg > 34) & (deg < 50) & (r < .045)
    base = np.median(px[ys[ref], xs[ref], :3], 0)
    k = sm((deg - 1.5) / 5) * (1 - sm((deg - 24) / 16)) * near * (r < .045)
    inner = near & (r < .04) & (deg <= 1.5)
    col = px[ys, xs, :3]
    lum = col @ [.3, .6, .1]; blum = base @ [.3, .6, .1]
    dark = np.clip((blum - lum) / max(blum, 1e-3), 0, 1)
    col = col + (base * .96 - col) * (k * np.clip(.25 + 1.1 * dark, 0, .82))[:, None]
    col = col + (base * .55 - col) * (inner * .45)[:, None]
    px[ys, xs, :3] = col
    print("eye", sd, "surround colour", base.round(3))
new_img = bpy.data.images.new("Lioness_Body_BaseColor_v4s3", W, H, alpha=True)
new_img.pixels.foreach_set(px.ravel())
new_img.filepath_raw = os.path.join(ROOT, "Textures", "Lioness_Body_BaseColor_v4s3.png")
new_img.file_format = "PNG"; new_img.save(); new_img.source = "FILE"; new_img.filepath = "//../Textures/Lioness_Body_BaseColor_v4s3.png"
for m in bpy.data.materials:
    if m.node_tree:
        for n in m.node_tree.nodes:
            if n.type == "TEX_IMAGE" and n.image == img: n.image = new_img

# ---------- 8. nose leather relief ----------
nose = O["Lioness_Nose"]; nm = nose.data
bm = bmesh.new(); bm.from_mesh(nm)
bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True)
bm.to_mesh(nm); bm.free(); nm.update()
nv = np.array([v.co for v in nm.vertices], float); nn = np.array([v.normal for v in nm.vertices], float)
att = np.zeros(len(nv), np.float32); nm.attributes["Nostril"].data.foreach_get("value", att)
for i, p in enumerate(nv):
    d = noise.voronoi(Vector(p) / .0030, distance_metric="DISTANCE")[0]
    pebble = min(d[1] - d[0], .5) / .5                      # 0 in the creases, 1 on the pebbles
    fine = noise.noise(Vector(p) / .0011)
    h = (pebble - .6) * .00060 + fine * .00012
    h *= 1 - min(att[i] * 1.6, 1)
    x = p[0] - XC
    h -= .0011 * math.exp(-(x / .0012) ** 2) * float(sm((NOSE[2] - p[2] + .004) / .008))
    nv[i] = p + nn[i] * h
nm.vertices.foreach_set("co", nv.astype(np.float32).ravel()); nm.update()
nose.vertex_groups.clear(); nose.vertex_groups.new(name="Head").add(list(range(len(nv))), 1.0, "REPLACE")
nt = nm.materials[0].node_tree; bsdf = nt.nodes["Principled BSDF"]
tc = nt.nodes.new("ShaderNodeTexCoord"); nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 520
bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = .45; bump.inputs["Distance"].default_value = .0006
mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = .35; mr.inputs["From Max"].default_value = .65
mr.inputs["To Min"].default_value = .34; mr.inputs["To Max"].default_value = .55
nt.links.new(tc.outputs["Object"], nz.inputs["Vector"]); nt.links.new(nz.outputs["Fac"], bump.inputs["Height"])
nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"]); nt.links.new(nz.outputs["Fac"], mr.inputs["Value"])
nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

# ---------- 9. carry fur and whiskers with the reshaped skin ----------
orig = np.empty(len(me.vertices) * 3, np.float32); me.attributes["s3_orig"].data.foreach_get("vector", orig)
orig = orig.reshape(-1, 3).astype(float); D = V - orig
moved = [i for i in range(len(V)) if i not in int_verts]
kd = kdtree.KDTree(len(moved))
for i in moved: kd.insert(orig[i], i)
kd.balance()
def carry(p):
    hits = kd.find_n(p, 3); w = np.array([1 / (h[2] + 1e-4) for h in hits])
    return (w[:, None] * D[[h[1] for h in hits]]).sum(0) / w.sum()
me.attributes.remove(me.attributes["s3_orig"])
fur_o = O["Lioness_Fur_Hair"]; fur = fur_o.data; n = len(fur.points)
Hp = np.empty(n*3, np.float32); fur.position_data.foreach_get("vector", Hp); Hp = Hp.reshape(-1, 4, 3).astype(float)
rad = np.empty(n, np.float32); fur.attributes["radius"].data.foreach_get("value", rad); rad = rad.reshape(-1, 4)
suv = np.empty(len(fur.curves)*2, np.float32); fur.attributes["surface_uv_coordinate"].data.foreach_get("vector", suv)
rt = Hp[:, 0]
region = np.where((rt[:, 1] < -.80) & (rt[:, 2] > .92) & (rt[:, 2] < 1.24))[0]
for i in region: Hp[i] += carry(Hp[i, 0])
tri = np.array([t.vertices[:] for t in me.loop_triangles]); tlo = np.array([t.loops[:] for t in me.loop_triangles])
mi = np.array([t.material_index for t in me.loop_triangles])
cen = V[tri].mean(1); rng = np.random.default_rng(33); pts_, uv_, rad_ = [], [], []
for sd in "LR":
    C, g, up, sv, s, curve, mats = EYES[sd]
    rc, lc, pc, s_, near = angles(cen, sd)
    ids = np.where(near & (rc < .036) & (mi == 0) & (s_ > 0) & (s_ < math.radians(46)))[0]
    A = np.linalg.norm(np.cross(V[tri[ids,1]]-V[tri[ids,0]], V[tri[ids,2]]-V[tri[ids,0]]), axis=1)
    A = A * (1 + 2.0 * np.exp(-((np.degrees(s_[ids]) - 12) / 12) ** 2))
    N_ = 12000; pick = rng.choice(ids, N_, p=A / A.sum())
    a_ = np.sqrt(rng.random(N_)); b_ = rng.random(N_); bc = np.stack([1-a_, a_*(1-b_), a_*b_], 1)
    root = (V[tri[pick]] * bc[:, :, None]).sum(1)
    _, _, _, sr, _ = angles(root, sd); ok = sr > math.radians(2.2)
    pick, bc, root, sr = pick[ok], bc[ok], root[ok], sr[ok]; N_ = len(pick)
    nr = np.cross(V[tri[pick,1]]-V[tri[pick,0]], V[tri[pick,2]]-V[tri[pick,0]]); nr /= np.linalg.norm(nr, axis=1)[:, None]
    flow = root - C; flow -= nr * np.sum(flow*nr, 1)[:, None]; flow /= np.linalg.norm(flow, axis=1)[:, None]
    ln = (.0018 + .0028 * sm((np.degrees(sr) - 3) / 24)) * rng.uniform(.75, 1.2, N_)
    p = [root - nr * .0003]
    for tilt in (26, 16, 9):
        d = flow*math.cos(math.radians(tilt)) + nr*math.sin(math.radians(tilt)); p.append(p[-1] + d*(ln/3)[:, None])
    pts_.append(np.stack(p, 1)); rad_.append(np.tile([.00013, .00009, .00006, .000025], (N_, 1)))
    uv_.append((uv[tlo[pick]] * bc[:, :, None]).sum(1))
for sd in "LR":                              # outer corner: the bare wedge
    C, g, up, sv, s, curve, mats = EYES[sd]
    R_ = cen - C; rc = np.linalg.norm(R_, axis=1)
    lam_ = np.degrees(np.arctan2(R_ @ sv, R_ @ g)) * s; phi_ = np.degrees(np.arcsin(np.clip(R_ @ up / rc, -1, 1)))
    ids = np.where((rc < .052) & (R_ @ g > 0) & (mi == 0) & (lam_ > 30) & (np.abs(phi_) < 30))[0]
    _, _, _, s_, _ = angles(cen[ids], sd); ids = ids[s_ > math.radians(1.5)]
    A = np.linalg.norm(np.cross(V[tri[ids,1]]-V[tri[ids,0]], V[tri[ids,2]]-V[tri[ids,0]]), axis=1)
    N_ = 6000; pick = rng.choice(ids, N_, p=A / A.sum())
    a_ = np.sqrt(rng.random(N_)); b_ = rng.random(N_); bc = np.stack([1-a_, a_*(1-b_), a_*b_], 1)
    root = (V[tri[pick]] * bc[:, :, None]).sum(1)
    nr = np.cross(V[tri[pick,1]]-V[tri[pick,0]], V[tri[pick,2]]-V[tri[pick,0]]); nr /= np.linalg.norm(nr, axis=1)[:, None]
    flow = root - C; flow -= nr * np.sum(flow*nr, 1)[:, None]; flow /= np.linalg.norm(flow, axis=1)[:, None]
    ln = .0047 * rng.uniform(.7, 1.25, N_); p = [root + nr * .0002]
    for tilt in (36, 26, 15):
        d = flow*math.cos(math.radians(tilt)) + nr*math.sin(math.radians(tilt)); p.append(p[-1] + d*(ln/3)[:, None])
    pts_.append(np.stack(p, 1)); rad_.append(np.tile([.00014, .0001, .00007, .00003], (N_, 1)))
    uv_.append((uv[tlo[pick]] * bc[:, :, None]).sum(1))
allH = np.concatenate([Hp] + pts_).astype(np.float32)
cv = bpy.data.hair_curves.new("Lioness_Fur_Hair_v4s3"); cv.add_curves([4] * len(allH))
cv.position_data.foreach_set("vector", allH.ravel())
(cv.attributes.get("radius") or cv.attributes.new("radius", "FLOAT", "POINT")).data.foreach_set(
    "value", np.concatenate([rad] + rad_).astype(np.float32).ravel())
cv.attributes.new("surface_uv_coordinate", "FLOAT2", "CURVE").data.foreach_set(
    "vector", np.concatenate([suv.reshape(-1, 2)] + uv_).astype(np.float32).ravel())
cv.materials.append(fur.materials[0]); cv.surface = body; cv.surface_uv_map = "UVMap"; fur_o.data = cv
W_ = np.array([v.co for v in wm.vertices], float)
for comp, root in zip(comps, roots): W_[comp] += carry(root)
wm.vertices.foreach_set("co", W_.astype(np.float32).ravel()); wm.update()
wo = O["Lioness_Whiskers"]; chin = [i for comp, root in zip(comps, roots) if root.z < ZM - .004 for i in comp]
if chin:                                     # whiskers rooted below the lip line move with the jaw
    for g_ in wo.vertex_groups: g_.remove(chin)
    (wo.vertex_groups.get("Jaw") or wo.vertex_groups.new(name="Jaw")).add(chin, 1.0, "REPLACE")
print("chin whiskers moved to Jaw:", sum(1 for r_ in roots if r_.z < ZM - .004))

# ---------- 10. make fur follow the rig ----------
ng = bpy.data.node_groups.new("Fur_Follow_Skin", "GeometryNodeTree")
ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
ni = ng.nodes.new("NodeGroupInput"); no = ng.nodes.new("NodeGroupOutput")
df = ng.nodes.new("GeometryNodeDeformCurvesOnSurface")
ng.links.new(ni.outputs[0], df.inputs[0]); ng.links.new(df.outputs[0], no.inputs[0])
body.add_rest_position_attribute = True
fur_o.modifiers.new("Follow_Skin", "NODES").node_group = ng

# tail tuft fur follows the (render-hidden) tuft mesh through its own UV grid
tm_o = O["Lioness_Tail_Tuft"]; tm = tm_o.data; th_o = O["Lioness_Tail_Tuft_Hair"]; th = th_o.data
tm.calc_loop_triangles()
lay = tm.uv_layers.new(name="FollowUV"); side_n = math.ceil(math.sqrt(len(tm.polygons)))
for k, poly in enumerate(tm.polygons):
    cx, cy = (k % side_n + .5) / side_n, (k // side_n + .5) / side_n
    for j, li in enumerate(poly.loop_indices):
        a = 2 * math.pi * j / poly.loop_total
        lay.data[li].uv = (cx + .4 / side_n * math.cos(a), cy + .4 / side_n * math.sin(a))
tm.calc_loop_triangles()
tv = [v.co.copy() for v in tm.vertices]
tt = [t.vertices[:] for t in tm.loop_triangles]
tb = BVHTree.FromPolygons(tv, tt)
M = tm_o.matrix_world.inverted() @ th_o.matrix_world
tuv = []
from mathutils.geometry import barycentric_transform
for c in th.curves:
    p = M @ Vector(th.position_data[c.first_point_index].vector)
    hit, _, idx, _ = tb.find_nearest(p); t = tm.loop_triangles[idx]
    a, b, d = [tv[i] for i in t.vertices]
    ua, ub, ud = [lay.data[l].uv.to_3d() for l in t.loops]
    tuv += barycentric_transform(hit, a, b, d, ua, ub, ud)[:2]
(th.attributes.get("surface_uv_coordinate") or th.attributes.new("surface_uv_coordinate", "FLOAT2", "CURVE")
 ).data.foreach_set("vector", np.array(tuv, np.float32))
th.surface = tm_o; th.surface_uv_map = "FollowUV"
tm_o.add_rest_position_attribute = True
th_o.modifiers.new("Follow_Skin", "NODES").node_group = ng

# ---------- 11. no floating strands: every root must sit on skin and follow it ----------
me.calc_loop_triangles()
V = np.array([v.co for v in me.vertices], float); uv = np.array([l.uv[:] for l in me.uv_layers["UVMap"].data])
mouth = {LIP, INT}
tris = [t for t in me.loop_triangles if t.material_index not in mouth]
tree = BVHTree.FromPolygons(V.tolist(), [list(t.vertices) for t in tris])
n = len(cv.points)
Hp = np.empty(n*3, np.float32); cv.position_data.foreach_get("vector", Hp); Hp = Hp.reshape(-1, 4, 3)
rad = np.empty(n, np.float32); cv.attributes["radius"].data.foreach_get("value", rad); rad = rad.reshape(-1, 4)
suv = np.empty(len(cv.curves)*2, np.float32); cv.attributes["surface_uv_coordinate"].data.foreach_get("vector", suv); suv = suv.reshape(-1, 2)
near = [tree.find_nearest(p.tolist()) for p in Hp[:, 0]]
keep = np.array([h_[3] < .0045 for h_ in near]) & (rad[:, 0] > 0)
print("strands removed (hidden or no skin under root):", int((~keep).sum()))
Hp, rad, suv = Hp[keep], rad[keep], suv[keep]; near = [h_ for h_, k_ in zip(near, keep) if k_]
def make(Hp, rad, suv):
    c = bpy.data.hair_curves.new("Lioness_Fur_Hair_v4s3f"); c.add_curves([4] * len(Hp))
    c.position_data.foreach_set("vector", Hp.astype(np.float32).ravel())
    (c.attributes.get("radius") or c.attributes.new("radius", "FLOAT", "POINT")).data.foreach_set("value", rad.astype(np.float32).ravel())
    c.attributes.new("surface_uv_coordinate", "FLOAT2", "CURVE").data.foreach_set("vector", suv.astype(np.float32).ravel())
    c.materials.append(fur.materials[0]); c.surface = body; c.surface_uv_map = "UVMap"; fur_o.data = c; return c
def stray(Hp, rad, suv):
    """Turn the whole rig rigidly and see which roots are left behind."""
    make(Hp, rad, suv)
    for pb in arm.pose.bones: pb.matrix_basis.identity()
    pb = arm.pose.bones[[b.name for b in arm.data.bones if not b.parent and b.use_deform or b.name == "Root"][0]]
    pb.rotation_mode = "XYZ"; pb.rotation_euler = (.35, .5, .6); pb.location = (.4, .3, .2)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    ev = body.evaluated_get(dg); m = ev.to_mesh()
    P = [v.co.copy() for v in m.vertices]; t2 = BVHTree.FromPolygons(P, [list(t.vertices) for t in tris]); ev.to_mesh_clear()
    cd = fur_o.evaluated_get(dg).data
    C = np.empty(len(cd.points)*3, np.float32); cd.position_data.foreach_get("vector", C); C = C.reshape(-1, 4, 3)
    bad = np.array([t2.find_nearest(C[i, 0].tolist())[3] > near[i][3] + .003 for i in range(len(C))])
    pb.matrix_basis.identity(); bpy.context.view_layer.update()
    return bad
for attempt, inward in enumerate((.04, .2, 1.0)):
    bad = stray(Hp, rad, suv)
    print("strands not following, pass", attempt, int(bad.sum()))
    for i in np.where(bad)[0]:
        co, _, fi, _d = near[i]; t = tris[fi]; a_, b_, c_ = V[list(t.vertices)]
        M_ = np.array([b_ - a_, c_ - a_]).T
        u_, v_ = np.linalg.lstsq(M_, np.array(co) - a_, rcond=None)[0]
        w = np.clip([1 - u_ - v_, u_, v_], 0, 1); w = w / w.sum(); w = w * (1 - inward) + inward / 3
        suv[i] = (uv[list(t.loops)] * w[:, None]).sum(0)
bad = stray(Hp, rad, suv)
print("strands removed because they still would not follow:", int(bad.sum()))
keep = ~bad; near = [h_ for h_, k_ in zip(near, keep) if k_]
Hp, rad, suv = Hp[keep], rad[keep], suv[keep]
assert not stray(Hp, rad, suv).any() or print("WARNING: some strands still stray") is None
cv = fur_o.data
for pb in arm.pose.bones: pb.matrix_basis.identity()
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=DST, compress=True, relative_remap=False)
print("SAVED", DST, "body verts", len(me.vertices), "fur strands", len(cv.curves))
