"""Run with Blender 4.3 in background mode, or Python 3.11 with bpy==4.3.0."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy
from mathutils import Vector
from stage import *
from materials.garden import make_library
from lighting.garden_lights import lighting

bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES'
sc.cycles.samples=24
sc.cycles.use_denoising=True
sc.render.resolution_x=1280;sc.render.resolution_y=720;sc.render.resolution_percentage=100
sc.render.fps=24;sc.frame_end=384
sc.render.image_settings.file_format='PNG'
sc.render.filepath='//frames/shot_'
sc.world=bpy.data.worlds.new("Blue hour")
sc.world.use_nodes=True
sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.051,.13,.22,1)
sc.world.mist_settings.use_mist=True
sc.world.mist_settings.depth=24
sc.view_settings.view_transform='AgX'
def new(name,data=None,p=(0,0,0)):
    o=bpy.data.objects.new(name,data)
    o.location=p;sc.collection.objects.link(o);return o
arm=new("Pendulum",None,PIVOT);lhs=new("Screen. L");rhs=new("Screen. R")
material = make_library(bpy)
for (name,g,col),(v,f) in SCENE.items():
    geom=bpy.data.meshes.new(name)
    geom.from_pydata(v,[],f);geom.update()
    obj=new(name,geom)
    if g:
        obj.parent=[None,arm,lhs,rhs][g]
        if g==1:obj.location=-PIVOT
    if name in ("Cedar","Sliding screen","Station","Footpath","Stairs","Seat brackets"):
        bevel=obj.modifiers.new("Rounded edges",'BEVEL');bevel.width=.005;bevel.segments=3
    obj.data.materials.append(material(name,col))
spill=lighting(bpy,new)
cam=new("35mm film",bpy.data.cameras.new("Optics"));sc.camera=cam
cam.data.dof.use_dof=True
cam.data.dof.aperture_blades=8
for frame in range(1,385):
    t=(frame-1)/24
    if frame%96==1:sc.timeline_markers.new(["01 / Unoccupied","02 / Message","03 / Departure","04 / After"][frame//96],frame=frame)
    arm.rotation_euler.x=angle(t);arm.keyframe_insert("rotation_euler",frame=frame)
    lhs.location.x=closure(t);rhs.location.x=-closure(t)
    for o in [lhs,rhs]:o.keyframe_insert("location",frame=frame)
    spill.data.energy=270*max(.003,1-closure(t)/.535);spill.data.keyframe_insert("energy",frame=frame)
    p,look,lens,d,ap=camera(t);cam.location=p
    cam.rotation_euler=Vector(look-p).to_track_quat('-Z','Y').to_euler()
    cam.keyframe_insert("location",frame=frame);cam.keyframe_insert("rotation_euler",frame=frame)
    cam.data.lens=lens;cam.data.keyframe_insert("lens",frame=frame)
    cam.data.dof.focus_distance=d;cam.data.dof.keyframe_insert("focus_distance",frame=frame)
    cam.data.dof.aperture_fstop=lens*.001/ap;cam.data.dof.keyframe_insert("aperture_fstop",frame=frame)
for ob in bpy.data.screens:
    for area in ob.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_perspective='CAMERA'
            area.spaces.active.overlay.show_overlays=False
sc.frame_set(118)
bpy.context.preferences.filepaths.save_version=0
from time import time_ns
out = DIR.parent / 'studio' / 'scenes' / f'rain-{time_ns()}.blend'
out.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
print("New scene:",out)
