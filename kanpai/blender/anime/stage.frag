#version 330
in vec3 P,N,L,flow,T;
flat in vec4 mat,optics,gaze;
uniform mat4 lightvp;
uniform sampler2DShadow shadow;
uniform vec3 eye,sun;
uniform sampler3D ambient,east,north,upward;
uniform vec3 boxLow,boxHigh;

vec3 indirect(vec3 pos,vec3 norm){
    vec3 dim=vec3(textureSize(ambient,0));
    vec3 p=((pos-boxLow)/(boxHigh-boxLow)*(dim-1.)+.5)/dim;
    vec3 f=texture(ambient,p).rgb+texture(east,p).rgb*norm.x+
           texture(north,p).rgb*norm.y+texture(upward,p).rgb*norm.z;
    return sqrt(clamp(f,vec3(.002),vec3(1.45)));
}
uniform int scene;
uniform float tick;
out vec4 frag;
float sat(float x){return clamp(x,0.,1.);}
float sq(float v){return v*v;}
float hash(vec2 p){
    vec3 q=fract(p.xyx*vec3(.1031,.103,.0973));
    q+=dot(q,q.yzx+33.33);
    return fract((q.x+q.y)*q.z);
}
float noise(vec2 p){
    vec2 i=floor(p),u=fract(p);
    u=u*u*(3.-2.*u);
    return mix(mix(hash(i),hash(i+vec2(1,0)),u.x),mix(hash(i+vec2(0,1)),hash(i+1.),u.x),u.y);
}
float shadowing(vec3 p,float angle){
    vec3 q=(lightvp*vec4(p,1.)).xyz*.5+.5;
    if(max(abs(q.x-.5),abs(q.y-.5))>.497)return .8;
    q.z-=.00049+.0005*(1.-angle);
    vec2 r=vec2(.00034,0.);
    float sum=0.;
    for(int j=0;j<13;j++){
        sum+=texture(shadow,q+vec3(r,0.));
        r=mat2(-.844,.774,-.774,-.844)*r;
    }
    return sum/13.;
}
float pool(float x,float x0,float r){return exp(-sq((x-x0)/r));}
// Optical coordinates are in portrait space. Preserve the size of the
// pupil as the animated upper and lower lid narrow the visible aperture.
vec3 cornea(){
    float i=sign(optics.x), h=optics.z;
    vec2 xy=vec2(L.x-optics.x,L.z*gaze.z);
    vec2 uv=(xy-gaze.xy+vec2(.0036*i,-.004))/vec2(.020,h*.905);
    float r=length(uv);
    float phi=atan(uv.y,uv.x);
    float ring=sin(49.*phi+sin(17.*phi)*1.7)+cos(82.*phi+3.*r);
    vec3 iris=mix(vec3(.56,.268,.113),vec3(.079,.395,.467),optics.w);
    vec3 dark=vec3(.075,.037,.077);
    vec3 c=mix(dark,iris, (.56-.39*uv.y+.064*ring)*smoothstep(.35,.86,r));
    c+=iris*.64*pool(r,.72,.12)*sat(-uv.y*1.6);
    c=mix(c,dark, smoothstep(.799,.99,r));
    c=mix(c,dark*.69,1.-smoothstep(.385,.495,r));
    float lid=smoothstep(-.03,.86,L.z/h);
    vec3 white=mix(vec3(1.,.96,.894),vec3(.60,.424,.413),.58*lid+.3*pow(sat(abs(xy.x)/optics.y),3.));
    c=mix(c,white,smoothstep(.99,1.032,r));
    c+=vec3(.23,.26,.39)*pool(uv.y,.38,.22)*sat(1.-r*r);
    float spark=1.-smoothstep(.199,.244,length(uv-vec2(-.315,.415)));
    spark+=1.-smoothstep(.062,.094,length(uv-vec2(.39,-.424)));
    spark+=.76*(1.-smoothstep(.036,.075,length(uv-vec2(-.035,.535))));
    return c+vec3(1.13,1.07,1.16)*spark;
}

void main(){
    int m=int(mat.w);
    vec3 c=mat.rgb;
    vec3 v=normalize(eye-P),n=normalize(N);
    if(dot(v,n)<0.)n=-n;
    float side=sat(dot(n,v));
    float z=gl_FragCoord.w;
    float d=1./z;
    float a=dot(sun,n);
    float light=shadowing(P,a);
    float shade=.09+.49*smoothstep(-.38,.39,a)+.42*max(0.,a);
    float rim=pow(1.-side,2.3)*sat(.65+.45*n.z+.4*n.x);
    float spec=pow(sat(dot(n,normalize(sun+v))),42.);
    vec3 amber=vec3(1.,.58,.235);
    vec3 fill=vec3(.455,.325,.42),key=vec3(.79,.594,.36);
    vec3 line=vec3(1.,.65,.36);
    vec3 bounce=vec3(.11,.046,.024)*sat(.43-n.z);
    float warmth=0.;
    if(scene==2){
        fill=vec3(.45,.484,.645);
        key=vec3(.80,.62,.35);
        line=vec3(1.,.845,.47);
        bounce=vec3(.10,.072,.05)*sat(.53-n.z);
        // Shadows from the high window mullions and bands of winter light.
        vec2 window=P.yz+sun.yz/sun.x*(5.-P.x);
        float bar=abs(fract((window.x+.14)/1.45)-.5);
        float cut=abs(fract((P.y-.36*P.x+.45*P.z)/3.)-.5);
        light*=.28+.72*smoothstep(.012,.04,bar)*smoothstep(.018,.11,cut);
    } else if(scene==3){
        fill=vec3(.32,.465,.75);
        key=vec3(.25,.28,.42);
        line=vec3(.58,.83,1.);
        for(int j=0;j<6;j++){
            float x=float[6](-7.,-2.,4.,9.,15.,21.)[j];
            vec3 r=vec3(x,1.59,3.08)-P;
            warmth+=exp(-.18*dot(r.xy,r.xy))*(.28+.72*sat(dot(normalize(r),n)))*(.8+sat(P.z*.4));
        }
        bounce=warmth*vec3(.12,.045,.012)+vec3(.02,.04,.10)*sat(-n.z);
        key+=warmth*vec3(.95,.437,.107);
        line+=amber*warmth*1.79;
    } else {
        float back=smoothstep(.86,2.48,P.y);
        float spill=pool(P.x,-1.18,.61)+pool(P.x,.35,.56)+pool(P.x,-3.68,.65);
        warmth=spill*back*pool(P.z,2.1,.82);
        fill*=1.-.35*back;
        key*=1.-.48*back;
        bounce+=amber*warmth*.24;
        key+=amber*warmth*.43;
        if(m==8 || m==0){
            bounce+=amber*.06*pool(P.y,.4,1.25)*pool(P.x,0.,1.45);
        }
    }
    if(m==8 || m==17){
        vec2 p=abs(n.z)>.6?P.xy:vec2(P.x+P.y,P.z);
        if(m==17)p=p.yx;
        p=vec2(p.x*2.6,p.y*28.);
        p.y+=.5*noise(p*.45)+.85*noise(p*.1);
        float b=noise(p);
        c*=.78+.32*b+.08*noise(p*vec2(2,14));
        if(m==17)c*=.79+.21*smoothstep(.005,.032,abs(fract(p.y*.13)-.5));
    }
    if(m==1){
        c=mix(c,vec3(.78,.249,.243),flow.x*.49);
        float blush=exp(-sq((abs(L.x)-.105)/.043)-sq((L.z+.076)/.029));
        c=mix(c,vec3(1.,.41,.34),blush*.52);
        c=mix(c,vec3(.90,.465,.34),.3*pool(L.z,-.074,.019)*pool(L.x,0.,.03));
        c*=1.-.13*pool(L.z,.066,.052)*sat(-L.y*10.);
    }
    vec3 gi=indirect(P,n);
    float sunlit=shade*(.08+.82*light);
    fill=fill*.55+gi*.55;
    key*=1.06;
    vec3 b=c*(fill+key*sunlit)+bounce;
    b+=line*rim*.255;
    vec3 edgeLight=scene==2?vec3(1.,.857,.61):scene==3?vec3(.25,.63,1.09):vec3(1.16,.506,.172);
    vec3 behind=normalize(vec3(.68,.61,.79));
    float contour=pow(sat(dot(n,behind)+.09),2.)*pow(1.-side,1.35);
    if(m==1 || m==2) {
        // Warm terminator and broad reflected light under the chin.
        vec3 sky=scene==3?vec3(.426,.536,.814):scene==2?vec3(.724,.663,.72):vec3(.737,.564,.566);
        vec3 soft=scene==3?vec3(.87,.86,.954):vec3(1.06,1.,.934);
        sky=sky*.61+.424*gi;
        vec3 portraitLight=normalize(vec3(-.86,-.41,.74));
        if(scene==2)portraitLight=normalize(vec3(-.47,.85,.64));
        if(scene==3)portraitLight=normalize(vec3(.71,.18,.64));
        float keySide=dot(n,portraitLight);
        float wrap=sat((keySide+.29)/1.29)*(.67+.33*light);
        wrap+=.075*sat(-n.x)*sat(n.z+.55);
        b=c*mix(sky,soft,wrap)+vec3(.035,.012,.014)*sat(.38-n.z);
        b+=vec3(.049,.026,.019)*pool(wrap,.42,.28);
        b+=edgeLight*contour*.72+line*rim*.17;
        float halfLambert=dot(normalize(portraitLight+v),n);
        b+=vec3(.127,.096,.076)*pow(sat(halfLambert),19.);
        b+=vec3(.061,.029,.025)*pool(keySide,-.12,.38)*(.58+.42*light);
        b+=vec3(.17,.132,.11)*pow(sat(halfLambert),64.)*flow.x*.42;
        b+=vec3(.121,.108,.096)*spec*(.36+.64*light);
        if(m==1){
            float front=sat(-L.y*13.);
            float socket=pool(abs(L.x),.071,.056)*pool(L.z,-.005,.035);
            float blush=pool(abs(L.x),.1,.041)*pool(L.z,-.076,.038);
            float temple=pool(abs(L.x),.152,.028)*pool(L.z,.024,.115);
            b*=1.-front*(.16*socket+.084*temple+.12*smoothstep(.02,.118,L.z));
            b+=front*vec3(.064,.055,.043)*pool(L.x,0.,.024)*pool(L.z,-.073,.014);
            b+=blush*front*vec3(.046,.029,.028);
            b-=vec3(.034,.062,.039)*pool(L.z,-.152,.012)*pool(L.x,0.,.04)*front;
        }
        if(scene==2)b+=vec3(.09,.079,.062)*pow(sat(.6*n.x-.64*n.y+.5*n.z),2.);
        if(scene==3)b+=warmth*vec3(.21,.107,.05);
    }
    if(m==3 || m==20){
        // Longitudinal anisotropic highlight and smaller, coloured secondary lobe.
        float phase=atan(flow.y,flow.x+.00001)+.063*sin(flow.z*8.+flow.x);
        float streak=sin(phase*19.+.7*sin(phase*13.)+flow.z*3.);
        vec3 h=normalize(v+vec3(-.3,-.47,1.3));
        vec3 tangent=T/max(length(T),.000001);
        float along=abs(dot(tangent,h));
        float stripe=pool(along,.125,.19)*pow(sat(dot(n,h)),3.);
        float brush=smoothstep(.005,.22,flow.z);
        float aa=1.-smoothstep(.049,.34,fwidth(phase));
        float fiber=brush*aa*(streak+.45*sin(phase*44.+flow.z*2.));
        float top=sat(n.z*.74+.36);
        vec3 hue=mix(vec3(.31,.34,.52),vec3(1.,.63,.418),sat(c.r*2.1-c.b));
        b=c*(fill*.9+key*sunlit+vec3(.19,.16,.18)*top)*(1.+fiber*.088);
        b+=hue*(.048*top+.29*stripe*(1.+.49*fiber)*brush+.07*spec);
        b+=vec3(.04,.061,.116)*sat(-n.x)*(.65+.35*top);
        b+=gi*c*.125+edgeLight*(1.09*contour+.223*rim)+line*.033*pool(n.z,.54,.109);
    }
    if(m==19)b=cornea()*(scene==3?.89:1.);
    if(m==22)b=c*(.73+.32*shade)+line*(spec*.68+rim*.14)+edgeLight*contour*.36;
    if(m==23)b=c*vec3(4.6,3.5,2.4)*(.53+.68*side);
    if(m==21){
        float bubble=noise((L.xy+L.z)*460.);
        b=vec3(1.,.932,.763)*(.77+.23*shade+.054*bubble+.052*light)+line*.11*rim;
    }
    if(m==4)b=c*(scene==3?.77:.96)*(.76+.28*shade);
    if(m==19)b+=vec3(.046,.049,.073)*gi;
    if(m==8)b+=gi*.064*pow(1.-side,1.3);
    if(m==5){
        float band=pow(abs(sin(7.*atan(n.x,n.y))),18.);
        b=c*vec3(.93,.825,.60)*(.72+.33*sat(.6+L.z*11.))+
          vec3(1.35,1.13,.82)*(spec+rim*.69+band*.11)+vec3(.11,.035,.01);
    }
    if(m==5 && c.r>.86 && c.g<.77){
        float column=atan(L.y,L.x);
        vec2 seed=vec2(column*12.,L.z*159.);
        float fleck=hash(floor(seed));
        vec2 bubble=fract(seed)-vec2(.19+.51*fleck,.26+.39*fleck);
        float ring=pool(length(bubble),.035+.14*fleck,.041);
        b*=.91+.082*cos(10.*column);
        b+=vec3(.46,.328,.196)*ring*step(.76,fleck);
    }
    if(m==6)b=vec3(1.38,.22,.052)+vec3(.43,.62,.22)*pow(side,3.);
    if(m==7)b=vec3(1.92,1.33,.664);
    if(m==9)b=c*vec3(1.55,1.26,1.19);
    if(m==10){
        vec2 p=vec2(P.x*1.6+P.y*.32,P.y*15.);
        float r=noise(p+vec2(0.,-tick*1.21))-.5;
        vec2 dir=normalize(P.xy-eye.xy);
        float x=eye.x+dir.x*(12.-eye.y)/max(.014,dir.y)+r*.78;
        float q=noise(vec2(x*1.5,4.));
        float glitter=pow(sat(.25+q*.87+r),6.);
        b=mix(vec3(.035,.105,.242),vec3(.185,.34,.57),q+r*.65)+
             mix(vec3(.32,.6,.98),vec3(1.31,.69,.24),smoothstep(.52,.74,q))*glitter;
    }
    if(m==11){
        float drift=noise(P.xy*3.)*.06+noise(P.xy*62.)*.043;
        b=vec3(.43,.559,.802)*(.72+.28*light)+drift+warmth*vec3(.64,.291,.089)*(.21+.79*light);
    }
    if(m==12)b=vec3(.89,.94,1.1);
    if(m==13)b=vec3(1.3,1.1,.98);
    if(m==14){
        float warpLight=pow(sat(dot(n,normalize(v+vec3(-.71,-.14,1.)))),7.);
        b+=warpLight*vec3(.055,.052,.061)*(.43+.57*light);
        vec2 cloth=(L.xy+L.z)*181.;
        vec2 thread=vec2(cloth.x+.36*cloth.y,cloth.y-.36*cloth.x);
        vec2 freq=fwidth(thread);
        vec2 warp=sin(thread*6.28)*(1.-smoothstep(vec2(.15),vec2(.7),freq));
        b+=.009*(warp.x+warp.y)+.015*noise(cloth*2.);
        b+=edgeLight*.31*contour+vec3(.052,.058,.082)*pow(1.-side,1.66);
        b+=.019*(noise(cloth)-.5)+line*.041*rim;
        b*=.93+.09*smoothstep(.18,.22,shade)+.034*noise(cloth*.084);
    }
    if(m==15)b+=vec3(1.,.82,.45)*(.78*spec+.17*rim);
    if(m==16)b=c*(.74+.23*noise(P.xz*5.));
    if(m==18)b=c*(.9+.36*light)+vec3(.16,.05,.0);
    if(scene==3 && d>9. && m!=10 && m!=12)
        b=mix(b,vec3(.225,.317,.555),.58*smoothstep(9.,34.,d));
    frag=vec4(b,d);
}
