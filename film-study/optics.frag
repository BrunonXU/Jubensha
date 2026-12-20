#version 330 core
in vec2 uv;
out vec4 film;
uniform sampler2D yard,entrance;
uniform vec2 size;
uniform float ct,dNear,dFar,slide,move;
float hash(vec2 p){
 vec3 b=fract(p.xyx*vec3(.1041,.11369,.13787));
 b+=dot(b,b.yzx+19.19);
 return fract((b.x+b.y)*b.z);
}
float field(vec2 p,float q,float f){
 // Fine sparse rain at different distances, with a shutter-length streak.
 p.x+=slide*q-.032*p.y;
 p*=vec2(28.,4.2)*f;
 float lane=floor(p.x);
 p.y-=ct*(6.5+hash(vec2(lane,.3))*2.7);
 vec2 cell=floor(p);
 float h=hash(cell);
 float c=hash(cell+vec2(.34,10.5));
 vec2 r=fract(p)-vec2(.2+c*.6,.17+.66*hash(cell+8.87));
 float fall=(1.-smoothstep(.001,.021*f,abs(r.x)))*(1.-smoothstep(.04,.113,abs(r.y)));
 return fall*max(0.,h-.49)*2.;
}
vec4 lens(sampler2D src,float diameter,vec2 xy){
 float lod=log2(max(1.,diameter*.39));
 if(diameter<.6 && abs(xy.x)<.5) return textureLod(src,uv,0.);
 vec4 c=vec4(0.);
 vec2 v=vec2(1.,0.);
 for(int i=0;i<16;++i){
   float u=(float(i)+.5)/16.;
   vec2 dir=v*sqrt(u)*.414*diameter;
   float z=fract(float(i)*.4375)-.5;
   c+=textureLod(src,uv+(dir+xy*z)/size,lod);
   v=mat2(-.737369,.67549,-.67549,-.737369)*v;
 }
 return c/16.;
}
void main(){
 vec3 bg=lens(yard,dFar,vec2(.11*move,0.)).rgb;
 vec4 fg=lens(entrance,dNear,vec2(move,0.));
 float mist=field(uv,.18,1.05)*.076+field(uv,.29,.69)*.058+field(uv,.146,1.46)*.095;
 bg+=vec3(.93,.961,1.)*mist*(1.-smoothstep(.68,1.,uv.y))*(1.-smoothstep(.2,17.,dFar))*(.99-.2*smoothstep(8.,14.,ct));
 vec3 color=fg.rgb+(1.-fg.a)*bg;
 float e=length((uv-.5)*vec2(1.,.65));
 color*=1.-.049*e*e;
 // Black level and the very small amount of breathing apparent in a negative transfer.
 color=(color-.10)*1.025+.098;
 float grain=(hash(gl_FragCoord.xy+ct*91.13)+hash(gl_FragCoord.xy+ct*72.11)-1.);
 color+=.023*grain;
 film=vec4(color,1.);
}
