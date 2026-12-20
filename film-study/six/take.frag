#version 330
in vec3 world,N,obj;
in vec4 proj;
in vec2 st;
flat in int k;
uniform int shadow;
uniform vec3 eye,lamp;
uniform float t, beat, focusDist, chairNo;
uniform sampler2D book,form,leaf,seal,windowView,wood,shade;
out vec4 frag;
float sat(float x){return clamp(x,0.,1.);}
float h(vec2 p){
  vec3 a=fract(p.xyx*vec3(.1337,.1754,.1938));
  a+=dot(a,a.yzx+21.72);
  return fract((a.x+a.y)*a.z);
}
float noise(vec2 q){
 vec2 i=floor(q),f=fract(q);
 f=f*f*(3.-2.*f);
 return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1)),f.x),f.y);
}
float box(float x,float a,float b,float r){return smoothstep(a-r,a+r,x)*(1.-smoothstep(b-r,b+r,x));}
float occlusion(){
  vec3 q=.5+.5*proj.xyz/proj.w;
  if(proj.w<.01||q.x<0.||q.x>1.||q.y<0.||q.y>1.)return 1.;
  float lit=0.;
  vec2 d=vec2(1.,0.);
  float m=gl_FragCoord.x;
  for(int i=0;i<14;i++){
    vec2 by=d*sqrt(float(i)+.2)*.00069;
    lit+=smoothstep(-.00014,.00008,texture(shade,q.xy+by).x-q.z+.00027);
    d=mat2(-.737,.676,-.676,-.737)*d;
  }
  return .12+.88*lit/14.;
}
float rain(vec2 pos,float scale){
    vec2 v=pos*vec2(124.,3.4)*scale;
    v.y-=(1.5+2.2*h(vec2(floor(v.x),.67)))*t;
    vec2 i=floor(v);vec2 a=fract(v)-vec2(.18+.64*h(i),.5);
    return (1.-smoothstep(.015,.116,abs(a.x)))*(1.-smoothstep(.04,.26,abs(a.y)))*smoothstep(.45,.93,h(i+2.1));
}
vec3 wetwindow(){
  vec2 p=st;
  float wet=rain(p,1.23)+rain(p,.8)*.68;
  vec2 l=p*vec2(411.,148.);
  float run=pow(noise(vec2(l.x,l.y*.097)),3.);
  vec3 garden=textureLod(windowView,vec2(p.x,p.y*.64+.18),3.).rgb;
  float g=dot(garden,vec3(.24,.64,.12));
  float glare=.54+.36*(1.-p.y)+.16*sin(19.*p.x+t*.18);
  float sky=(.053+.51*g+.26*(1.-p.y)*noise(p*vec2(6.,4.)+.003*t))*glare;
  sky*=.92+run*.21+.17*noise(l);
  sky+=wet*.17;
  vec2 beads=fract(l)-.51;
  sky+=.092*max(0.,1.-length(beads)*5.)*step(.77,h(floor(l)));
  return vec3(.56,.803,.943)*(1.49*sky)+vec3(.019,.019,.017);
}
vec3 lumber(vec3 p,vec3 n,float r){
 vec2 a=(abs(n.z)>.499)?p.xy:p.xz;
 if(abs(n.x)>.5)a=p.yz;
 if(k==0||k==2||k==17||k==7)a=a.yx;
 float deep=noise(a*vec2(1.3,8.)+r);
 float grain=noise(a*vec2(7.1,68.)+deep*1.4);
 float lines=noise(a*vec2(28.4,479.)+grain*3.2);
 vec3 worn=texture(wood,vec2(fract(a.y*.66+deep*.012+.15),.032+.274*fract(a.x*.52+.25))).rgb;
 float tint=.33*deep+.29*grain+.3*lines+worn.x*.69;
 if(k==1 && n.z>.7) {
    float f=abs(fract(.6+6.7*a.y)-.5);
    tint*=.96+.13*h(vec2(floor(.6+a.y*6.7),.51));
    tint*=.52+.48*smoothstep(.002,.009,f);
 }
 return vec3(.434,.29,.177)*(.454+tint*.91);
}
void main(){
 if(shadow==1){frag=vec4(gl_FragCoord.zzz,1);return;}
 vec3 x=world;
 vec3 n=normalize(N);vec3 V=normalize(eye-x);
 if(dot(n,V)<0.)n=-n;
 vec3 D=lamp-x;
 float dl=length(D);vec3 L=D/dl;
 vec3 moon=normalize(vec3(-.75,3.2,2.34)-x);
 float warmfactor=(t>86.&&t<97.)?.135:(t>44.6&&t<74.)?.50:1.;
 float spot=smoothstep(.365,.941,L.z+.075*sin(t*2.27))*smoothstep(-.16,.61,dot(n,L));
 float lit=occlusion();
 float grain=noise(obj.xy*vec2(790.,310.));
 vec3 paper=vec3(.913,.818,.669);
 vec3 alb=lumber(obj,n,.31);
 float gloss=.154;
 if(k==0||k==17)alb*=.57;
 if(k==2||k==7)alb*=.69;
 if(k==5)alb=vec3(.215,.25,.247)*(.45+.95*noise(obj.yz*3.));
 if(k==3) {alb=vec3(.68,.43,.19);gloss=.77;}
 if(k==9||k==18)alb=vec3(.219,.066,.041)*(.51+grain*.6);
 if(k==15) {alb=vec3(.095,.156,.165);gloss=.56;}
 if(k==19)alb=vec3(.51,.09,.039);
 if(k==20)alb=vec3(.55,.105,.056)*(.65+.32*noise(vec2(atan(obj.x,obj.y)*44.,obj.z*14.)));
 if(k==24)alb=vec3(.87,.81,.7)*(.954+.073*noise(obj.xz*711.));
 if(k==25)alb=vec3(.27,.39,.44);
 if(k==26)alb=vec3(.16,.094,.07);
 if(k==28){alb*=.88;gloss=.38;}
 if(k==10||k==11||k==12||k==13||k==27){
    vec3 printTone=vec3(1.);
    if(k==11)printTone=texture(book,st).rgb;
    if(k==12)printTone=texture(form,st).rgb;
    if(k==13){printTone=texture(seal,st).rgb;if(printTone.g>.74)discard;}
    if(k==27)printTone=texture(leaf,st).rgb;
    alb=paper*(.944+.057*grain+.07*noise(obj.xy*57.))*printTone;
    if(k==11||k==27||k==10)alb*=.63+.37*smoothstep(.0,.047,abs(obj.x));
   if(k==12||k==13)alb*=.74+.26*smoothstep(.006,.051,length(vec2(.054,-.108)-obj.xy)+.08*smoothstep(.18,.7,abs(t-41.29)));
   float fall=1.-smoothstep(.06,.298,length(x.xy+vec2(.079*sin(1.62*t),.014)));
   alb*=.56+.25*fall;
    gloss=.022;
 }
 vec3 spec=reflect(-V,n);
 float sun=sat(dot(n,moon)*.77+.22);
 float pattern=.5+.5*smoothstep(.024,.12,abs(fract(x.x*.66+x.y*.31+x.z*.12+.012*sin(1.54*t))-.5));
 float miss=1.-.59*smoothstep(1.58,3.16,length(x.xy));
 vec3 bounce=vec3(.197,.301,.397)*(.37+.87*sun)*pattern*miss;
 vec3 amber=vec3(1.24,.876,.512)*lit*warmfactor*(.086*max(0.,dot(n,L))+.98*spot)/(dl*dl*.745+.79);
 vec3 split=vec3(.29,.5,.68)*sun*pow(1.-max(dot(n,V),0.),2.)*.725;
 float highlight=pow(max(0.,dot(n,normalize(L+V))),23.);
 float specwin=pow(max(0.,dot(n,normalize(moon+V))),31.);
 vec3 col=alb*(bounce+amber+split)+gloss*(vec3(.66,.409,.231)*highlight*lit*warmfactor+vec3(.29,.48,.61)*specwin);
 if(k==1&&n.z>.97){
   float aa=1.;
   if(t<12.01||t>=99.){
     vec2 v=max(abs(x.xy)-vec2(.249,.17),vec2(0));aa*=1.-.52*exp(-length(v)*45.);
   }
   if(t>=87.9&&t<96.){
     float cup=length(x.xy-vec2(.035,0.));
     float ring=length(x.xy-vec2(-.065,-.01))+.00125*noise(x.xy*312.);
     aa*=1.-.78*exp(-cup*cup*505.);
     aa*=1.-.54*box(ring,.022,.028,.0016);
     col+=vec3(.057,.086,.109)*box(ring,.026,.027,.0008)*grain;
   }
   col*=aa;
 }
 if(k==1 && n.z>.8){
    vec3 windowP=x+spec*(3.12-x.y)/max(.013,spec.y);
    float pane=.37+.63*smoothstep(.0,.12,abs(fract(windowP.x/.26)-.5));
    float sheen=smoothstep(.17,.31,spec.y)*box(windowP.z,.62,3.13,.35)*box(windowP.x,-3.1,3.1,.53);
    col+=vec3(.030,.059,.071)*sheen*pane*(grain+.38);
 }

 if(k==36){
     vec3 ink=texture(form,st).rgb;
     col=ink*vec3(.83,.733,.56)*(bounce+.85*amber)*(.9+.065*grain);
     col*=.63+.37*smoothstep(.01,.079,abs(obj.x));
 }
 if(k==29||k==30||k==31||k==32||k==33||k==37){
    vec2 pos=vec2(atan(obj.x,-obj.y)*.103,obj.z);
    float fibers=noise(pos*vec2(1000.,82.));
    float grain2=noise(pos*vec2(332.,311.));
    float age=noise(pos*vec2(52.,94.)+.32*grain2);
    float irregular=.88+grain2*.126+.064*(fibers-.5)+.076*age;
    float rim=pow(1.-max(0.,dot(n,V)),2.);
    vec3 cast=vec3(.781,.709,.59)*irregular;
    vec3 key=normalize(vec3(-.094,.08,1.98)-world);
    vec3 litface=vec3(.123,.173,.203)*(.79+.24*smoothstep(.08,.2,obj.z))+vec3(.68,.501,.302)*(.083+.88*max(dot(n,key),0.))*lit;
    litface+=vec3(.06,.13,.197)*pow(max(0.,dot(n,moon)),2.2);
    litface+=vec3(.148,.267,.358)*rim*.74;
    litface+=vec3(.42,.255,.109)*beat*(.48+max(0.,-n.y)*.64);
    if(k==29){
      // Fine slubs, sewing edges, old ink in the creases, wax on the high points.
      float seam=abs(fract((obj.x*8.12+.5+grain2*.020))-.5);
      float ear=smoothstep(.07,.086,abs(obj.x));
      float relief=.91+.105*noise(obj.xz*571.);
      float edge=1.-smoothstep(.0,.016,seam);
      cast*=relief*(1.-.087*edge);
      cast*=1.-.167*exp(-pow(abs(obj.z-.111)*99.,2.))*smoothstep(.009,.028,abs(obj.x))*(1.-smoothstep(.04,.063,abs(obj.x)));
      litface*=.64+.36*smoothstep(.006,.063,obj.z);
      cast*=1.-.11*smoothstep(.86,.92,grain2);
      cast*=1.-.15*exp(-pow(abs(obj.z-.133)*280.,2.))*exp(-pow(abs(obj.x)*29.,8.));
    }
    if(k==30||k==31)cast=k==30?vec3(.234,.167,.117):vec3(.074,.052,.043);
    if(k==32){
      vec3 paperink=texture(seal,st).rgb;
      cast=paperink*(.86+.19*grain2);
      litface+=(chairNo==6.?.57:.21)*vec3(1.,.944,.797);
    }
    if(k==33||k==37)cast=(k==33?vec3(.50,.072,.027):vec3(.73,.625,.415));
    col=cast*litface;
    if(chairNo==6.&&k==29)col+=.057*vec3(.47,.66,.83);
 }
 if(k==35)col=vec3(.043,.023,.021)+vec3(.064,.112,.131)*specwin+vec3(.152,.116,.09)*highlight+vec3(.054,.027,.009)*beat;
 if(k==34)col=vec3(.394,.045,.014);
 if(k==1&&n.z>.9){
    vec2 spotQ=vec2(abs(x.x),x.y);
    float d=min(min(length(spotQ-vec2(.615,-.014)),length(spotQ-vec2(.356,.437))),min(length(spotQ-vec2(0.,.611)),length(spotQ-vec2(0.,-.708))));
    col*=1.-.57*(1.-smoothstep(.068,.143,d));
    col*=.835;
 }
 if(k==6)col=wetwindow()*.76;

 if(k==16)col=vec3(1.,.90,.663);
 if(k==15&&x.z>1.9&&n.z<-.39)col+=vec3(.686,.417,.198);
 if(k==17)col+=vec3(.079,.12,.156)*(.45+.55*noise(x.xy*29.));
 if(k==20)col+=vec3(.161,.022,.014)*(.74+.24*sin(73.*atan(obj.x,obj.y)));
 if(k==28)col+=vec3(.113,.071,.031)*(.52+.45*sin(37.*obj.z)+.6*grain);
 if(k==24)col+=vec3(.099,.166,.237)*sat(.78+.69*n.z-.48*n.x);
 float haze=1.-exp(-.025*length(eye-x));
 col=mix(col,vec3(.064,.116,.164),haze);
 if(k!=6 && k!=16){
   vec3 P=eye;float ray=length(x-eye);
   float shaft=0.;
   for(int i=0;i<9;i++){
      P-=V*(ray/9.);
      vec3 d=lamp-P;
      shaft+=smoothstep(.91,.988,d.z/max(.0001,length(d)))*exp(-length(d)*1.71);
   }
   col+=vec3(.177,.119,.072)*shaft*ray*.11*warmfactor;
 }
 float distanceBlur=abs(1./max(.18,length(eye-x))-1./focusDist);
 float radius=distanceBlur*(t>=7.75&&t<11.25?.85:1.);
 frag=vec4(col,clamp(radius*.55,.0,1.));
}
