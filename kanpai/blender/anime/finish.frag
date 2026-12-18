#version 330
in vec2 uv;
uniform sampler2D image;
uniform int scene;
uniform float focus;
out vec4 frag;

// Disc-shaped aperture. Reject foreground samples on bright background edges.
vec3 defocus(vec4 p,float blur){
    vec2 stepSize=vec2(1.,1.778)*.0082*blur;
    vec2 r=vec2(1.,0.);
    vec3 sum=textureLod(image,uv,3.).rgb;
    float weight=1.;
    for(int i=0;i<16;i++){
        float radius=sqrt((float(i)+.33)/16.);
        vec4 sampleColor=textureLod(image,uv+stepSize*r*radius,2.88);
        float y=dot(sampleColor.rgb,vec3(.24,.65,.11));
        float k=(1.+smoothstep(.69,1.22,y)*2.3)*smoothstep(.22,.82,abs(sampleColor.w-focus));
        sum+=sampleColor.rgb*k;
        weight+=k;
        r=mat2(-.737,.676,-.676,-.737)*r;
    }
    return sum/weight;
}
void main(){
    vec4 p=textureLod(image,uv,0.);
    float d=abs(p.w-focus);
    float f=scene==0?1.5:scene==1?.65:scene==2?2.65:3.;
    bool closeup=focus<2.56;
    if(closeup)f=.265;
    float blur=smoothstep(f,f+(closeup?1.09:(scene==1?1.25:2.5)),d);
    vec3 c=textureLod(image,uv,.38).rgb;
    if(blur>.002){
        vec3 soft=closeup?defocus(p,blur):textureLod(image,uv,2.24).rgb;
        c=mix(c,soft,blur*.98);
    }
    vec3 b=textureLod(image,uv,3.6).rgb;
    vec3 wide=textureLod(image,uv,5.65).rgb;
    c+=max(vec3(0.),b-.73)*.19+max(vec3(0.),wide-.49)*.24;
    if(scene==3){
        if(p.w>56.) c+=vec3(.124,.147,.169)*pow(1.-uv.y,1.7);
        c+=vec3(1.,.63,.27)*max(vec3(0.),b-.69)*.36;
    }
    if(scene==2){
        float window=smoothstep(.42,1.03,uv.x+.27*uv.y);
        c+=vec3(.121,.091,.049)*window*window;
        c+=vec3(.062,.049,.032)*smoothstep(.7,.92,uv.x-.31*uv.y);
    }
    vec2 st=uv-.5;
    c*=1.059-dot(st,st)*.52;
    c=(c-.41)*1.072+.41;
    // Cool lifted toe, smooth highlight shoulder to retain white fabric detail.
    c+=vec3(.014,.026,.052)*max(0.,1.-c.r);
    c=min(c,vec3(.74))+.26*(1.-exp(-max(vec3(0.),c-.74)/.26));
    float grain=fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));
    frag=vec4(c+(grain-.5)*.016,1.);
}
