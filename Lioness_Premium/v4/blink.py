import bpy,math,sys
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=sys.argv[1],use_scripts=False)
a=bpy.data.objects['Lioness_Rig'];a.animation_data.action=None
for s in 'LR':
    for n,d in (('Upper',34),('Lower',-18)):
        pb=a.pose.bones[f'Eyelid_{n}_{s}'];pb.rotation_mode='XYZ';pb.rotation_euler=(math.radians(d),0,0)
for o in bpy.data.objects:
    if o.type=='CURVES': o.hide_render=False
sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=24;sc.cycles.use_denoising=True
sc.render.resolution_x=sc.render.resolution_y=640;sc.camera=bpy.data.objects['Cam_Eye'];sc.render.filepath='r/s2_Blink.png'
bpy.ops.render.render(write_still=True);print("DONE blink")
