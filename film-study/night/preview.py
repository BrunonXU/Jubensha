"""Bounded 10-second silent GL motion preview, original geometry only.
Python 3.12, NumPy, ModernGL, Pillow. No source photographs or image cards.
  python -B preview.py --stills 0
  python -B preview.py --stills 85 162 239
  python -B preview.py --motion-preview
"""
from pathlib import Path
from math import sin,cos
import json,os,sys,time,hashlib,subprocess as sp,argparse
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.dont_write_bytecode=True
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
sys.path[:0]=[str(HERE),str(ROOT/'pipeline'),str(ROOT/'output/film/renderlibs')]
import numpy as np
from PIL import Image
import moderngl as gl
import machine
import hall_scene
F=240
fps=24
SIZE=(1600,900)
ff=next((ROOT/'output/tools/imageio_ffmpeg/binaries').glob('ffmpeg*.exe'))
cfg=json.loads((ROOT/'pipeline/budget.json').read_text('utf-8'))
V=lambda p:np.array(p,dtype=float)
def smooth(a):
    a=max(0,min(1,a));return a*a*(3-2*a)
def pose(k):
    t=k/24
    if k<162:
        u=k/161.
        s=.70*u+.30*smooth(u)
        eye=V((-.273+.511*s-.12*sin(s*6.3),-.754+8.659*s,.535+.115*s+.021*sin(8.1*s)))
        look=V((-.14-.31*sin(3.26*s)+.26*s,9.61+2.36*s,.69+.17*sin(s*2.97)))
        focal=1.51+.098*s
        focus=4.07+.42*sin(s*3.14)
        aperture=2.84
        slip=0.
    else:
        u=(k-162)/77
        s=.38*u+.62*smooth(u)
        eye=V((.558-.551*s,7.55+.675*s,.69-.167*s))
        look=V((-1.176,8.369+.261*s,.394-.088*s))
        focal=1.522+.013*s
        focus=1.84-.24*s
        aperture=6.12
        slip=.935*smooth((u-.034)/.962)
    light=.844+.056*sin(.99*t+.57)+.064*sin(1.79*t)+.113*smooth((t-3.25)/1.42)
    fw=look-eye;fw/=np.linalg.norm(fw)
    rt=np.cross(fw,[0,0,1]);rt/=np.linalg.norm(rt)
    up=np.cross(rt,fw)
    return dict(tm=t,eye=eye,fw=fw,rt=rt,up=up,focal=focal,focus=focus,aperture=aperture,
                slip=slip,lantern=light,res=SIZE)
def read(name):
    return (HERE/name).read_text('utf-8')
def uni(p,**kwargs):
    for name,v in kwargs.items():
        if name in p:p[name].value=tuple(v) if isinstance(v,np.ndarray) else v
def cube():
    v=[]
    for axis in range(3):
        for side in (-1.,1.):
            nn=[0,0,0];nn[axis]=side
            for a,b in [(-1,-1),(1,-1),(1,1),(-1,-1),(1,1),(-1,1)]:
                q=nn.copy();q[(axis+1)%3]=a;q[(axis+2)%3]=b;v.append([*q,*nn])
    return np.asarray(v,dtype='f4')
def budget():
    h=machine.inventory()
    if h['ram_free_mib']<cfg['reserve_ram_mib']+1850 or h['workspace']['free_mib']<cfg['reserve_disk_mib']+294 or h['system_disk']['free_mib']<cfg['reserve_system_mib']+256:raise RuntimeError('Low memory or disk space')
    if h['gpu'].get('free_mib',0)<cfg['reserve_vram_mib']+1260:raise RuntimeError('Low video memory')
    return h
def alloc(ctx,depth=True,mode='f2'):
    tex=ctx.texture(SIZE,4,dtype=mode)
    tex.repeat_x=tex.repeat_y=False
    return tex,ctx.framebuffer([tex],ctx.depth_renderbuffer(SIZE) if depth else None)
def build(log):
    start=time.monotonic()
    interior,exterior,trees=hall_scene.build()
    assert all(np.isfinite(a).all() for a in (interior,exterior,trees))
    assert (interior[:,3:6]>0).all() and (exterior[:,3:6]>0).all()
    ctx=gl.create_standalone_context(require=330)
    renderer=ctx.info['GL_RENDERER']
    log.update(renderer=renderer,cube_instances=len(interior)+len(exterior),
               sliding_parts=int(interior[:,9].sum()),triangles=(len(interior)+len(exterior))*12+len(trees)//3)
    print(log,flush=True)
    baseShader=read('geometry.vert')
    def prog(v,f):
        return ctx.program(vertex_shader=v,fragment_shader='#version 330\n'+read('common.glsl')+read(f))
    wall=prog(baseShader,'interior.frag')
    yard=prog(baseShader,'garden.frag')
    foliage=prog(baseShader.replace('#version 330','#version 330\n#define FREE'),'garden.frag')
    block=ctx.buffer(cube().tobytes())
    def inst(p,data):
        attrs=(block,'3f 3f','vertex','normal') if 'normal' in p else (block,'3f 12x','vertex')
        return ctx.vertex_array(p,[attrs,(ctx.buffer(data.tobytes()),'3f 3f 4f /i','offset','extent','data')])
    surfaces=inst(wall,interior);outside=inst(yard,exterior)
    canopy=ctx.vertex_array(foliage,[(ctx.buffer(trees.tobytes()),'3f 3f','vertex','m')])
    q=read('screen.vert')
    rain=prog(q,'rain.frag')
    post=prog(q,'lens.frag')
    copy=ctx.program(vertex_shader=q,fragment_shader='#version 330\nin vec2 uv;out vec4 result;uniform sampler2D src;void main(){result=texture(src,uv);}')
    rainq,postq,copyq=[ctx.vertex_array(p,[]) for p in [rain,post,copy]]
    noise=ctx.texture((512,512),2,np.random.default_rng(5721).integers(0,256,(512,512,2),dtype='u1').tobytes())
    noise.build_mipmaps();noise.use(6)
    out,ofb=alloc(ctx)
    wet,wfb=alloc(ctx,False)
    ref,rfb=alloc(ctx)
    frame,ffb=alloc(ctx)
    finish,dst=alloc(ctx,False,'f1')
    for p in (wall,yard,foliage,post,rain,copy):
        uni(p,grainTex=6,through=1,mirrorTex=2,source=3,yard=0,src=1)
    log['load_s']=round(time.monotonic()-start,3)
    def draw(k):
        a=pose(k)
        for sign,target in [(-1.,rfb),(1.,ffb)]:
            m=V((1,1,sign))
            data=dict(a,mirror=sign)
            for key in ('eye','rt','up','fw'):data[key]=a[key]*m
            for p in [wall,yard,foliage,rain]:uni(p,**data)
            ctx.enable_only(gl.DEPTH_TEST)
            ofb.use();ofb.clear(.365,.501,.613,80.)
            outside.render(instances=len(exterior));canopy.render()
            ctx.disable(gl.DEPTH_TEST)
            wfb.use();out.use(0);rainq.render(vertices=3)
            wet.build_mipmaps();wet.use(1)
            target.use();target.clear(0,0,0,80.)
            copyq.render(vertices=3)
            ctx.enable(gl.DEPTH_TEST)
            if sign<0:out.use(2)
            else:ref.use(2)
            surfaces.render(instances=len(interior))
            if sign<0:ref.build_mipmaps()
        ctx.disable(gl.DEPTH_TEST)
        frame.build_mipmaps();frame.use(3)
        dst.use();uni(post,**a);postq.render(vertices=3)
        return dst.read(components=3,alignment=1)
    return draw
def stats(buf):
    a=np.frombuffer(buf,'u1').reshape(SIZE[1],SIZE[0],3)
    y=a[::8,::8]@V((.2126,.7152,.0722))
    return [float(round(q,2)) for q in [y.mean(),*np.percentile(y,[1,50,95,99.9])]]
def signature():
    return hashlib.sha256(b''.join(p.read_bytes() for p in sorted(HERE.iterdir()) if p.suffix in ['.py','.frag','.vert','.glsl'])).hexdigest()[:20]
def run(args):
    info=budget()
    print('Free MiB',info['ram_free_mib'],info['gpu']['free_mib'],info['workspace']['free_mib'],flush=True)
    log=dict(source=signature(),size=SIZE)
    audit=HERE/'sample.json'
    prev=json.loads(audit.read_text()) if audit.exists() else {}
    if args.motion_preview:
        if prev.get('source')!=log['source'] or not all(any(int(f)>=162 if second else int(f)<162 for f in prev.get('frames',{})) for second in (0,1)):
            raise RuntimeError('Inspect one sample from each setup first')
    else:
        if not args.stills or len(args.stills)>cfg['max_preview_frames'] or not all(0<=k<F for k in args.stills):raise ValueError('Choose 1-3 frames within 0..239')
        if not prev and len(args.stills)>1:raise ValueError('First validate a single small sample')
    draw=build(log)
    if not args.motion_preview:
        log['frames']=prev.get('frames',{}) if prev.get('source')==log['source'] else {}
        for k in args.stills:
            t=time.monotonic();buf=draw(k);elapsed=time.monotonic()-t
            im=Image.frombytes('RGB',SIZE,buf).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            im.resize((960,540),Image.Resampling.LANCZOS).save(HERE/f'check-{k:03d}.jpg',quality=96)
            log['frames'][str(k)]={'s':round(elapsed,3),'luma':stats(buf)}
            print(k,log['frames'][str(k)],flush=True)
        log['vs_previous']={a:log[a]-prev[a] for a in ('triangles','cube_instances') if a in prev}
        audit.write_text(json.dumps(log,indent=2),encoding='utf8')
        return
    # The only video mode is the requested 240 frame, ten-second motion check.
    dest=HERE/'hall.mp4'
    if dest.exists():raise FileExistsError('Keep the delivered preview intact')
    tmp=HERE/'hall.working.mp4'
    cmd=[str(ff),'-nostdin','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1600x900','-framerate','24','-i','pipe:0','-an',
         '-vf','vflip,scale=1280:720:flags=lanczos:out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-threads','6','-preset','veryfast','-crf','14',
         '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-movflags','+faststart',str(tmp)]
    start=time.monotonic();curve=[];peak=0
    with sp.Popen(cmd,stdin=sp.PIPE,creationflags=sp.BELOW_NORMAL_PRIORITY_CLASS) as process:
        for k in range(F):
            if k%24==0:
                hw=budget()
                peak=max(peak,hw['gpu']['used_mib']-info['gpu']['used_mib'])
                print('frame',k,round(time.monotonic()-start,1),'s',flush=True)
                if time.monotonic()-start>cfg['preview_timeout_s'] or peak>cfg['max_task_vram_mib']:raise RuntimeError('Preview exceeded budget')
            buf=draw(k)
            curve.append(stats(buf));process.stdin.write(buf)
        process.stdin.close()
        if process.wait():raise RuntimeError('Encoder failed')
    if signature()!=log['source']:raise RuntimeError('Inputs changed during render')
    if tmp.stat().st_size<100000:raise RuntimeError('Empty video')
    record=sp.check_output([str(ff),'-v','error','-i',str(tmp),'-vf','scale=96:54','-f','framemd5','-']).decode()
    lines=[line for line in record.splitlines() if not line.startswith('#')]
    assert len(lines)==F and len(set(l.split(',')[-1] for l in lines))==F
    log.update(frames=F,fps=fps,output=[1280,720],silent=True,seconds=round(time.monotonic()-start,2),peak_vram_delta_mib=peak,luma=curve,
               sample_count=F,bytes=tmp.stat().st_size,sha256=hashlib.sha256(tmp.read_bytes()).hexdigest())
    (HERE/'review.json').write_text(json.dumps(log,indent=2),encoding='utf8')
    tmp.replace(dest);print(dest,log['seconds'],log['bytes'])
if __name__=='__main__':
    p=argparse.ArgumentParser()
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--stills',nargs='+',type=int)
    g.add_argument('--motion-preview',action='store_true')
    args=p.parse_args()
    with machine.exclusive(ROOT/'studio/.worker.lock'):run(args)
