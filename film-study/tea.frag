#version 330 core
in vec2 st;in vec3 p,n,world;flat in int id;
uniform sampler2D room,give,take;
uniform float t;
uniform vec3 cup,R,L;
out vec4 outputColor;

float sat(float a){return clamp(a,0.,1.);}
float hash(vec2 p){
  vec3 b=fract(p.xyx*vec3(.1131,.10369,.13787));
  b+=dot(b,b.yzx+19.19);
  return fract((b.x+b.y)*b.z);
}
float noise(vec2 q){
  vec2 i=floor(q),f=fract(q);
  f=f*f*(3.-2.*f);
  return mix(mix(hash(i),hash(i+vec2(1.,0)),f.x),mix(hash(i+vec2(0,1.)),hash(i+1.),f.x),f.y);
}
float drop(vec2 q,float x,float y){
  q/=vec2(x,y);return exp(-dot(q,q));
}
float strip(float a,float b,float c,float th){
  return smoothstep(a-th,a+th,c)*(1.-smoothstep(b-th,b+th,c));
}
vec3 roomshade(){
  vec3 color=texture(room,st).rgb;
  if(st.y<=.5)return color;
  vec2 q=world.xy-cup.xy;
  vec2 l=world.xy-L.xy;
  vec2 r=world.xy-R.xy;
  // Broad skylight, progressively softer with distance from the wood.
  float h=max(0.,cup.z);
  float sh=.21*drop(q-vec2(.009,-.007),.059+h,.062+h)*exp(-19.*h);
  float d=length(q);
  sh+=.39*(1.-smoothstep(.021,.029+h,d))*exp(-170.*h);
  sh+=.13*(1.-smoothstep(.017,.045+h,d))*exp(-36.*h);
  float lh=max(0.,L.z);
  sh+=.28*drop(l+vec2(.10,.042),.124,.052+lh)*exp(-12.*lh);
  sh+=.23*drop(l+vec2(.030,.048),.036,.026+lh)*exp(-36.*lh);
  sh+=.23*drop(l+vec2(.14,.037),.052,.037+lh)*exp(-72.*lh);
  float shadow=drop(l+vec2(.008,.032),.011,.012+lh)
              +drop(l+vec2(.019,.045),.012,.012+lh)
              +drop(l+vec2(.05,.053),.011,.01+lh);
  sh+=.23*shadow*exp(-119.*lh);
  sh+=.23*drop(r-vec2(.094,-.025),.109,.070+R.z)*exp(-13.*R.z);
  color*=1.-.91*min(.74,sh);
  // Soft broken reflections on the rubbed wood.
  float g=noise(world.xy*vec2(223.,1433.));
  float blur=-q.y*.044+.002;
  float reflected=(1.-smoothstep(.022,.042+blur,abs(q.x-.002*(g-.5))))*smoothstep(.021,.054,-q.y);
  color+=vec3(.082,.073,.064)*reflected*exp(-abs(q.y)*11.)*(.46+g)*exp(-19.*h);
  // The ring stays behind where the foot rested.
  float ring=length(world.xy+vec2(.0043,0.))+.00067*(noise(world.xy*230.)-.5);
  float wet=strip(.0216,.0267,ring,.0019)*smoothstep(3.,11.,t)*(.45+.72*noise(world.xy*145.));
  color*=1.-.37*wet;
  color+=vec3(.126,.120,.112)*wet*(1.-smoothstep(.0001,.0012,abs(ring-.0254)))*smoothstep(.34,.7,g);
  return color;
}
vec3 skin(){
  vec4 q=id==2?texture(give,st):texture(take,st);
  if(q.a<.59)discard;
  vec3 col=q.rgb*(id==2 ? vec3(.796,.808,.797):vec3(.913,.904,.885));
  vec3 relative=world-cup;
  float adj=max(0.,length(relative.xy)-.037);
  col*=1.-.224*exp(-132.*adj)*(1.-smoothstep(.064,.096,relative.z));
  col*=.827+.173*smoothstep(.0,.028,world.z);
  col=mix(col,vec3(.43,.404,.36),.046);
  return col;
}
vec3 stoneware(){
   vec3 N=normalize(n);
   vec3 eye=normalize(vec3(0.,-.94,(t>4.285 && t<6.333)?.241:.22)-world);
   float r=length(p.xy);
   float unitA=atan(p.x,-p.y);
   float ax=unitA*.038;
   vec2 co=vec2(ax,p.z);
   float rng=noise(co*1500.);
   float spot=noise(co*695.+.31);
   float mottling=noise(co*106.);
   vec3 cool=vec3(.704,.673,.598);
   float ed=length(p.xy-vec2(.0,-.037));
   float cut=smoothstep(.065,.071,p.z)*(1.-smoothstep(.0066,.0084,ed));
   float nick=.075-.0057*pow(max(0.,1.-ed/.0085),.73);
   cut*=smoothstep(nick-.0025,nick-.0008,p.z);
   vec3 base=cool+vec3(.033*(mottling-.5)+.029*(rng-.5)+.015*(spot-.5));
   float line=strip(.06126,.06402,p.z+.00012*sin(60.*unitA)+.00007*(rng-.5),.00025)*smoothstep(.036,.037,r);
   base=mix(base,vec3(.343,.407,.476)+.044*(mottling-.55),line*.91);
   base=mix(base,vec3(.481,.340,.224)+.067*(spot-.5),cut);
   base-=vec3(.13,.145,.16)*smoothstep(.898,.975,spot);
   float win=dot(N,normalize(vec3(-.7,.14,.73)));
   float wall=dot(N,normalize(vec3(.24,-.74,.46)));
   vec3 light=vec3(.819,.81,.802)+vec3(.275,.272,.259)*max(win,0.)+.092*max(0.,wall);
   float cavity=1.-smoothstep(.0342,.036,r);
   float ao=mix(.71,1.,smoothstep(0.,.017,p.z));
   ao*=1.-.19*cavity;
   vec3 color=base*light*ao;
   vec3 spec=reflect(-eye,N);
   float hl=exp(-pow(abs((spec.x+.86)*11.),2.))*smoothstep(-.04,.38,spec.z+.23);
   float edge=pow(1.-max(0.,dot(eye,N)),3.);
   float soft=pow(max(0.,dot(N,normalize(vec3(-.83,-.45,.85)))),14.);
   float panes=strip(-.976,-.868,spec.x+.022*noise(co*72.),.026)*strip(-.10,.154,spec.z,.031);
   float bar=strip(-.012,.003,p.z-.042,.0014);
   color+=vec3(.098,.104,.109)*hl+vec3(.067,.069,.065)*soft+vec3(.084,.088,.091)*panes*(.48+.48*bar);
   color+=vec3(.18,.17,.15)*smoothstep(.25,1.,N.z)*smoothstep(.067,.074,p.z);
   color+=vec3(.091,.09,.081)*edge*(1.-cut);
   color*=1.-.071*smoothstep(.017,.024,abs(p.x))*(1.-smoothstep(.0,.018,p.z));
   // Finger occlusion follows both wrists separately.
   vec3 from=world-R;
   float go=drop(from.xz-vec2(.023,.033),.017,.019)*exp(-abs(from.y+.033)*27.);
   float go2=drop(from.xz-vec2(.039,.049),.022,.026)*.69;
   float receive=drop(world.xy-L.xy-vec2(-.039,-.047),.05,.042)*exp(-abs(world.z-L.z-.008)*29.);
   color*=1.-min(.43,.37*go+.32*go2+.34*receive);
   if(id==7){
      float age=max(0.,t-2.84);
      float wave=.17*sin(535.*r-26.*age)*exp(-2.34*age)*step(2.84,t);
      wave+=.025*sin(352.*r-14.*t)*exp(-1.34*abs(t-5.38));
      float v=smoothstep(-.012,.006,p.y+.002*wave);
      float reflectWin=strip(-.024,-.007,p.x+.012*wave,.0014)*(.38+.62*v);
      float hot=(.28+.73*v+.96*wave)*(.6+.4*smoothstep(-.017,.035,p.y));
      color=mix(vec3(.244,.124,.042),vec3(.631,.403,.163),hot);
      color+=vec3(.16,.18,.168)*reflectWin;
      color*=1.-.43*smoothstep(.0305,.0335,r);
      color+=vec3(.34,.33,.26)*strip(.0330,.0335,r,.00017)*v;
   }
   return color;
}
void main(){
 vec3 c;
 if(id==0)c=roomshade();else if(id<4)c=skin();else c=stoneware();
 outputColor=vec4(c,1.);
}
