import bpy,bmesh,sys,numpy as np,json,hashlib
def run(path):
    bpy.ops.wm.open_mainfile(filepath=path,use_scripts=False)
    a=bpy.data.objects['Lioness_Rig'];o=bpy.data.objects['Lioness_Body'];sc=bpy.context.scene
    h=lambda x:hashlib.sha1(repr(x).encode()).hexdigest()[:8]
    bm=bmesh.new();bm.from_mesh(o.data)
    nm=sum(not e.is_manifold for e in bm.edges);bm.free()
    names=[g.name for g in o.vertex_groups]
    w=[[g.weight for g in v.groups if g.weight>0 and a.data.bones.get(names[g.group]) and a.data.bones[names[g.group]].use_deform] for v in o.data.vertices]
    print("bones",len(a.data.bones),"rest",h([(b.name,[round(v,5) for r in b.matrix_local for v in r]) for b in a.data.bones]),"actions",len(bpy.data.actions),
      "keys",h([(x.name,[(c.data_path,c.array_index,[tuple(round(v,4) for v in k.co) for k in c.keyframe_points]) for l in x.layers for s in l.strips for cb in s.channelbags for c in cb.fcurves]) for x in bpy.data.actions]))
    print("verts",len(o.data.vertices),"nonmanifold",nm,"unweighted",sum(not x for x in w),"max_infl",max(map(len,w)),"bad_sum",sum(abs(sum(x)-1)>.01 for x in w))
    for m in o.modifiers:
        if m.type!='ARMATURE': m.show_viewport=False
    def lengths():
        ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
        P=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',P);P=P.reshape(-1,3)
        E=np.empty(len(me.edges)*2,np.int32);me.edges.foreach_get('vertices',E);E=E.reshape(-1,2);ev.to_mesh_clear()
        return np.linalg.norm(P[E[:,0]]-P[E[:,1]],axis=1),(P[E[:,0]]+P[E[:,1]])/2
    a.data.pose_position='REST';bpy.context.view_layer.update();r,mid=lengths();a.data.pose_position='POSE'
    head=(mid[:,1]<-.75)&(mid[:,2]>.95)&(r>.0008)
    out={}
    ad=a.animation_data
    for act in bpy.data.actions:
        for pb in a.pose.bones: pb.matrix_basis.identity()
        ad.action=act;ad.action_slot=act.slots[0];s,e=act.frame_range;worst=0
        for f in sorted({round(x) for x in np.linspace(s,e,16)}):
            sc.frame_set(f);L,_=lengths();q=L[head]/r[head];worst=max(worst,100*((q>1.5)|(q<.5)).mean())
        out[act.name]=round(float(worst),2)
    return out
x=run(sys.argv[1]);y=run(sys.argv[2])
print("head bad-edge % (stage1, stage2)");[print(k,x[k],y[k]) for k in x]
