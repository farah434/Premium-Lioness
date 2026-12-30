import bpy,sys,time
blend,prefix,res,spp,*cams=sys.argv[1:]
bpy.ops.wm.open_mainfile(filepath=blend,use_scripts=False)
sc=bpy.context.scene
for a in bpy.data.armatures: a.pose_position='REST'
sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=int(spp);sc.cycles.use_denoising=True;sc.cycles.use_adaptive_sampling=True
sc.render.resolution_x=sc.render.resolution_y=int(res);sc.render.resolution_percentage=100;sc.render.use_persistent_data=True
for c in cams:
    t=time.time();sc.camera=bpy.data.objects['Cam_'+c];sc.render.filepath=f'{prefix}_{c}.png';bpy.ops.render.render(write_still=True);print("DONE",c,round(time.time()-t),flush=True)
