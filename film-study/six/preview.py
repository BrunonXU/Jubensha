"""Realtime previz from evaluated Blender geometry. Only selected time spans are stored."""
import sys,subprocess as sp,time
from pathlib import Path
import numpy as np
from PIL import Image
P=Path(__file__).resolve().parent;ROOT=P.parent.parent
sys.path[:0]=[str(P),str(ROOT/'pipeline'),str(ROOT/'output/film/renderlibs')]
from machine import inventory,exclusive
from portraits import transforms,norm
import moderngl as gl
ff=next((ROOT/'output/tools/imageio_ffmpeg/binaries').glob('ffmpeg*.exe'))
def matrix(m):return np.array(m,'f4').T.copy().tobytes()
def shadowview(at):
    f=norm(np.array((0.,0.,.71))-at)
    r=norm(np.cross(f,[0,1,0]));u=np.cross(r,f)
    view=np.eye(4);view[:3,:3]=np.stack([r,u,-f]);view[:3,3]=-view[:3,:3]@at
    return np.array([[.672,0,0,0],[0,.672,0,0],[0,0,-1.071,-.4142],[0,0,-1,0]])@view
def ramp(a,b,t):
    t=min(1.,max(0.,(t-a)/(b-a)));return t*t*(3.-2.*t)
def main(stills):
    width,height=1280,720
    ctx=gl.create_standalone_context()
    pr=ctx.program(vertex_shader=(P/'take.vert').read_text(),fragment_shader=(P/'take.frag').read_text())
    meshes={};templates={};buffers={}
    x=transforms(0)
    info=np.load(P/'rushes.npz')
    vf=info['frames'];tim=info['times'];pages=info['leaves']
    for _,asset,_,_ in x:
        if asset in meshes:continue
        dat=np.load(P/(asset+'.npy'));templates[asset]=dat
        buf=ctx.buffer(dat.tobytes());buffers[asset]=buf
        meshes[asset]=ctx.vertex_array(pr,[(buf,'3f 3f 2f 1f','pos','normal','uv','code')])
    page=templates['paper']
    inds=np.rint(page[:,6]*48).astype(int)*5+np.rint((1-page[:,7])*4).astype(int)
    tx=[]
    for j,(name,path) in enumerate([('book',P/'title.png'),('form',P/'question.png'),('leaf',P/'leaf.png'),('seal',P/'numbers.png'),('wood',P.parent/'plates/gate-test.png'),('windowView',P.parent/'plates/yard-test.png')]):
        with Image.open(path) as im:
            tex=ctx.texture(im.size,3,im.convert('RGB').tobytes())
        tex.build_mipmaps();tex.use(j);tex.repeat_x=tex.repeat_y=False
        pr[name]=j;tx.append(tex)
    shadow=ctx.depth_texture((1280,1280))
    shadow.compare_func='';shadow.repeat_x=shadow.repeat_y=False
    smap=ctx.framebuffer(depth_attachment=shadow)
    pr['shade']=6
    target=ctx.framebuffer(ctx.renderbuffer((width,height),samples=4),ctx.depth_renderbuffer((width,height),samples=4))
    lut=ctx.texture((width,height),4)
    lut.repeat_x=lut.repeat_y=False
    result=ctx.framebuffer(lut)
    output=ctx.framebuffer(ctx.renderbuffer((width,height)))
    post=ctx.program(vertex_shader="""#version 330
    out vec2 uv;
    void main(){
       uv=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(uv*2.-1.,0.,1.);
    }""",fragment_shader=(P/'eye.frag').read_text(encoding='utf8'))
    quad=ctx.vertex_array(post,[])
    post['take']=7
    post['words']=8
    lettering=ctx.texture((1280,720),4)
    lettering.use(8)
    from script import overlay,caption
    ctx.enable_only(gl.DEPTH_TEST)
    def draw(k):
        t=tim[k]/24
        page[:,:6]=pages[k][inds];buffers['paper'].write(page.tobytes())
        cam=vf[k,0];q=np.linalg.inv(cam)@np.array([0.,0.,-1.,0.])
        eye=q[:3]/q[3]
        lamp=(vf[k,1+[i[0] for i in x].index('Pendant')]@np.array([0.,0.,-1.35,1.]))[:3]
        pr['focusDist']=.90 if t<3.18 or 5.5<t<7.75 else (1.225 if t<7.75 else (.542 if t<11.25 else min(1.68,max(.4,float(np.linalg.norm(eye-np.array([0,-.75,.938])))+.72*(1.-ramp(14.55,18.59,t))))))
        pr['t']=float(t);pr['eye']=tuple(eye);pr['lamp']=tuple(lamp)
        pr['L'].write(matrix(shadowview(lamp)));pr['V'].write(matrix(cam))
        for a,fb in [(1,smap),(0,target)]:
            if a:tx[0].use(6)
            else:shadow.use(6)
            fb.use();fb.clear(.015,.021,.026,1.,depth=1.)
            pr['shadow']=a
            for i,(name,geo,_,_) in enumerate(x):
                tr=vf[k,i+1]
                no=((i-6)//4+1 if i>=6 else 0)
                if no==6 and t<7.75:continue
                pr['chairNo']=float(no)
                hit=(2.7+.8*(no-1)) if no!=6 else 14.60
                pr['beat']=float(.7*np.exp(-((t-hit)/.337)**2)+(.49 if no==6 else 0.))
                if tr[2,3]<-4 or (a and geo in ['light','mark','bones','slider','sill']):continue
                pr['M'].write(matrix(tr));meshes[geo].render()
        ctx.copy_framebuffer(result,target)
        output.use();ctx.disable(gl.DEPTH_TEST)
        lut.build_mipmaps();lut.use(7)
        ix,alpha=caption(t)
        if ix>=0:lettering.write(overlay(ix))
        post['fade']=float(alpha)
        post['t']=float(t)
        quad.render(vertices=3)
        ctx.enable_only(gl.DEPTH_TEST)
        return output.read(components=3,alignment=1)
    if stills:
        wanted=[.68,1.84,2.72,3.65,4.31,5.16,5.93,7.52,8.08,8.64,9.76,10.95,11.35,12.51,13.83,14.65,15.77,17.3,18.4,19.32]
        cmd=[ff,'-nostdin','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-i','pipe:0','-vf','scale=352:198,tile=4x5','-frames:v','1','-q:v','2',P/'sample.jpg']
        with sp.Popen(cmd,stdin=sp.PIPE) as proc:
            for k in wanted:proc.stdin.write(draw(abs(tim-k*24).argmin()))
            proc.stdin.close();assert proc.wait()==0
    else:
        cmd=[ff,'-nostdin','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-framerate','24','-s','1280x720','-i','pipe:0','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709','-c:v','h264_nvenc','-preset','p5','-rc','vbr','-cq','19','-b:v','4M','-maxrate','7M','-bufsize','11M','-g','24',P/'silent.mp4']
        with sp.Popen(cmd,stdin=sp.PIPE) as proc:
            for k in range(len(tim)):
                proc.stdin.write(draw(k))
            proc.stdin.close();assert proc.wait()==0
        print(len(tim),'frames OK')
if __name__=='__main__':
    with exclusive(ROOT/'studio/.worker.lock'):
        h=inventory();assert h['ram_free_mib']>10000 and h['gpu']['free_mib']>2990 and h['workspace']['free_mib']>21300 and h['system_disk']['free_mib']>8800
        main('--frames' in sys.argv)
