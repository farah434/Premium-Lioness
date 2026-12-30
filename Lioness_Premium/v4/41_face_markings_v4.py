"""Stage v4-1 (Blender 5.0.1): lioness facial markings, iris, eyelid rims. No geometry/rig/animation edits.
Usage: blender --background --factory-startup --python 41_face_markings_v4.py -- <Lioness_Premium dir>"""
import bpy, sys, os, numpy as np
from mathutils import Vector, kdtree
ROOT = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "Project", "Lioness_Premium.blend"), use_scripts=False)
O = bpy.data.objects; body = O["Lioness_Body"]; me = body.data
M = body.matrix_world
P = np.array([M @ v.co for v in me.vertices]); n = len(P)
N = np.array([v.normal for v in me.vertices])

def centre(name):
    o = O[name]; return np.mean([o.matrix_world @ v.co for v in o.data.vertices], 0)
EL, ER = centre("Lioness_Eye_L"), centre("Lioness_Eye_R")
NOSE = centre("Lioness_Nose")
XC = (EL[0] + ER[0]) / 2

def sm(x):
    x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)

# ear weight from the rig's own vertex groups
ear_groups = {g.index for g in body.vertex_groups if g.name.startswith("Ear_")}
EAR = np.array([min(1.0, sum(g.weight for g in v.groups if g.group in ear_groups)) for v in me.vertices])
# whisker roots: for each whisker strand, the point closest to the skin
kd = kdtree.KDTree(n)
for i, p in enumerate(P): kd.insert(p, i)
kd.balance()
w = O["Lioness_Whiskers"]; adj = [[] for _ in w.data.vertices]
for e in w.data.edges:
    a, b = e.vertices; adj[a].append(b); adj[b].append(a)
seen, roots = set(), []
for s in range(len(adj)):
    if s in seen: continue
    stack, comp = [s], []; seen.add(s)
    while stack:
        a = stack.pop(); comp.append(a)
        for b in adj[a]:
            if b not in seen: seen.add(b); stack.append(b)
    pts = [w.matrix_world @ w.data.vertices[i].co for i in comp]
    best = min(pts, key=lambda p: kd.find(p)[2])
    if (np.array(best) - NOSE)[2] < 0.06: roots.append(np.array(kd.find(best)[0]))
lips = None
if "mouth_side" in me.attributes:
    lv = P[np.array([a.value for a in me.attributes["mouth_side"].data]) > 0]
    if len(lv):
        lk = kdtree.KDTree(len(lv))
        for i, p in enumerate(lv): lk.insert(p, i)
        lk.balance(); lips = lk

# ---- world position of every texel ----
src = bpy.data.images["Lioness_Body_BaseColor.png"]; W, H = src.size
tex = np.array(src.pixels[:], np.float32).reshape(H, W, 4)
pos = np.zeros((H, W, 3), np.float32); nor = np.zeros((H, W, 3), np.float32)
ear = np.zeros((H, W), np.float32); cov = np.zeros((H, W), bool)
uv = me.uv_layers.active.data; me.calc_loop_triangles()
for t in me.loop_triangles:
    q = np.array([uv[l].uv[:] for l in t.loops]) * (W, H) - 0.5
    lo = np.maximum(np.floor(q.min(0) - 1).astype(int), 0); hi = np.minimum(np.ceil(q.max(0) + 1).astype(int), (W - 1, H - 1))
    d = (q[1, 1]-q[2, 1])*(q[0, 0]-q[2, 0]) + (q[2, 0]-q[1, 0])*(q[0, 1]-q[2, 1])
    if abs(d) < 1e-9 or (hi < lo).any(): continue
    x, y = np.meshgrid(np.arange(lo[0], hi[0]+1), np.arange(lo[1], hi[1]+1))
    a = ((q[1, 1]-q[2, 1])*(x-q[2, 0]) + (q[2, 0]-q[1, 0])*(y-q[2, 1])) / d
    b = ((q[2, 1]-q[0, 1])*(x-q[2, 0]) + (q[0, 0]-q[2, 0])*(y-q[2, 1])) / d
    c = 1 - a - b
    inside = (a > -0.08) & (b > -0.08) & (c > -0.08)
    x, y = x[inside], y[inside]; bc = np.stack([a[inside], b[inside], c[inside]], 1)
    v = list(t.vertices)
    pos[y, x] = bc @ P[v]; nor[y, x] = bc @ N[v]; ear[y, x] = bc @ EAR[v]; cov[y, x] = True

p = pos[cov]; nm = nor[cov]; col = tex[cov][:, :3] * 255.0; e = np.clip(ear[cov], 0, 1)
head = sm((-0.62 - p[:, 1]) / 0.08) * sm((p[:, 2] - 0.86) / 0.05)

def paint(mask, rgb, strength=1.0):
    global col
    m = np.clip(mask * strength, 0, 1)[:, None]
    col = col * (1 - m) + np.array(rgb, np.float32) * m

# feathered edges: jitter the lookup position so no marking has a clean outline
pj = p + 0.0028 * np.stack([np.sin(p[:, 1]*610 + p[:, 2]*370), np.sin(p[:, 2]*540 + p[:, 0]*450), np.sin(p[:, 0]*580 + p[:, 1]*410)], 1)

def blob(c, radii):
    return sm((1.6 - np.linalg.norm((pj - c) / np.array(radii), axis=1)) / 1.3)

def stroke(points, r0, r1):
    out = np.zeros(len(p))
    for i in range(len(points) - 1):
        a, b = points[i], points[i+1]; ab = b - a
        t = np.clip((p - a) @ ab / (ab @ ab), 0, 1)
        d = np.linalg.norm(p - (a + t[:, None] * ab), axis=1)
        r = r0 + (r1 - r0) * (i + t) / (len(points) - 1)
        out = np.maximum(out, sm((1.5 - d / r) / 1.0))
    return out

CREAM, DARK = (226, 207, 171), (46, 30, 20)
# darker crown and nose bridge, pale underside
paint(head * sm((nm[:, 2] - .35) / .5) * sm((p[:, 2] - NOSE[2] - .06) / .08), (150, 108, 66), .35)
paint(sm((-nm[:, 2] - .15) / .8), (214, 192, 154), .32)
for E_, s in ((EL, 1.0), (ER, -1.0)):
    V = lambda x, y, z: E_ + np.array([x * s, y, z])
    paint(blob(V(.004, -.002, -.027), (.024, .030, .011)) * head, (214, 190, 150), .70)    # under-eye patch
    paint(blob(V(.000, -.004, .027), (.022, .030, .008)) * head, (206, 178, 136), .35)     # brow highlight
    paint(stroke([V(-.001, 0, .000), V(.026, .006, .006)], .017, .008) * head, DARK, .35)  # outer eye line
    ring = np.linalg.norm((p - E_) * np.array([1, .8, 1.15]), axis=1)
    paint(sm((.0275 - ring) / .007) * head, DARK, .80)                          # lid rim
    inner = V(-.014, -.002, -.008)
    side = np.array([XC + s * .036, NOSE[1] + .066, NOSE[2] + .030])
    end = np.array([XC + s * .034, NOSE[1] + .030, NOSE[2] + .002])
    paint(stroke([inner, side, end], .0095, .0052) * head, DARK, .92)            # tear line
    pad = np.array([XC + s * .030, NOSE[1] + .018, NOSE[2] - .024])
    paint(blob(pad, (.032, .040, .019)) * head, (222, 205, 170), .72)            # whisker pad
paint(blob(np.array([XC, NOSE[1] + .035, NOSE[2] - .062]), (.045, .060, .026)) * head, (220, 204, 172), .72)  # chin
paint(blob(np.array([XC, NOSE[1] + .115, NOSE[2] - .085]), (.060, .085, .040)), (214, 192, 154), .40)                  # throat
paint(stroke([NOSE + (0, .003, -.014), NOSE + (0, .010, -.037)], .0032, .0028) * head, DARK, .85)            # philtrum
for r in roots:
    paint(sm((.0052 - np.linalg.norm(p - r, axis=1)) / .0030), (52, 34, 23), .90)
if lips is not None:
    near = np.where(head > 0)[0]
    d = np.full(len(p), 1.0)
    d[near] = [lips.find(q)[2] for q in p[near]]
    paint(sm((.0085 - d) / .0045), (40, 24, 20), .92)
# ear backs near-black, inner ear pale
paint(sm((e - .30) / .4) * sm((nm[:, 1] + .20) / .40), (38, 27, 20), .92)
paint(sm((e - .35) / .4) * sm((-nm[:, 1] - .25) / .4), (178, 148, 112), .18)
# faint juvenile-style rosettes retained on many adult females: belly and inner/lower legs
rng = np.random.default_rng(7)
area = np.where((nm[:, 2] < .1) & (p[:, 2] < .65) & (p[:, 2] > .12))[0]
for c in p[rng.choice(area, 150, replace=False)]:
    paint(sm((1.3 - np.linalg.norm(p - c, axis=1) / rng.uniform(.008, .016)) / .8), (128, 88, 52), .28)
# soft tonal break-up in 3D so the coat is not one flat colour
noise = np.zeros(len(p))
for f in (23.0, 57.0, 131.0):
    k = rng.normal(0, 1, (3, 3)); k /= np.linalg.norm(k, axis=1)[:, None]
    noise += np.prod(np.sin(p @ k.T * f + rng.uniform(0, 6, 3)), axis=1)
col *= 1 + 0.04 * np.clip(noise, -1.5, 1.5)[:, None]

out = tex.copy(); out[cov, :3] = np.clip(col / 255.0, 0, 1)
os.makedirs(os.path.join(ROOT, "Textures"), exist_ok=True)
img = bpy.data.images.new("Lioness_Body_BaseColor_v4", W, H, alpha=True)
img.pixels.foreach_set(out.ravel()); img.filepath_raw = os.path.join(ROOT, "Textures", "Lioness_Body_BaseColor_v4.png")
img.file_format = "PNG"; img.save()

# ---- iris ----
S = 1024; yy, xx = np.mgrid[0:S, 0:S]; x = (xx - S/2)/(S/2); y = (yy - S/2)/(S/2); r = np.hypot(x, y); th = np.arctan2(y, x)
fib = np.zeros_like(r)
for k, a in ((37, .5), (71, .3), (113, .2)):
    fib += a * np.sin(th*k + 3*np.sin(th*7 + k) + r*9)
def ramp(stops):
    return np.stack([np.interp(r, [s[0] for s in stops], [s[1][i] for s in stops]) for i in range(3)], -1)
ic = ramp([(0, (150, 96, 28)), (.24, (186, 128, 34)), (.34, (214, 156, 50)), (.50, (176, 112, 30)), (.60, (108, 64, 18)), (.65, (24, 15, 8)), (.75, (46, 30, 20)), (1.5, (70, 48, 36))])
ic *= (1 + .22 * fib * sm((r - .2)/.08) * sm((.62 - r)/.05))[..., None]
pup = sm((.215 - r)/.015)[..., None]; ic = ic*(1-pup) + 3*pup
iris = bpy.data.images.new("Lioness_Eye_Iris_v4", S, S, alpha=True)
iris.pixels.foreach_set(np.dstack([np.clip(ic/255, 0, 1), np.ones((S, S))]).astype(np.float32).ravel())
iris.filepath_raw = os.path.join(ROOT, "Textures", "Lioness_Eye_Iris_v4.png"); iris.file_format = "PNG"; iris.save()

for mat in bpy.data.materials:
    if not mat.node_tree: continue
    for node in mat.node_tree.nodes:
        if node.type == "TEX_IMAGE" and node.image:
            if node.image.name.startswith("Lioness_Body_BaseColor"): node.image = img
            elif node.image.name.startswith("Lioness_Eye_Iris"): node.image = iris
b = bpy.data.materials["Eye_Globe"].node_tree.nodes["Principled BSDF"]
b.inputs["Emission Strength"].default_value = 0.015
l = bpy.data.materials["Eyelid_Skin"].node_tree.nodes["Principled BSDF"]
l.inputs["Base Color"].default_value = (0.012, 0.007, 0.004, 1); l.inputs["Roughness"].default_value = 0.95
l.inputs["Specular IOR Level"].default_value = 0.03
for k in ("Sheen Weight", "Coat Weight"): l.inputs[k].default_value = 0.0

img.filepath = "//../Textures/Lioness_Body_BaseColor_v4.png"; iris.filepath = "//../Textures/Lioness_Eye_Iris_v4.png"
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "v4", "Lioness_Premium_v4_stage1.blend"), compress=True, relative_remap=False)
print("SAVED whisker roots", len(roots), "lips", lips is not None, "texels", int(cov.sum()))
