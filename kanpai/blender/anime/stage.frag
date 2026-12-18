#version 330
in vec3 P,N,L;
flat in vec4 mat;
uniform mat4 lightvp;
uniform sampler2DShadow shadow;
uniform vec3 eye,sun;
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
    q.z-=.00055+.00043*(1.-angle);
    vec2 r=vec2(.00043,0.);
    float sum=0.;
    for(int j=0;j<9;j++){
        sum+=texture(shadow,q+vec3(r,0.));
        r=mat2(-.84,.77,-.77,-.84)*r;
    }
    return sum/9.;
}
float pool(float x,float x0,float r){return exp(-sq((x-x0)/r));}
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
    float shade=.15+.48*smoothstep(-.2,.10,a)+.37*max(0.,a);
    float rim=pow(1.-side,2.3)*sat(.65+.45*n.z+.4*n.x);
    float spec=pow(sat(dot(n,normalize(sun+v))),42.);
    vec3 amber=vec3(1.,.58,.235);
    vec3 fill=vec3(.53,.325,.44),key=vec3(.68,.60,.40);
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
        float blush=exp(-sq((abs(L.x)-.105)/.043)-sq((L.z+.076)/.029));
        c=mix(c,vec3(1.,.41,.34),blush*.416);
        c=mix(c,vec3(.90,.465,.34),.3*pool(L.z,-.074,.019)*pool(L.x,0.,.03));
        c*=1.-.13*pool(L.z,.066,.052)*sat(-L.y*10.);
    }
    float sunlit=shade*(.14+.74*light);
    vec3 b=c*(fill+key*sunlit)+bounce;
    b+=line*rim*.44;
    if(m==1 || m==2) {
        vec3 skinTint=scene==3?vec3(.57,.55,.77):vec3(.81,.566,.578);
        float k=shade*(.46+.54*light);
        b=c*mix(skinTint,vec3(1.00,.97,.95),.11+.86*k)+line*rim*.39;
        if(m==1)b+=vec3(.096,.092,.073)*spec;
    }
    if(m==3){
        float shine=pool(n.z,.56,.106)*sat(dot(n,normalize(vec3(-.2,-1.,.55))));
        b=c*(fill*.93+key*sunlit)+line*(.125*shine+.036*spec+.58*rim);
        b+=vec3(.05,.045,.091)*sat(-n.x);
    }
    if(m==4)b=c*(scene==3?.69:1.);
    if(m==5){
        float band=pow(abs(sin(7.*atan(n.x,n.y))),18.);
        b=c*vec3(1.05,.92,.56)*(.76+.31*sat(.6+L.z*11.))+
          vec3(1.35,1.13,.82)*(spec+rim*.88+band*.14)+vec3(.11,.035,.01);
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
        vec2 cloth=(L.xy+L.z)*160.;
        b+=.019*(noise(cloth)-.5)+line*.16*rim;
        b*=.93+.09*smoothstep(.18,.22,shade)+.034*noise(cloth*.084);
    }
    if(m==15)b+=vec3(1.,.82,.45)*(.78*spec+.17*rim);
    if(m==16)b=c*(.74+.23*noise(P.xz*5.));
    if(m==18)b=c*(.9+.36*light)+vec3(.16,.05,.0);
    if(scene==3 && d>9. && m!=10 && m!=12)
        b=mix(b,vec3(.225,.317,.555),.58*smoothstep(9.,34.,d));
    frag=vec4(b,d);
}
