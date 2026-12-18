#version 330
in vec2 uv;
uniform sampler2D image;
out vec4 frag;

void main(){
    vec2 px=1./vec2(textureSize(image,0));
    vec4 c=texture(image,uv);
    float edge=0.,ao=0.;
    // Estimate concavity from opposed pairs so that tilted planar surfaces
    // do not receive an occlusion term. Reject depth discontinuities.
    float radius=clamp(.022/max(1.,c.a),.0038,.014);
    for(int i=0;i<4;i++){
        vec2 r=vec2[](vec2(1,0),vec2(0,1),vec2(.71,.71),vec2(-.71,.71))[i]*px;
        float a=texture(image,uv+r*1.5).a-c.a;
        float b=texture(image,uv-r*1.5).a-c.a;
        edge=max(edge,smoothstep(.004,.028,(a+b)/max(1.,c.a)));
        for(int j=0;j<2;j++){
            float scale=j==0?.33:1.;
            vec2 delta=r*radius*scale/px.x;
            float t=texture(image,uv+delta).a-c.a;
            float u=texture(image,uv-delta).a-c.a;
            float falloff=1.-smoothstep(.091,.29,max(abs(t),abs(u)));
            ao+=smoothstep(.001,.047*scale,-t-u)*falloff;
        }
    }
    vec3 color=c.rgb*exp(-vec3(.034,.048,.054)*ao);
    float outline=.47*edge*(1.-smoothstep(5.7,12.,c.a))*(1.-smoothstep(.91,1.42,c.r));
    frag=vec4(mix(color,vec3(.092,.044,.101),outline),c.a);
}
