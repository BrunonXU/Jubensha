"""Realtime film export. Python 3.12 + numpy + moderngl + FFmpeg. Use --proof for stills."""
import sys,subprocess,shutil,time
if __name__ == '__main__' and '--proof' not in sys.argv and '--approved-film' not in sys.argv:
    sys.exit('未启动渲染。使用 studio.cmd preview 查看单帧。整片需取得本次确认。')
from stage import *
TMP=DIR.parent/'output'/'film';TMP.mkdir(exist_ok=True,parents=True)
sys.path.insert(0,str(TMP/'renderlibs'))
import moderngl as m
gl=m.create_standalone_context(require=330)
WIDTH,HEIGHT=1600,900
resolution=(WIDTH,HEIGHT)
vs="""#version 330
in vec3 point, norm;
in vec4 mat;
in float layer;
uniform vec3 eye,right,up,forward;
uniform float focal,angle,shut,mirror;
out vec3 w,N;
out vec4 color;
void main(){
  w=point;N=norm;color=mat;
  if(layer==1.) {
    mat2 rot=mat2(cos(angle),sin(angle),-sin(angle),cos(angle));
    w.yz=rot*(w.yz-vec2(0,3.28))+vec2(0,3.28);N.yz=rot*N.yz;
  }
  if(layer==2.)w.x+=shut;
  if(layer==3.)w.x-=shut;
  vec3 v=w-eye;
  float d=dot(v,forward);
  gl_Position=vec4(dot(v,right)*focal,dot(v,up)*focal*1.7777778,d*1.001-.06003,d);
  if(mirror<0. && mat.a<0.)gl_Position=vec4(-4.);
}
"""
common="""
float hash(vec2 p){
    vec3 p3=fract(p.xyx*vec3(.1031,.1030,.0973));p3+=dot(p3,p3.yzx+33.33);
    return fract((p3.x+p3.y)*p3.z);
}
float noise(vec2 p){
    vec2 a=floor(p),d=fract(p);d=d*d*(3.-2.*d);
    return mix(mix(hash(a),hash(a+vec2(1,0)),d.x),mix(hash(a+vec2(0,1)),hash(a+1.),d.x),d.y);
}
vec3 fog=vec3(.046,.110,.159);
vec3 gold=vec3(1.,.32,.077);
float sat(float f){return clamp(f,0.,1.);}
uniform float t,shut;
uniform vec3 eye,forward;
uniform vec2 res;
"""
fs="""#version 330
in vec3 w,N;
in vec4 color;
uniform sampler2D reflection;
uniform float angle;
out vec4 result;
"""+common+"""
float closed;
vec3 n,rd;
vec3 light(vec3 p,float intensity,vec3 base){
    vec3 r=p-w;
    float d2=dot(r,r);
    vec3 l=normalize(r);float diff=max(.04,dot(n,l));
    float spec=pow(max(0.,dot(reflect(rd,n),l)),35.);
    return (base*diff+vec3(.45)*spec)*gold*intensity/(.18+d2);
}
vec2 drip(vec2 p){
    vec2 a=floor(p),q=fract(p)-.5;
    float h=hash(a);float time=fract(t*1.63+h);
    q+=.44*(vec2(h,hash(a+1.))-.5);float d=length(q);
    return .6*(1.-time)*normalize(q)*sin(d*124.-time*35.)*(1.-smoothstep(0.,.088,abs(d-time*.273)))*step(.28,h);
}
void main(){
    rd=normalize(w-eye);
    n=faceforward(normalize(N),rd,normalize(N));
    closed=1.-shut/.535;
    vec3 c=color.rgb;
    vec2 uv=gl_FragCoord.xy/res;
    float d=distance(w,eye);
    float dep=dot(w-eye,forward);
    float grain=noise(w.xy*vec2(4.,130.)+noise(w.xy*27.)+w.z*87.);
    float patina=noise(w.xy*89.+w.z*32.);
    c*=.79+.36*grain+.12*patina;
    if(color.a<0.){
        vec2 p=w.xy;
        vec2 waves=drip(p*2.6)+drip(p*2.26+vec2(8.));
        vec2 pp=p*vec2(7,67)+vec2(t*.8,t);
        vec2 rough=vec2(noise(pp),noise(pp*.75+7.))-.5;
        vec2 offset=(rough*.032+waves*.026)*vec2(.43,1.)*clamp(3.7/d,.22,1.7);
        vec3 refl=texture(reflection,clamp(uv+offset,.001,.999)).rgb;
        c=refl*(.23+.47*pow(1.-abs(rd.z),2.))+.006;
        c+=vec3(.13,.2,.26)*pow(length(waves),3.)+.012*rough.x;
    }else{
        vec3 lightDir=normalize(vec3(-.42,.61,.66));
        vec3 base=c;
        vec3 sky=vec3(.28,.56,.93)*(.17+max(0.,dot(n,lightDir))*.98);
        c=base*(sky+.025)+vec3(.11,.21,.32)*pow(max(0.,dot(reflect(rd,n),lightDir)),21.);
        c+=light(vec3(-2.67,1.52,2.07),3.2,base);
        c+=light(vec3(3.71,2.78,1.92),2.9,base);
        c+=light(vec3(-.03,5.65,2.23),1.5,base);
        c+=light(vec3(-5.21,4.63,1.54),1.5,base);
        c+=light(vec3(-2.2,6.1,1.4),closed*3.,base);
        c+=light(vec3(.58,-.69,1.82),1.23,base)*exp(-dot(w.xy-vec2(.7,0),w.xy-vec2(.7,0))*.38);
        if(color.r>.90&&color.g<.025)c=0.52*c+color.rgb*(.114+.22*abs(n.z));
        if(color.a>0.)c=color.rgb*color.a*(color.a==2.4?.6:1.);
        vec2 shadow=(w.xy-vec2(.97,-.027+sin(angle)*2.782))*vec2(5.85,12.);
        if(abs(color.g-.123)<.0001&&w.z<.51&&w.y<1.)c*=1.-.71*exp(-dot(shadow,shadow));
    }
    float mist=1.-exp(-.063*max(d-1.3,0.)*(.75+.54*noise(w.xy*.46+t*.07)));
    c=mix(c,fog*(.75+.33*noise(w.xz*.2)),mist);
    result=vec4(c,dep);
}
"""
from post.finish import shaders
screen, depth, film=shaders(common)
def batch():
    data=[]
    for (name,g,c),(v,f) in SCENE.items():
        pts=V(v)
        tri=pts[np.array([(face[0],face[i],face[i+1]) for face in f for i in range(1,len(face)-1)])]
        normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        normal/=np.maximum(np.linalg.norm(normal,axis=1)[:,None],1e-10)
        data.append(np.hstack([tri.reshape((-1,3)),normal.repeat(3,0),np.tile((*c,g),(len(tri)*3,1))]))
    return np.vstack(data).astype('f4')
prog=gl.program(vertex_shader=vs,fragment_shader=fs)
scene=gl.vertex_array(prog,[(gl.buffer(batch()),"3f 3f 4f 1f","point","norm","mat","layer")])
def post(shader):
    p=gl.program(vertex_shader=screen,fragment_shader=shader)
    return p,gl.vertex_array(p,[])
blur,blur_pass=post(depth);final,final_pass=post(film)
def target(z=False,dtype='f2'):
    tex=gl.texture(resolution,4,dtype=dtype);tex.repeat_x=tex.repeat_y=False
    return tex,gl.framebuffer([tex],gl.depth_renderbuffer(resolution) if z else None)
refl,rf=target(True);base,bf=target(True);lens,lf=target();out,of=target(dtype='f1')
def uniform(p,**kwargs):
    for k,v in kwargs.items():
        if k in p:p[k].value=tuple(v) if isinstance(v,np.ndarray) else v
def frame(index):
    t=index/24
    p,look,f,d,a=camera(t);forward=look-p;forward/=np.linalg.norm(forward)
    right=np.cross(forward,[0,0,1]);right/=np.linalg.norm(right)
    up=np.cross(right,forward)
    def setup(prog,s=1):
        m=V((1,1,s))
        uniform(prog,t=t,res=resolution,eye=p*m,right=right*m,up=up*m,forward=forward*m,mirror=float(s),focal=f/18,angle=angle(t),shut=closure(t))
    gl.enable(m.DEPTH_TEST)
    for fb,s in [(rf,-1),(bf,1)]:
        fb.use();fb.clear(.046,.11,.159,99);setup(prog,s)
        if s<0:base.use(0)
        else:refl.use(0)
        scene.render()
    gl.disable(m.DEPTH_TEST)
    lf.use();base.use(0)
    uniform(blur,res=resolution,focus=float(d),ap=a*.5*f/36*WIDTH)
    blur_pass.render(vertices=3);lens.build_mipmaps()
    of.use();lens.use(0);setup(final);final_pass.render(vertices=3)
    return of.read(components=3,alignment=1)
if __name__=='__main__':
    if '--proof' in sys.argv:
        from PIL import Image
        for idx in [51,124,210,271,339]:
            img=Image.frombytes('RGB',resolution,frame(idx)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            img.resize((960,540)).save(TMP/f'frame{idx}.jpg',quality=94)
    else:
        ff=shutil.which('ffmpeg') or next((DIR.parent/'output/tools/imageio_ffmpeg/binaries').glob('ffmpeg*.exe'))
        movie=subprocess.Popen([str(ff),'-loglevel','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s',f'{WIDTH}x{HEIGHT}','-r','24','-i','-','-vf','vflip,scale=1280:720:flags=lanczos:out_color_matrix=bt709','-c:v','libx264','-threads','8','-preset','fast','-crf','16','-pix_fmt','yuv420p','-colorspace','bt709','-movflags','+faststart',str(DIR/f'rain-review-{time.time_ns()}.mp4')],stdin=subprocess.PIPE)
        for idx in range(384):
            pixels=frame(idx)
            if idx%96==95:
                previous=np.frombuffer(pixels,dtype='uint8').astype('float32')
            elif idx>=96 and idx%96<9:
                f=(idx%96+1)/10
                f=f*f*(3.-2.*f)
                pixels=(previous*(1-f)+np.frombuffer(pixels,dtype='uint8').astype('float32')*f).astype('uint8').tobytes()
            movie.stdin.write(pixels)
            if idx%48==0:print(idx,flush=True)
        movie.stdin.close();sys.exit(movie.wait())
