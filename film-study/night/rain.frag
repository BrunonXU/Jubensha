
in vec2 uv;
uniform sampler2D yard;
out vec4 result;
float layer(vec2 at,float level){
 at.x-=.128*at.y;
 at*=vec2(23.+level,2.75+level*.13);
 at.y+=tm*(10.+level*.39); at.x+=level*19.;
 vec2 k=floor(at);float h=hsh(k);
 vec2 f=fract(at)-.5;f.x+=.76*(h-.5);
 return (1.-smoothstep(.012,.074,abs(f.x)))*(1.-smoothstep(.04,.311,abs(f.y)))*smoothstep(.23,.88,h);
}
void main(){
 vec4 ground=texture(yard,uv);
 vec3 D=fw+(rt*(uv.x-.5)+up*(uv.y-.5)*.5625)*2./focal;
 float r=0.;
 if(D.x<-.01){
   for(int j=0;j<5;j++){
      float a=float(j);
      float d=(-2.14-a*.734-eye.x)/D.x;
      if(d<ground.a)r+=layer(eye.yz+d*D.yz,a)*(.14-.015*a);
   }
 }
 result=vec4(ground.rgb+moon*r,ground.a);
}
