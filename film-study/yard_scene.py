"""A self-contained, 16s Blender camera and swing test. Emit evaluated triangles for a GPU rehearsal."""
import bpy,sys,math,json
from pathlib import Path
from math import pi,cos,sin,exp,sqrt
from mathutils import Vector, Quaternion
import numpy as np
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'pipeline'))
from machine import exclusive,inventory
def ease(a,b,t):
    u=max(0,min(1,(t-a)/(b-a)))
    return u*u*u*(10+u*(-15+6*u))
def add(name,data,loc=(0,0,0)):
    o=bpy.data.objects.new(name,data);s.collection.objects.link(o)
    o.location=loc
    return o
def material(n,color,tex=None,value=1.0):
    m=bpy.data.materials.new(n);m.use_nodes=True
    nd=m.node_tree.nodes
    if tex:
        nd.clear()
        tx=nd.new('ShaderNodeTexImage');tx.image=bpy.data.images.load(str(P/'plates'/tex))
        tx.location=(-370,10)
        em=nd.new('ShaderNodeEmission');em.inputs[1].default_value=value
        out=nd.new('ShaderNodeOutputMaterial');out.location=(290,0)
        m.node_tree.links.new(tx.outputs[0],em.inputs[0]);m.node_tree.links.new(em.outputs[0],out.inputs[0])
        tx.extension='EXTEND'
    else:
        m.diffuse_color=(*color,1)
        node=nd['Principled BSDF'];node.inputs[0].default_value=(*color,1);node.inputs['Roughness'].default_value=.79
    return m
def panel(n,x,y,z,w,h,mat):
    g=bpy.data.meshes.new(n)
    g.from_pydata([(-w/2,0,-h/2),(w/2,0,-h/2),(w/2,0,h/2),(-w/2,0,h/2)],[],[(0,1,2,3)])
    uv=g.uv_layers.new()
    for i,k in enumerate(((0,0),(1,0),(1,1),(0,1))):uv.data[i].uv=k
    g.materials.append(mat)
    return add(n,g,(x,y,z))
def tube(name,points,radii,mat,count=10,parent=None):
    coords=[];faces=[];last=Vector((0,1,0))
    points=[Vector(p) for p in points]
    for j,p in enumerate(points):
        d=(points[min(j+1,len(points)-1)]-points[max(j-1,0)]).normalized()
        if abs(last.dot(d))>.997:last=Vector((1,0,0))
        a=(last-d*last.dot(d)).normalized();b=d.cross(a)
        last=a
        for i in range(count):
            q=2*pi*i/count
            r=radii[j] if isinstance(radii,list) else radii
            coords.append(p+r*(a*cos(q)+b*sin(q)))
            if j:
                index=j*count+i;h=j*count+(i+1)%count
                faces.append((index-count,h-count,h,index))
    g=bpy.data.meshes.new(name);g.from_pydata(coords,[],faces)
    g.materials.append(mat)
    for p in g.polygons:p.use_smooth=True
    ob=add(name,g);ob.parent=parent
    return ob
def mesh_export(objects,ref,path):
    # Positions in world space or pivot-local space. Flat mesh groups are drawn with
    # a single rigid transform, including all ropework and the plank bevels.
    out=[]
    dg=bpy.context.evaluated_depsgraph_get()
    for ob in objects:
        ev=ob.evaluated_get(dg)
        m=ev.to_mesh()
        mat=ev.matrix_world.copy()
        if ref:mat=ref.matrix_world.inverted() @ mat
        norm=mat.to_3x3().inverted().transposed()
        code=mats.index(ob.data.materials[0])
        m.calc_loop_triangles()
        uv=m.uv_layers.active
        verts=[mat@v.co for v in m.vertices]
        normals=[(norm@v.normal).normalized() for v in m.vertices]
        for tri in m.loop_triangles:
            for i,j in zip(tri.vertices,tri.loops):
                tc=uv.data[j].uv if uv else (0,0)
                n=normals[i] if tri.use_smooth else (norm@tri.normal).normalized()
                out.append((*verts[i],*n,tc[0],1-tc[1],code))
        ev.to_mesh_clear()
    np.save(P/'work'/path,np.array(out,dtype=np.float32))
def build():
    global s,mats
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene;s.name='留门 · 16s'
    s.frame_end=384;s.render.resolution_x=1600;s.render.resolution_y=900
    s.render.fps=24;s.render.resolution_percentage=100
    s.render.engine='CYCLES';s.cycles.samples=4;s.cycles.max_bounces=1
    s.view_settings.view_transform='Standard'
    s.world=bpy.data.worlds.new('Covered sky');s.world.color=(.23,.24,.24)
    s.render.filepath='//work/yard_'
    mats=[material('Veranda',None,'yard-test.png'),material('Weathered wood',None,'gate-test.png',.69),
          material('Wet chestnut',(.105,.064,.035)),material('Hemp',(.159,.117,.071)),material('Under knots',(.055,.039,.023))]
    back=panel('Back • wet summer',.31,7.75,0,8.29,8.29*941/1672,mats[0])
    gate=panel('Gate • unfinished name',-.046,.824,.015,.791,.791/1.5,mats[1])
    gate.rotation_euler.z=-.053
    # Camera calibrated at the far end of the move. Two different depths along the branch.
    def pos(u,v,d):
        r=(d-.10)/(7.75-.10)
        return Vector((.666+r*(.31+8.29*(u-.5)-.666),d,r*(.50-v)*8.29*941/1672))
    a,b=pos(.66,.13,5.36),pos(.753,.119,5.035)
    centre=(a+b)*.5
    axis=(b-a).normalized()
    forward=Vector((-axis.y,axis.x,0)).normalized()
    pivot=add('Pendulum',None,centre);pivot.rotation_mode='QUATERNION'
    angle=math.atan2(axis.y,axis.x)
    length=1.555
    # A single bevelled plank with two rope stops below.
    bpy.ops.mesh.primitive_cube_add(size=1)
    plank=bpy.context.object;plank.name='Seat • wet cypress';plank.parent=pivot
    plank.dimensions=((b-a).length+.118,.209,.047)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    plank.location=(0,0,-length);plank.rotation_euler=(0,.032,angle)
    mod=plank.modifiers.new('Worn edge','BEVEL');mod.segments=3;mod.width=.005
    plank.data.materials.append(mats[2])
    for j,p in enumerate([a,b]):
        c=p-centre
        k=length+(.010 if j else -.010)
        # Twisted rope filaments, a dark heart, a hanging end and the stopper.
        tube('Core %d'%j,[c,c+Vector((0,0,-k-.061))],.0072,mats[4],9,pivot)
        for side in range(3):
            path=[]
            for i in range(461):
                h=i/460*(k+.058)
                q=h*2*pi/.047+side*2*pi/3
                path.append(c+Vector((.0056*cos(q),.0056*sin(q),-h)))
            tube('Lay %d-%d'%(j,side),path,.0056,mats[3],5,pivot)
        for top in [False,True]:
            path=[]
            base=c+Vector((0,0,-.057 if top else -k-.035))
            for i in range(88):
                q=i*.221
                path.append(base+Vector((.013*cos(q),.013*sin(q),-.00049*i+.003*sin(q))))
            tube('Binding %d/%d'%(j,top),path,.0074,mats[3],7,pivot)
        tail=c+Vector((0,0,-k-.047))
        tube('End %s'%j,[tail,tail+forward*.014+Vector((0,0,-.038)),tail+forward*(.028+j*.014)+Vector((0,0,-.059-j*.022))],[.009,.009,.011],mats[3],7,pivot)
        # Loose loop over the branch in the stationary coordinate system.
        pts=[]
        for i in range(49):
            q=2*pi*i/48
            pts.append(p+Vector((.012*sin(q),-.026*cos(q),.052*sin(q)+.01)))
        tube('Hitch %s'%j,pts,.009,mats[3],7)
    data=bpy.data.lights.new('Skylight','AREA');data.energy=345;data.size=6.2
    light=add('Cloud cover',data,(0,2,4.7));light.rotation_euler=(centre-light.location).to_track_quat('-Z','Y').to_euler()
    cam=add('Observer',bpy.data.cameras.new('37 mm'));s.camera=cam
    cam.data.lens=37;cam.data.sensor_fit='HORIZONTAL'
    cam.data.dof.use_dof=True;cam.data.dof.aperture_fstop=2.9;cam.data.dof.aperture_blades=9
    cam.rotation_mode='QUATERNION'
    for f in range(1,385):
        t=(f-1)/24
        track=.12*ease(.4,5.85,t)+.844*ease(2.27,11.45,t)+.036*ease(9,15.75,t)
        advance=ease(.4,14.2,t)
        # The operator slows, leans forward, then settles. Very slight breathing.
        cam.location=(.666*track+.0028*sin(t*1.86)+.0005*sin(5.43*t),
                      .100*advance+.0018*sin(2.65*t),
                      .0021*sin(1.61*t)+.00064*sin(4.06*t)+.008*sin(6.28*track))
        cam.rotation_quaternion=Quaternion((0,0,1),.0012*cos(t*1.82)+.005*(1-track))@Quaternion((1,0,0),pi/2+.002*sin(t*1.3)+.00038*sin(t*4.47))@Quaternion((0,0,1),.0025*cos(1.11*t)+.004*(1-track))
        focus=ease(3.68,7.08,t)
        # Dioptre interpolation brings the lettering briefly into focus, then reaches the step.
        cam.data.dof.focus_distance=1/((1-focus)/(.824-cam.location.y-.06*(1-ease(0,1.38,t)))+focus/(5.12+1.72*ease(10.5,15.3,t)))
        cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_quaternion',frame=f)
        cam.data.dof.keyframe_insert('focus_distance',frame=f)
        theta=.129*math.exp(-.119*(t-5.45))*cos(sqrt(9.81/length)*(t-5.45))
        pivot.rotation_quaternion=Quaternion(axis,theta)
        pivot.keyframe_insert('rotation_quaternion',frame=f)
    for second,name in [(0,'元'),(3.68,'Look past'),(7.08,'At the branch'),(11.45,'A pair of slippers')]:
        s.timeline_markers.new(name,frame=1+round(24*second))
    s.frame_set(1)
    allmesh=[o for o in s.objects if o.type=='MESH']
    mesh_export([o for o in allmesh if o.parent==pivot],pivot,'swing.npy')
    mesh_export([o for o in allmesh if not o.parent and o!=gate],None,'garden.npy')
    mesh_export([gate],None,'near.npy')
    data=[]
    for i in range(384):
        s.frame_set(i+1)
        dg=bpy.context.evaluated_depsgraph_get()
        pr=cam.calc_matrix_camera(dg,x=1600,y=900)
        vp=pr@cam.matrix_world.inverted()
        data.append([list(map(list,vp)),list(map(list,pivot.matrix_world)),list(cam.location),cam.data.dof.focus_distance])
    (P/'work/yard_keys.json').write_text(json.dumps(data))
    s.frame_set(210)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_perspective='CAMERA'
            area.spaces.active.overlay.show_overlays=False
            area.spaces.active.shading.type='MATERIAL'
    bpy.context.preferences.filepaths.save_version=0
    target=P/'Yard-16s.blend'
    if target.exists():raise FileExistsError(target)
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True,relative_remap=True)
    print(target)
if __name__=='__main__':
    with exclusive(P.parent/'studio/.worker.lock'):
        h=inventory();assert h['ram_free_mib']>10000 and h['gpu']['free_mib']>2900 and h['workspace']['free_mib']>20800 and h['system_disk']['free_mib']>8700
        build()
