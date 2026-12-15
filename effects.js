export const comet = `
    int river=gl_VertexID%3;
    bool head=gl_VertexID<3;
    float s=head?1.:pow(hash(id),.72);
    float age=max(0.,t-(1.-s)*.72);
    float rise=1.-pow(1.-sat(age/1.38),3.);
    float drop=sat((age-1.38)/.84);
    float theta=float(river)*TAU/3.+age*3.8+4.8*pow(drop,1.9);
    float radius=mix(4.8,2.,rise)*(1.-pow(drop,1.75))+.06;
    float spread=head?0.:(.12+.56*pow(1.-s,1.35))*(1.-.66*drop);
    float dr=(hash(id+38.)+hash(id+445.)-1.)*2.4*spread;
    float dy=(hash(id+17.)+hash(id+995.)-1.)*1.4*spread;
    float angle=theta+(head?0.:(hash(id+241.)-.5)*.32*(1.2-.6*s));
    vec3 pos=polar(max(.04,radius+dr),angle,.28*sin(theta*2.)*(1.-drop)+dy);
    float rx=river==0?.38:(river==1?-.42:.24);
    float rz=river==0?.30:(river==1?-.28:-.46);
    pos=mix(pos,tilt(pos,rx,rz),(1.-pow(drop,1.2))*.55);
    pos.y+=.35+5.2*rise-5.4*pow(drop,2.45);
    vec3 p=project(pos);
    float fade=smoothstep(0.,.15,t)*(1.-smoothstep(2.14,2.26,t));
    float twinkle=.68+.32*sin(t*9.+hash(id+112.)*TAU);
    float intensity=(.07+.28*pow(s,1.55))*twinkle*clamp(11./max(p.z,1.6),.45,1.45);
    vec3 col=river==0?gold:(river==1?blue:pink);
    point(p,col*fade*(head?1.45:intensity),head?220.:2.+4.*hash(id+132.),head?1.:0.);
`;

export const dust = `
    float collapse=smoothstep(1.25,2.22,t);
    vec3 pos=a.xyz;
    float clock=t+.65*pow(t,1.5);
    float speed=a.w==0.?.85:(a.w==1.?1.25:(a.w==2.?-1.55:2.1));
    bool belt=params.x>.5;
    float angle=belt?clock*.72*speed:t*(.78+2.4*collapse);
    pos.xz=rotate(pos.xz,angle)*(1.-.88*pow(collapse,1.4));
    float center=1.85+.8*smoothstep(.55,1.65,clock)-2.4*pow(sat((clock-1.78)/.44),2.35);
    pos.y=belt?center+pos.y*(1.-.86*collapse):mix(pos.y+1.75,.35,pow(collapse,1.2));
    float fade=belt?1.-smoothstep(2.05,2.28,t):1.-smoothstep(1.55,2.08,t);
    vec3 col=belt && a.w==2.?mix(b.rgb,pink,.65):b.rgb;
    point(project(pos),col*fade*(belt?.095:.19),b.w,0.);
`;

export const core = `
    float y=1.85+.8*smoothstep(.65,1.72,t)-2.4*pow(sat((t-1.78)/.44),2.35);
    vec3 pos=a.xyz*(1.-.65*smoothstep(1.25,2.22,t));
    pos.y+=y;
    point(project(pos),b.rgb*.48*(1.-smoothstep(2.25,2.52,t)),2.2,0.);
`;

export const flash = `
    point(project(vec3(0.,params.x,0.)),vec3(1.,.88,.70)*params.y,params.z,params.w);
`;

export const ringDust = `
    vec3 pos=a.xyz;
    pos.xz=rotate(pos.xz,t*1.15+view.w);
    pos.y+=7.46;
    point(project(pos),b.rgb*orb*.26,b.w*1.1,0.);
`;

export const fireworks = `
    float elapsed=t-params.x;
    float lag=float(gl_VertexID%3);
    float dt=max(0.,elapsed-lag*.032);
    float particle=floor(id/3.)+params.x*517.;
    float phi=acos(1.-2.*(floor(id/3.)+.5)/380.)+.12*(hash(particle+8.)-.5);
    float theta=2.399963*floor(id/3.)+.16*hash(particle+16.);
    vec3 dir=polar(sin(phi),theta,cos(phi));
    float shell=hash(particle+20.);
    float speed=(shell<.28?.40:(shell<.62?.68:.92))+.22*hash(particle);
    float r=(params.w*(1.-exp(-dt*5.6))+.42*dt)*speed;
    vec3 center=vec3(params.y,params.z,-.45);
    center.xz=rotate(center.xz,-lens.y);
    vec3 pos=center+r*dir;
    pos.y-=.38*dt*dt;
    float fade=smoothstep(0.,.05,dt)*(1.-smoothstep(.32,1.10,elapsed));
    float twinkle=.72+.28*sin(dt*13.+hash(particle+1.)*TAU);
    vec3 col=palette(hash(particle+31.));
    if (gl_VertexID==1140) {
        point(project(center),gold*exp(-sq((elapsed-.04)/.14)),58.,1.);
    } else {
        point(project(pos),col*twinkle*fade*.7*pow(.49,lag),5.-lag*1.2,0.);
    }
`;

// Curves are sampled in model coordinates. Two triangles per interval give
// consistent subpixel cores and broad halos even on mobile GPUs with 1px lines.
export const paths = `
const vec3 amber=vec3(1.58,1.12,.38);
const vec3 ice=vec3(.29,1.02,1.92);
vec3 spiral(float fraction,float lane) {
    float head=clamp(.99*growth+.04,.05,.998);
    float h=mix(max(.01,head-.45-.43*growth),head,fraction);
    float r=3.24*pow(max(1.-.91*h,.025),1.15)+.06+.08*sin(18.*h+lane*2.1-t*2.5);
    return polar(r,.25+lane*TAU*.5+h*6.8*TAU+t*2.45+view.w,.34+h*7.12);
}
float spiralFade() {
    return canopy*smoothstep(.005,.08,growth)*(1.-smoothstep(.90,.998,growth));
}
`;
export const trail = `
    float lane=mod(id,2.);
    bool head=id<2.;
    float fraction=id<112.?1.:pow(hash(id),.82);
    vec3 pos=spiral(fraction,lane);
    vec3 offset=vec3(hash(id+8.),hash(id+53.),hash(id+812.))-.5;
    if (!head) pos+=offset*(.26+.98*pow(1.-fraction,1.35));
    vec3 p=project(pos);
    vec3 hue=lane<.5?amber:ice;
    float light=head?.96:(.10+.48*fraction)*(.5+hash(id+173.));
    float size=head?72.*clamp(11./p.z,.8,1.4):3.8+hash(id+62.)*4.2;
    point(p,hue*light*spiralFade(),size,head?2.:0.);
`;

export const curves = `
out vec3 radiance;
out float across;
flat out float softness;
vec3 path(float s,out vec3 col,out float width) {
    float lane=params.y;
    float theta=s*TAU;
    if (params.x==0.) {
        col=(lane<.5?amber:ice)*(.14+.86*pow(s,1.35))*spiralFade()*.23;
        width=14.;
        return spiral(s,lane);
    }
    if (params.x==1.) {
        float h=mix(.015,min(.985,growth*1.04),s);
        float phase=lane<.5?1.1:2.7;
        float turns=lane<.5?4.15:3.35;
        float shift=params.z;
        float angle=pow(h,.8)*turns*TAU+(lane<.5?.2:3.45)+t*.25
                   +.35*sin(h*5.+phase)+view.w+.045*shift;
        float r=3.2*pow(1.-h*.93,1.18)+(lane<.5?.22:.16)*(1.15-.55*h)
               +.26*(1.-.65*h)*sin(h*9.5+phase)+.85*exp(-h*14.);
        float y=.1+h*7.34+.18*(1.-.5*h)*cos(h*7.8-phase*1.3)*sat(h*6.)
               +.035*shift*sin(h*11.+phase);
        float taper=pow(sin(h*TAU*.5),.35);
        float swell=.55+.45*sin(h*13.+t*1.4+phase);
        col=amber*taper*(.32+.68*swell)*smoothstep(.45,.92,growth)*(1.-abs(shift)*.57);
        width=(shift==0.?3.4:1.65)*(lane<.5?1.:.8);
        return polar(max(.06,r),angle,max(.03,y));
    }
    if (params.x==2.) {
        float spin=t*(lane<.5?1.15:-1.35);
        vec3 p=polar(lane<.5?.795:.66,theta,0.);
        p=tilt(p,lane<.5?.44:-.48,lane<.5?.34:-.36);
        p.xz=rotate(p.xz,spin+view.w);
        p.y+=7.46;
        float comet=.55+.65*pow(.5+.5*cos(theta+spin*.4),3.);
        col=(lane<.5?amber:vec3(1.88,.66,1.4))*comet*orb*1.5;
        width=4.5;
        return p;
    }
    if (params.x==3.) {
        float phase=fract(t*.22+lane/5.);
        float r=2.75+phase*6.5+.14*sin(theta*3.-t*1.9+lane*1.4)+.07*cos(theta*5.+t*1.3);
        float arc=sat(.25+.85*sin(theta*2.+t*.8+lane*2.1)+.35*cos(theta*3.-lane));
        col=(mod(lane,2.)<.5?amber:ice)*arc*sin(phase*TAU*.5)*smoothstep(2.15,2.75,t)*.66;
        width=2.8;
        return polar(r,theta,.02);
    }
    if (params.x==4.) {
        float dt=t-9.55;
        float r=mix(.2,lane<.5?5.2:4.1,1.-pow(1.-sat(dt/1.02),2.6));
        col=(lane<.5?ice:amber)*.4*(1.-smoothstep(.25,1.02,dt));
        width=2.7;
        return tilt(polar(r,theta,0.),lane<.5?.22:-.24,0.)+vec3(0.,7.46,0.);
    }
    float dt=t-2.20-.11*lane;
    float r=mix(.25,11.2*(1.-.18*lane),1.-pow(1.-sat(dt/1.15),3.15));
    r*=1.+.055*sin(theta*3.+dt*2.8)+.032*cos(theta*5.-dt*3.5);
    col=(mod(lane,2.)<.5?ice:amber)*smoothstep(0.,.08,dt)*(1.-smoothstep(2.75,3.3,t));
    width=6.;
    return polar(r,theta,.55+(1.-lane*.18)*exp(-dt*1.45)*(.68+.32*sin(theta*4.+dt*4.2)));
}
void main() {
    float end=float(gl_VertexID/2);
    across=float(gl_VertexID%2)*2.-1.;
    vec3 col;
    float width;
    vec3 p=project(path((float(gl_InstanceID)+end)/params.w,col,width));
    vec3 next=project(path((float(gl_InstanceID)+end+.2)/params.w,col,width));
    vec2 dir=next.xy/max(next.z,.1)-p.xy/max(p.z,.1);
    vec2 normal=vec2(-dir.y,dir.x)/max(length(dir),.0000001);
    gl_Position=clipPosition(p);
    gl_Position.xy+=normal*width*across*p.z*screen.z*2./screen.xy;
    softness=params.x==0.?1.:0.;
    radiance=col*screen.w;
}`;
export const silk = `#version 300 es
precision highp float;
in vec3 radiance;
in float across;
flat in float softness;
out vec4 color;
void main() {
    float d=across*across;
    float glow=mix(exp(-21.*d)+.16*exp(-4.*d),exp(-4.6*d),softness);
    color=vec4(radiance*glow,1.);
}`;
