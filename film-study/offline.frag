#version 330 core
uniform sampler2D shot,oldframe,letter;
uniform vec4 lens;
uniform vec4 aperture;
uniform float clockTime,black,transition,shade,opacity;
uniform int code, caption;
in vec2 uv;
out vec4 C;
float hash(vec2 p){
 vec3 b=fract(p.xyx*vec3(.1041,.11369,.13787));b+=dot(b,b.yzx+19.19);
 return fract((b.x+b.y)*b.z);
}
float drizzle(vec2 p,float f){
  p.x+=.037*p.y;
  vec2 cell=p*vec2(27.,4.2)*f;
  cell.y-=clockTime*(5.2+hash(vec2(floor(cell.x),.33))*2.94);
  float v=hash(floor(cell));
  vec2 dist=fract(cell)-(.18+.65*vec2(hash(floor(cell)+.5),hash(floor(cell)+.93)));
  return (1.-smoothstep(.001,.025*f,abs(dist.x)))*(1.-smoothstep(.03,.104,abs(dist.y)))*max(v-.51,0.);
}
void main(){
   vec2 xy=uv;
   vec3 c;
   if(code==0){
       c=texture(shot,xy).rgb;
   }else{
       vec2 pos=lens.xy+(xy-.5)/lens.z;
       vec2 tex=aperture.xy+aperture.zw*pos;
       float r=lens.w;
       c=textureLod(shot,tex,r).rgb;
       float vignette=smoothstep(.24,.74,length((xy-.5)*vec2(1.,.86)));
       c*=1.-.088*vignette;
       c=(c-.21)*1.045+.21;
       if(code==11||code==41||code==34||code==42||code==54||code==24){
         float rain=(drizzle(pos,1.2)+drizzle(pos,.85))*(code==11?.159:.066);
         if(code==42)rain*=.27;
         c+=rain*(1.-smoothstep(.62,1.,xy.y));
       }
       if(code==13 || code==51 || code==52 || code==43){
          c*=.946+.054*smoothstep(-.28,.44,pos.x+.24*pos.y-.18*sin(clockTime*.92));
       }
       c*=.996+.009*sin(clockTime*1.13);
       c+=.025*(hash(gl_FragCoord.xy+clockTime*74.)+hash(gl_FragCoord.xy+clockTime*41.)-1.);
   }
   if(transition<.9999)c=mix(texture(oldframe,uv).rgb,c,transition);
   c*=shade;
   if(caption==1)c*=1.-opacity*.21*smoothstep(.714,.98,uv.y);
   if(caption>0){
      vec4 g=texture(letter,uv);
      c=mix(c,g.rgb,opacity*g.a);
   }
   C=vec4(c*black,1.);
}
