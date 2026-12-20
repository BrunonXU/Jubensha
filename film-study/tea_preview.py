"""Realtime 3D playback of Blender sample, limited to the 16 s test scene."""
from pathlib import Path
import subprocess as sp
import numpy as np
from PIL import Image,ImageFont,ImageDraw
import sys,json,time
from yard_preview import gl
from yard_preview import ff,W,H,size,read,fmat,work,P,ROOT
from machine import inventory,exclusive
def cards():
    drawing=Image.new('RGB',(1610,448))
    font=ImageFont.truetype('C:/Windows/Fonts/STSONG.TTF',82)
    pen=ImageDraw.Draw(drawing)
    for j,caption in enumerate(('耽误你了。','没事，我也在等人。')):
        pen.text((820,108+224*j),caption,font=font,anchor='mm',fill=(0,255,0),stroke_width=5,stroke_fill=(0,232,0))
        pen.text((820,108+224*j),caption,font=font,anchor='mm',fill=(255,255,0),stroke_width=1,stroke_fill=(255,255,0))
    return drawing

def film(test):
    ctx=gl.create_standalone_context()
    mesh=ctx.program(vertex_shader=read('yard.vert'),fragment_shader=read('tea.frag'))
    optics=ctx.program(vertex_shader="""#version 330
    out vec2 uv;void main(){
     uv=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(uv*2.-1.,0.,1.);
    }""",fragment_shader=read('tea_lens.frag'))
    quad=ctx.vertex_array(optics,[])
    tx=[];objects=[]
    for i,a in enumerate(('tea_room','tea_cup','tea_give','tea_receive')):
        b=ctx.buffer(np.load(work/(a+'.npy')).tobytes())
        objects.append(ctx.vertex_array(mesh,[(b,'3f 3f 2f 1f','pos','normal','uv','kind')]))
    for i,(filename,slot) in enumerate([('tea-table','room'),('tea-give','give'),('tea-receive','take'),(None,'words')]):
        im=Image.open(P/'plates'/(filename+'.png')) if filename else cards()
        u=ctx.texture(im.size,len(im.getbands()),im.tobytes())
        u.repeat_x=u.repeat_y=False;u.build_mipmaps();u.use(i)
        tx.append(u)
        (mesh if filename else optics)[slot]=i
    ms=ctx.framebuffer(ctx.renderbuffer(size,components=4,samples=4),ctx.depth_renderbuffer(size,samples=4))
    scene=ctx.texture(size,4)
    scene.repeat_x=scene.repeat_y=False;scene.use(4)
    scene.filter=gl.LINEAR,gl.LINEAR
    target=ctx.framebuffer(scene);screen=ctx.framebuffer(ctx.renderbuffer(size,components=4))
    optics['scene']=4
    keys=np.asarray(json.loads(read('work/tea_keys.json')),float)
    def display(k,steps):
        t=k/24.
        def xy(w):
            q=keys[k,0]@w
            return np.array((.5+.5*q[0]/q[3],.5-.5*q[1]/q[3]))
        narrow=(k>=103 and k<152)
        cp=keys[k,1,:,3].copy();cp[2]+=.075
        p=xy(cp)
        optics['rim']=(*p,2*(xy(cp+np.array([.038,0,0,0]))[0]-p[0]))
        opacity=0;which=0
        for i,(x,y) in enumerate([(7.04,8.89),(9.55,12.12)]):
            if x<t<y:
                opacity=min(1.,(t-x)*6,(y-t)*6);which=i
        optics['line']=(opacity,which)
        optics['t']=t
        def draw(q):
            ctx.enable_only(gl.DEPTH_TEST)
            ms.use();ms.clear(0,0,0,0,depth=1)
            mesh['vp'].write(fmat(q[0]));mesh['t']=t
            mesh['cup']=tuple(q[1,:3,3]);mesh['R']=tuple(q[2,:3,3]);mesh['L']=tuple(q[3,:3,3])
            for i,ob in enumerate(objects):
                mesh['model'].write(fmat(np.eye(4) if not i else q[i]))
                ob.render()
            ctx.copy_framebuffer(target,ms)
            screen.use();ctx.disable(gl.DEPTH_TEST);quad.render(vertices=3)
            return screen.read(components=3,alignment=1)
        if steps==1:return draw(keys[k])
        # Shutter integrates subframes only within a shot. No optical flow and no cuts blended.
        data=np.zeros((W*H*3,),np.uint16)
        for v in np.linspace(-.218,.218,steps):
            nxt=k+(1 if v>0 else -1)
            if nxt<0 or nxt>=384 or max(k,nxt) in (103,152):nxt=k
            q=keys[k]+abs(v)*(keys[nxt]-keys[k])
            data+=np.frombuffer(draw(q),np.uint8)
        return ((data+steps//2)//steps).astype(np.uint8).tobytes()
    print(ctx.info['GL_RENDERER'],flush=True)
    if test:
        fr=[3,45,61,83,105,116,124,140,154,163,182,210,244,268,282,296,306,316,338,374]
        cmd=[ff,'-y','-v','error','-f','rawvideo','-s','1600x900','-pix_fmt','rgb24','-i','-','-vf','scale=416:234,tile=4x5','-frames:v','1','-q:v','2',work/'tea-grid.jpg']
        with sp.Popen(cmd,stdin=sp.PIPE) as p:
            for k in fr:p.stdin.write(display(k,1))
            p.stdin.close()
            if p.wait():raise RuntimeError('frame sheet')
        return
    cmd=[ff,'-nostdin','-v','error','-y','-f','rawvideo','-s','1600x900','-pix_fmt','rgb24','-framerate','24','-i','pipe:0','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-an','-colorspace','bt709','-c:v','h264_nvenc','-preset','p5','-rc','vbr','-cq','16','-b:v','11M','-maxrate','23M','-bufsize','36M',work/'tea-silent.mp4']
    start=time.perf_counter()
    with sp.Popen(cmd,stdin=sp.PIPE) as proc:
        for k in range(384):
            t=k/24.
            blur=5 if (.91<=t<=2.65 or 6.08<t<7.55 or 11.91<t<13.74) else (3 if (4.71<t<5.66 or 7.8<t<9 or 10.64<t<11.74) else 1)
            proc.stdin.write(display(k,blur))
            if k%96==95:print(k+1,round(time.perf_counter()-start,1),flush=True)
        proc.stdin.close()
        if proc.wait():raise RuntimeError('encode failed')
if __name__=='__main__':
    with exclusive(ROOT/'studio/.worker.lock'):
        hw=inventory();print(hw['ram_free_mib'],hw['gpu']['free_mib'])
        assert hw['ram_free_mib']>10240 and hw['gpu']['free_mib']>3150 and hw['workspace']['free_mib']>20800 and hw['system_disk']['free_mib']>8750
        film('--stills' in sys.argv)
