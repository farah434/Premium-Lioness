import bpy,sys,hashlib,json,numpy as np
def fp(path):
    bpy.ops.wm.open_mainfile(filepath=path,use_scripts=False)
    h=lambda x:hashlib.sha1(repr(x).encode()).hexdigest()
    a=bpy.data.objects['Lioness_Rig']
    r={'bones':len(a.data.bones),'rest':h([(b.name,[round(v,5) for row in b.matrix_local for v in row]) for b in a.data.bones]),'actions':len(bpy.data.actions)}
    r['keys']=h([(x.name,[(c.data_path,c.array_index,[(round(k.co.x,4),round(k.co.y,5)) for k in c.keyframe_points]) for l in x.layers for s in l.strips for cb in s.channelbags for c in cb.fcurves]) for x in bpy.data.actions])
    ms=[o for o in bpy.data.objects if o.type=='MESH']
    r['geo']=h([(o.name,[tuple(round(v,5) for v in p.co) for p in o.data.vertices]) for o in ms])
    r['weights']=h([(o.name,[[(g.group,round(g.weight,4)) for g in v.groups] for v in o.data.vertices]) for o in ms])
    r['hair']=[len(o.data.curves) for o in bpy.data.objects if o.type=='CURVES']
    return r
a,b=fp(sys.argv[1]),fp(sys.argv[2])
for k in a: print(k,"SAME" if a[k]==b[k] else "CHANGED",a[k] if isinstance(a[k],(int,list)) else "")
