"""Realtime previz from evaluated Blender geometry. Only selected time spans are stored."""
import sys,subprocess as sp,time
from pathlib import Path
import numpy as np
from PIL import Image
P=Path(__file__).resolve().parent;ROOT=P.parent.parent
sys.path[:0]=[str(P),str(ROOT/'pipeline'),str(ROOT/'output/film/renderlibs')]
from machine import inventory,exclusive
from setpiece import transforms,norm
import moderngl as gl
ff=next((ROOT/'output/tools/imageio_ffmpeg/binaries').glob('ffmpeg*.exe'))
def matrix(m):return np.array(m,'f4').T.copy().tobytes()
def shadowview(at):
    f=norm(np.array((0.,0.,.71))-at)
    r=norm(np.cross(f,[0,1,0]));u=np.cross(r,f)
    view=np.eye(4);view[:3,:3]=np.stack([r,u,-f]);view[:3,3]=-view[:3,:3]@at
    return np.array([[.672,0,0,0],[0,.672,0,0],[0,0,-1.071,-.4142],[0,0,-1,0]])@view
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
    for j,(name,path) in enumerate([('book',P/'title.png'),('form',P/'form.png'),('leaf',P/'leaf.png'),('seal',P/'seal.png'),('wood',P.parent/'plates/gate-test.png'),('windowView',P.parent/'plates/yard-test.png')]):
        with Image.open(path) as im:
            tex=ctx.texture(im.size,3,im.convert('RGB').tobytes())
        tex.build_mipmaps();tex.use(j);tex.repeat_x=tex.repeat_y=False
        pr[name]=j;tx.append(tex)
    shadow=ctx.depth_texture((1280,1280))
    shadow.compare_func='';shadow.repeat_x=shadow.repeat_y=False
    smap=ctx.framebuffer(depth_attachment=shadow)
    pr['shade']=6
    target=ctx.framebuffer(ctx.renderbuffer((width,height),samples=4),ctx.depth_renderbuffer((width,height),samples=4))
    result=ctx.framebuffer(ctx.renderbuffer((width,height)))
    ctx.enable_only(gl.DEPTH_TEST)
    def draw(k):
        t=tim[k]/24
        page[:,:6]=pages[k][inds];buffers['paper'].write(page.tobytes())
        cam=vf[k,0];q=np.linalg.inv(cam)@np.array([0.,0.,-1.,0.])
        eye=q[:3]/q[3]
        lamp=(vf[k,1+[i[0] for i in x].index('Pendant')]@np.array([0.,0.,-1.35,1.]))[:3]
        pr['t']=float(t);pr['eye']=tuple(eye);pr['lamp']=tuple(lamp)
        pr['L'].write(matrix(shadowview(lamp)));pr['V'].write(matrix(cam))
        for a,fb in [(1,smap),(0,target)]:
            if a:tx[0].use(6)
            else:shadow.use(6)
            fb.use();fb.clear(.015,.021,.026,1.,depth=1.)
            pr['shadow']=a
            for i,(name,geo,_,_) in enumerate(x):
                tr=vf[k,i+1]
                if tr[2,3]<-4 or (a and geo in ['light','mark','bones','slider','sill']):continue
                pr['M'].write(matrix(tr));meshes[geo].render()
        ctx.copy_framebuffer(result,target)
        return result.read(components=3,alignment=1)
    if stills:
        wanted=[.25,1.75,3.63,5.56,7.85,8.54,9.32,11.18,37.32,39.77,41.22,42.79,45.,48.2,69.3,71.89,88.97,92.8,101.,104.]
        cmd=[ff,'-nostdin','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-i','pipe:0','-vf','scale=352:198,tile=4x5','-frames:v','1','-q:v','2',P/'interior.jpg']
        with sp.Popen(cmd,stdin=sp.PIPE) as proc:
            for k in wanted:proc.stdin.write(draw(abs(tim-k*24).argmin()))
            proc.stdin.close();assert proc.wait()==0
    else:
        cmd=[ff,'-nostdin','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-framerate','24','-s','1280x720','-i','pipe:0','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709','-c:v','h264_nvenc','-preset','p4','-rc','vbr','-cq','14','-b:v','9M','-maxrate','16M','-bufsize','24M','-g','24',P/'interior.mp4']
        with sp.Popen(cmd,stdin=sp.PIPE) as proc:
            for k in range(len(tim)):
                proc.stdin.write(draw(k))
            proc.stdin.close();assert proc.wait()==0
        print(len(tim),'frames OK')
if __name__=='__main__':
    with exclusive(ROOT/'studio/.worker.lock'):
        h=inventory();assert h['ram_free_mib']>10000 and h['gpu']['free_mib']>2990 and h['workspace']['free_mib']>21300 and h['system_disk']['free_mib']>8800
        main('--frames' in sys.argv)
