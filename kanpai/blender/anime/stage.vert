#version 330
in vec3 vertex,normal;
in float index;
uniform mat4 vp;
uniform sampler2D models;
out vec3 P,N,L;
flat out vec4 mat;
vec4 col(int k){return texelFetch(models,ivec2(k,int(index)),0);}
void main(){
    mat4 model=mat4(col(0),col(1),col(2),col(3));
    L=vertex;
    P=(model*vec4(vertex,1)).xyz;
    N=transpose(inverse(mat3(model)))*normal;
    mat=col(4);
    gl_Position=vp*vec4(P,1);
}
