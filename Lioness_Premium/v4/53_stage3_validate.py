"""Compare Stage 2 with Stage 3. Usage: python 53_stage3_validate.py -- <stage2> <stage3> <report.json>"""
import bpy, bmesh, sys, json, math, hashlib, numpy as np
from mathutils.bvhtree import BVHTree
s2, s3, out = sys.argv[sys.argv.index("--") + 1:]
h = lambda x: hashlib.sha1(repr(x).encode()).hexdigest()[:12]
def run(path):
    bpy.ops.wm.open_mainfile(filepath=path, use_scripts=False)
    a = bpy.data.objects["Lioness_Rig"]; o = bpy.data.objects["Lioness_Body"]; sc = bpy.context.scene
    fur = bpy.data.objects["Lioness_Fur_Hair"]; me = o.data
    bm = bmesh.new(); bm.from_mesh(me)
    names = [g.name for g in o.vertex_groups]
    W = [[g.weight for g in v.groups if g.weight > 0 and names[g.group] in a.data.bones] for v in me.vertices]
    r = {"blender": bpy.app.version_string, "bones": len(a.data.bones), "actions": len(bpy.data.actions),
         "rest_hash": h([(b.name, [round(v, 5) for row in b.matrix_local for v in row]) for b in a.data.bones]),
         "keys_hash": h([(x.name, [(c.data_path, c.array_index, [(round(k.co.x, 4), round(k.co.y, 5)) for k in c.keyframe_points])
                          for l in x.layers for s in l.strips for cb in s.channelbags for c in cb.fcurves])
                         for x in bpy.data.actions]),
         "verts": len(me.vertices), "faces": len(me.polygons), "boundary_edges": sum(e.is_boundary for e in bm.edges),
         "non_manifold_non_boundary": sum(not e.is_manifold and not e.is_boundary for e in bm.edges),
         "unweighted": sum(not w for w in W), "max_influences": max(map(len, W)),
         "bad_weight_sum": sum(abs(sum(w) - 1) > .01 for w in W), "fur_strands": len(fur.data.curves),
         "missing_images": [i.name for i in bpy.data.images if i.source == "FILE" and not i.has_data and not i.size[0]]}
    bm.free()
    mouth = {i for i, s in enumerate(o.material_slots) if s.material.name in ("Lip_Margin", "Mouth_Interior")}
    skip = {k for p in me.polygons if p.material_index in mouth for k in p.edge_keys}
    keep = np.array([e.key not in skip for e in me.edges])
    E = np.array([e.vertices[:] for e in me.edges])
    rad = np.empty(len(fur.data.points), np.float32); fur.data.attributes["radius"].data.foreach_get("value", rad)
    pick = np.where(rad.reshape(-1, 4)[:, 0] > 0)[0][::60]
    def state():
        dg = bpy.context.evaluated_depsgraph_get()
        ev = o.evaluated_get(dg); m = ev.to_mesh()
        P = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get("co", P); P = P.reshape(-1, 3)
        tree = BVHTree.FromPolygons(P.tolist(), [p.vertices[:] for p in m.polygons]); ev.to_mesh_clear()
        cd = fur.evaluated_get(dg).data
        C = np.empty(len(cd.points) * 3, np.float32); cd.position_data.foreach_get("vector", C); C = C.reshape(-1, 4, 3)
        gap = np.array([tree.find_nearest(C[i, 0].tolist())[3] for i in pick]) * 1000
        L = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1)
        return L, (P[E[:, 0]] + P[E[:, 1]]) / 2, gap
    def reset():
        a.animation_data.action = None
        for pb in a.pose.bones: pb.matrix_basis.identity()
    a.data.pose_position = "REST"; bpy.context.view_layer.update(); R, mid, g0 = state(); a.data.pose_position = "POSE"
    head = (mid[:, 1] < -.75) & (mid[:, 2] > .95) & (R > .0008) & keep
    def bad(L): q = L[head] / R[head]; return 100 * float(((q > 1.5) | (q < .5)).mean())
    r["fur_gap_rest_mm_p99"] = round(float(np.percentile(g0, 99)), 2)
    acts = {}
    for act in bpy.data.actions:
        reset(); ad = a.animation_data; ad.action = act; ad.action_slot = act.slots[0]; s, e = act.frame_range
        worst = gap = gmax = 0
        for f in sorted({round(x) for x in np.linspace(s, e, 9)}):
            sc.frame_set(f); L, _, g = state()
            worst = max(worst, bad(L)); gap = max(gap, float(np.percentile(g, 99))); gmax = max(gmax, float(g.max()))
        acts[act.name] = {"head_edges_over_stretched_pct": round(worst, 2), "fur_gap_mm_p99": round(gap, 2),
                          "fur_gap_mm_max": round(gmax, 1)}
    r["actions_detail"] = acts
    poses = {}
    for label, turns in {"jaw10": {"Jaw": 10}, "jaw20": {"Jaw": 20}, "jaw30": {"Jaw": 30},
                         "blink": {"Eyelid_Upper_L": 34, "Eyelid_Upper_R": 34, "Eyelid_Lower_L": -18, "Eyelid_Lower_R": -18}}.items():
        reset()
        for n, d in turns.items():
            pb = a.pose.bones[n]; pb.rotation_mode = "XYZ"; pb.rotation_euler = (math.radians(d), 0, 0)
        bpy.context.view_layer.update(); L, _, g = state()
        poses[label] = {"head_edges_over_stretched_pct": round(bad(L), 2), "fur_gap_mm_p99": round(float(np.percentile(g, 99)), 2)}
    r["test_poses"] = poses
    return r
res = {"stage2": run(s2), "stage3": run(s3)}
res["rig_and_keys_identical"] = all(res["stage2"][k] == res["stage3"][k] for k in ("bones", "actions", "rest_hash", "keys_hash"))
json.dump(res, open(out, "w"), indent=1)
print("WROTE", out)
