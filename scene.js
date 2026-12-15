import { createRenderer } from './renderer.js';
import * as tree from './shaders.js';
import * as effects from './effects.js';
import * as jewels from './jewels.js';

const clamp = (x) => Math.min(1, Math.max(0, x));
export function smooth(from, to, value) {
    const p = clamp((value - from) / (to - from));
    return p * p * (3 - 2 * p);
}

// Original start time, horizontal offset, elevation, and radius.
const bursts = [
    [10.75, -8.35, 5.85, 2.76],
    [11.45, 8.55, 6.1, 2.96],
    [12.55, -8.65, 6.25, 2.68],
    [13.35, 8.25, 5.65, 2.84],
    [14.55, -8.1, 6.0, 2.74],
    [15.25, 8.2, 6.15, 2.88],
    [16.15, -8.05, 5.8, 2.8],
    [16.55, 8.25, 5.95, 2.86],
];

function cameraFrame(t, canvas, controls, path) {
    const time = Math.min(18, t) * 120;
    const index = Math.min(path.count - 2, Math.floor(time));
    const sample = (k) => {
        const start = path.data[index * 8 + k];
        return start + (path.data[index * 8 + k + 8] - start) * (time - index);
    };
    const aspect = canvas.width / canvas.height;
    const framing = Math.min(1, aspect / 0.92);
    const scale = (canvas.height / 720) * framing;
    const distance = sample(0);
    const yaw = sample(1) + controls.yaw + Math.max(0, t - 18) * 0.12;
    const pitch = sample(2) + controls.pitch;
    const burst = clamp((t - 9.55) / 5);
    const orbit = 3.6 * (burst < 0.5 ? 4 * burst ** 3 : 1 - 4 * (1 - burst) ** 3);
    const relative = -0.52 * orbit - 0.12 * Math.max(0, t - 9.55);
    const u = clamp((t - 2.65) / 6.3);
    const growth = u * (1 - 0.15 * (1 - u) ** 2);
    // Reserve the lower part of a landscape frame for the closing inscription.
    const finale = smooth(13.6, 16.4, t) * smooth(.72, 1.3, aspect);
    const focal = sample(6) * scale * controls.zoom * (1 - .105 * finale);
    return {
        scale,
        lens: [distance, yaw, pitch, sample(7)],
        view: [sample(4), sample(3) - .59 * finale, focal, relative],
        motion: [t, growth, smooth(2.65, 3.45, t), smooth(8.35, 9.45, t)],
    };
}

export function makeScene(gl, data) {
    const renderer = createRenderer(gl, data);
    function points(source, geometry, helpers = '') {
        const vertex = tree.mote + helpers + 'void main(){float id=float(gl_VertexID);\n' + source + '}';
        return renderer.object(vertex, tree.sparkle, geometry);
    }
    const dust = points(effects.dust, data.dust);
    const comet = points(effects.comet, { count: 7503 });
    const core = points(effects.core, data.core);
    const flash = points(effects.flash, { count: 1 });
    const ocean = points(tree.disc, data.disc);
    const wave = points(tree.tide, data.wave);
    const shadow = renderer.object(tree.camera + tree.shadow, tree.needles, { count: 64 * 22 }, true);
    const boughs = renderer.object(tree.branch, tree.needles, data.bough, true);
    const lights = points(tree.treeLights, data.tree);
    const gems = points(tree.gems, data.flare);
    const ring = points(effects.ringDust, data.ring);
    const heads = points(effects.trail, { count: 2812 }, effects.paths);
    const crown = points(tree.crown, data.crown);
    const fireworks = points(effects.fireworks, { count: 1141 });
    const bokeh = points(tree.bokeh, data.bokeh);
    const stars = points(jewels.skyStars, { count: 3600 });
    const snow = renderer.object(tree.camera + jewels.snowfall, jewels.snowCrystal, { count: 184 });
    const baubles = renderer.object(tree.camera + jewels.baubles, jewels.glass, data.ornaments);
    const topper = renderer.object(tree.camera + jewels.star, jewels.facet, { count: 10 }, true);
    const segments = 640;
    const curves = renderer.object(
        tree.camera + effects.paths + effects.curves,
        effects.silk,
        { count: segments },
        true,
    );
    renderer.link();

    function render(t, controls) {
        const frame = cameraFrame(t, gl.canvas, controls, data.camera);
        const [, growth, , orb] = frame.motion;
        const curve = (kind, lane, thread = 0) => curves(frame, [kind, lane, thread, segments]);
        renderer.begin();
        stars(frame);
        if (t < 2.55) {
            const collapse = smooth(1.25, 2.22, t);
            const y = 1.85 + 0.8 * smooth(0.65, 1.72, t) - 2.4 * clamp((t - 1.78) / 0.44) ** 2.35;
            const fade = 1 - smooth(2.25, 2.52, t);
            core(frame);
            flash(frame, [
                y,
                fade * 0.85,
                Math.min(420, 2200 / frame.lens[0]) * (1 - 0.35 * collapse),
                3,
            ]);
            if (t < 2.28) {
                dust(frame, [0, 0, 0, 0]);
                dust(frame, [1, 0, 0, 0]);
                comet(frame);
            }
        }
        if (t >= 2.15) {
            ocean(frame);
            for (let i = 0; i < 5; i++) curve(3, i);
        }
        if (t >= 2.18 && t < 4.35) {
            wave(frame);
            if (t < 3.3) {
                const intensity = Math.exp(-(((t - 2.24) / 0.28) ** 2)) * smooth(2.18, 2.24, t);
                flash(frame, [0.55, intensity * 3, 850, 3]);
                for (let i = 0; i < 4; i++) curve(5, i);
            }
        }
        if (t >= 2.65) {
            if (t > 9.8) lights(frame, [1, 0, 0, 0]);
            renderer.solid();
            if (growth > 0.06) shadow(frame);
            boughs(frame, [0.83, 1.63, 0.2, 0.46]);
            boughs(frame, [1, 0, 0, 1]);
            baubles(frame);
            renderer.additive();
            // The source layers light emitted through gaps in the needles
            // using distance from the tree axis, rather than leaf depth.
            gl.disable(gl.DEPTH_TEST);
            lights(frame, [0, 0, 0, 0]);
            gems(frame);
            gl.enable(gl.DEPTH_TEST);
            for (let lane = 0; lane < 2; lane++) {
                if (growth < 0.998) curve(0, lane);
                if (growth > 0.45) {
                    curve(1, lane);
                    curve(1, lane, 1);
                    if (lane === 0) curve(1, lane, -1);
                }
            }
            if (growth < 0.998) {
                heads(frame);
                flash(frame, [
                    1.1 + 6.42 * (growth * 0.99 + 0.04),
                    0.56 * frame.motion[2] * (1 - orb),
                    84,
                    1,
                ]);
            }
        }
        if (orb > 0) {
            renderer.solid();
            topper(frame);
            renderer.additive();
            curve(2, 0);
            curve(2, 1);
            ring(frame);
            const radius = (12.4 * 15) / Math.max(frame.lens[0], 3.5);
            flash(frame, [7.46, orb * (0.55 + 0.10 * Math.sin(t * 4.5)), radius * 16, 4]);
        }
        if (t >= 9.55 && t < 17.9) {
            crown(frame);
            if (t < 10.58) {
                flash(frame, [7.46, 2 * Math.exp(-(((t - 9.61) / 0.24) ** 2)), 540, 1]);
                curve(4, 0);
                curve(4, 1);
            }
        }
        // Keep the tree alive after the original finale. Bring the bursts
        // inside the narrower field of view on a phone.
        const span = (gl.canvas.width / frame.view[2]) * frame.lens[0];
        for (const [start, x, y, r] of bursts) {
            const cycle = Math.floor((t - start) / 9);
            if (cycle < 0) continue;
            const birth = start + cycle * 9;
            if (t - birth < 1.15) {
                const side = Math.sign(x) * Math.min(Math.abs(x), span * 0.365);
                const lift = 1.92 * (1 - smooth(7, 16, span));
                fireworks(frame, [birth, side, y + lift, Math.min(r, span * 0.15)]);
            }
        }
        if (t > 3.2) snow(frame);
        bokeh(frame);
        renderer.present(frame.lens[1], t);
    }
    return { render, resize: renderer.resize };
}
