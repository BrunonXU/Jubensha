uniform float tm,slip,lantern;
uniform vec3 eye,rt,up,fw;
uniform vec2 res;
uniform float focal;
uniform sampler2D grainTex;
const vec3 moon=vec3(.664,.857,1.);
const vec3 lamp=vec3(1.,.547,.226);
float sat(float x){return clamp(x,0.,1.);}
float hsh(vec2 x){
 vec3 p=fract(x.xyx*vec3(.1031,.1030,.0973));
 p+=dot(p,p.yzx+33.33);return fract((p.x+p.y)*p.z);
}
float n2(vec2 p){vec2 g=floor(p),f=fract(p); return textureLod(grainTex,(g+f*f*(3.-2.*f)+.5)/512.,0.).r;}
float fb(vec2 p){return n2(p)*.53+n2(p*2.1+13.1)*.26+n2(p*4.49+50.72)*.14+n2(p*9.2)*.07;}
float tr(vec2 p){return texture(grainTex,(p+.5)/512.).g;}
float fall(float x){return exp(-x*x);}
vec2 movingRipple(vec2 p){
 vec2 u=floor(p),v=fract(p)-.5;
 float h=hsh(u-9.),l=fract(.99*tm+h);
 v-=(vec2(h,hsh(u+2.))-.5)*.51;
 float d=length(v);
 return v/(d+.0001)*sin((d-l*.294)*98.)*(1.-smoothstep(.0,.105,abs(d-.29*l)))*(1.-l)*step(.27,h);
}
