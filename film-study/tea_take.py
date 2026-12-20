"""The chipped rim. 16 seconds, 24fps. Dimensions in metres. Run from MistRadio with the local Blender Python."""
from pathlib import Path
import sys, math, json
from math import pi, sin, cos, exp, sqrt
import numpy as np
import bpy
from mathutils import Vector
P=Path(__file__).resolve().parent
sys.path[:0]=[str(P),str(P.parent/'pipeline')]
from machine import inventory,exclusive
import yard_scene as stage
from yard_scene import add,ease,material,mesh_export
def mesh(name,verts,indices,ms,tex=None):
    m=bpy.data.meshes.new(name);m.from_pydata(verts,[],indices)
    for material_ in ms:m.materials.append(material_)
    if tex is not None:
        uv=m.uv_layers.new()
        for l in m.loops:uv.data[l.index].uv=tex[l.vertex_index]
    m.update()
    return add(name,m)
def matte(name,file,level):
    m=material(name,None,file,level);t=m.node_tree
    im=t.nodes.get('Image Texture');e=t.nodes.get('Emission')
    alpha=t.nodes.new('ShaderNodeBsdfTransparent');alpha.location=(0,-166)
    mix=t.nodes.new('ShaderNodeMixShader');mix.location=(234,40)
    out=t.nodes.get('Material Output');out.location=(480,0)
    t.links.new(im.outputs[1],mix.inputs[0]);t.links.new(alpha.outputs[0],mix.inputs[1])
    t.links.new(e.outputs[0],mix.inputs[2]);t.links.new(mix.outputs[0],out.inputs[0])
    return m
def surface():
    # A camera-projected receiving plane with a vertical continuation at its back edge.
    # The two surfaces share the seam of the real table in the reference.
    m=material('Table • worn walnut',None,'tea-table.png')
    t=m.node_tree
    diff=t.nodes.new('ShaderNodeBsdfDiffuse');diff.location=(0,-170)
    t.links.new(t.nodes.get('Image Texture').outputs[0],diff.inputs['Color'])
    mix=t.nodes.new('ShaderNodeMixShader');mix.location=(240,-50);mix.inputs[0].default_value=.62
    t.links.new(t.nodes.get('Emission').outputs[0],mix.inputs[1]);t.links.new(diff.outputs[0],mix.inputs[2])
    output=t.nodes.get('Material Output');output.location=(475,0)
    t.links.new(mix.outputs[0],output.inputs[0])
    return m
def room():
    points=[];uv=[]
    pitch=math.atan2(.165,.94)
    for v in (1,.5,0):
        off=(.5-v)*.46*.5625
        if v==1:off-=.012
        d=.22/(sin(pitch)-min(0,off)*cos(pitch))
        for u in (0,1):
            points.append(((u-.5)*.46*d,-.94+d*(cos(pitch)+off*sin(pitch)),.22+d*(-sin(pitch)+off*cos(pitch))))
            uv.append((u,1-v))
    o=mesh('A late visitor • weathered table and lace',points,[(0,1,3,2),(2,3,5,4)],[stage.mats[0],stage.mats[1]],uv)
    o.data.polygons[1].material_index=1
    return o
def make_hand(giving=True):
    # UV relief in camera space. The far fingers, palm and thumb straddle the ceramic at
    # different depths. The hand moves rigidly in 3D and never crossfades between poses.
    W,H=(1672,941) if giving else (2172,724)
    nx,ny=(325,195) if giving else (190,76)
    v=[];uv=[];faces=[]
    for j in range(ny+1):
        y=H*j/ny
        cut=np.interp(y,[0,415,500,560,620,645,675,701,739,775,807,831,880,941],
                      [751,652,620,555,495,470,433,404,366,338,317,315,318,314])
        for i in range(nx+1):
            x=W*i/nx
            if giving:
                a=.000177
                xx=(x-261)*a;zz=.0147+(875-y)*a
                wrist=ease(573,1060,x)
                w=5+107*(1-ease(460,609,y))
                near=ease(cut-w,cut+w,x)
                back=.0455-.011*ease(179,93,x)+.004*sin((x+y)*.012)
                front=-.046+.011*ease(368,565,x)-.0019*cos((x-y)*.017)
                depth=(back*(1-near)+near*front)*(1-wrist)+(.013+.003*cos(.012*y))*wrist
                if x>1250:depth+=.032*ease(1250,1672,x)
            else:
                xx=(x-2100)*.000148
                zz=(701-y)*.000148
                depth=-.0495+.028*ease(1300,370,x)+.004*ease(1920,2110,x)
                depth+=.003*sin((x-y*.55)*.015)
            # Project the texture in the original working pose before moving the wrist.
            z=zz+(.003 if not giving else 0)-(.22-zz)*depth/.94
            if not giving:z-=.013
            v.append((xx*(1+depth/.94),depth,z))
            uv.append((x/W,1-y/H))
            if i and j:
                k=len(v)-1;faces.append((k-1,k,k-nx-1,k-nx-2))
    return mesh('Serving hand' if giving else 'Visiting hand',v,faces,[stage.mats[2 if giving else 3]],uv)
def ceramic(name,profile,fluid=False):
    steps=240;pts=[];faces=[];uv=[]
    for j,(r,h) in enumerate(profile):
        for i in range(steps):
            a=2*pi*i/steps
            # Remove a small asymmetric wedge along the actual lip, not a painted stain.
            theta=(a+pi)%(2*pi)-pi
            pit=max(0,1-abs(theta+.013)/(.225 if theta<0 else .20))
            chip=pit**.68*.0058*(.960+.049*cos(a*139)+.064*sin(a*57))*(0 if fluid else ease(.0652,.0739,h))
            radius=r+(0 if fluid else min(1,r/.01)*(.00018*sin(3*a+8*h)+.00009*cos(7*a+7*h)))
            z=h-chip+(.00013*sin(5*a)*ease(.058,.073,h) if not fluid else 0)
            pts.append((radius*sin(a),-radius*cos(a),z));uv.append((i/steps,h/.075))
            if j:
                l=j*steps+i;k=j*steps+(i+1)%steps
                faces.append((l-steps,k-steps,k,l))
    o=mesh(name,pts,faces,[stage.mats[7]] if fluid else stage.mats[4:7],uv)
    for f in o.data.polygons:
        f.use_smooth=True
        if not fluid:
            p=f.center
            if .0614<p.z<.06435 and p.xy.length>.037:f.material_index=1
            if abs(p.x)<.0074 and p.y<-.033 and p.z>.067 and p.z>.0721-.0058*(1-abs(p.x/.0074)):f.material_index=2
    return o
def motion(t):
    # Approach decelerates just before touchdown. The thumb changes its grip before the twist.
    approach=ease(.52,2.67,t)
    lower=ease(1.59,2.92,t)
    settle=.00057*exp(-21*max(0,t-2.85))*abs(sin((t-2.85)*38)) if t>2.85 else 0.
    adjust=ease(3.38,4.16,t)
    turn=.84*ease(4.70,5.44,t)+.16*ease(5.29,5.74,t)
    pull=ease(5.94,7.61,t);uplift=ease(6.12,7.37,t)
    arriving=ease(7.63,8.94,t)
    accept=ease(10.53,11.85,t)
    raise_cup=ease(12.00,13.34,t)
    away=ease(12.17,13.92,t)
    x=.302*(1-approach)-.0043*turn-.302*away
    z=.074*(1-lower)+settle+.145*raise_cup
    cup=(x,.009*(1-approach)-.009*away,z)
    angle=-.96+1.56*turn-.083*(1-approach)+.029*away
    right=(.302*(1-approach)-.0049*adjust+.0122*turn+.308*pull,
           .009*(1-approach)-.0009*adjust+.0007*turn+.031*pull,
           .074*(1-lower)+settle+.00094*adjust+.0021*turn+.087*uplift)
    left=(-.085+.030*arriving+.076*accept-.302*away,
          .0003-.0004*arriving-.001*accept-.009*away,
          .00025+.00053*sin(t*1.23)**2+.006*arriving+.023*accept+.145*raise_cup)
    return cup,angle,right,left,pull,accept,away
def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene;stage.s=s;s.name='留门 · 把缺口转过来'
    s.frame_end=384;s.render.fps=24;s.render.resolution_x=1600;s.render.resolution_y=900;s.render.resolution_percentage=100
    s.render.engine='CYCLES';s.cycles.samples=4;s.cycles.max_bounces=2;s.cycles.transparent_max_bounces=6
    s.world=bpy.data.worlds.new('Clouded');s.world.color=(.255,.26,.28)
    s.view_settings.view_transform='Standard';s.render.filepath='//work/tea_'
    stage.mats=[surface(),material('Light from the garden',None,'tea-table.png'),
                matte('Cotton • hand', 'tea-give.png',.693),matte('Wool • hand','tea-receive.png',.78),
                material('White stoneware',(.681,.619,.494)),material('Underglaze',(.127,.192,.262)),
                material('Chip • exposed clay',(.246,.156,.086)),material('Tea',(.128,.064,.018))]
    for m,rough in zip(stage.mats[4:],(.221,.224,.67,.085)):
        m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=rough
    tea=add('Yunomi • 76 mm',None)
    wall=ceramic('Cup • actual broken lip',[(.00001,.004),(.019,.004),(.022,.0036),(.0223,.0009),(.023,.00005),(.0249,.00006),(.0255,.0008),(.0259,.0047),(.028,.006),(.031,.008),(.034,.0114),(.036,.015),(.037,.020),(.0373,.024),(.0374,.034),(.0376,.050),(.0377,.0614),(.0377,.06435),(.0378,.066),(.03796,.070),(.03804,.0731),(.0378,.074),(.03725,.0747),(.0364,.075),(.0353,.07487),(.03455,.07425),(.03413,.0733),(.0341,.070),(.0338,.066),(.0336,.059),(.0332,.025),(.031,.019),(.024,.014),(.00001,.014)])
    fluid=ceramic('Roasted green tea',[(.0342,.0678),(.0339,.0676),(.0334,.067),(.0325,.06685),(.029,.0668),(.00001,.0668)],True)
    wall.parent=fluid.parent=tea
    bg=room();giver=make_hand(True);receiver=make_hand(False)
    for name,loc,power,diam in [('Window',(-.35,.12,.54),9.2,.62),('Bounce',(.26,-.26,.32),1.28,.51)]:
        d=bpy.data.lights.new(name,'AREA');d.energy=power;d.size=diam
        light=add(name,d,loc);light.rotation_euler=(-light.location).to_track_quat('-Z','Y').to_euler()
    cam=add('The space between them',bpy.data.cameras.new('Near the edge'));s.camera=cam
    cam.data.dof.use_dof=True;cam.data.dof.aperture_fstop=10;cam.data.dof.aperture_blades=9
    cam.data.sensor_fit='HORIZONTAL';cam.data.clip_start=.03
    for k in range(384):
        t=k/24.;cup,ang,r,l,pull,accept,away=motion(t)
        tea.location=cup;tea.rotation_euler=(0,.013*(1-ease(1,2.77,t))-.027*away,ang)
        giver.location=r;giver.rotation_euler=(.014*sin(t*2.1),-.076*pull,.032-.056*ease(4.79,5.64,t)+.17*pull)
        receiver.location=l;receiver.rotation_euler=(0,.101*accept+.04*away,.057*accept)
        if k<103:lens,centre,h=87+2.7*ease(0,4.29,t),-.012,.054
        elif k<152:lens,centre,h=186+4*ease(4.3,6.34,t),0,.067
        else:lens,centre,h=95+7.6*ease(6.35,15.82,t),-.017+.015*ease(12.24,15.6,t),.047-.028*ease(12.3,15.88,t)
        cam.location=(.00084*sin(t*1.44),-.94,(.241 if 103<=k<152 else .22)+.0005*sin(t*2.15))
        cam.rotation_euler=(Vector((centre+.00061*sin(t*2.25),0,h))-cam.location).to_track_quat('-Z','Y').to_euler()
        cam.data.lens=lens;cam.data.dof.focus_distance=.938+.018*ease(12.45,14.6,t)
        for ob in (tea,giver,receiver,cam):
            ob.keyframe_insert('location',frame=k+1)
            ob.keyframe_insert('rotation_euler',frame=k+1)
        cam.data.keyframe_insert('lens',frame=k+1)
        cam.data.dof.keyframe_insert('focus_distance',frame=k+1)
    for frame,label in ((1,'等'),(69,'落杯'),(104,'缺口'),(114,'转杯'),(153,'退手'),(191,'将接未接'),(291,'举杯'),(325,'余温')):
        s.timeline_markers.new(label,frame=frame)
    s.frame_set(72)
    for ob,ref,fn in [([bg],None,'tea_room'),([wall,fluid],tea,'tea_cup'),([giver],giver,'tea_give'),([receiver],receiver,'tea_receive')]:
        mesh_export(ob,ref,fn+'.npy')
    keys=[]
    for f in range(1,385):
        s.frame_set(f)
        dg=bpy.context.evaluated_depsgraph_get()
        vp=cam.calc_matrix_camera(dg,x=1600,y=900)@cam.matrix_world.inverted()
        keys.append([list(map(list,mat)) for mat in (vp,tea.matrix_world,giver.matrix_world,receiver.matrix_world)])
    (P/'work/tea_keys.json').write_text(json.dumps(keys))
    s.frame_set(78)
    for ar in bpy.context.screen.areas:
        if ar.type=='VIEW_3D':
            ar.spaces.active.region_3d.view_perspective='CAMERA'
            ar.spaces.active.overlay.show_overlays=False
            ar.spaces.active.shading.type='MATERIAL'
    bpy.context.preferences.filepaths.save_version=0
    num=1
    while (P/('Tea-%02d.blend'%num)).exists():num+=1
    out=P/('Tea-%02d.blend'%num)
    bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True,relative_remap=True)
    print(out)
if __name__=='__main__':
    with exclusive(P.parent/'studio/.worker.lock'):
        hi=inventory();assert hi['ram_free_mib']>10600 and hi['gpu']['free_mib']>3000 and hi['workspace']['free_mib']>21000 and hi['system_disk']['free_mib']>8750
        build()
