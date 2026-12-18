#version 330
in vec2 uv;
uniform sampler2D image;
out vec4 frag;
void main(){
    vec2 px=1./vec2(textureSize(image,0));
    vec4 c=texture(image,uv);
    float edge=0.,ao=0.;
    for(int i=0;i<4;i++){
        vec2 r=vec2[](vec2(1,0),vec2(0,1),vec2(.71,.71),vec2(-.71,.71))[i]*px;
        float a=texture(image,uv+r*1.6).a-c.a;
        float b=texture(image,uv-r*1.6).a-c.a;
        edge=max(edge,smoothstep(.004,.026,(a+b)/max(1.,c.a)));
        float t=texture(image,uv+r*8.).a-c.a;
        float u=texture(image,uv-r*8.).a-c.a;
        ao+=clamp((-t-u)*12.,0.,1.)*(1.-smoothstep(.18,.56,max(abs(t),abs(u))));
    }
    vec3 color=c.rgb*(1.-.067*ao);
    float outline=.67*edge*(1.-smoothstep(5.7,12.,c.a))*(1.-smoothstep(.91,1.42,c.r));
    frag=vec4(mix(color,vec3(.092,.044,.101),outline),c.a);
}
