#version 330
in vec3 vertex,normal,strand,tangent;
in float index;
uniform mat4 vp;
uniform sampler2D models;
out vec3 P,N,L,flow,T;
flat out vec4 mat,optics,gaze;
vec4 col(int k){return texelFetch(models,ivec2(k,int(index)),0);}
void main(){
    mat4 model=mat4(col(0),col(1),col(2),col(3));
    L=vertex;
    P=(model*vec4(vertex,1)).xyz;
    N=transpose(inverse(mat3(model)))*normal;
    flow=strand;
    T=mat3(model)*tangent;
    mat=col(4);
    optics=col(5);
    gaze=col(6);
    gl_Position=vp*vec4(P,1);
}
