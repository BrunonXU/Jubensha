
in vec3 P,N,L,H;
flat in float kind,tone,seed;
out vec4 result;
uniform sampler2D mirrorTex,through;
uniform float mirror;
float fixedNoise(vec2 x){return textureLod(grainTex,(x+.5)/512.,0.).r;}
float boards(vec2 u){
  float bend=n2(u*vec2(.95,3.)+seed)*.039+n2(u*vec2(3.4,14.4))*.007;
  vec2 st=vec2(u.x,u.y+bend);
  float m=n2(st*vec2(1.83,38.2)+seed);
  float g=tr(st*vec2(3.71,357.38)+seed);
  float cut=tr(st*vec2(16.35,908.45)-seed);
  float scratch=pow(max(0.,tr(st*vec2(25.,536.)+5.)),6.);
  float line=(.5+.5*sin(st.y*236.+m*4.))*(1.-smoothstep(.0025,.011,fwidth(st.y)));
  return .464+.28*m+.28*g+.19*cut+.086*line+.25*scratch;
}
vec3 fleck(vec2 at,float seed){
  vec2 cell=floor(at);float j=hsh(cell+seed);
  vec2 p=fract(at)-.5;
  p+=.718*(vec2(j,hsh(cell+2.13))-.5);
  float s=.021+.101*hsh(cell+14.);
  float q=length(p/vec2(1.,1.3));
  float cover=1.-smoothstep(s*.69,s+.012,q);
  return vec3(p*cover/(s+.07),cover*smoothstep(.25,.79,j));
}
vec3 rainGlass(vec2 a){
  vec3 g1=fleck(a*29.4,2.);
  vec3 g2=fleck(a*52.2+8.,.2);
  vec2 st=a*vec2(10.,2.);
  float seed=hsh(vec2(floor(st.x),19.));
  st.y+=tm*(.14+.23*seed)+seed*39.;
  vec2 id=floor(st);
  vec2 q=fract(st)-.5;
  q.y+=.17;
  q.x+=.74*(hsh(id)-.5)+.036*sin(a.y*27.+seed*72.);
  float d=length(q*vec2(1.,3.8));
  float r=.045;
  float k=1.-smoothstep(.026,.057,d);
  float tail=smoothstep(.006,.066,q.y)*(1.-smoothstep(.08,.59,q.y))*(1.-smoothstep(.002,.021,abs(q.x)));
  return g1*.56+g2*.32+vec3(q.x*k*10.+q.x*tail*24.,q.y*k*56.,k+.22*tail);
}
void main(){
  if(mirror<0. && (kind==2.||P.z<.001))discard;
  vec2 uv=gl_FragCoord.xy/res;
  vec3 ray=normalize(P-eye);
  vec3 n=faceforward(N,ray,N);
  float dep=dot(P-eye,fw), dist=length(P-eye);
  vec3 side=H-abs(L)+abs(N)*100.;
  float edge=min(side.x,min(side.y,side.z));
  float chamfer=1.-smoothstep(.00015,.0024+min(.003,dist*.00042),edge);
  float grainAxis=H.z>max(H.y,H.x)?2.:(H.x>H.y?0.:1.);
  vec2 coord=grainAxis>1.5?vec2(L.z,L.x+L.y):(grainAxis>.5?vec2(L.y,L.x+L.z):vec2(L.x,L.y+L.z));
  coord+=seed*.375;
  float fog=1.-exp(-max(0.,dist-.5)*.020);
  vec3 haze=vec3(.106,.176,.217);
  float toWindow=P.x+1.245;
  float endD=12.02-P.y;
  float cold=exp(-max(0.,toWindow)*.795);
  float jamb=smoothstep(0.,.18,abs(fract((P.y-.43)/2.22+.5)-.5));
  float left=(.59+.41*jamb)*(.6+.4*smoothstep(0.,.78,endD));
  float soft=smoothstep(0.,.45,length(P.yz-vec2(8.69,.35)));
  float op=slip/.93;
  float sun=sat((P.y-8.24+.27*toWindow)/(.018+.24*max(.0,toWindow)))*
     sat((8.24+slip-P.y+.34*toWindow)/(.016+.37*max(0.,toWindow)))*smoothstep(0.,.24,op);
  sun*=sat(1.-.33*max(0.,toWindow));
  float shine=dot(n,normalize(vec3(-.79,.16,.6)));
  // Light crossing the real window plane, broken by the ribs, outer hedge and upper sash.
  float paneY=P.y+.47*toWindow;
  float paneZ=P.z+.62*toWindow;
  float diffuseWidth=.012+.052*max(.02,toWindow);
  float screen=smoothstep(.025,.115+diffuseWidth,abs(fract((paneY-.43)/1.11+.5)-.5));
  float grill=.57+.43*smoothstep(.02,.34,abs(fract((paneY-.43)/.2775+.5)-.5));
  float bars=.58+.42*smoothstep(.023,.27,abs(fract((paneZ-.292)/.3125+.5)-.5));
  float source=smoothstep(.21,.5,paneZ)*(1.-smoothstep(1.86,2.36,paneZ));
  float branches=fb(vec2(paneY,paneZ)*1.96+vec2(tm*.018,.0));
  float shafts=screen*grill*bars*source*smoothstep(.19,.67,branches);
  shafts*=.91-.52*smoothstep(6.8,7.2,paneY)*(1.-smoothstep(10.28,10.62,paneY));
  float v=1.-abs(dot(n,ray));
  vec3 c=vec3(0.);
  if(kind==4.||kind==9.){
    vec2 g=P.yz-vec2(P.y-L.y,P.z-L.z);
    vec3 drop=rainGlass(g+seed);
    float frosted=kind==9.?1.:0.;
    float fm=fb((g+seed*.61)*6.6);
    vec2 wrink=vec2(tr(g*157.+5.2),tr(g*183.2))-.5;
    vec2 st=uv+drop.xy*.016+wrink*(.0017+.015*frosted)*(min(1.,2.1/dist));
    float fuzz=1.2+.65*fm+frosted*1.68+.78*smoothstep(.51,.91,v);
    vec3 outlight=textureLod(through,clamp(st,.001,.999),fuzz).rgb;
    float alpha=.114+.17*fm+.368*frosted;
    c=mix(outlight*vec3(.815,.911,1.),vec3(.182,.315,.401)*(.78+.36*fm),alpha);
    c*=mix(1.12,.59,frosted);
    float dirt=smoothstep(0.,.038,edge);
    c*=.68+.32*dirt;
    c*=.934+.091*tr(g*469.);
    c+=moon*(drop.y*.205+drop.z*.147+drop.x*.041)*(1.-frosted*.43);
    c=mix(c,vec3(.075,.116,.156),.31*v*v*v);
    c*=.8+.24*smoothstep(.24,1.84,P.z);
  }else if(kind==2.){
    float g=boards(coord);
    vec2 p=P.xy;
    float wear=fb(p*vec2(2.3,1.07));
    float veins=tr(coord*vec2(3.3,96.));
    float shade=(.85+.14*left)*(.55+.45*smoothstep(0.,.27,min(1.22-abs(P.x),endD)));
    float sep=abs(fract((P.x+1.235)/.1765)-.5);
    float groove=1.-smoothstep(.43,.497,sep);
    vec2 d=vec2(tr(p*vec2(133.,6.5)),tr(p*vec2(151.,9.4)))-.5;
    float damp=(.22+.78*smoothstep(.26,.7,wear));
    vec2 st=uv+vec2(.0024,.0096)*(d+vec2(veins-.5,(g-.96)*.64))*(1.2-.63*damp)+vec2(0.,(tone-1.)*.006);
    vec3 refl=textureLod(mirrorTex,clamp(st,.002,.998),1.16+.67*(1.-damp)).rgb;
    vec3 diffuse=vec3(.092,.096,.107)*(.39+.43*cold*left)*g*tone;
    vec2 foot=vec2((P.y-8.61)*1.03,(P.x+1.24)*.68);
    float dampZone=exp(-dot(foot,foot)*1.71);
    float boardFalloff=smoothstep(0.,.1,min(1.23-abs(P.x),endD));
    float lower=exp(-max(endD,0.)*1.22)*fall((P.x-.036)*1.81);
    float nearReveal=exp(-max(0.,endD)*.93)*fall((P.x-.777)*2.53);
    float blue=smoothstep(0.,.36,1.-v);
    c=diffuse*shade+moon*sun*(.141+.114*wear)*g;
    c+=moon*shafts*(.078+.057*wear)*g*(1.-.18*toWindow)*shade;
    c+=refl*vec3(.91,.91,.944)*(.229+.565*pow(v,1.48))*(.67+.36*damp+.13*veins+.24*dampZone);
    c+=lamp*lantern*(.466*lower+.091*nearReveal)*(.58+.63*veins);
    c+=lamp*.078*lantern*exp(-.64*max(endD,0.))*fall((P.x-.125)*2.64)*g;
    c*=.67+.33*groove;
    c+=moon*chamfer*.024*cold;
    c*=.74+.26*boardFalloff;
  }else if(kind==6. || kind==11.){
    float hot=kind==6.?1.58:.88;
    c=lamp*lantern*hot*tone*(.9+.18*sin(P.x*5.+.3*tm));
  }else{
    float base=boards(coord);
    vec2 uvw=P.xy+vec2(.343,1.)*P.z;
    float flakes=fb(uvw*3.);
    float small=tr(uvw*356.);
    float light=.036+.063*(.35+.67*max(shine,0.))+.118*cold*left*(.17+.89*max(shine,0.));
    light*=.5+.53*smoothstep(.024,.55,P.z);
    light*=.65+.35*smoothstep(.035,.6,2.59-P.z);
    light+=.059*max(0.,-n.x)*(1.-cold)*(.3+.7*jamb);
    light+=.117*sun*(.29+.71*max(0.,shine));
    light+=.054*op*fall((P.y-(8.39+slip))/.66)*sat(1.-toWindow*.37);
    float mat=kind==1.?.82:1.;
    if(kind==8.)mat=.297;
    if(kind==7.)mat=.65;
    if(kind==5.)mat=1.63;
    if(kind==3.||kind==10.){
      base=.632+.461*flakes+.181*small;
      mat=kind==10.?1.24:1.52;
    }
    vec3 tint=vec3(1.15,.991,.795);
    if(kind==3.||kind==10.)tint=vec3(1.,.99,.919);
    if(kind==5.)tint=vec3(1.47,1.21,.743);
    if(kind==7.)tint=vec3(.809,.96,1.02);
    // The interior keeps neutral umber in the shadow, deep blue along grazing edges.
    float weather=.61+.35*flakes+.135*small;
    float baseAO=smoothstep(0.,.112,P.z);
    float filmLight=(light+.131*shafts*max(.12,shine))*base*mat*tone*weather;
    c=tint*mix(vec3(.717,.842,.948),moon,.77)*filmLight;
    float gleam=pow(sat(dot(reflect(ray,n),normalize(vec3(-.76,.09,.48)))),6.);
    c+=moon*(.045*gleam+.034*pow(v,4.))*base*mat*weather;
    if(kind==5.)c+=vec3(.14,.135,.115)*(.51+.42*small)*(.63+.78*gleam)*tone;
    c+=moon*(.064+gleam*.094)*chamfer*(.2+.74*max(shine,0.)+.19*v)*weather;
    float warm=exp(-abs(P.y-12.014)*3.7)*(
        .335*exp(-P.z*9.34)*fall(P.x*.976)+
        .141*exp(-abs(P.x-.778)*12.)*(1.-.36*P.z)+
        .032*exp(-P.z*1.7)*fall(P.x));
    c+=lamp*max(.0,warm)*lantern*(.68+.68*base);
    c+=moon*.055*exp(-abs(12.-P.y)*4.)*base*tone*mat*sat(1.-P.x*.72);
    if(abs(P.x+1.18)<.17)c+=moon*.023*(.51+.86*v)*base;
    c*=.82+.18*baseAO;
  }
  c=mix(c,haze,fog);
  result=vec4(c,dep);
}
