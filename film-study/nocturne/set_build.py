from pathlib import Path
import sys,bpy,math,json,numpy as np
from mathutils import Vector
P=Path(__file__).resolve().parent;ROOT=P.parent.parent
sys.path[:0]=[str(P),str(ROOT/'pipeline')]
import setpiece as S
from machine import inventory,exclusive
def make(name,data):
    ob=bpy.data.objects.new(name,data);bpy.context.scene.collection.objects.link(ob)
    return ob
def surface(i,c):
    m=bpy.data.materials.new(str(i)+' • '+c)
    rgb=tuple(pow(int(c[j:j+2],16)/255,2.1) for j in (0,2,4))+(1.,)
    m.diffuse_color=rgb;m.use_nodes=True
    g=m.node_tree;bs=g.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value=rgb
    bs.inputs['Roughness'].default_value=.38
    if i in (3,15):bs.inputs['Metallic'].default_value=.57
    if i in (6,11,12,13,27):
        fn={11:'title',12:'form',13:'seal',27:'leaf'}.get(i)
        if fn:f=P/(fn+'.png')
        else:f=P.parent/'plates/yard-test.png'
        tex=g.nodes.new('ShaderNodeTexImage')
        tex.image=bpy.data.images.load(str(f),check_existing=True)
        tex.location=(-620,73)
        if i==6:
            bs.inputs['Base Color'].default_value=(.002,.004,.006,1)
            g.links.new(tex.outputs[0],bs.inputs['Emission Color']);bs.inputs['Emission Strength'].default_value=.28
        elif i==13:
            gt=g.nodes.new('ShaderNodeMath');gt.operation='LESS_THAN';gt.inputs[1].default_value=.65
            g.links.new(tex.outputs[0],gt.inputs[0]);g.links.new(gt.outputs[0],bs.inputs['Alpha'])
        else:g.links.new(tex.outputs[0],bs.inputs[0])
    if i==16:bs.inputs['Emission Color'].default_value=(1.,.55,.224,1);bs.inputs['Emission Strength'].default_value=6
    return m
def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene;s.name='雾雨 · 第三席'
    s.render.engine='CYCLES';s.render.fps=24;s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100
    s.frame_end=2592;s.cycles.samples=4;s.cycles.max_bounces=2
    s.world=bpy.data.worlds.new('Storm');s.world.color=(.026,.052,.092)
    s.render.filepath='//scratch/day_'
    mats=[surface(i,c) for i,c in enumerate(S.colors)]
    data={}
    for key,items in S.group.items():
        pts=[];uv=[];faces=[];mi=[];smooth=[]
        for m,verts,f,t,n in items:
            j=len(pts)
            faces.extend([tuple(int(k)+j for k in el) for el in f])
            pts.extend(verts);mi.extend([m]*len(f));smooth.extend([n]*len(f))
            uv.extend(t if t else [(0,0)]*len(verts))
        g=bpy.data.meshes.new(key);g.from_pydata(pts,[],faces)
        use=sorted(set(mi))
        for c in use:g.materials.append(mats[c])
        for k,fa in enumerate(g.polygons):
            fa.material_index=use.index(mi[k]);fa.use_smooth=smooth[k]
        tex=g.uv_layers.new()
        for l in g.loops:tex.data[l.index].uv=uv[l.vertex_index]
        g.update();g.calc_loop_triangles()
        dat=[]
        for tri in g.loop_triangles:
            for i in tri.vertices:
                coord=g.vertices[i].co;n=g.vertices[i].normal if tri.use_smooth else tri.normal
                dat.append((*coord,*n,uv[i][0],1-uv[i][1],mi[tri.polygon_index]))
        np.save(P/(key+'.npy'),np.array(dat,dtype='f4'))
        data[key]=g
    ob={name:make(name,data[model]) for name,model,_,_ in S.transforms(0)}
    turning=ob['Turn'];base=turning.shape_key_add(name='Bound edge')
    turning.data.shape_keys.use_relative=False;base.interpolation='KEY_LINEAR'
    for i in range(1,25):
        k=turning.shape_key_add(name='Paper %02d'%i);k.interpolation='KEY_LINEAR'
        for j,p in enumerate(base.data):
            x,y,z=p.co;phase=i/24;ang=math.pi*phase+math.sin(math.pi*phase)*(-.85*x/.235+.18*y/.157)
            k.data[j].co=(x*math.cos(ang),y,x*math.sin(ang))
    def light(name,ty,xyz,energy,color,size=1):
        src=bpy.data.lights.new(name,ty);src.energy=energy;src.color=color
        if ty=='AREA':src.size=size
        lamp=make(name,src);lamp.location=xyz;return lamp
    lamp=light('Tungsten','POINT',(0,0,-1.33),66,(1,.62,.31));lamp.parent=ob['Pendant'];lamp.data.shadow_soft_size=.116
    for j in (-1,1):
        w=light('Overcast','AREA',(1.48*j,2.97,1.74),34,(.37,.613,1.),2.12)
        w.rotation_euler=(Vector((0,0,.74))-w.location).to_track_quat('-Z','Y').to_euler()
    cam=make('Operator',bpy.data.cameras.new('Visitor'));cam.data.sensor_fit='HORIZONTAL';cam.data.clip_start=.007;s.camera=cam
    for t,m in ((0,'酒馆'),(8.5,'昨日非门'),(12.,'回廊 · 外部剪辑'),(36.75,'卖契'),(41,'朱印'),(44.75,'来访'),(48.5,'滑门 · 外部剪辑'),(68,'遗伞'),(72.25,'交还 · 外部剪辑'),(88,'冷茶'),(94.625,'旧宅 · 外部剪辑'),(100,'合书')):
        s.timeline_markers.new(m,frame=1+round(t*24))
    intervals=((0,12),(36.75,48.5),(68,72.25),(88,94.625),(100,108))
    times=[k for a,b in intervals for k in range(round(24*a),round(24*b))]
    last={}
    for k in times:
        t=k/24
        for name,model,loc,rot in S.transforms(t):
            a=ob[name];a.location=loc;a.rotation_euler=rot
            if name in ['Seat 3','Journal','Turn','Agreement','Seal','Hanko','Cinnabar','Cold tea','Umbrella','Entry','Pendant']:
                a.keyframe_insert('location',frame=k+1);a.keyframe_insert('rotation_euler',frame=k+1)
        x,target,lens=S.shot(t)
        cam.location=x;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=lens
        cam.keyframe_insert('location',frame=k+1);cam.keyframe_insert('rotation_euler',frame=k+1);cam.data.keyframe_insert('lens',frame=k+1)
        shape=turning.data.shape_keys
        shape.eval_time=240*(S.e(8.43,10.17,t) if t<99 else 1-S.e(99.64,101.49,t))
        shape.keyframe_insert('eval_time',frame=k+1)
    frames=[];leaves=[]
    for k in times:
        s.frame_set(k+1);dg=bpy.context.evaluated_depsgraph_get()
        vp=cam.calc_matrix_camera(dg,x=960,y=540)@cam.matrix_world.inverted()
        frames.append([np.array(vp)]+[np.array(o.matrix_world) for o in ob.values()])
        ev=turning.evaluated_get(dg).data
        leaves.append(np.array([(*v.co,*v.normal) for v in ev.vertices]))
    np.savez_compressed(P/'rushes.npz',times=times,frames=np.array(frames,'f4'),leaves=np.asarray(leaves,'f4'))
    s.frame_set(159)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_perspective='CAMERA'
            area.spaces.active.overlay.show_overlays=False
    for im in bpy.data.images:
        if im.source=='FILE' and im.filepath:im.pack()
    i=1
    while (P/('Interior-%02d.blend'%i)).exists():i+=1
    dest=P/('Interior-%02d.blend'%i)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True,relative_remap=True)
    print('sampled',len(frames),dest)
if __name__=='__main__':
    with exclusive(ROOT/'studio/.worker.lock'):
        h=inventory();assert h['ram_free_mib']>10000 and h['gpu']['free_mib']>2950 and h['workspace']['free_mib']>21000 and h['system_disk']['free_mib']>8800
        build()
