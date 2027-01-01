"""One frame from every action, camera fitted to the pose. Usage: python 54_stage3_actions.py -- <blend> <outdir>
Skips files already rendered, so it can be re-run until complete. Saves nothing to the .blend."""
import bpy, sys, os, time, numpy as np
from mathutils import Vector
blend, out = sys.argv[sys.argv.index("--") + 1:]; os.makedirs(out, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=blend, use_scripts=False)
sc = bpy.context.scene; a = bpy.data.objects["Lioness_Rig"]; body = bpy.data.objects["Lioness_Body"]
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 8; sc.cycles.use_denoising = True
sc.render.resolution_x = 480; sc.render.resolution_y = 360; sc.render.use_persistent_data = True
cam = bpy.data.cameras.new("audit"); cam.type = "ORTHO"; co = bpy.data.objects.new("audit", cam)
sc.collection.objects.link(co); sc.camera = co; start = time.time()
for act in sorted(bpy.data.actions, key=lambda x: x.name):
    path = os.path.join(out, act.name + ".png")
    if os.path.exists(path): continue
    if time.time() - start > 190: break
    for pb in a.pose.bones: pb.matrix_basis.identity()
    a.animation_data.action = act; a.animation_data.action_slot = act.slots[0]
    s, e = act.frame_range; sc.frame_set(round(s + (e - s) * .5))
    ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = ev.to_mesh()
    P = np.array([v.co for v in m.vertices]); ev.to_mesh_clear()
    lo, hi = P.min(0), P.max(0); c = Vector((lo + hi) / 2)
    d = Vector((1, -.25, .08)).normalized()
    co.location = c + d * 6; co.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    cam.ortho_scale = max(hi[1] - lo[1], (hi[2] - lo[2]) * 1.34) * 1.15
    sc.render.filepath = path; bpy.ops.render.render(write_still=True); print("DONE", act.name, round(time.time() - start), flush=True)
print("COUNT", len([f for f in os.listdir(out) if f.endswith(".png")]))
