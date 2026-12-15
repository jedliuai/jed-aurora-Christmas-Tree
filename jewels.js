// The ten triangular faces meet at a raised center. Project the actual
// vertices so that the cut gold facets catch different light as the lens turns.
export const star = `
out vec3 faceColor;
out vec3 barycentric;
void main() {
    int facet = gl_InstanceID;
    float angle = float(facet) * TAU / 10.;
    float size = .345 * smoothstep(8.35, 9.24, t);
    float inner = .454;
    vec3 left = vec3(sin(angle), cos(angle), 0.) * (facet%2==0 ? 1. : inner);
    vec3 right = vec3(sin(angle+TAU/10.), cos(angle+TAU/10.), 0.) * (facet%2==0 ? inner : 1.);
    vec3 apex = vec3(0.,.008,.34);
    vec3 normal = normalize(cross(right-apex,left-apex));
    float turn = .45*sin(lens.y+view.w+t*1.15);
    normal.xz = rotate(normal.xz,turn);
    vec3 light = normalize(vec3(.85*cos(t*1.52),.66*sin(t*1.52),.74));
    float lambert = sat(dot(normal,light));
    float glint = pow(sat(dot(normal,normalize(light+vec3(0.,0.,1.)))),32.);
    faceColor = (mix(vec3(.38,.105,.009),vec3(1.8,1.14,.32),lambert)
                + glint*vec3(2.25,2.12,1.7))*orb*screen.w;
    vec3 point = gl_VertexID==0 ? apex : (gl_VertexID==1 ? left : right);
    barycentric = gl_VertexID==0 ? vec3(1,0,0) : (gl_VertexID==1 ? vec3(0,1,0) : vec3(0,0,1));
    point.xz = rotate(point.xz,turn);
    gl_Position = clipPosition(project(vec3(0.,7.46,0.))+point*size*vec3(1.,1.,-1.));
}`;

export const facet = `#version 300 es
precision highp float;
in vec3 faceColor;
in vec3 barycentric;
out vec4 color;
void main() {
    vec3 edge = 1.-smoothstep(vec3(0.),max(fwidth(barycentric)*1.2,vec3(.018)),barycentric);
    float rim = max(edge.x,max(edge.y,edge.z)*.5);
    color = vec4(faceColor*(.55+.7*barycentric.x)+vec3(1.,.80,.45)*rim,1.);
}`;

// Use the same growth wave as the needles so the baubles stay attached.
export const baubles = `
out vec3 enamel;
out float shine;
void main() {
    float wave=.085*cos(2.*(b.x-(.25+a.w*3.15*TAU+t*1.45)))*(1.-smoothstep(.88,1.,growth));
    float unfold=smoothstep(0.,.26,growth+.12-a.w+wave);
    float visible=smoothstep(.45,.98,unfold);
    float theta = b.x+t*.25+view.w;
    float radius = (.106+.018*sin(4.*b.x))*(1.-a.w*.43)*visible;
    float swing = .10*sin(t*1.7+b.x);
    vec3 pos = a.xyz;
    pos.xz = rotate(pos.xz,t*.25+view.w)*pow(unfold,.72);
    pos.y -= 1.44*radius+.26*(1.-unfold);
    pos.xz += direction(theta+1.57)*swing*radius;
    vec3 p = project(pos);
    float phase = float(gl_VertexID%7);
    enamel = phase<3. ? vec3(.64,.021,.051) :
             (phase<5. ? vec3(.84,.342,.043) : vec3(.028,.24,.34));
    shine = .5+.5*cos(theta+lens.y+t*.35);
    gl_Position = clipPosition(p);
    gl_PointSize = max(1.,3.15*radius*view.z/max(p.z,.35));
    if (visible<.04 || p.z>lens.x+.24)
        gl_Position=vec4(2.,2.,2.,1.);
}`;

export const glass = `#version 300 es
precision highp float;
in vec3 enamel;
in float shine;
out vec4 color;
void main() {
    vec2 p=(gl_PointCoord-.5)*3.15;
    if (abs(p.x)<.18 && p.y<-.93 && p.y>-1.24) {
        color=vec4(vec3(.96,.52,.16)*(.65+.24*cos(45.*p.x)),1.);
        return;
    }
    if (abs(p.x)<.035 && p.y<=-1.24) {
        color=vec4(.63,.41,.19,1.);
        return;
    }
    float r2=dot(p,p);
    if (r2>1.) discard;
    vec3 n=vec3(p,sqrt(1.-r2));
    float fresnel=pow(1.-n.z,2.4);
    float diffuse=max(0.,dot(n,normalize(vec3(-.52,-.74,.46))));
    float spec=pow(max(0.,dot(n,normalize(vec3(-.46+.20*shine,-.56,.8)))),52.);
    float stripe=exp(-pow(abs(p.y+.16*n.z)*35.,2.));
    float reflection=exp(-pow(abs(p.y-.62*n.z)*6.,2.))*.19;
    vec3 surface=enamel*(.12+diffuse+.6*fresnel+reflection);
    surface+=vec3(1.,.72,.32)*stripe*.58+vec3(.62,.82,1.)*fresnel*.64;
    surface+=vec3(1.,.95,.84)*spec*2.1;
    color=vec4(surface,1.);
}`;

export const skyStars = `
    float azimuth=hash(id+12.)*TAU;
    float elevation=hash(id+329.)*1.53-.54;
    vec3 pos=polar(76.,azimuth,76.*tan(elevation));
    vec3 p=project(pos);
    float kind=hash(id+104.);
    float phase=TAU*hash(id+76.);
    float flicker=.48+.52*sq(.5+.5*sin(t*(1.+kind)+phase));
    vec3 light=mix(vec3(.55,.77,1.),vec3(1.,.8,.54),hash(id+731.));
    float magnitude=pow(kind,6.);
    point(p,light*flicker*(.042+.42*magnitude),1.6+3.3*magnitude,0.);
`;

export const snowfall = `
out float angle;
out float luminosity;
out float blur;
void main() {
    float id=float(gl_VertexID);
    float seed=fract(sin(id*64.33+54.)*1276.29);
    float offset=fract(sin(id*7.31+5.)*4731.28);
    float depth=fract(sin(id*27.+97.)*1297.87);
    float age=fract(offset+t*(.037+.037*depth));
    vec3 pos=polar(3.4+depth*10.,seed*TAU,12.-age*13.);
    pos.x+=.41*sin(t*.71+offset*TAU)+.16*tan(.55*cos(t+id));
    pos.z+=.29*cos(t*.59+id);
    vec3 p=project(pos);
    gl_Position=clipPosition(p);
    float size=clamp(152./max(p.z,1.),4.,39.);
    gl_PointSize=size*screen.z;
    angle=t*(.35+.53*offset)+seed*TAU;
    float fade=smoothstep(.0,.12,age)*(1.-smoothstep(.82,1.,age));
    float depthFade=smoothstep(1.8,5.,p.z)*(1.-smoothstep(19.,27.,p.z));
    luminosity=fade*depthFade*smoothstep(3.2,5.8,t)*(.11+.28*offset)*screen.w;
    blur=1.-smoothstep(3.,6.,p.z);
}`;

export const snowCrystal = `#version 300 es
precision highp float;
in float angle;
in float luminosity;
in float blur;
out vec4 color;
void main() {
    vec2 p=gl_PointCoord*2.-1.;
    float r=length(p);
    if(r>1.) discard;
    float sector=abs(mod(atan(p.y,p.x)+angle+.523599,1.047198)-.523599);
    vec2 q=r*vec2(cos(sector),sin(sector));
    float branch=abs(q.y-abs(q.x-.49)*1.07);
    float twig=abs(q.y-(q.x-.69)*1.23);
    float d=min(q.y,min(branch,twig)+max(0.,q.y-.21));
    float line=1.-smoothstep(.012,.044+fwidth(p.x)*.72,d);
    float light=mix(line*(1.-smoothstep(.74,1.,r)),.48*exp(-r*r*3.5),blur);
    color=vec4(vec3(.74,.88,1.)*luminosity*light,1.);
}`;
