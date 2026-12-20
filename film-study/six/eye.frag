#version 330
in vec2 uv;
uniform sampler2D take,words;
uniform float t,fade;
out vec4 pixel;
float hash(vec2 p){ vec3 a=fract(p.xyx*vec3(.1061,.1833,.1331));a+=dot(a,a.yxz+31.41);return fract((a.x+a.y)*a.z);}
void main(){
 vec4 raw=textureLod(take,uv,0.);
 float focus=raw.a;
 float opening=1.-smoothstep(.17,1.61,t);
 float depth=max(.0,focus*3.77-.08);
 if(t>11.24 && t<16.89)depth*=.44;
 float blur=max(opening*3.8,depth);
 vec3 c=textureLod(take,uv,blur).rgb;
 vec3 bloom=textureLod(take,uv,3.6).rgb;
 float grain=(hash(gl_FragCoord.xy+t*82.)+hash(gl_FragCoord.xy+t*77.24)-1.);
 c=mix(c,bloom,.077)+.11*max(vec3(0.),bloom-.288);
 vec2 q=uv-.5;
 float iris=length(q*vec2(1.,.79));
 c*=1.-.415*smoothstep(.26,.685,iris);
 c=pow(max(c,vec3(0)),vec3(.984,.944,.907));
 c=c*vec3(.933,.926,.936)+vec3(.006,.009,.012);
 c=mix(c,vec3(dot(c,vec3(.241,.611,.148))),.086);
 c+=.03*grain;
 float eye=smoothstep(.12,1.36,t)*.78;
 float v=abs(q.y+q.x*q.x*.062)+.83*q.x*q.x;
 if(t<1.5)c*=1.-smoothstep(eye-.082,eye+.081,v);
 float shut=(smoothstep(7.62,7.75,t)*(1.-smoothstep(7.75,7.92,t)));
 c*=1.-.88*shut;
 if(fade>.0){
    c*=1.-.213*fade*smoothstep(.71,.97,uv.y);
    vec4 txt=texture(words,uv);c=mix(c,txt.rgb,txt.a*fade);
 }
 pixel=vec4(c*smoothstep(.03,.53,t)*(1.-smoothstep(19.38,19.99,t)),1.);
}
