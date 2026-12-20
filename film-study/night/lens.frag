
in vec2 uv;
uniform sampler2D source;
uniform float focus,aperture;
out vec4 result;
void main(){
 vec2 d=uv-.5;
 vec2 st=uv+d*(.011*dot(d,d)-.006);
 vec4 raw=textureLod(source,st,0.);
 float depth=max(.13,raw.a);
 float coc=clamp(abs(1./depth-1./focus)*aperture,0.,13.);
 vec3 c=mix(raw.rgb,textureLod(source,st,log2(1.+coc)).rgb,smoothstep(.15,1.22,coc));
 vec3 halo=textureLod(source,st,3.3).rgb*.35+textureLod(source,st,4.85).rgb*.32+textureLod(source,st,6.43).rgb*.33;
 c+=.094*halo;
 c+=vec3(.245,.119,.042)*max(halo.r-halo.b*.99,0.);
 c*=1.-.67*dot(d,d);
 c=max(vec3(0.),c*1.231-.010);
 // Soft rolloff of the real door practical, with a small 35 mm grain floor.
 c=vec3(.012,.018,.024)+c/sqrt(1.+c*c);
 float g=hsh(gl_FragCoord.xy+floor(tm*24.+.2)*vec2(19.618,7.339));
 c+=(g-.5)*.016;
 result=vec4(c,1.);
}
