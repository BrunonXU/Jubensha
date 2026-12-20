"""24fps second cut. No Ken Burns tracks. Shared motion sources are indexed in film frames."""
from pathlib import Path
import sys,numpy as np,subprocess as sp,time,json
P=Path(__file__).resolve().parent;A=P.parent
sys.path.insert(0,str(A))
from roughcut import ff,gl,text_layer,words,ease,Image,ImageFont,ImageDraw,inventory,exclusive
w,h=1280,720
interior=P/'interior.mp4';hall=A/'night/hall.mp4';yard=A/'work/yard-silent.mp4';tea=A/'work/tea-silent.mp4';outside=P/'yard-silent.mp4'
# on-screen time, clip, source start (seconds), lighting setup, overlap in frames, reverse or hold
cuts=[
 (0.,interior,0.,1,0,''),(12.,hall,0.,2,2,''),(18.75,hall,6.75,2,1,''),
 (20.75,yard,0.,3,6,''),(36.75,interior,12.,1,5,''),
 (48.5,hall,6.75,2,2,'extend'),(52.,tea,0.,4,7,''),
 (68.,interior,23.75,1,7,''),(72.25,None,0.,5,5,'hold'),
 (75.,hall,7.5,2,6,'back'),(77.5,tea,2.02,4,7,''),
 (81.,outside,0.,3,8,''),(88.,interior,28.,1,5,''),
 (94.625,outside,7.,3,11,''),(100.,interior,34.625,1,7,'')]
def card(txt,kind):
    if kind!='normal':return text_layer(txt,kind)
    a=Image.new('RGBA',(1600,900));d=ImageDraw.Draw(a)
    f=ImageFont.truetype('C:/Windows/Fonts/STSONG.TTF',43)
    d.text((812,802),txt,font=f,anchor='mm',fill='#eeeade',stroke_width=3,stroke_fill=(4,8,10,180))
    d.text((812,802),txt,font=f,anchor='mm',fill='#eeeade',stroke_width=1,stroke_fill=(238,234,222,234))
    return a
def run():
    ctx=gl.create_standalone_context()
    pr=ctx.program(vertex_shader="""#version 330
    out vec2 uv;
    void main(){uv=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(uv*2.-1.,0.,1.);}
    """,fragment_shader=(P/'transfer.frag').read_text())
    quad=ctx.vertex_array(pr,[]);pr['source']=0;pr['past']=1;pr['caption']=2
    old=ctx.texture((w,h),3);old.use(1)
    current=ctx.texture((w,h),3)
    caption=ctx.texture((1600,900),4);caption.use(2)
    with Image.open(A/'boards/05-promise.png') as im:
        hands=ctx.texture(im.size,3,im.convert('RGB').tobytes());hands.build_mipmaps()
    target=ctx.framebuffer(ctx.renderbuffer((w,h)));target.use()
    previous=None;last=None
    yardKeys=json.loads((A/'work/yard_keys.json').read_text())
    def align(t):
        # Screen to true UVs of the standing facade, including the return camera path.
        f=round(24*(t-(81. if t>=81 else 20.75)))
        back=t>=81.
        f=max(0,min(167 if back else 383,f))
        vp,_,co,_=yardKeys[200+f if back else f]
        m=np.array(vp)
        if back:
            a=f/167.
            m[:,3]-=m[:,:3]@np.array([.08+.536*a,.39+1.15*a,-.19+.08*a])
        geom=np.array([[8.29,0,.31-8.29/2],[0,0,7.75],[0,-8.29*941/1672,8.29*941/3344],[0,0,1.]])
        q=np.array([[.5,0,0,.5],[0,-.5,0,.5],[0,0,0,1.]])@m@geom
        return np.linalg.inv(q).astype('f4').T.copy().tobytes()
    cmd=[ff,'-nostdin','-v','error','-y','-f','rawvideo','-s','1280x720','-pix_fmt','rgb24','-framerate','24','-i','pipe:0','-i',P/'mix.wav','-map','0:v','-map','1:a','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-c:v','h264_nvenc','-preset','p5','-rc','vbr','-cq','18','-b:v','4600k','-maxrate','8M','-bufsize','15M','-g','48','-c:a','aac','-b:a','224k','-metadata','title=留门 · 夜雨版','-movflags','+faststart',P/'preview.mp4']
    with sp.Popen(cmd,stdin=sp.PIPE) as enc:
        for i,(start,path,at,scene,blend,option) in enumerate(cuts):
            begin=round(start*24);end=round((cuts[i+1][0] if i+1<len(cuts) else 108.)*24)
            pr['scene']=scene
            if last is not None:old.write(last)
            if path:
                scale='scale=1280:720:in_color_matrix=bt709'
                if option=='back':scale+=',reverse'
                if option=='extend':scale+=',tpad=stop_mode=clone:stop=6'
                dur=(end-begin)/24.
                args=[ff,'-nostdin','-loglevel','error','-ss',str(at),'-threads','4','-t',str(dur+.003),'-i',path,'-an','-vf',scale,'-frames:v',str(end-begin),'-pix_fmt','rgb24','-f','rawvideo','pipe:1']
                reader=sp.Popen(args,stdout=sp.PIPE)
                current.use(0)
            else:hands.use(0)
            for k in range(begin,end):
                if path:
                    data=reader.stdout.read(w*h*3)
                    if len(data)!=w*h*3:raise RuntimeError((k,path,len(data)))
                    current.write(data);current.build_mipmaps()
                t=k/24
                if scene==3:pr['yardUV'].write(align(t))
                pr['now']=t;pr['weight']=ease((k-begin)/blend) if blend else 1.
                pr['fade']=ease(t/.65)*(1.-ease((t-106.46)/1.47))
                pr['soft']=2.1*ease((t-100.8)/3.3)
                kindid=0;opacity=0
                for a,b,tx,kind in words:
                    if a<=t<b and kind!='baked':
                        if tx!=previous:
                            caption.write(card(tx,kind).tobytes());previous=tx
                        kindid=1 if kind=='normal' else 2
                        rise=.15 if kind=='normal' else .44
                        opacity=ease((t-a)/rise)*ease((b-t)/rise)
                        break
                pr['kind']=kindid;pr['alpha']=opacity
                quad.render(vertices=3)
                last=target.read(components=3,alignment=1)
                enc.stdin.write(last)
            if path:
                reader.stdout.close();reader.wait()
            print(end,flush=True)
        enc.stdin.close();assert enc.wait()==0
    dest=A/'留门-夜雨版.mp4'
    (P/'preview.mp4').replace(dest)
    print(dest)
if __name__=='__main__':
    with exclusive(A.parent/'studio/.worker.lock'):
        hw=inventory();assert hw['ram_free_mib']>10300 and hw['gpu']['free_mib']>2950 and hw['workspace']['free_mib']>21000
        run()
