#version 330
uniform sampler2D flux,planes;
uniform mat4 vp,inverseVP;
uniform vec3 low,high,lamp;
uniform ivec3 grid;
layout(location=0) out vec4 power;
layout(location=1) out vec4 orientation;
void main(){
    ivec2 screen=ivec2(gl_FragCoord.xy);
    ivec3 index=ivec3(screen.x%grid.x,screen.y,screen.x/grid.x);
    vec3 p=mix(low,high,vec3(index)/vec3(grid-1));
    vec2 centre=(vp*vec4(p,1.)).xy*.5+.5;
    vec3 energy=vec3(0.),direction=vec3(0.);
    vec2 disk=vec2(.718,.696);
    // Projected radii are quadratic for denser near-field sampling. The
    // Jacobian accounts for each virtual emitter's projected area.
    for(int k=0;k<72;k++){
        float u=(float(k)+.5)/72.;
        vec2 uv=centre+disk*(.145*u*u);
        disk=mat2(-.73737,.67549,-.67549,-.73737)*disk;
        if(max(abs(uv.x-.5),abs(uv.y-.5))>=.5)continue;
        vec4 albedo=texture(flux,uv);
        if(albedo.a<.5)continue;
        vec4 plane=texture(planes,uv);
        vec3 offset=(inverseVP*vec4(vec3(uv,plane.w)*2.-1.,1.)).xyz-p;
        float dist=length(offset);
        vec3 toLight=offset/max(dist,.0001);
        float form=max(0.,-dot(toLight,plane.xyz))*smoothstep(.012,.055,dist)*
            (1.-smoothstep(.78,1.25,dist))/(.005+dist*dist);
        vec3 reflected=albedo.rgb*lamp*min(.22,form*.080*u*u*u);
        energy+=reflected;
        direction+=toLight*dot(reflected,vec3(.27,.62,.11));
    }
    power=vec4(energy,1.);
    orientation=vec4(direction,1.);
}
