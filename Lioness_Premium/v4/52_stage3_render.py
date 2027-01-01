"""Stage 3 renders. Usage: python 52_stage3_render.py -- <blend> <outprefix> <res> <samples> <pose> <cam> [cam...]
pose: rest | blink | jaw<deg> | <action name>:<frame>. Scene cameras are Cam_<name>. Nothing is saved to the .blend."""
import bpy, sys, math, time
blend, prefix, res, spp, pose, *cams = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=blend, use_scripts=False)
sc = bpy.context.scene; arm = bpy.data.objects["Lioness_Rig"]
if pose == "rest":
    arm.data.pose_position = "REST"
else:
    arm.data.pose_position = "POSE"; ad = arm.animation_data
    ad.action = None
    for pb in arm.pose.bones: pb.matrix_basis.identity()
    def turn(name, deg):
        pb = arm.pose.bones[name]; pb.rotation_mode = "XYZ"; pb.rotation_euler = (math.radians(deg), 0, 0)
    if pose == "blink":
        for s in "LR": turn(f"Eyelid_Upper_{s}", 34); turn(f"Eyelid_Lower_{s}", -18)
    elif pose.startswith("jaw"):
        turn("Jaw", float(pose[3:]))
    else:
        name, frame = pose.split(":")
        act = bpy.data.actions[name]; ad.action = act; ad.action_slot = act.slots[0]; sc.frame_set(int(frame))
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(spp)
sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling = True
sc.render.resolution_x = sc.render.resolution_y = int(res); sc.render.resolution_percentage = 100
sc.render.use_persistent_data = True
for c in cams:
    t = time.time(); sc.camera = bpy.data.objects["Cam_" + c]; sc.render.filepath = f"{prefix}_{c}.png"
    bpy.ops.render.render(write_still=True); print("DONE", c, round(time.time() - t), flush=True)
