import { readScene } from './renderer.js';
import { makeScene, smooth } from './scene.js';

const canvas = document.querySelector('canvas');
const status = document.querySelector('#status');
const greeting = document.querySelector('#greeting');
const pause = document.querySelector('#pause');
const music = document.querySelector('audio');
const sound = document.querySelector('#sound');
const fullscreen = document.querySelector('#fullscreen');
const controls = { yaw: 0, pitch: 0, zoom: 1 };
const touches = new Map();
let elapsed = 0;
let paused = false;
let scene;
let previous;
let musicEnabled = false;
let idleTimer;
let frameId = null;

function requestFrame() {
    if (scene && !document.hidden && frameId === null) {
        frameId = requestAnimationFrame(frame);
    }
}

function resize() {
    if (!scene) return;
    const w = canvas.clientWidth,
        h = canvas.clientHeight;
    if (!w || !h) return;
    const cap = matchMedia('(pointer:coarse)').matches ? 3000000 : 8294400;
    const ratio = Math.min(
        Math.max(devicePixelRatio, 1.5),
        Math.sqrt(cap / (w * h)),
        4096 / Math.max(w, h),
    );
    const width = Math.round(w * ratio);
    const height = Math.round(h * ratio);
    if (width !== canvas.width || height !== canvas.height || previous === undefined) {
        scene.resize(width, height);
        requestFrame();
    }
}

function frame(now) {
    frameId = null;
    if (!scene || document.hidden) return;
    if (!paused && previous !== undefined) {
        if (musicEnabled && !music.paused && music.readyState >= 2) {
            elapsed = music.currentTime;
        } else {
            elapsed += Math.min(0.1, (now - previous) / 1000);
        }
    }
    previous = now;
    scene.render(elapsed, controls);
    greeting.style.opacity = smooth(14.8, 16, elapsed);
    if (!paused) requestFrame();
}

function showControls() {
    clearTimeout(idleTimer);
    document.body.classList.remove('idle');
    if (!paused) idleTimer = setTimeout(() => document.body.classList.add('idle'), 3200);
}
function label(button, name) {
    button.title = name;
    button.setAttribute('aria-label', name);
}
function setPause(value) {
    paused = value;
    previous = undefined;
    syncMusic();
    requestFrame();
    label(pause, paused ? '继续' : '暂停');
    pause.classList.toggle('paused', paused);
    showControls();
}
function zoom(factor) {
    controls.zoom = Math.max(0.6, Math.min(2.6, controls.zoom * factor));
    requestFrame();
}
function resetView() {
    Object.assign(controls, { yaw: 0, pitch: 0, zoom: 1 });
    requestFrame();
}
function pinchDistance() {
    const [a, b] = touches.values();
    return Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY);
}
canvas.addEventListener('pointerdown', (event) => {
    canvas.setPointerCapture(event.pointerId);
    touches.set(event.pointerId, event);
    showControls();
});
canvas.addEventListener('pointermove', (event) => {
    showControls();
    const last = touches.get(event.pointerId);
    if (!last) return;
    const distance = touches.size === 2 ? pinchDistance() : 0;
    touches.set(event.pointerId, event);
    if (distance > 0) {
        zoom(pinchDistance() / distance);
    } else if (touches.size === 1) {
        controls.yaw -= ((event.clientX - last.clientX) * 5) / canvas.clientWidth;
        const pitch = controls.pitch + ((event.clientY - last.clientY) * 3) / canvas.clientHeight;
        controls.pitch = Math.max(-0.65, Math.min(0.75, pitch));
        requestFrame();
    }
});
canvas.addEventListener('lostpointercapture', (event) => touches.delete(event.pointerId));
canvas.addEventListener(
    'wheel',
    (event) => {
        event.preventDefault();
        zoom(Math.exp(-event.deltaY * 0.001));
    },
    { passive: false },
);
canvas.addEventListener('dblclick', resetView);
pause.addEventListener('click', () => setPause(!paused));
function replay() {
    elapsed = 0;
    resetView();
    setPause(false);
}
document.querySelector('#replay').addEventListener('click', replay);

function updateSoundButton() {
    sound.setAttribute('aria-pressed', String(musicEnabled));
    label(sound, musicEnabled ? '关闭配乐' : '开启配乐');
}

// The static LAN server doesn't provide byte ranges. A local blob lets the
// browser seek to the current animation time even on the first play.
async function loadMusic() {
    try {
        const response = await fetch('./waltz.m4a');
        if (!response.ok) throw Error('Music request failed: ' + response.status);
        music.addEventListener('loadedmetadata', () => { sound.disabled = false; }, { once: true });
        music.addEventListener('error', () => {
            musicEnabled = false;
            sound.hidden = true;
        });
        music.src = URL.createObjectURL(await response.blob());
    } catch (error) {
        console.error(error);
        sound.hidden = true;
    }
}

function syncMusic() {
    if (!musicEnabled || paused || document.hidden || !scene || elapsed >= 18) {
        music.pause();
        return;
    }
    if (Math.abs(music.currentTime - elapsed) > .035) music.currentTime = elapsed;
    music.play().catch((error) => {
        if (error.name === 'AbortError') return;
        musicEnabled = false;
        updateSoundButton();
    });
}

sound.addEventListener('click', () => {
    musicEnabled = !musicEnabled;
    updateSoundButton();
    if (musicEnabled && elapsed >= 18) replay();
    else syncMusic();
    showControls();
});
music.addEventListener('ended', () => {
    musicEnabled = false;
    updateSoundButton();
});
fullscreen.hidden = !document.fullscreenEnabled;
fullscreen.addEventListener('click', async () => {
    if (document.fullscreenElement) await document.exitFullscreen();
    else await document.documentElement.requestFullscreen();
});
document.addEventListener('fullscreenchange', () => {
    label(fullscreen, document.fullscreenElement ? '退出全屏' : '全屏');
    fullscreen.classList.toggle('expanded', !!document.fullscreenElement);
});
document.addEventListener('keydown', (event) => {
    if (event.code === 'Space' && event.target === document.body) {
        event.preventDefault();
        setPause(!paused);
    }
});
document.addEventListener('visibilitychange', () => {
    previous = undefined;
    syncMusic();
    requestFrame();
});
window.addEventListener('resize', resize);
canvas.addEventListener('webglcontextlost', (event) => {
    event.preventDefault();
    cancelAnimationFrame(frameId);
    frameId = null;
    scene = null;
    music.pause();
    status.hidden = false;
    status.textContent = '正在恢复星空…';
});
canvas.addEventListener('webglcontextrestored', start);

async function start() {
    const gl = canvas.getContext('webgl2', { alpha: false, depth: false, antialias: false });
    if (!gl) {
        status.textContent = '请使用支持 WebGL 2 的浏览器并开启硬件加速';
        return;
    }
    try {
        const response = await fetch('./scene.bin');
        if (!response.ok) throw Error('Scene request failed: ' + response.status);
        scene = makeScene(gl, readScene(await response.arrayBuffer()));
        previous = undefined;
        resize();
        syncMusic();
        document.body.classList.add('ready');
        status.hidden = true;
        showControls();
    } catch (error) {
        console.error(error);
        status.textContent = '星空加载失败，请刷新重试';
    }
}
loadMusic();
start();
