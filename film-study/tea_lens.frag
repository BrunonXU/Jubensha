#version 330 core
in vec2 uv;
uniform sampler2D scene,words;
uniform vec3 rim;
uniform float t;
uniform vec2 line;
out vec4 outColor;
float hash(vec2 p){
 vec3 b=fract(p.xyx*vec3(.1041,.11369,.13787));b+=dot(b,b.yzx+19.19);return fract((b.x+b.y)*b.z);
}
float noise(vec2 q){
 vec2 i=floor(q),f=fract(q);f=f*f*(3.-2.*f);
 return mix(mix(hash(i),hash(i+vec2(1.,0)),f.x),mix(hash(i+vec2(0,1.)),hash(i+vec2(1)),f.x),f.y);
}
float vapour(vec2 q){
  q=vec2(q.x,-q.y*.5625)/rim.z;
  if(q.y<0.||q.y>.92||abs(q.x)>.84)return 0.;
  vec2 w=q+vec2(.082*sin(t*2.33-q.y*5.),-t*.34);
  w.x+=.215*(noise(w*vec2(4.,3.))-.5)+.045*sin(w.y*13.+t*1.44);
  float veil=noise(w*vec2(13.,3.))*.67+noise(w*vec2(26.,6.))*.33;
  float base=(1.-smoothstep(.09,.47,abs(w.x)))*smoothstep(.0,.14,q.y)*(1.-smoothstep(.21,.91,q.y));
  return .091*base*smoothstep(.23,.76,veil);
}
void main(){
 vec2 v=uv;
 vec3 c=texture(scene,v).rgb;
 float extra=1.-smoothstep(.3,.62,length(uv-.5));
 float w=.075+.039*(1.-extra);
 vec2 d=vec2(.00055,.00098);
 c=c*(1.-4.*w)+w*(texture(scene,v+vec2(d.x,0)).rgb+texture(scene,v-vec2(d.x,0)).rgb+texture(scene,v+vec2(0,d.y)).rgb+texture(scene,v-vec2(0,d.y)).rgb);
 float steam=vapour(v-rim.xy);
 c+=steam*vec3(.88,.914,.903);
 c=(c-.13)*1.038+.132;
 c*=.946+.049*extra;
 c=mix(c,vec3(dot(c,vec3(.25,.62,.13))),.055);
 c+=.022*(hash(gl_FragCoord.xy+t*67.)+hash(gl_FragCoord.xy+t*95.)-1.);
 vec2 cc=(uv-vec2(.5,.894))*vec2(1600./805.,900./112.)+.5;
 if(line.x>0. && cc.x>0. && cc.y>0. && cc.x<1. && cc.y<1.){
   vec2 g=vec2(cc.x,(cc.y+line.y)*.5);
   vec2 alpha=texture(words,g).rg;
   c=mix(c,vec3(.065,.058,.046),alpha.g*line.x*.82);
   c=mix(c,vec3(.969,.952,.87),alpha.r*line.x);
 }
 outColor=vec4(c,1);
}
