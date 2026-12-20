#version 330 core
in vec2 st;
in vec3 p,n,world;
flat in int id;
uniform sampler2D back, gate;
uniform vec2 ground,mirror;
uniform float now;
out vec4 pixel;
float dotn(vec2 p){
 vec3 b=fract(p.xyx*vec3(.1031,.11369,.13787));
 b+=dot(b,b.yzx+19.19);
 return fract((b.x+b.y)*b.z);
}
float noise(vec2 p){
 vec2 f=fract(p),i=floor(p);f=f*f*(3.-2.*f);
 return mix(mix(dotn(i),dotn(i+vec2(1,0)),f.x),mix(dotn(i+vec2(0,1)),dotn(i+1.),f.x),f.y);
}
float ring(vec2 uv, vec2 c,float clock,float seed){
 float age=fract(clock),r=floor(clock)+seed*37.;
 vec2 center=c+vec2(.125,.028)*vec2(dotn(vec2(r,0))-.5,dotn(vec2(r,1))-.5);
 vec2 q=uv-center;q.y*=2.55;
 float x=length(q)-.024*pow(age,.7);
 return .065*cos(x*1700.)*exp(-x*x*140000.)*smoothstep(.0,.1,age)*(1.-age)*(1.-age);
}
void main(){
 vec3 col=vec3(0);
 if(id==0){
    col=texture(back,st).rgb;
    vec2 here=st-ground;
    here.y+=.17*here.x;
    col*=1.-.162*exp(-dot(here*vec2(14.,52.),here*vec2(14.,52.)));
    // Small rings left by the last drops on the bare ground.
    if(st.x>.41 && st.x<.725 && st.y>.69 && st.y<.91){
       vec2 c=vec2(.575,.803);
       float sheen=ring(st,c,now*.83,.3)+ring(st,c,now*1.18,.83)+ring(st,c,now*.57,.2)+ring(st,c,now*.91,5.);
       vec2 l=st-mirror;
       l.x+=.004*(noise(st*vec2(240.,410.))-.5);
       l.y+=.015*(noise(st*vec2(54.,720.))-.5)-l.x*.055;
       float echo=(1.-smoothstep(.045,.069,abs(l.x)))*(1.-smoothstep(.0,.017,abs(l.y)));
       col+=sheen;
       col*=1.-echo*.105;
    }
    float sky=noise(st*vec2(2.2,4.1)+vec2(now*.07,0.));
    col*=.984+.037*sky;
 }else if(id==1){
    col=texture(gate,st).rgb;
    float sky=noise(st*vec2(2.,2.75)+vec2(now*.052,0.));
    col*=vec3(.828,.816,.784)*(.88+.135*st.x+.083*sky);
    col*=1.-.17*smoothstep(.984,1.,st.x);
    col+=.014*exp(-abs(st.x-.994)*550.);
 }else{
    vec3 N=normalize(n);
    float brightness=.45+.5*dot(N,normalize(vec3(-.36,-.25,1.)));
    // Cloudy sky, brown soil and the dark interior on the opposite side.
    if(id==2){
       vec2 basis=vec2(dot(p.xy,vec2(.855,-.519)),dot(p.xy,vec2(.519,.855)));
       float level=basis.y+p.z*1.28;
       vec2 grain=vec2(basis.x*6.2,(level+.005*noise(basis*12.))*380.);
       float fibres=.075*noise(grain)+.053*noise(grain*2.7)+.026*noise(grain*vec2(.3,.17));
       float knots=1.-.38*exp(-110.*pow(abs(basis.x)-.31,2.));
       col=vec3(.258,.208,.164)*(.70+.55*brightness)+vec3(fibres-.086);
       col*=knots;
       col+=vec3(.094,.101,.095)*max(N.z,0.)*(.62+.38*noise(grain*.21));
       col+=.027*pow(max(0.,N.z),6.);
    }else{
       float fleck=noise(p.xz*vec2(561.,477.));
       col=vec3(.243,.203,.151)*(.71+.85*brightness)+.085*(fleck-.42);
       if(id==4)col*=.64;
       if(id==3 && world.z>.78)col*=.87;
    }
    col=mix(col,vec3(.63,.63,.59),.076);
 }
 pixel=vec4(col,1);
}
