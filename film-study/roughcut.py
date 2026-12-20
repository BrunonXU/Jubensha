"""Picture edit only. No camera or mesh rendering. Reads existing films as video, and the 5 boards as stills."""
from picture_lock import *
import sys,subprocess as sp,time
from PIL import Image,ImageFont,ImageDraw
import numpy as np
sys.path[:0]=[str(ROOT/'output/film/renderlibs'),str(ROOT/'pipeline')]
from machine import exclusive,inventory
import moderngl as gl
ff=next((ROOT/'output/tools/imageio_ffmpeg/binaries').glob('ffmpeg*.exe'))
sz=WIDTH,HEIGHT
def ease(v):
    v=min(1,max(0,v))
    return v*v*(3-2*v)
def text_layer(line,kind):
    a=Image.new('RGBA',sz)
    d=ImageDraw.Draw(a)
    def letters(x,y,tx,font,point,pad,colour,stroke=0):
        f=ImageFont.truetype('C:/Windows/Fonts/'+font,point)
        w=[f.getlength(c)+pad for c in tx]
        x-=(sum(w)-pad)*.5
        for c,step in zip(tx,w):
            d.text((round(x),int(y)),c,anchor='lm',font=f,fill=colour,stroke_width=stroke,stroke_fill=(29,23,18,168))
            x+=step
    ivory=(247,242,224,255);s='STSONG.TTF'
    if kind=='normal':
        f=ImageFont.truetype('C:/Windows/Fonts/'+s,42)
        d.text((811,804),line,font=f,anchor='mm',fill=ivory,stroke_width=2,stroke_fill=(17,16,11,195))
    if kind=='credit':
        letters(800,448,line,s,47,8,ivory,1)
    if kind=='date':
        x=1309
        f=ImageFont.truetype('C:/Windows/Fonts/'+s,43)
        for j,c in enumerate('京都'):d.text((x,344+j*55),c,font=f,anchor='mm',fill=ivory,stroke_width=1,stroke_fill=(18,17,13,159))
        f=ImageFont.truetype('C:/Windows/Fonts/'+s,28)
        for j,c in enumerate('一九九八年'):d.text((x-53,348+j*37),c,font=f,anchor='mm',fill=ivory,stroke_width=1,stroke_fill=(18,17,13,159))
        d.rectangle((x-62,530,x-43,549),fill=(153,53,36,208))
    if kind=='title':
        letters(788,421,'留门','STKAITI.TTF',162,48,ivory)
        d.rounded_rectangle((989,423,1031,513),radius=3,fill=(134,47,35,230))
        for j,c in enumerate('三席'):letters(1010,447+38*j,c,'STKAITI.TTF',31,0,ivory)
        letters(800,591,'头颅们的失眠夜',s,29,11,(229,218,194,255))
    return a
class Clip:
    def __init__(self,clip,start):
        self.reader=sp.Popen([ff,'-nostdin','-loglevel','error','-threads','3','-ss',str(start),'-i',W/(clip+'-silent.mp4'),'-map','0:v:0','-an','-vf','scale=in_color_matrix=bt709','-f','rawvideo','-pix_fmt','rgb24','pipe:1'],stdout=sp.PIPE,stderr=sp.DEVNULL)
    def read(self):
        data=self.reader.stdout.read(WIDTH*HEIGHT*3)
        if len(data)!=WIDTH*HEIGHT*3:raise ValueError('incomplete source frames')
        return data
    def close(self):
        self.reader.stdout.close();self.reader.wait()
def run():
    ctx=gl.create_standalone_context()
    pr=ctx.program(vertex_shader="""#version 330
       out vec2 uv;
       void main(){
         uv=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
         gl_Position=vec4(uv*2.-1.,0.,1.);
       }""",fragment_shader=(P/'offline.frag').read_text(encoding='utf8'))
    quad=ctx.vertex_array(pr,[])
    pr['shot']=0;pr['oldframe']=1;pr['letter']=2
    boards={}
    for index in range(1,6):
        path=next((P/'boards').glob('%02d-*.png'%index))
        with Image.open(path) as a:
            tex=ctx.texture(a.size,3,a.convert('RGB').tobytes())
            tex.repeat_x=tex.repeat_y=False;tex.build_mipmaps()
            boards[index]=tex
    old=ctx.texture(sz,3);old.use(1)
    current=ctx.texture(sz,3)
    label=ctx.texture(sz,4);label.use(2)
    prevlabel=None
    target=ctx.framebuffer(ctx.renderbuffer(sz,components=4));target.use()
    out=P/'留门-完整粗剪.mp4'
    tmp=W/'cut-check.mp4'
    cmd=[ff,'-nostdin','-v','error','-y','-f','rawvideo','-s','1600x900','-pix_fmt','rgb24','-framerate','24','-i','pipe:0','-i',W/'film-master.wav','-map','0:v:0','-map','1:a:0','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-c:v','h264_nvenc','-preset','p5','-rc','vbr','-cq','18','-b:v','6600k','-maxrate','12M','-bufsize','23M','-g','48','-c:a','aac','-b:a','256k','-metadata','title=留门 | 头颅们的失眠夜 · 第三席','-movflags','+faststart',tmp]
    with sp.Popen(cmd,stdin=sp.PIPE) as stream:
        last=None
        for i,(start,source,a,b,fade) in enumerate(cuts):
            if last is not None:old.write(last)
            first=round(start*FPS)
            stop=round((cuts[i+1][0] if i+1<len(cuts) else END)*FPS)
            code=int(source) if source.isdigit() else 0
            pr['code']=code
            if code:
                slot=code%10-1
                pr['aperture']=(.5*(slot%2)+.0022,.5*(slot//2)+.0042,.4956,.4916)
                boards[code//10].use(0)
            else:
                reader=Clip(source,a);current.use(0)
            for k in range(first,stop):
                t=k/FPS;u=(k-first)/max(1,stop-first-1);q=.63*u+.37*ease(u)
                if code:
                    z,x,y=[(1-q)*ii+q*jj for ii,jj in zip(a,b)]
                    blur=0.
                    if source=='12' and start>=100:blur=2.5*ease((t-100.3)/3.03)
                    if source=='11':blur=1.01*(1.-ease(t/.95))
                    if source=='51':blur=.24
                    pr['lens']=(x+.00062*math.sin(1.84*t),y+.0011*math.sin(t*1.125),z,blur)
                else:current.write(reader.read())
                pr['black']=ease(t/.83)*(1.-ease((t-106.36)/1.58))
                pr['shade']=1.-.765*ease((t-100.25)/2.75)
                pr['transition']=ease((t-start)/fade) if fade else 1.
                pr['clockTime']=t
                opacity=0;kindid=0
                for onset,off,text,kind in words:
                    if onset<=t<off and kind!='baked':
                        if text!=prevlabel:
                            label.write(text_layer(text,kind).tobytes());prevlabel=text
                        kindid=1 if kind=='normal' else 2
                        ramp=.173 if kind=='normal' else .578
                        opacity=ease((t-onset)/ramp)*ease((off-t)/ramp)
                        break
                pr['opacity']=opacity;pr['caption']=kindid
                quad.render(vertices=3)
                last=target.read(components=3,alignment=1)
                stream.stdin.write(last)
            if not code:reader.close()
            if i%4==0:print(source,stop,flush=True)
        stream.stdin.close()
        if stream.wait():raise RuntimeError('video encode failed')
    tmp.replace(out)
    print(out,round(out.stat().st_size/1e6,2),'MB')
if __name__=='__main__':
    export()
    with exclusive(ROOT/'studio/.worker.lock'):
        hw=inventory();assert hw['ram_free_mib']>10100 and hw['gpu']['free_mib']>2910 and hw['workspace']['free_mib']>21000 and hw['system_disk']['free_mib']>8750
        run()
