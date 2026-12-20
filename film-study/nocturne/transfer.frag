#version 330
uniform sampler2D source,past,caption;
uniform int scene,kind;
uniform mat3 yardUV;
uniform float now,weight,alpha,fade,soft;
in vec2 uv;
out vec4 outp;
float h(vec2 p){
 vec3 a=fract(p.xyx*vec3(.1061,.1833,.1331));a+=dot(a,a.yxz+31.41);
 return fract((a.x+a.y)*a.z);
}
float n(vec2 q){
 vec2 i=floor(q),f=fract(q);f*=f*(3.-2.*f);
 return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1)),f.x),f.y);
}
float b(float x,float lo,float hi,float z){return smoothstep(lo-z,lo+z,x)*(1.-smoothstep(hi-z,hi+z,x));}
float s(float a,float b,float k){return smoothstep(a,b,now)* (1.-smoothstep(b,b+k,now));}
float haze(vec2 xy){
 vec2 q=xy*vec2(18.,11.)+vec2(.12,-.21)*now;
 vec2 id=floor(q);float light=h(id+.75);
 return pow(max(0.,1.-27.*length(fract(q)-vec2(.13+.7*h(id),.13+.7*light))),2.)*light;
}
float rain(vec2 xy,float k){
 vec2 w=xy;
 w.x+=.069*w.y;
 vec2 p=w*vec2(52.,7.)*k;
 p.y-=now*(6.98+3.*h(vec2(floor(p.x),k)));
 vec2 l=floor(p);
 vec2 v=fract(p)-vec2(.17+.66*h(l),.5);
 return (.99-smoothstep(.01,.062*k,abs(v.x)))*(1.-smoothstep(.007,.19,abs(v.y)))*smoothstep(.52,.97,h(l+.41));
}
float shafts(vec2 p,float o){
 float a=p.x+.19*p.y+o;
 float x=.5+.5*cos(a*33.);
 return (1.-smoothstep(.33,.4,x))*.68+.32;
}
vec3 fetch(vec2 pos,float lod){
 if(scene==5)return textureLod(source,vec2(.5024,.504)+pos*vec2(.4952,.492),lod).rgb;
 return textureLod(source,pos,lod).rgb;
}
void main(){
 vec2 p=uv;
 float vign=1.-smoothstep(.22,.694,length((p-.5)*vec2(1.,.79)));
 float grain=h(gl_FragCoord.xy+95.2*now)+h(gl_FragCoord.xy-now*35.33)-1.;
 float lens=soft;
 if(scene==5)lens+=2.*(1.-smoothstep(72.23,73.06,now));
 vec3 c=fetch(p,lens);
 float lum=dot(c,vec3(.254,.639,.107));
 float cloud=n(p*vec2(2.8,3.1)+vec2(now*.136,-.01*now));
 vec3 mist=fetch(p,lens+3.3);
 float moving=.49+.29*sin(1.05*now)+.089*sin(.46*now);
 if(scene==1){
   // A swinging practical in the inn and a rain-cooled skylight, each falling off independently.
   c=pow(max(c,vec3(.0)),vec3(1.05,1.,.97));
   c*=vec3(.95,.95,.96);
   if(now<8.5 || now>=100.){
     float lobe=exp(-22.*dot(p-vec2(.54,.55),p-vec2(.54,.55)));
     c+=vec3(.053,.038,.022)*lobe;
     c+=vec3(.092,.085,.068)*haze(p)*lobe;
     c*=.87+.16*cloud;
   }
   if((8.5<=now&&now<12.)||(now>=36.74&&now<44.75)){
     float slant=p.x+.41*p.y;
     float pane=smoothstep(.22,.52,slant+.19*sin(2.2*now));
     float profile=1.-smoothstep(.50,.99,abs(slant-.59-.15*sin(now*1.85)));
     c*=.46+.43*profile+.12*pane;
     c*=.76+.24*shafts(p*.53,.036*sin(.92*now));
     c=mix(c,vec3(lum*.52,lum*.69,lum*.827),.15);
   }
   if(44.75<=now&&now<72.25){
     c*=1.26;
     c+=vec3(.009,.019,.027)+vec3(.024,.034,.043)*cloud;
     c+=vec3(.013,.02,.024)*haze(p);
   }
   if(now>88.&&now<94.625){
     float recede=mix(.16,.7,smoothstep(88.6,94.65,now));
     c*=.56+.49*smoothstep(recede-.16,recede+.15,p.x-.17*p.y+.085);
     c*=vec3(.83,.97,1.03);
   }
   c+=vec3(.009,.015,.019);
 }else if(scene==2){
   c=pow(c,vec3(1.037,.994,.954));c*=vec3(.94,1.,1.01);
 }else{
   vec3 tint=vec3(.52,.754,.901);
   float mem=s(28.52,32.72,4.13)+s(80.46,82.25,4.98);
   float sky=pow(lum,1.33);
   vec3 cool=vec3(sky)*tint;
   vec3 natural=pow(max(vec3(0),c),vec3(1.37));
   if(scene==3){
     float wind=cloud*.23+.85;
     float lantern=exp(-14.*dot((p-vec2(.29,.51))*vec2(1.5,1.),(p-vec2(.29,.51))*vec2(1.5,1.)));
     float window=b(p.y,.19,.57,.02)*b(p.x,.09,.407,.05);
     float plaque=1.-smoothstep(23.,27.3,now);
     float light=lantern*window*(1.-plaque);
     c=(.83*cool+.17*natural)*vec3(.737,.76,.84)*wind;
     c+=vec3(.12,.064,.023)*light*lum*(.67+sin(now)*.31);
     c+=vec3(.153,.091,.058)*plaque*lum*b(p.y,.22,.75,.15);
     // Warm memory is restricted to the old timber, not the dark doorway or the moving seat.
     vec3 proj=yardUV*vec3(p,1.);
     vec2 w=proj.xy/proj.z;
     float base=.579-.033*(w.x-.51);
     float front=b(w.x,.511,.569,.003)*b(w.y,.181,base,.004);
     float siding=b(w.x,.567,.81,.003)*b(w.y,.385-.042*(w.x-.567),base,.004);
     float paint=max(front,siding)*(.40+.52*n(w*vec2(390.,29.))+.17*n(w*vec2(21.,69.)));
     paint*=smoothstep(.16,.275,lum)*(1.-smoothstep(.46,.6,lum));
     vec3 old=natural*vec3(.854,.803,.770)+vec3(.145,-.012,-.019)*paint+.03*vec3(1.,.69,.46);
     c=mix(c,old,mem*.91);
     float f=(rain(p,1.)+.73*rain(p,.645)+.57*rain(p,1.58));
     c+=vec3(.051,.074,.089)*f*(.58+.42*cloud)*(1.-.56*mem)*(1.-.89*plaque);
     if(now>94.625)c*=1.-.37*smoothstep(96.8,99.97,now);
   }else{
     float pod=1.-smoothstep(.09,.465,length((p-vec2(.495+.044*cos(now*.78),.586))*vec2(1.,.73)));
     float room=(.66+.33*pod)*(.84+.135*cloud);
     c=(.54*cool+.47*natural)*room;
     float touch=smoothstep(.275,.43,lum)*pod;
     c+=natural*vec3(.352,.198,.092)*touch;
     float spill=shafts(.71*p,moving*.035);
     c*=.82+.18*spill;
     if(scene==5){
       c*=1.115;
       c+=vec3(.079,.103,.141)*(rain(p,.69)+rain(p,1.43));
       float shutter=1.-smoothstep(72.28,72.94,now);
       c*=1.-.965*(1.-smoothstep(shutter-.084,shutter+.084,p.x));
     }
   }
   // Retain the subtitle glyphs that are already on the tea motion test.
   if(scene==4&&now>59.0&&now<64.14)c=mix(c,vec3(.964,.928,.85),smoothstep(.51,.91,lum)*b(p.y,.866,.922,.003)*b(p.x,.364,.641,.005));
   c+=vec3(.008,.014,.021);
 }
 c+=max(mist-.39,vec3(0))*.089;
 c*=.732+.268*vign;
 c+=grain*.022;
 if(weight<1.)c=mix(texture(past,p).rgb,c,weight);
 if(now>100.2)c*=1.-.711*smoothstep(100.55,103.95,now);
 if(kind==1)c*=1.-.23*alpha*smoothstep(.72,.98,p.y);
 if(kind>0){
    vec4 mask=texture(caption,p);
    c=mix(c,mask.rgb,mask.a*alpha);
 }
 outp=vec4(c*fade,1);
}
