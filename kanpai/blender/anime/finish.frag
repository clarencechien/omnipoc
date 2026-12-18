#version 330
in vec2 uv;
uniform sampler2D image;
uniform int scene;
uniform float focus;
out vec4 frag;
void main(){
    vec4 p=textureLod(image,uv,0.);
    float d=abs(p.w-focus);
    float f=scene==0?1.5:scene==1?.65:scene==2?2.65:3.;
    bool closeup=focus<2.56;
    if(closeup)f=.235;
    float blur=smoothstep(f,f+(closeup?.96:(scene==1?1.25:2.5)),d);
    vec3 c=mix(textureLod(image,uv,.21).rgb,textureLod(image,uv,closeup?3.5:2.26).rgb,blur*.91);
    vec3 b=textureLod(image,uv,3.6).rgb;
    vec3 wide=textureLod(image,uv,5.65).rgb;
    c+=max(vec3(0.),b-.71)*.24+max(vec3(0.),wide-.49)*.33;
    if(scene==3){
        if(p.w>56.) c+=vec3(.124,.147,.169)*pow(1.-uv.y,1.7);
        c+=vec3(1.,.63,.27)*max(vec3(0.),b-.69)*.46;
    }
    if(scene==2){
        float window=smoothstep(.42,1.03,uv.x+.27*uv.y);
        c+=vec3(.14,.086,.035)*window*window;
        c+=vec3(.075,.052,.027)*smoothstep(.7,.92,uv.x-.31*uv.y);
    }
    vec2 st=uv-.5;
    c*=1.054-dot(st,st)*.43;
    c=(c-.41)*1.064+.41;
    c+=vec3(.02,.014,.043)*max(0.,1.-c.r);
    float grain=fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));
    frag=vec4(c+(grain-.5)*.018,1.);
}
