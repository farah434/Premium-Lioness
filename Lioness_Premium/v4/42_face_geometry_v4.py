"""Stage v4-2 (Blender 5.0.1): eyelids built from face skin, new nose, muzzle/cheek/chin/forehead shaping.
Bones and actions are not edited. Usage: python 42_face_geometry_v4.py -- <Lioness_Premium dir>"""
import bpy, bmesh, sys, os, json, math, numpy as np
from mathutils import Vector, kdtree
from mathutils.bvhtree import BVHTree
ROOT = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "v4", "Lioness_Premium_v4_stage1.blend"), use_scripts=False)
O = bpy.data.objects; body = O["Lioness_Body"]; me = body.data; arm = O["Lioness_Rig"]
prm = json.load(open(os.path.join(ROOT, "v2", "eye_params.json"))); RG = prm["RG"]
for a in bpy.data.armatures: a.pose_position = "REST"
NOSE = np.mean([v.co for v in O["Lioness_Nose"].data.vertices], 0)
XC = (prm["eyes"]["L"][0] + prm["eyes"]["R"][0]) / 2
def sm(x):
    x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)

# ---------- 1. smooth positional field for muzzle, cheeks, jaw, forehead ----------
ny, nz = NOSE[1], NOSE[2]
BLOBS = []  # centre, radii, direction, millimetres
for s in (1, -1):
    BLOBS += [((XC+s*.038, ny+.022, nz-.030), (.034, .045, .028), (s*.5, -.75, -.1), 7.5),   # whisker pad
              ((XC+s*.040, ny+.090, nz+.028), (.028, .060, .030), (s, 0, .35), 5.0),          # broad nose bridge
              ((XC+s*.072, ny+.085, nz-.004), (.022, .040, .024), (-s, .2, 0), 3.0),          # muzzle/cheek break
              ((XC+s*.125, -.895, 1.105), (.045, .060, .040), (s, 0, .1), 6.0),               # zygomatic
              ((XC+s*.100, -.835, 1.010), (.048, .060, .045), (s, 0, -.6), 5.5),              # jaw angle
              ((XC+s*.078, -.945, 1.190), (.034, .035, .016), (0, -.7, .7), 3.0)]             # brow
BLOBS += [((XC, ny+.075, nz+.045), (.032, .075, .028), (0, -.1, 1), 2.5),
          ((XC, ny+.006, nz-.038), (.005, .032, .022), (0, 1, 0), 3.5),                       # philtrum
          ((XC, ny+.042, nz-.074), (.040, .050, .028), (0, -1, -.35), 6.0),                   # chin
          ((XC, -.895, 1.222), (.060, .065, .040), (0, -.4, 1), 3.0)]                         # forehead
def field(P):
    D = np.zeros_like(P)
    for c, r, d, mm in BLOBS:
        q = np.linalg.norm((P - np.array(c)) / np.array(r), axis=1)
        d = np.array(d, float); D += np.exp(-2 * q * q)[:, None] * d / np.linalg.norm(d) * mm / 1000
    return D

# ---------- 2. eye frames and almond outline ----------
LM = math.radians(54)
def up_edge(l, s): u = np.clip(l/LM, -1, 1); return math.radians(25)*np.maximum(1-u*u, 0)**.65 + math.radians(5)*u*s
def lo_edge(l, s): u = np.clip(l/LM, -1, 1); return -math.radians(23)*np.maximum(1-u*u, 0)**.75 + math.radians(5)*u*s
def taper(l): return np.maximum(1 - (l/LM)**2, 0)**.5
EYES = {}
for sd in ("L", "R"):
    g, up, side = [np.array(v) for v in prm["frames"][sd]]; C = np.array(prm["eyes"][sd])
    s = np.sign((C[0]-XC) * side[0])       # +1 when +side points away from the midline
    l = np.linspace(-LM, LM, 240)
    curve = np.concatenate([np.stack([l, up_edge(l, s)], 1), np.stack([l, lo_edge(l, s)], 1)])
    EYES[sd] = (C, g, up, side, s, curve)
def angles(P, sd):
    C, g, up, side, s, curve = EYES[sd]; R = P - C; r = np.linalg.norm(R, axis=1)
    lam = np.arctan2(R @ side, R @ g); phi = np.arcsin(np.clip(R @ up / np.maximum(r, 1e-9), -1, 1))
    near = (r < .046) & (R @ g > 0)
    sd_ = np.full(len(P), 9.0); cp = np.zeros((len(P), 2))
    for i in np.where(near)[0]:
        d = np.hypot(curve[:, 0]-lam[i], curve[:, 1]-phi[i]); k = d.argmin(); cp[i] = curve[k]
        inside = abs(lam[i]) < LM and lo_edge(lam[i], s) < phi[i] < up_edge(lam[i], s)
        sd_[i] = -d[k] if inside else d[k]
    return r, lam, phi, sd_, near, cp
def new_radius(r, lam, phi, s_, s):
    deg = np.degrees(s_); upper = phi > math.radians(5)*np.clip(lam/LM, -1, 1)*s
    lid = RG + .0017 + .0021*sm(deg/8) - .0005*np.exp(-((deg-15)/4.0)**2)*upper
    t = sm((deg - 9) / 22)
    out = lid*(1-t) + np.maximum(r, lid - .0015)*t
    out = r + (out - r)*sm((.031 - r)/.006)          # leave skin away from the socket where it is
    return np.where((s_ < 0) & (r < .028), np.minimum(r, RG - .0022), out), upper
def from_angles(C, g, up, side, r, lam, phi):
    return C + r[:, None]*(np.cos(phi)[:, None]*(np.cos(lam)[:, None]*g + np.sin(lam)[:, None]*side) + np.sin(phi)[:, None]*up)

# ---------- 3. local subdivision, then shape ----------
bm = bmesh.new(); bm.from_mesh(me)
for radius in (.036, .027):
    cs = [Vector(EYES[k][0]) for k in EYES]
    edges = [e for e in bm.edges if min(((e.verts[0].co+e.verts[1].co)/2 - c).length for c in cs) < radius]
    bmesh.ops.subdivide_edges(bm, edges=edges, cuts=1, use_grid_fill=True)
nose_c = Vector(NOSE)
edges = [e for e in bm.edges if ((e.verts[0].co+e.verts[1].co)/2 - nose_c).length < .075 and e.calc_length() > .005]
bmesh.ops.subdivide_edges(bm, edges=edges, cuts=1, use_grid_fill=True)
bm.to_mesh(me); bm.free(); me.update()
P = np.array([v.co for v in me.vertices], float)
P += field(P)
for sd, (C, g, up, side, s, curve) in EYES.items():
    r, lam, phi, s_, near, cp = angles(P, sd)
    near = near & (r < .032)
    snap = near & (np.abs(s_) < math.radians(3.2))
    lam = np.where(snap, cp[:, 0], lam); phi = np.where(snap, cp[:, 1], phi); s_ = np.where(snap, 0.0, s_)
    rn, upper = new_radius(r, lam, phi, s_, s)
    P[near] = from_angles(C, g, up, side, rn, lam, phi)[near]
    move = near & (r < .027) & (s_ > math.radians(2.5)) & (s_ < math.radians(42))
    E = np.array([e.vertices[:] for e in me.edges]); deg_ = np.bincount(E.ravel(), minlength=len(P))
    for it in range(14):
        acc = np.zeros_like(P); np.add.at(acc, E[:, 0], P[E[:, 1]]); np.add.at(acc, E[:, 1], P[E[:, 0]])
        P[move] = .4*P[move] + .6*(acc/np.maximum(deg_, 1)[:, None])[move]
        r2, lam2, phi2, s2, near2, _ = angles(P, sd)
        keep = move & near2 & (s2 > 0) & (s2 < math.radians(16))
        rr, _u = new_radius(r2, lam2, phi2, s2, s)
        P[keep] = from_angles(C, g, up, side, rr, lam2, phi2)[keep]
    r, lam, phi, s_, near, cp = angles(P, sd); s_ = np.where(snap, 0.0, s_)
    upper = phi > math.radians(5)*np.clip(lam/LM, -1, 1)*s
    # ---------- 4. eyelid weights on the face skin ----------
    w = taper(lam) * (1 - sm(np.degrees(np.maximum(s_, 0)) / 17)) * near * (np.abs(lam) < LM)
    w = np.where(s_ < 0, taper(lam)*near, w) * sm((.029 - r)/.005)
    for kind, sel in (("Upper", upper), ("Lower", ~upper)):
        name = f"Eyelid_{kind}_{sd}"; grp = body.vertex_groups.get(name) or body.vertex_groups.new(name=name)
        for i in np.where(sel & (w > .02))[0]:
            v = me.vertices[int(i)]
            old = sorted(((g_.group, g_.weight) for g_ in v.groups if g_.group != grp.index and g_.weight > 0), key=lambda x: -x[1])[:3]
            tot = sum(x[1] for x in old)
            for gi in [g_.group for g_ in v.groups]: body.vertex_groups[gi].remove([int(i)])
            for gi, wt in old: body.vertex_groups[gi].add([int(i)], wt/tot*(1-float(w[i])), "REPLACE")
            grp.add([int(i)], float(w[i]) if tot else 1.0, "REPLACE")
me.vertices.foreach_set("co", P.astype(np.float32).ravel()); me.update()

# ---------- 5. lid margins replace the old shells ----------
lm = bpy.data.materials["Eyelid_Skin"]
b = lm.node_tree.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = .42; b.inputs["Specular IOR Level"].default_value = .25
for sd, (C, g, up, side, s, curve) in EYES.items():
    for kind, edge in (("Upper", up_edge), ("Lower", lo_edge)):
        o = O[f"Lioness_Eyelid_{kind}_{sd}"]; N, K = 40, 8
        lam = np.linspace(-LM, LM, N); phi = edge(lam, s)
        line = from_angles(C, g, up, side, np.full(N, RG+.0019), lam, phi)
        verts, faces = [], []
        for i in range(N):
            tan = line[min(i+1, N-1)] - line[max(i-1, 0)]; tan /= np.linalg.norm(tan)
            a = line[i]-C; a /= np.linalg.norm(a); bb = np.cross(tan, a)
            rad = .0005 + (.0006 if kind == "Upper" else .0004)*float(taper(lam[i]))
            verts += [tuple(line[i] + rad*(math.cos(t)*a + math.sin(t)*bb)) for t in np.linspace(0, 2*math.pi, K, endpoint=False)]
        for i in range(N-1):
            for j in range(K): faces.append((i*K+j, (i+1)*K+j, (i+1)*K+(j+1)%K, i*K+(j+1)%K))
        faces += [tuple(range(K))[::-1], tuple((N-1)*K+j for j in range(K))]
        new = bpy.data.meshes.new(o.name + "_v4"); new.from_pydata(verts, [], faces); new.update()
        bm = bmesh.new(); bm.from_mesh(new); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(new); bm.free()
        for p in new.polygons: p.use_smooth = True
        new.materials.append(lm); o.data = new
        o.vertex_groups.clear()
        gl = o.vertex_groups.new(name=f"Eyelid_{kind}_{sd}"); gh = o.vertex_groups.new(name="Head")
        for i in range(N):
            w = float(taper(lam[i])); idx = list(range(i*K, i*K+K)); gl.add(idx, w, "REPLACE"); gh.add(idx, 1-w, "REPLACE")

# ---------- 6. eyes: flatter cornea, deeper iris, clean catchlight ----------
for sd, (C, g, up, side, s, curve) in EYES.items():
    e = O["Lioness_Eye_"+sd].data
    cornea = {v for p in e.polygons if p.material_index == 1 for v in p.vertices}
    for i in cornea:
        d = np.array(e.vertices[i].co) - C; d /= np.linalg.norm(d)
        e.vertices[i].co = C + d*RG*1.015*(1 + .05*max(float(d @ g), 0)**4)
c = bpy.data.materials["Eye_Cornea"].node_tree.nodes["Principled BSDF"]
c.inputs["Roughness"].default_value = .015; c.inputs["Specular IOR Level"].default_value = .22; c.inputs["Alpha"].default_value = .018
gm = bpy.data.materials["Eye_Globe"].node_tree; pb = gm.nodes["Principled BSDF"]
tx = [n for n in gm.nodes if n.type == "TEX_IMAGE"][0]
hs = gm.nodes.new("ShaderNodeHueSaturation"); hs.inputs["Value"].default_value = .42; hs.inputs["Saturation"].default_value = 1.08
gm.links.new(tx.outputs["Color"], hs.inputs["Color"]); gm.links.new(hs.outputs["Color"], pb.inputs["Base Color"])
pb.inputs["Emission Strength"].default_value = 0.0; pb.inputs["Coat Weight"].default_value = 0.0; pb.inputs["Specular IOR Level"].default_value = 0.05

# ---------- 7. nose leather ----------
bm = bmesh.new(); bm.from_mesh(me); bvh = BVHTree.FromBMesh(bm); bm.free()
zc = NOSE[2] + .003
# outline (x, z) in metres, right half from top centre to bottom point
half = [(0, .0170), (.012, .0185), (.024, .0180), (.0315, .0125), (.0300, .0035), (.0215, -.0045), (.0115, -.0125), (.0040, -.0200), (0, -.0215)]
outline = half + [(-x, z) for x, z in half[-2:0:-1]]
def catmull(pts, k=8):
    out = []
    for i in range(len(pts)):
        p0, p1, p2, p3 = [np.array(pts[(i+j-1) % len(pts)]) for j in range(4)]
        for t in np.arange(k)/k:
            out.append(.5*(2*p1 + (p2-p0)*t + (2*p0-5*p1+4*p2-p3)*t*t + (3*p1-p0-3*p2+p3)*t**3))
    return np.array(out)
rim = catmull(outline); NS, NR = len(rim), 26
def surface(x, z):
    hit = bvh.ray_cast(Vector((XC+x, NOSE[1]-.09, zc+z)), Vector((0, 1, 0)), .3)[0]
    return hit.y if hit else bvh.find_nearest(Vector((XC+x, NOSE[1], zc+z)))[0].y
yr = np.array([surface(x, z) for x, z in rim*1.0]); front = surface(0, 0)
verts = [None]; faces = []; dark = []
def point(x, z, r):
    ysurf = surface(x, z)
    h = .0058*(1 - r**6) - .0012*r**10 + .0012
    cav = 0.0; rimh = 0.0
    for sg in (1, -1):
        cx, cz = sg*.0170, .0035; a = math.radians(32*sg)
        dx = (x-cx)*math.cos(a) + (z-cz)*math.sin(a); dz = -(x-cx)*math.sin(a) + (z-cz)*math.cos(a)
        q = math.hypot(dx/.0085, dz/.0048)
        cav = max(cav, float(sm((1.25-q)/.65))); rimh = max(rimh, math.exp(-((q-1.45)/.3)**2))
    h += .0024*rimh*(1-r**8) - .0105*cav
    h -= .0016*math.exp(-(x/.0016)**2)*float(sm((-z+.002)/.008))
    return (XC+x, ysurf - h, zc+z), cav
p0, c0 = point(0, 0, 0); verts[0] = p0; dark.append(c0)
for i in range(1, NR+1):
    r = i/NR
    for x, z in rim:
        p, cv = point(x*r, z*r, r); verts.append(p); dark.append(cv)
for j in range(NS): faces.append((0, 1+j, 1+(j+1) % NS))
for i in range(NR-1):
    a, bb = 1+i*NS, 1+(i+1)*NS
    for j in range(NS): faces.append((a+j, bb+j, bb+(j+1) % NS, a+(j+1) % NS))
new = bpy.data.meshes.new("Lioness_Nose_v4"); new.from_pydata(verts, [], faces); new.update()
bm = bmesh.new(); bm.from_mesh(new); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
if sum(f.normal.y for f in bm.faces) > 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
bm.to_mesh(new); bm.free()
for p in new.polygons: p.use_smooth = True
att = new.attributes.new("Nostril", "FLOAT", "POINT"); att.data.foreach_set("value", np.array(dark, np.float32))
nose = O["Lioness_Nose"]; mat = bpy.data.materials["Nose_Leather"]; new.materials.append(mat); nose.data = new
nose.vertex_groups.clear(); nose.vertex_groups.new(name="Head").add(list(range(len(verts))), 1.0, "REPLACE")
nt = mat.node_tree
ramp = [n for n in nt.nodes if n.type == "VALTORGB"][0].color_ramp
ramp.elements[0].color = (.052, .024, .019, 1); ramp.elements[1].color = (.004, .002, .002, 1)
nt.nodes["Principled BSDF"].inputs["Roughness"].default_value = .46

for v in me.vertices:
    q = math.hypot((v.co.x-XC)/.029, (v.co.z-zc)/.0185)
    if q < 1 and v.co.y < NOSE[1]+.04: v.co.y += .012*float(sm((1-q)/.35))
me.update()

# ---------- 8. carry fur and whiskers with the surface ----------
fur = O["Lioness_Fur_Hair"].data; n = len(fur.points)
H = np.empty(n*3, np.float32); fur.position_data.foreach_get("vector", H); H = H.reshape(-1, 4, 3).astype(float)
rad = np.empty(n, np.float32); fur.attributes["radius"].data.foreach_get("value", rad); rad = rad.reshape(-1, 4)
root = H[:, 0].copy(); delta = field(root); moved = root + delta
for sd, (C, g, up, side, s, curve) in EYES.items():
    r, lam, phi, s_, near, cp = angles(moved, sd)
    rn, _ = new_radius(r, lam, phi, s_, s)
    idx = near & (r < .040)
    moved[idx] = from_angles(C, g, up, side, rn, lam, phi)[idx]
    rad[idx & (s_ < math.radians(3.5))] = 0
    shorten = idx & (s_ >= math.radians(3.5)) & (s_ < math.radians(20))
    k = sm((np.degrees(s_[shorten]) - 2) / 22)[:, None, None]
    H[shorten] = H[shorten, :1] + (H[shorten] - H[shorten, :1]) * (.6 + .4*k)
H += (moved - root)[:, None, :]
x, z = moved[:, 0]-XC, moved[:, 2]-zc
under = (moved[:, 1] < NOSE[1]+.04) & ((x/.031)**2 + (z/.0205)**2 < 1)
rad[under] = 0
me.calc_loop_triangles(); uvl = me.uv_layers.active.data; rng = np.random.default_rng(21)
V = np.array([v.co for v in me.vertices], float)
tri = np.array([t.vertices[:] for t in me.loop_triangles]); tlo = np.array([t.loops[:] for t in me.loop_triangles])
cen = V[tri].mean(1); new_pts, new_uv, new_rad = [], [], []
for sd, (C, g, up, side, s, curve) in EYES.items():
    rc, _, _, s_, near, _ = angles(cen, sd)
    near = near & (rc < .030)
    ids = np.where(near & (s_ > math.radians(-3)) & (s_ < math.radians(36)))[0]
    A = np.linalg.norm(np.cross(V[tri[ids, 1]]-V[tri[ids, 0]], V[tri[ids, 2]]-V[tri[ids, 0]]), axis=1)
    N_ = 11000; pick = rng.choice(ids, N_, p=A/A.sum())
    a_ = np.sqrt(rng.random(N_)); b_ = rng.random(N_); bc = np.stack([1-a_, a_*(1-b_), a_*b_], 1)
    rt = (V[tri[pick]]*bc[:, :, None]).sum(1)
    nr = np.cross(V[tri[pick, 1]]-V[tri[pick, 0]], V[tri[pick, 2]]-V[tri[pick, 0]]); nr /= np.linalg.norm(nr, axis=1)[:, None]
    flow = rt - C; flow -= nr*np.sum(flow*nr, 1)[:, None]; flow /= np.linalg.norm(flow, axis=1)[:, None]
    _, _, _, sr, _, _ = angles(rt, sd)
    ln = (.0022 + .0048*sm((np.degrees(sr)-4)/24))*rng.uniform(.75, 1.2, N_)
    pts = [rt - nr*.0003]
    for tilt in (38, 25, 16):
        d = flow*math.cos(math.radians(tilt)) + nr*math.sin(math.radians(tilt)); pts.append(pts[-1] + d*(ln/3)[:, None])
    block = np.stack(pts, 1); rads = np.tile([.00013, .00009, .00006, .000025], (N_, 1)); rads[sr < math.radians(3.5)] = 0; new_rad.append(rads); new_pts.append(block); new_uv.append((np.array([[uvl[l].uv[:] for l in tlo[i]] for i in pick])*bc[:, :, None]).sum(1))
old_uv = np.empty(len(fur.curves)*2, np.float32); fur.attributes["surface_uv_coordinate"].data.foreach_get("vector", old_uv)
allH = np.concatenate([H] + new_pts).astype(np.float32)
allR = np.concatenate([rad] + new_rad).astype(np.float32)
allU = np.concatenate([old_uv.reshape(-1, 2)] + new_uv).astype(np.float32)
cv = bpy.data.hair_curves.new("Lioness_Fur_Hair_v4"); cv.add_curves([4]*len(allH))
cv.position_data.foreach_set("vector", allH.ravel())
(cv.attributes.get("radius") or cv.attributes.new("radius", "FLOAT", "POINT")).data.foreach_set("value", allR.ravel())
cv.attributes.new("surface_uv_coordinate", "FLOAT2", "CURVE").data.foreach_set("vector", allU.ravel())
cv.materials.append(fur.materials[0]); cv.surface = body; O["Lioness_Fur_Hair"].data = cv; cv.update_tag()

w = O["Lioness_Whiskers"].data; adj = [[] for _ in w.vertices]
for e in w.edges:
    a, bb = e.vertices; adj[a].append(bb); adj[bb].append(a)
W = np.array([v.co for v in w.vertices], float); seen = set()
tree = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [p.vertices[:] for p in me.polygons])
for s0 in range(len(adj)):
    if s0 in seen: continue
    st, comp = [s0], []; seen.add(s0)
    while st:
        a = st.pop(); comp.append(a)
        for bb in adj[a]:
            if bb not in seen: seen.add(bb); st.append(bb)
    base = min(comp, key=lambda i: tree.find_nearest(Vector(W[i]))[3])
    W[comp] += field(W[base:base+1])[0]
w.vertices.foreach_set("co", W.astype(np.float32).ravel()); w.update()
for v in me.vertices:        # export limit: four influences, normalised
    gs = sorted(((g_.group, g_.weight) for g_ in v.groups if g_.weight > 0), key=lambda x: -x[1])
    tot = sum(x[1] for x in gs[:4])
    if tot and (len(gs) > 4 or abs(tot-1) > 1e-3):
        for gi, _w in gs[4:]: body.vertex_groups[gi].remove([v.index])
        for gi, wt in gs[:4]: body.vertex_groups[gi].add([v.index], wt/tot, "REPLACE")
for a in bpy.data.armatures: a.pose_position = "POSE"
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "v4", "stage2_geo.blend"), compress=True, relative_remap=False)
print("SAVED verts", len(me.vertices), "nose verts", len(new.vertices))
