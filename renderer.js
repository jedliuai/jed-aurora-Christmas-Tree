const fullscreen = `#version 300 es
out vec2 uv;
void main() {
    uv = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2);
    gl_Position = vec4(uv * 2.0 - 1.0, 0., 1.);
}`;

const downsample = `#version 300 es
precision highp float;
uniform sampler2D source;
uniform vec2 delta;
uniform float threshold;
in vec2 uv;
out vec4 color;
void main() {
    vec3 sum = 4.0 * texture(source,uv).rgb;
    sum += texture(source,uv+delta).rgb + texture(source,uv-delta).rgb;
    vec2 d = vec2(delta.x,-delta.y);
    sum += texture(source,uv+d).rgb + texture(source,uv-d).rgb;
    color = vec4(max(sum * .125 - threshold,0.),1.);
}`;

const composite = `#version 300 es
precision highp float;
uniform sampler2D source, glow1, glow2, glow3, sky;
uniform float pan, aspect, exposure, seconds;
in vec2 uv;
out vec4 color;
void main() {
    vec2 skyUV = vec2((uv.x-.5)*min(aspect*.5625,1.)+.5-pan, uv.y);
    vec3 bg = texture(sky,skyUV).rgb * .03113;
    // A slow, translucent polar veil behind the model. Its folds travel more
    // slowly than the stars so that the sky retains depth during the orbit.
    float u = (uv.x-.5)*aspect + .65*pan;
    float arc = uv.y-.74-.13*sin(3.3*u+.23*seconds)-.045*sin(8.1*u-.27*seconds);
    float curtain = .5+.5*sin(42.*u+.47*seconds+3.*sin(6.7*u+.31*seconds)+arc*4.);
    float veil = exp(-abs(arc)*8.) * (.47+.53*curtain);
    vec3 aurora = mix(vec3(.008,.048,.057),vec3(.041,.014,.065),.5+.5*sin(4.*u));
    bg += aurora*veil*(.23+.65*smoothstep(.08,.52,abs(uv.x-.5)));
    vec3 hdr = texture(source,uv).rgb + .38*texture(glow1,uv).rgb
             + .28*texture(glow2,uv).rgb + .22*texture(glow3,uv).rgb;
    vec3 x = hdr*exposure + bg * 1.42;
    float title = smoothstep(14.65,16.,seconds)*(1.-smoothstep(.10,.29,uv.y));
    float center = 1.-smoothstep(.13,.42,abs(uv.x-.5));
    x *= 1.-.89*title*center;
    x *= 1.-.35*smoothstep(.23,.71,length(uv-.5));
    vec3 mapped = (x*(2.51*x+.03))/(x*(2.43*x+.59)+.14);
    color = vec4(pow(mapped,vec3(1./2.2)),1.);
}`;

export function readScene(buffer) {
    const size = new DataView(buffer).getUint32(0, true);
    const index = JSON.parse(new TextDecoder().decode(new Uint8Array(buffer, 4, size)));
    const scene = {};
    for (const [key, [offset, count, width]] of Object.entries(index)) {
        const Type = key === 'camera' ? Float32Array : key === 'sky' ? Uint8Array : Uint16Array;
        scene[key] = { count, width, data: new Type(buffer, 4 + size + offset, count * width) };
    }
    return scene;
}

export function createRenderer(gl, scene) {
    const hdr =
        gl.getExtension('EXT_color_buffer_float') || gl.getExtension('EXT_color_buffer_half_float');
    const exposure = hdr ? 1 : 1.5;
    const programs = [];
    const buffers = new Map();
    const targets = [];
    let width, height;

    function program(vertex, fragment) {
        const handle = gl.createProgram();
        for (const [type, source] of [
            [gl.VERTEX_SHADER, vertex],
            [gl.FRAGMENT_SHADER, fragment],
        ]) {
            const shader = gl.createShader(type);
            gl.shaderSource(shader, source);
            gl.compileShader(shader);
            gl.attachShader(handle, shader);
            gl.deleteShader(shader);
        }
        gl.linkProgram(handle);
        const locations = {};
        const result = { handle, locations };
        programs.push(result);
        return result;
    }

    function link() {
        for (const { handle, locations } of programs) {
            if (!gl.getProgramParameter(handle, gl.LINK_STATUS)) {
                const errors = gl.getAttachedShaders(handle).map((s) => gl.getShaderInfoLog(s));
                throw Error(errors.join('\n') + gl.getProgramInfoLog(handle));
            }
            for (let i = 0; i < gl.getProgramParameter(handle, gl.ACTIVE_UNIFORMS); i++) {
                const { name } = gl.getActiveUniform(handle, i);
                locations[name] = gl.getUniformLocation(handle, name);
            }
        }
    }

    function texture(internal, w, h, format, type, pixels = null) {
        const tex = gl.createTexture();
        gl.bindTexture(gl.TEXTURE_2D, tex);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, pixels ? gl.REPEAT : gl.CLAMP_TO_EDGE);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
        gl.texImage2D(gl.TEXTURE_2D, 0, internal, w, h, 0, format, type, pixels);
        return tex;
    }
    const sky = texture(gl.RGB8, 1280, 720, gl.RGB, gl.UNSIGNED_BYTE, scene.sky.data);
    const blur = program(fullscreen, downsample);
    const finish = program(fullscreen, composite);

    function resize(w, h) {
        width = gl.canvas.width = w;
        height = gl.canvas.height = h;
        for (const target of targets) {
            gl.deleteTexture(target.tex);
            gl.deleteFramebuffer(target.fbo);
            if (target.depth) gl.deleteRenderbuffer(target.depth);
        }
        targets.length = 0;
        for (let level = 0; level <= 5; level++) {
            const w0 = Math.max(1, w >> level),
                h0 = Math.max(1, h >> level);
            const fbo = gl.createFramebuffer();
            gl.bindFramebuffer(gl.FRAMEBUFFER, fbo);
            const tex = texture(
                hdr ? gl.RGBA16F : gl.RGBA8,
                w0,
                h0,
                gl.RGBA,
                hdr ? gl.HALF_FLOAT : gl.UNSIGNED_BYTE,
            );
            gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex, 0);
            const target = { w: w0, h: h0, fbo, tex };
            if (!level) {
                target.depth = gl.createRenderbuffer();
                gl.bindRenderbuffer(gl.RENDERBUFFER, target.depth);
                gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT24, w, h);
                gl.framebufferRenderbuffer(
                    gl.FRAMEBUFFER,
                    gl.DEPTH_ATTACHMENT,
                    gl.RENDERBUFFER,
                    target.depth,
                );
            }
            if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE) {
                throw Error('Incomplete scene framebuffer');
            }
            targets.push(target);
        }
    }

    // Each object shares one GPU buffer across its passes, e.g. lights and their reflection.
    function object(vertex, fragment, geometry, instanced = false) {
        const { handle, locations: u } = program(vertex, fragment);
        const vao = gl.createVertexArray();
        gl.bindVertexArray(vao);
        const { data, count, width: stride } = geometry;
        if (data) {
            if (!buffers.has(data)) {
                const buffer = gl.createBuffer();
                gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
                gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW);
                buffers.set(data, buffer);
            }
            gl.bindBuffer(gl.ARRAY_BUFFER, buffers.get(data));
            const bytes = data.BYTES_PER_ELEMENT;
            for (let k = 0; k < stride; k += 4) {
                const slot = k / 4;
                gl.enableVertexAttribArray(slot);
                gl.vertexAttribPointer(
                    slot,
                    Math.min(4, stride - k),
                    bytes === 2 ? gl.HALF_FLOAT : gl.FLOAT,
                    false,
                    stride * bytes,
                    k * bytes,
                );
                if (instanced) gl.vertexAttribDivisor(slot, 1);
            }
        }
        return (frame, params) => {
            gl.useProgram(handle);
            gl.bindVertexArray(vao);
            gl.uniform4fv(u.lens, frame.lens);
            gl.uniform4fv(u.view, frame.view);
            gl.uniform4fv(u.motion, frame.motion);
            gl.uniform4f(u.screen, width, height, frame.scale, 1 / exposure);
            if (params) gl.uniform4fv(u.params, params);
            if (instanced) gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, count);
            else gl.drawArrays(gl.POINTS, 0, count);
        };
    }

    function begin() {
        gl.bindFramebuffer(gl.FRAMEBUFFER, targets[0].fbo);
        gl.viewport(0, 0, width, height);
        gl.enable(gl.DEPTH_TEST);
        gl.depthMask(true);
        gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
        additive();
    }
    function additive() {
        gl.enable(gl.BLEND);
        gl.blendFunc(gl.ONE, gl.ONE);
        gl.depthMask(false);
    }
    function solid() {
        gl.disable(gl.BLEND);
        gl.depthMask(true);
    }

    function sample(location, unit, tex) {
        gl.activeTexture(gl.TEXTURE0 + unit);
        gl.bindTexture(gl.TEXTURE_2D, tex);
        gl.uniform1i(location, unit);
    }

    function present(yaw, seconds) {
        gl.disable(gl.DEPTH_TEST);
        gl.disable(gl.BLEND);
        gl.bindVertexArray(null);
        gl.useProgram(blur.handle);
        for (let level = 1; level < targets.length; level++) {
            const { fbo, w, h } = targets[level];
            const previous = targets[level - 1];
            gl.bindFramebuffer(gl.FRAMEBUFFER, fbo);
            gl.viewport(0, 0, w, h);
            sample(blur.locations.source, 0, previous.tex);
            gl.uniform2f(blur.locations.delta, 1 / previous.w, 1 / previous.h);
            gl.uniform1f(blur.locations.threshold, level === 1 ? 0.23 / exposure : 0);
            gl.drawArrays(gl.TRIANGLES, 0, 3);
        }
        gl.bindFramebuffer(gl.FRAMEBUFFER, null);
        gl.viewport(0, 0, width, height);
        gl.useProgram(finish.handle);
        const u = finish.locations;
        sample(u.source, 0, targets[0].tex);
        sample(u.glow1, 1, targets[2].tex);
        sample(u.glow2, 2, targets[4].tex);
        sample(u.glow3, 3, targets[5].tex);
        sample(u.sky, 4, sky);
        gl.uniform1f(u.pan, (yaw * 1.15) / (2 * Math.PI));
        gl.uniform1f(u.aspect, width / height);
        gl.uniform1f(u.exposure, exposure);
        gl.uniform1f(u.seconds, seconds);
        gl.drawArrays(gl.TRIANGLES, 0, 3);
    }
    return { object, link, resize, begin, solid, additive, present };
}
