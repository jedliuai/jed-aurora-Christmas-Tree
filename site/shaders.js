// Model space is Y-up. The source camera measures focal length in 720p pixels.
export const camera = `#version 300 es
precision highp float;
layout(location=0) in vec4 a;
layout(location=1) in vec4 b;
layout(location=2) in vec4 c;
uniform vec4 lens;    // distance, azimuth, pitch, roll
uniform vec4 view;    // target x/y, focal length, relative tree rotation
uniform vec4 screen;  // drawing buffer dimensions, pixel scale, inverse exposure
uniform vec4 motion;  // seconds, growth, canopy opacity, crown opacity
uniform vec4 params;
#define t motion.x
#define growth motion.y
#define canopy motion.z
#define orb motion.w
const float TAU = 6.283185307;
float sat(float x) { return clamp(x,0.,1.); }
float sq(float x) { return x*x; }
vec2 direction(float x) { return vec2(cos(x),sin(x)); }
vec2 rotate(vec2 p,float angle) {
    vec2 v=direction(angle);
    return vec2(dot(p,vec2(v.x,-v.y)),dot(p,v.yx));
}
vec3 polar(float r,float theta,float y) {
    return vec3(r*cos(theta),y,r*sin(theta));
}
vec3 tilt(vec3 p,float rx,float rz) {
    p.yz=rotate(p.yz,rx);
    p.xy=rotate(p.xy,rz);
    return p;
}
vec3 project(vec3 world) {
    world.xy-=view.xy;
    world.xz=rotate(world.xz,lens.y);
    world.yz=rotate(world.yz,lens.z);
    return vec3(rotate(world.xy,-lens.w),lens.x-world.z);
}
vec4 clipPosition(vec3 p) {
    return vec4(2.*p.xy*view.z/screen.xy,p.z-.70,p.z);
}
`;

export const mote = camera + `
out vec3 tint;
out float style;
float hash(float p) {
    vec3 v=fract(vec3(p)*vec3(.1031,.1030,.0973));
    v+=dot(v,v.yzx+33.33);
    return fract((v.x+v.y)*v.z);
}
const vec3 gold=vec3(1.95,1.48,.54);
const vec3 blue=vec3(.52,1.32,2.08);
const vec3 pink=vec3(1.96,.72,1.44);
vec3 palette(float f) { return f<.333?gold:(f<.666?blue:pink); }
void point(vec3 p,vec3 color,float size,float shape) {
    gl_Position=clipPosition(p);
    float pixels=size*screen.z;
    gl_PointSize=max(1.5,pixels);
    tint=color*screen.w*min(1.,sq(pixels/1.5));
    style=shape;
    if (max(max(tint.r,tint.g),tint.b)<.0001) gl_Position=vec4(2.,2.,2.,1.);
}
`;

// Styles: fine particle, faceted star, defocused light, glass orb with diffraction rays.
export const sparkle = `#version 300 es
precision highp float;
in vec3 tint;
in float style;
out vec4 color;
void main() {
    vec2 p=gl_PointCoord*2.-1.;
    float d=dot(p,p);
    if (d>1.) discard;
    if (style<.5) {
        color=vec4(tint*(exp(-8.5*d)+.15*exp(-3.8*d)),1.);
        return;
    }
    if (style>1.5 && style<2.5) {
        color=vec4(tint*(.46*exp(-6.5*d)+.54*exp(-30.*d)),1.);
        return;
    }
    float r=sqrt(d);
    vec2 q=abs(p);
    float axis=min(q.x,q.y);
    float diagonal=abs(q.x-q.y)*.707;
    float w=max(fwidth(p.x)*.42,.002);
    float spokes=exp(-axis/(w+.006*(1.-r)))*pow(1.-r,1.45);
    spokes+=.56*exp(-diagonal/(w+.007))*pow(max(0.,1.-r*1.47),2.);
    float mist=.03*exp(-d*12.)+.22*exp(-d*85.);
    float core=2.5*exp(-d*820.);
    if (style<1.5) {
        color=vec4(tint*(spokes*1.5+mist+core),1.);
    } else {
        float a=atan(p.y,p.x);
        float rays=pow(.5+.5*cos(24.*a+sin(9.*a)),4.)*.14;
        float glass=style>3.5?.18*exp(-d*28.):
            .36*exp(-d*125.)+1.25*exp(-pow(abs(r-.126)*83.,2.));
        float streak=exp(-q.y*190.)*(1.-r);
        color=vec4(tint*(glass+(.14+rays)*pow(1.-r,3.)+.48*streak+.32*spokes),1.);
    }
}`;

export const shadow = `
out vec3 wood;
void main() {
    float theta=float(gl_InstanceID%64+gl_VertexID%2)*TAU/64.+t*.25+view.w;
    float fraction=float(gl_InstanceID/64+gl_VertexID/2)/22.;
    float h=fraction*growth*.96;
    float radius=1.65*pow(1.-h*.95,1.2)*smoothstep(.06,.35,growth);
    radius*=1.-smoothstep(.70,1.,fraction);
    vec3 p=project(polar(radius,theta,.04+h*7.34));
    gl_Position=clipPosition(p);
    wood=vec3(.003,.011,.021)*(.75+.25*cos(theta*5.))*screen.w;
}`;

export const branch = camera + `
out vec3 wood;
void main() {
    float wave=.085*cos(2.*(b.w-(.25+a.w*3.15*TAU+t*1.45)))*(1.-smoothstep(.88,1.,growth));
    float unfold=smoothstep(0.,.26,growth+.12-a.w+wave);
    if (unfold<.03) {
        gl_Position=vec4(2.,2.,2.,1.);
        return;
    }
    vec3 from=a.xyz, to=b.xyz;
    // The inner whorl fills the gaps between needle clusters in the close-up.
    float scale=pow(unfold,.72)*params.x;
    float spin=t*.25+view.w+params.y;
    from.xz=rotate(from.xz,spin)*scale;
    to.xz=rotate(to.xz,spin)*scale;
    float drop=.26*(1.-unfold)+params.z*(1.-.6*a.w);
    from.y=max(.03,from.y-drop);
    to.y=max(.03,to.y-drop);
    vec3 p0=project(from), p1=project(to);
    vec2 delta=p1.xy/max(.1,p1.z)-p0.xy/max(.1,p0.z);
    vec2 normal=vec2(-delta.y,delta.x)/max(length(delta),.000001);
    float end=float(gl_VertexID/2);
    float side=float(gl_VertexID%2)*2.-1.;
    vec3 p=mix(p0,p1,end);
    float width=c.w==3.?6.5:(c.w==0.?4.:(c.w==1.?2.5:1.4));
    width*=mix(1.,.26,end)*clamp(13./max(p.z,1.),.94,1.36);
    gl_Position=clipPosition(p);
    gl_Position.xy+=normal*width*side*screen.z*p.z/screen.xy;
    float front=1.-smoothstep(-.15,.65,p.z-lens.x);
    float shade=mix(.31,1.,front)*unfold*canopy;
    float frost=smoothstep(.12,.8,length(to.xz))*(.5+.5*cos(b.w*3.+spin));
    vec3 needles=c.rgb*mix(vec3(.36,.52,.62),vec3(.89,1.08,1.14),end);
    needles+=vec3(.16,.22,.28)*end*frost*(c.w==2.?1.2:.16);
    wood=needles*shade*screen.w*params.w;
}`;

export const needles = `#version 300 es
precision highp float;
in vec3 wood;
out vec4 color;
void main(){ color=vec4(wood,1.); }`;

export const treeLights = `
    float wave=.075*sin(a.y-t*3.6+a.w*9.)*(1.-smoothstep(.88,1.,growth));
    float bloom=smoothstep(0.,.42,growth+.22-a.w+wave);
    float angle=a.y+t*.25-2.4*(1.-bloom)+view.w;
    vec3 pos=polar(a.x*pow(bloom,.68),angle,max(.02,a.z-(1.-bloom)*.28));
    float reflection=1.;
    if (params.x>0.) {
        pos.y=-pos.y*.58-.10;
        pos.x+=.10*sin(pos.y*8.+t*3.2);
        reflection=.14*sat(1.-abs(pos.y)/3.4)*smoothstep(9.8,12.,t);
    }
    vec3 p=project(pos);
    float edge=exp(-sq(a.w-growth)/.008)*(1.-smoothstep(.92,1.,growth));
    float pulse=exp(-sq(a.w-mod(t*.42,1.15))/.018)*smoothstep(.85,1.,growth);
    vec3 tintWave=1.+vec3(.60,.38,.10)*(1.1*edge+.85*pulse);
    float energy=canopy*bloom*(.72+.28*sin(t*7.5+c.x))*clamp(16./p.z,.55,1.4);
    energy*=mix(.09,1.,1.-smoothstep(.08,.55,p.z-lens.x));
    point(p,b.rgb*tintWave*(energy*.61*reflection),b.w*1.89,0.);
`;
export const gems = `
    float activeLight=sat((growth+.04-a.w)/.18);
    vec3 p=project(polar(a.x,a.y+t*.25+view.w,a.z));
    float tw=.34+.66*pow(.5+.5*sin(t*5.8+c.x),1.85);
    float radius=b.w*21.5*14.8/max(p.z,3.)*(.68+.42*tw);
    float visible=1.-smoothstep(.15,.45,p.z-lens.x);
    float sparkle=.26+.74*pow(tw,2.);
    point(p,b.rgb*activeLight*visible*sparkle,radius*2.65,1.);
`;
export const disc = `
    float r=a.x*mix(.78,1.,smoothstep(1.8,2.9,t));
    float th=a.y+t*.22/(1.+a.x*.22);
    float swell=sin(r*1.38-t*(2.4+.95/6.)+.55*sin(2.*th+t*.55));
    float second=sin(r*2.45-t*(3.8+1.35/6.)+3.*th);
    float y=.20+a.z+(.54*swell+.23*second)*clamp((r-.8)/2.2,.15,1.)*exp(-r*.042);
    vec3 p=project(polar(r,th,max(.02,y)));
    float light=smoothstep(2.15,2.75,t)*(.52+.95*pow(swell*.5+.5,1.45));
    light*=clamp(16./max(p.z,1.5),.48,1.42)*(.78+.22*sin(t*4.2+a.w));
    point(p,b.rgb*.072*light,b.w*1.26,0.);
`;
export const tide = `
    float dt=max(t-2.2,0.);
    float r=mix(.18,a.x*1.48,1.-pow(1.-sat(dt/1.32),3.25));
    float th=a.y+dt*.65/(1.+.22*r);
    float front=.5+13.3*(1.-pow(1.-sat(dt/1.25),3.1));
    float band=exp(-sq(r-front)/3.2-dt*.62);
    float height=2.35*smoothstep(.02,.16,dt)*band*(.72+.28*sin(th*5.-dt*4.5));
    float crest=sin(r*2.15-dt*10.2);
    float y=.55+height+1.15*crest*exp(-r*.085-dt*.34)+a.z*1.35
           +.36*sin(r*3.8-dt*14.+3.*th)*exp(-r*.12-dt*.40);
    vec3 p=project(polar(r,th,max(.05,y)));
    float fade=smoothstep(2.18,2.27,t)*(1.-smoothstep(3.25,4.35,t));
    float light=(.78+.85*pow(crest*.5+.5,1.45)+1.95*band)*fade;
    light*=(.72+.28*sin(12.*t+a.w))*clamp(17./max(1.4,p.z),.6,1.85);
    bool glint=gl_VertexID%211==0 && band>.35;
    point(p,b.rgb*light*mix(.32,.15,smoothstep(.65,1.85,dt)),glint?42.:b.w,glint?1.:0.);
`;
export const crown = `
    float dt=max(t-9.55,0.);
    float drag=(1.-exp(-dt*2.85))/1.12+.075*min(dt,4.5);
    vec3 pos=a.xyz*a.w*drag;
    pos.y+=7.46-c.y*pow(max(0.,dt-.55),1.22)*.72;
    pos.xz+=smoothstep(.9,2.6,dt)*.24*vec2(sin(t*1.5+c.x),cos(t*1.3+c.x));
    pos.xz=rotate(pos.xz,dt*(1.15+1.25/(.8+.24*(length(pos.xz)+.30))));
    vec3 p=project(pos);
    float fade=smoothstep(0.,.08,dt)*(1.-smoothstep(15.2,17.9,t))*sat((pos.y-.02)/.55);
    float intensity=(.64+.36*sin(t*9.5+c.x))*clamp(16./max(p.z,1.6),.5,1.45);
    float near=1.-smoothstep(6.,11.,p.z);
    float size=clamp(b.w*15.5/max(p.z,1.),2.4,32.);
    point(p,b.rgb*fade*intensity*(.20-.105*near),size*1.19,near>.6?2.:0.);
`;
export const bokeh = `
    vec3 pos=a.xyz;
    pos.y=mod(pos.y-t*.24,6.8)-.2;
    pos.x+=.28*sin(t*.6+a.w);
    vec3 p=project(pos);
    float near=1.-smoothstep(3.2,7.8,p.z);
    point(p,b.rgb*near*.16,32.+near*50.,2.);
`;
