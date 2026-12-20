#version 330 core
in vec3 pos, normal;
in vec2 uv;
in float kind;
uniform mat4 vp, model;
out vec2 st;
out vec3 p, n, world;
flat out int id;
void main(){
 vec4 P=model*vec4(pos,1.);
 gl_Position=vp*P;
 gl_Position.y=-gl_Position.y;
 p=pos; world=P.xyz; st=uv; n=mat3(model)*normal;
 id=int(kind+0.5);
}
