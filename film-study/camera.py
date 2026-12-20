"""Build a Blender animatic from sixteen original plates and animate cameras and foreground flats.
The very same evaluated Blender cameras drive the lightweight preview compositor.
"""
from pathlib import Path
import sys,math,json,random
P=Path(__file__).resolve().parent
sys.path[:0]=[str(P),str(P.parent/'pipeline')]
import bpy
from mathutils import Vector
from machine import exclusive, inventory
from edit import *
def obj(name,data,col,loc):
    o=bpy.data.objects.new(name,data)
    col.objects.link(o);o.location=loc
    return o
def mat(name,rgb):
    m=bpy.data.materials.new(name);m.diffuse_color=(*rgb,1)
    m.use_nodes=True
    m.node_tree.nodes['Principled BSDF'].inputs[0].default_value=(*rgb,1)
    return m
def emission(name):
    m=bpy.data.materials.new('Backdrop • '+name);m.use_nodes=True
    n=m.node_tree.nodes;n.clear()
    tex=n.new('ShaderNodeTexImage')
    im=bpy.data.images.load(str(P/'plates'/(name+'.png')), check_existing=True);tex.image=im
    tex.location=(-410,45)
    e=n.new('ShaderNodeEmission');o=n.new('ShaderNodeOutputMaterial');o.location=(245,0)
    m.node_tree.links.new(tex.outputs[0],e.inputs[0]);m.node_tree.links.new(e.outputs[0],o.inputs[0])
    h=10*im.size[1]/im.size[0]
    g=bpy.data.meshes.new('Art • '+name)
    g.from_pydata([(-5,0,-h/2),(5,0,-h/2),(5,0,h/2),(-5,0,h/2)],[],[(0,1,2,3)])
    uv=g.uv_layers.new()
    for i,p in enumerate(((0,0),(1,0),(1,1),(0,1))):uv.data[i].uv=p
    g.materials.append(m)
    return g,h
def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene;s.name='未相认 • A rain that remembers'
    s.frame_end=FPS*RUN;s.render.fps=FPS
    s.render.resolution_x=W;s.render.resolution_y=round(W/ASPECT);s.render.resolution_percentage=100
    s.render.engine='CYCLES';s.cycles.samples=8;s.cycles.max_bounces=2
    s.view_settings.view_transform='Standard';s.render.film_transparent=False
    s.world=bpy.data.worlds.new('Night');s.world.color=(.002,.004,.009)
    s.render.filepath='//work/preview_'
    bpy.ops.mesh.primitive_cube_add(size=1)
    cube=bpy.context.object.data
    cube.name='Shared cedar mullion';cube.materials.append(mat('Cedar',(.044,.016,.009)))
    bpy.data.objects.remove(bpy.context.object,do_unlink=True)
    cards={n:emission(n) for n in dict.fromkeys(a[1] for a in TAKES)}
    shots=[];op=[]
    for i,(start,name,a,b,fade) in enumerate(TAKES):
        label='%02d • %s'%(i+1,name)
        col=bpy.data.collections.new(label);s.collection.children.link(col)
        base=24*i
        card,h=cards[name]
        ob=obj('Painting '+label,card,col,(base,0,0))
        cam=obj('Cam '+label,bpy.data.cameras.new(label),col,(base,-10,0))
        cam.data.lens=52
        cam.data.sensor_fit='HORIZONTAL'
        cam.data.passepartout_alpha=1
        cam.data.dof.use_dof=True;cam.data.dof.aperture_fstop=.52;cam.data.dof.aperture_blades=9
        mark=s.timeline_markers.new(label,frame=round(FPS*start)+1);mark.camera=cam
        if i==0:s.camera=cam
        startf=round(start*FPS)+1;lastf=round(end(i)*FPS)
        def loc(t):
            z,x,y=pose(i,t)
            return (base+10*(x-.5),-10*52/36/z,h*(.5-y))
        for f in range(startf,lastf+1):
            t=(f-1)/FPS
            x,y,z=loc(t)
            cam.location=(x,y,z);cam.rotation_euler=(pi/2,0,0)
            cam.keyframe_insert('location',frame=f)
            cam.data.dof.focus_distance=-y
            cam.data.dof.keyframe_insert('focus_distance',frame=f)
        # Art department flats occupy separate depth planes in front of the backgrounds.
        bars=[]
        for side,dist,edge,width in screens(i):
            k=0 if (b[1]-a[1])*side<0 else 1
            x,y,z=loc(start if k==0 else end(i))
            span=-y*36/52*dist
            ex=x+(edge-.5)*span
            item=obj('Lattice '+label,cube,col,(ex+side*span*width/2,y*(1-dist),0))
            item.scale=(span*width,.055,9.8)
            bars.append((item,dist))
        if bars:
            light=bpy.data.lights.new('Window rim '+label,'AREA');light.energy=52;light.size=2;light.color=(1,.61,.29)
            lamp=obj('Lamp '+label,light,col,(base-.2,loc(start)[1]-1.5,2))
            lamp.rotation_euler=(Vector((base,loc(start)[1]+3,0))-lamp.location).to_track_quat('-Z','Y').to_euler()
        shots.append((cam,ob,bars,h,base))
    # Sample actual camera-to-frame intersections and occluders at film rate.
    for f in range(1,s.frame_end+1):
        idx=shot((f-1)/FPS);cam,ob,bars,h,base=shots[idx];s.frame_set(f)
        x,y,z=cam.matrix_world.translation
        span=-y*cam.data.sensor_width/cam.data.lens
        stripes=[]
        for obj1,dist in bars:
            span2=(obj1.location.y-y)*cam.data.sensor_width/cam.data.lens
            c=.5+(obj1.location.x-x)/span2;w=obj1.scale.x/span2
            stripes.append([c-w/2,c+w/2,dist])
        op.append([idx,(x-base)/10+.5,.5-z/h,span/10,span/(ASPECT*h),stripes])
    for ar in bpy.context.screen.areas:
        if ar.type=='VIEW_3D':
            ar.spaces.active.region_3d.view_perspective='CAMERA'
            ar.spaces.active.overlay.show_overlays=False
            ar.spaces.active.shading.type='MATERIAL'
    s.frame_set(229)
    bpy.context.preferences.filepaths.save_version=0
    number=1
    while (P/('Memory-%02d.blend'%number)).exists():number+=1
    out=P/('Memory-%02d.blend'%number)
    bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True,relative_remap=True)
    (P/'work/cameras.json').write_text(json.dumps(op),encoding='utf-8')
    print(out,len(op))
if __name__=='__main__':
    with exclusive(P.parent/'studio/.worker.lock'):
        hw=inventory()
        assert hw['ram_free_mib']>10000 and hw['workspace']['free_mib']>20800,hw
        build()
