"""Post shaders stay independent from scene preparation and sound."""
def shaders(common):
    screen="""#version 330
out vec2 uv;
void main(){
    vec2 p=vec2(gl_VertexID==1 ? 2. : 0.,gl_VertexID==2 ? 2. : 0.);
    gl_Position=vec4(p*2.-1.,0.,1.);uv=p;
}
"""
    depth="""#version 330
in vec2 uv;out vec4 result;
uniform sampler2D src;
uniform float focus,ap;
"""+common+"""
void main(){
   vec4 source=texture(src,uv);
   float rad=min(23.,abs(1./source.a-1./focus)*ap);
   float wt=1.;
   vec3 sum=source.rgb;
   if(rad>.31){
     vec2 q=vec2(1.,0.);
     for(int i=0;i<76;i++){
        q=mat2(-.737369,.67549,-.67549,-.737369)*q;
        vec4 pix=texture(src,uv+q*sqrt((float(i)+.5)/76.)*rad/res);
        float b=1.+min(3.,pix.r*1.3);
        if(pix.a<source.a-.34&&abs(1./pix.a-1./focus)*ap<rad*.65)b*=.05;
        wt+=b;sum+=pix.rgb*b;
     }
   }
   result=vec4(sum/wt,source.a);
}
"""
    film="""#version 330
in vec2 uv;out vec4 result;
uniform sampler2D src;
uniform vec3 right,up;
uniform float focal;
"""+common+"""
float streak(vec2 st,float id,float speed,float width,float len){
    st.x-=st.y*.114;
    st.x+=id*21.;
    st.y+=t*speed;
    vec2 cell=floor(st);float r=hash(cell);
    vec2 d=fract(st)-.5;
    d.x+=.82*(r-.5);
    d.y+=.41*(hash(cell+8.)-.5);
    return (1.-smoothstep(0.,width,abs(d.x)))*(1.-smoothstep(.02,len,abs(d.y)))*r;
}
vec3 halo(vec3 p,float d,vec3 v,float power){
    vec3 l=p-eye;
    float b=dot(l,v);
    float a=length(l-v*b);
    return gold*power*min(1.,max(0.,d/b))*(exp(-a*2.)*.082+exp(-a*6.)*.45)*smoothstep(0.,.5,b);
}
void main(){
    vec4 v=textureLod(src,uv,0.);
    vec3 c=v.rgb;
    float d=v.a;
    vec3 dir=normalize(forward+((uv.x-.5)*right+(uv.y-.5)*up*.5625)*2./focal);
    c+=halo(vec3(-2.67,1.52,2.07),d,dir,1.);
    c+=halo(vec3(3.71,2.78,1.92),d,dir,1.);
    c+=halo(vec3(-.03,5.65,2.23),d,dir,.81);
    c+=halo(vec3(-5.21,4.63,1.54),d,dir,.64);
    c+=halo(vec3(-2.2,6.3,1.53),d,dir,(1.-shut/.535)*1.97);
    vec3 glow=vec3(0.);
    for(float j=3.;j<9.;j++){
       vec2 q=vec2(.79,.6);
       for(int i=0;i<7;i++){
          glow+=textureLod(src,uv+q*exp2(j-.12)/res,j).rgb;
          q=mat2(.62349,.781831,-.781831,.62349)*q;
       }
    }
    c+=glow*.0095;
    float rain=0.;
    for(int i=0;i<5;i++){
        float id=float(i)+1.;
        vec2 p=uv*vec2(66.+id*32.,5.+id*3.5);
        rain+=streak(p,id,5.+id*.55,.056+id*.012,.215)*smoothstep(0.,id*1.65,d)*.059;
    }
    rain+=streak(uv*vec2(21.,3.),9.,6.6,.094,.33)*.023;
    c+=vec3(.48,.68,.93)*rain;
    c*=.993-.74*dot(uv-.5,uv-.5);
    c=max(c*1.35-.009,0.);
    c=(c*(2.51*c+.03))/(c*(2.43*c+.59)+.14);
    c=pow(max(c,0.),vec3(.47));
    c+=.029*(hash(gl_FragCoord.xy+floor(t*24.))-.5);
    c*=smoothstep(0.,.55,t)*(1.-smoothstep(15.05,16.,t));
    result=vec4(c,1.);
}
"""
    return screen, depth, film
