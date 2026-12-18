#version 330
in vec2 uv;
uniform sampler2D image;
out vec4 frag;

void main(){
    vec2 px=1./vec2(textureSize(image,0));
    vec4 c=texture(image,uv);
    float edge=0.,ao=0.;
    vec3 bounce=vec3(0.);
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
            vec4 first=texture(image,uv+delta);
            vec4 second=texture(image,uv-delta);
            float t=first.a-c.a;
            float u=second.a-c.a;
            float falloff=1.-smoothstep(.091,.29,max(abs(t),abs(u)));
            float cavity=smoothstep(.002,.051*scale,-t-u)*falloff;
            ao+=cavity;
            // Small-scale colour transfer between moving surfaces in view.
            bounce+=cavity*(first.rgb*first.rgb+second.rgb*second.rgb);
        }
    }
    vec3 color=c.rgb*exp(-vec3(.034,.048,.054)*ao)+.012*c.rgb*bounce;
    float outline=.148*edge*(1.-smoothstep(5.7,12.,c.a))*(1.-smoothstep(.91,1.42,c.r));
    frag=vec4(mix(color,vec3(.092,.044,.101),outline),c.a);
}
