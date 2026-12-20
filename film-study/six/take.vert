#version 330
uniform mat4 M,V,L;
uniform int shadow;
in vec3 pos,normal;
in vec2 uv;
in float code;
out vec3 world,N,obj;
out vec4 proj;
out vec2 st;
flat out int k;
void main(){
 vec4 q=M*vec4(pos,1);
 world=q.xyz;N=mat3(M)*normal;obj=pos;
 proj=L*q;
 st=uv;k=int(code+.5);
 gl_Position=shadow==1?proj:V*q;
 if(shadow==0)gl_Position.y=-gl_Position.y;
}
