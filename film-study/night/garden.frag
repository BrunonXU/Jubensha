
in vec3 P,N,L,H;
flat in float kind,tone,seed;
out vec4 result;
void main(){
 vec3 rd=normalize(P-eye);
 vec3 n=normalize(cross(dFdx(P),dFdy(P)));
 if(dot(n,rd)>0.)n=-n;
 vec3 sky=vec3(.365,.501,.613);
 float d=length(P-eye);
 float depth=dot(P-eye,fw);
 vec2 p=P.xy+P.z*vec2(.82,-.372);
 float freckles=fb(p*8.);
 float fine=tr(p*352.);
 float patches=fb(P.xy*1.9+vec2(P.z));
 float slope=.24+.76*max(0.,dot(n,normalize(vec3(-.66,.27,.81))));
 float top=sat(P.z*.16+.45);
 vec3 c;
 if(kind<13.5){
    vec2 q=P.xy;
    vec2 normal=.013*(movingRipple(q*3.35)+movingRipple(q*2.4+12.));
    float water=kind<12.5?smoothstep(.31,.57,patches):.43;
    water*=smoothstep(2.09,2.86,-P.x);
    float wetDot=fall((rd.z-.2)*1.4);
    vec2 wobble=(vec2(tr(q*127.),tr(q*190.+13.))-.5)*.038;
    vec3 rr=reflect(rd,normalize(n+vec3(wobble+normal*5.,0)));
    float patch=fb(vec2(rr.y*7.+q.y*.4,rr.z*9.+q.x*.5));
    vec3 env=sky*(.18+.62*smoothstep(.25,.72,patch));
    float ripple=length(normal)*27.;
    c=moon*(.093+.102*freckles+.046*fine)*(.47+.78*max(n.z,0.))*tone;
    if(kind<12.5)c*=.69;
    c*=mix(.63,1.,smoothstep(1.72,2.65,-P.x));
    c+=env*(.085+water*.73)*(.2+.8*slope)+moon*ripple*water*.61;
 }else if(kind<14.5||kind>16.5){
    float l=tr(P.xy*vec2(176.,95.)+P.z*12.);
    c=vec3(.117,.135,.149)*(.28+slope*.94)*(.25+.53*freckles+.62*l);
    if(kind>16.5)c+=moon*.13*pow(max(0.,dot(reflect(rd,n),normalize(vec3(-.8,.28,.92)))),24.);
 }else if(kind<15.5){
    c=vec3(.072,.135,.140)*tone*(.24+1.74*slope)*(.29+top*.47+.24*patches);
    c+=moon*.26*pow(max(0.,dot(reflect(rd,n),normalize(vec3(-.88,-.31,1.)))),14.)*smoothstep(.75,1.53,tone);
 }else{
    c=vec3(.163,.215,.247)*tone*(.52+.35*patches+.26*freckles+.11*fine);
    c*=.71+.33*top;
 }
 float haze=max(d*.95+(-P.x-2.)*.43-1.4,0.);
 float fog=(1.-exp(-.086*haze))*(.77+.25*fb(P.xy*.74+tm*.035));
 c=mix(c,sky*(.68+.33*top),fog);
 result=vec4(c,depth);
}
