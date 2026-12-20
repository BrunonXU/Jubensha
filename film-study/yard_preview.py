"""16-second GPU animatic using evaluated Blender triangles and camera keys, no changes to scene or plates."""
from pathlib import Path
import numpy as np
from PIL import Image
import json,sys,subprocess as sp,time
P=Path(__file__).resolve().parent; ROOT=P.parent
sys.path[:0]=[str(ROOT/'output/film/renderlibs'),str(ROOT/'pipeline')]
import moderngl as gl
from machine import inventory,exclusive
ff=next((ROOT/'output/tools/imageio_ffmpeg/binaries').glob('ffmpeg*.exe'))
work=P/'work'
W,H=1600,900
size=W,H
def read(fname):return (P/fname).read_text(encoding='utf8')
def fmat(a):return np.asarray(a,'f4').T.copy().tobytes()
def preview(test):
    ctx=gl.create_standalone_context()
    pr=ctx.program(vertex_shader=read('yard.vert'),fragment_shader=read('yard.frag'))
    comp=ctx.program(vertex_shader="""#version 330
    out vec2 uv;
    void main(){
       uv=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(uv*2.-1.,0.,1.);
    }""",fragment_shader=read('optics.frag'))
    quad=ctx.vertex_array(comp,[])
    meshes=[]
    for name in ('garden','swing','near'):
        buf=ctx.buffer(np.load(work/(name+'.npy')).tobytes())
        meshes.append(ctx.vertex_array(pr,[(buf,'3f 3f 2f 1f','pos','normal','uv','kind')]))
    art=[]
    for slot,(name,attr) in enumerate([('yard-test','back'),('gate-test','gate')]):
        with Image.open(P/'plates'/(name+'.png')) as im:
            tx=ctx.texture(im.size,3,im.convert('RGB').tobytes())
        tx.repeat_x=tx.repeat_y=False;tx.build_mipmaps();tx.use(slot);pr[attr]=slot
        art.append(tx)
    multi=ctx.framebuffer(ctx.renderbuffer(size,components=4,samples=4),ctx.depth_renderbuffer(size,samples=4))
    txs=[ctx.texture(size,4) for _ in range(2)]
    fbos=[ctx.framebuffer(tx) for tx in txs]
    end=ctx.framebuffer(ctx.renderbuffer(size,components=4))
    comp['size']=size;comp['yard']=2;comp['entrance']=3
    keys=json.loads(read('work/yard_keys.json'))
    def frame(k):
        vp,model,co,focus=keys[k]
        pr['vp'].write(fmat(vp))
        pr['now']=k/24
        mx=np.array(model)
        # Map the seat position onto the background plate at the ground and reflection depths.
        def mark(h):
            x,y,z,_=mx@np.array((0,0,-1.555,1.))
            r=(7.75-co[1])/(y-co[1])
            return .5+(co[0]+(x-co[0])*r-.31)/8.29, .5-(co[2]+(h-co[2])*r)/(8.29*941/1672)
        pr['ground']=mark(-.793);pr['mirror']=mark(-1.021)
        ctx.enable_only(gl.DEPTH_TEST)
        for j in range(2):
            multi.use();multi.clear(0,0,0,0,depth=1)
            pr['model'].write(fmat(np.eye(4)))
            meshes[j*2].render()
            if not j:
                pr['model'].write(fmat(model));meshes[1].render()
            ctx.copy_framebuffer(fbos[j],multi)
            txs[j].repeat_x=txs[j].repeat_y=False
            txs[j].build_mipmaps();txs[j].use(j+2)
        end.use();ctx.disable(gl.DEPTH_TEST)
        comp['ct']=k/24
        comp['slide']=co[0]
        comp['move']=.5*(co[0]-keys[max(k-1,0)][2][0])*W/(.824-co[1])
        scale=(.037**2/2.9)/(.036*(1-.037/focus))*W
        comp['dNear']=scale*abs(1/(.824-co[1])-1/focus)
        comp['dFar']=scale*abs(1/(6.5-co[1])-1/focus)
        quad.render(vertices=3)
        return end.read(components=3,alignment=1)
    print(ctx.info['GL_RENDERER'],flush=True)
    if test:
        for k in (35,98,142,194,259,347):
            sp.run([ff,'-y','-v','error','-f','rawvideo','-s','1600x900','-pix_fmt','rgb24','-i','-','-frames:v','1','-vf','scale=640:360','-q:v','2',work/('optics-%03d.jpg'%k)],input=frame(k),check=True)
        return
    cmd=[ff,'-nostdin','-v','error','-y','-f','rawvideo','-s','1600x900','-pix_fmt','rgb24','-framerate','24','-i','pipe:0','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-an','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-c:v','h264_nvenc','-preset','p5','-rc','vbr','-cq','16','-b:v','11M','-maxrate','23M','-bufsize','36M',work/'yard-silent.mp4']
    start=time.perf_counter()
    with sp.Popen(cmd,stdin=sp.PIPE) as proc:
        for k in range(384):
            proc.stdin.write(frame(k))
            if k%96==95:print(k+1,round(time.perf_counter()-start,1),flush=True)
        proc.stdin.close()
        if proc.wait():raise RuntimeError('encode failed')
if __name__=='__main__':
    with exclusive(ROOT/'studio/.worker.lock'):
        hw=inventory();print(hw['ram_free_mib'],hw['gpu']['free_mib'])
        assert hw['ram_free_mib']>10240 and hw['gpu']['free_mib']>3150 and hw['workspace']['free_mib']>20800 and hw['system_disk']['free_mib']>8750
        preview('--stills' in sys.argv)
