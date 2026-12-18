#version 330
// Reflective shadow map from the light. The two attachments store outgoing
// diffuse flux per projected area and the illuminated world-space normal.
flat in vec4 mat;
in vec3 N;
uniform vec3 sun;
layout(location=0) out vec4 flux;
layout(location=1) out vec4 planes;
void main(){
    vec3 n=normalize(N);
    if(dot(n,sun)<0.) n=-n;
    vec3 albedo=pow(clamp(mat.rgb,0.,1.),vec3(2.2));
    flux=vec4(albedo,1.);
    planes=vec4(n,gl_FragCoord.z);
}
