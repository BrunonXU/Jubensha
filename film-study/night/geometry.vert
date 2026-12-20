#version 330
uniform vec3 eye,rt,up,fw;
uniform float focal,slip,tm;
out vec3 P,N,L,H;
flat out float kind,tone,seed;
#ifdef FREE
in vec3 vertex;
in vec3 m;
#else
in vec3 vertex,normal;
in vec3 offset,extent;
in vec4 data;
#endif
void main(){
#ifdef FREE
 P=vertex;
 if(m.z>.5)P.xy+=vec2(.033,.022)*sin(1.4*tm+P.y*2.21+P.x*1.7)*(.57+.43*sin(P.z*8.+tm*3.3));
 kind=m.x; tone=m.y; seed=123.*m.y; H=vec3(0.);N=vec3(0.);L=P;
#else
 kind=data.x;tone=data.y;seed=data.z;H=extent*.5;L=vertex*H;
 P=offset+L;P.y+=slip*data.w;
 N=normal;
#endif
 vec3 d=P-eye;
 float f=dot(d,fw);
 gl_Position=vec4(focal*dot(d,rt),focal*1.77777778*dot(d,up),f*1.00135-.06754,f);
}
