#!/usr/bin/env python3
"""
Cosmic Crystalline Christmas Tree Renderer v2.6 (Deep Dark Nebula Sky + Few Large Staggered Couture Skirt Tiers)
Upgrades:
  1. Deeper, Darker Obsidian-Blue-Gold Volumetric Nebula Sky (背景压暗, 主体高光更通透立体)
  2. Tree Body Composed of Only 6 Large Overlapping Staggered-Height Sculpted Skirt Drapes (仅用6片错落大裙摆构成完整树体)
  3. Preserved Heavy 4-Face 3D Forged Metallic Rings (Shot 1) + Concentric Base Ripples (Shots 2-6)
"""

import math
import os
import time
import cv2
import numpy as np

WIDTH = 1280
HEIGHT = 720
FPS = 30
DURATION = 18.0
TOTAL_FRAMES = int(FPS * DURATION)

OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))
STORYBOARD_PNG = os.path.join(OUTPUT_DIR, "christmas_tree_keyframes_preview.png")


# =============================================================================
# Math & Color Utilities
# =============================================================================
def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


def smoothstep(e0, e1, x):
    t = clamp((x - e0) / max(e1 - e0, 1e-8), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def ease_out_cubic(t):
    t = clamp(t)
    return 1.0 - (1.0 - t) ** 3


def ease_in_out_cubic(t):
    t = clamp(t)
    return 4.0 * t * t * t if t < 0.5 else 1.0 - ((-2.0 * t + 2.0) ** 3) / 2.0


def lerp(a, b, t):
    return a + (b - a) * t


def blue_gold_palette(u):
    u = np.mod(u, 1.0)
    stops = np.array([
        [1.18, 0.90, 0.42],
        [0.92, 0.64, 0.24],
        [0.16, 0.44, 0.96],
        [0.52, 0.78, 1.15],
        [1.18, 0.90, 0.42],
    ], dtype=np.float32)
    pos = u * 4.0
    idx = np.floor(pos).astype(np.int32)
    frac = (pos - idx)[..., None]
    frac = frac * frac * (3.0 - 2.0 * frac)
    return stops[idx] * (1.0 - frac) + stops[idx + 1] * frac


# =============================================================================
# Shared Geometry Definition: 8 Rhythmic Overlapping A-Line Skirts (主次分明+投影叠接)
# =============================================================================
# Non-uniform rhythmic spacing: wider grand drapes at bottom, tighter crisp tiers near apex.
# (y_top, y_hem, r_top, r_hem, phase_tilt, tilt_amp, l_freq, l_amp)
SKIRT_LAYERS = [
    (1.48, 0.10, 0.70, 3.80, 0.20, 0.16, 14, 0.26),  # 0: Grand floor-sweeping base skirt
    (2.34, 0.96, 0.58, 3.18, 1.95, 0.16, 12, 0.22),  # 1: Lower-mid wide drape
    (3.12, 1.82, 0.46, 2.58, 3.70, 0.14, 11, 0.19),  # 2: Mid drape
    (3.84, 2.64, 0.36, 2.02, 5.45, 0.12, 10, 0.16),  # 3: Mid-upper drape
    (4.46, 3.38, 0.26, 1.50, 1.25, 0.10,  9, 0.13),  # 4: Upper drape
    (5.00, 4.04, 0.18, 1.04, 3.00, 0.08,  8, 0.10),  # 5: Sub-crown drape
    (5.46, 4.62, 0.10, 0.64, 4.75, 0.05,  7, 0.07),  # 6: High crown drape
    (5.84, 5.14, 0.03, 0.32, 0.85, 0.03,  5, 0.04),  # 7: Spire tip
]


def eval_skirt_surface(layer_spec, th, v_frac):
    y_top, y_hem, r_top, r_hem, phase_tilt, tilt_amp, l_freq, l_amp = layer_spec
    v = np.maximum(v_frac, 0.0)
    r_base = r_top + (r_hem - r_top) * np.power(v, 0.88)
    y_base = y_top + (y_hem - y_top) * np.power(v, 1.32)

    stagger_y = (
        tilt_amp * np.sin(th * 2.0 + phase_tilt)
        + (tilt_amp * 0.50) * np.cos(th * 3.0 - phase_tilt * 1.3)
    ) * v
    stagger_r = 0.065 * np.sin(th * 2.0 + phase_tilt) * v

    petal = np.abs(np.sin(0.5 * l_freq * th + phase_tilt))
    r_petal = l_amp * np.power(v, 1.25) * petal
    y_petal = -0.22 * l_amp * np.power(v, 1.45) * petal

    return r_base * (1.0 + stagger_r) + r_petal, y_base + stagger_y + y_petal


# =============================================================================
# Deep Dark Volumetric Blue-Bronze-Obsidian Nebula Sky (压暗背景，凸显主树与星环)
# =============================================================================
def generate_reference_nebula_bg(w=WIDTH, h=HEIGHT, seed=108):
    """
    Deep, velvety obsidian-dark cosmic sky with low-key painterly swirling amber-bronze
    and midnight-sapphire smoky clouds (darker version of image_353437.jpg for high contrast).
    """
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx / w) * 2.0 - 1.0
    ny = (yy / h) * 2.0 - 1.0

    def fbm(octaves=5, seed_off=0, start_g=(4, 6)):
        r = np.random.default_rng(seed + seed_off)
        acc = np.zeros((h, w), dtype=np.float32)
        amp = 0.55
        gh, gw = start_g
        for _ in range(octaves):
            grid = r.uniform(0.0, 1.0, (gh, gw)).astype(np.float32)
            grid_wrap = np.concatenate([grid, grid[:, :1]], axis=1)
            up = cv2.resize(grid_wrap, (w + w // gw, h), interpolation=cv2.INTER_CUBIC)[:, :w]
            acc += amp * up
            amp *= 0.54
            gh, gw = min(gh * 2, h // 2), min(gw * 2, w // 2)
        return (acc - acc.min()) / max(acc.max() - acc.min(), 1e-6)

    # 2-pass domain warping for painterly swirling smoky filaments
    wx = (fbm(4, 11, (3, 5)) - 0.5) * 220.0
    wy = (fbm(4, 23, (3, 5)) - 0.5) * 160.0
    map_x = np.mod(xx + wx, w).astype(np.float32)
    map_y = np.clip(yy + wy, 0, h - 1).astype(np.float32)

    raw_smoke1 = fbm(6, 37, (4, 6))
    raw_smoke2 = fbm(6, 59, (4, 6))
    smoke_gold = cv2.remap(raw_smoke1, map_x, map_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    smoke_blue = cv2.remap(raw_smoke2, map_x, map_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)

    # Horizontally periodic 360-degree sky dome so rapid camera orbits sweep seamlessly with ZERO seam!
    sky_mask = np.clip(1.0 - np.power(np.clip((ny + 0.25) / 1.25, 0.0, 1.0), 1.65), 0.0, 1.0)
    vig_y = np.clip(1.0 - 0.24 * (ny * ny * 0.55), 0.65, 1.0)
    ang_x = (xx / w) * (2.0 * math.pi)

    # Distinct periodic amber-gold & midnight-sapphire nebula bands around the 360° dome (clearly visible while orbiting!)
    gold_zone = (
        np.power(0.5 + 0.5 * np.cos(ang_x + 1.1), 2.2) * np.exp(-((ny + 0.42) ** 2 / 0.38)) * 1.15
        + np.power(0.5 + 0.5 * np.cos(ang_x - 1.9), 2.4) * np.exp(-((ny + 0.08) ** 2 / 0.30)) * 0.95
        + 0.08
    )
    blue_zone = (
        np.power(0.5 + 0.5 * np.cos(ang_x - 0.8), 2.0) * np.exp(-((ny + 0.50) ** 2 / 0.40)) * 1.10
        + np.power(0.5 + 0.5 * np.cos(ang_x + 2.3), 2.2) * np.exp(-((ny + 0.24) ** 2 / 0.42)) * 0.88
        + 0.07
    )

    # Darker obsidian voids + reduced overall sky luminance ("视频背景亮度再降低一些")
    cloud_gold = np.power(np.clip(smoke_gold - 0.33, 0.0, 1.0), 2.05) * gold_zone * sky_mask * vig_y
    cloud_blue = np.power(np.clip(smoke_blue - 0.29, 0.0, 1.0), 1.95) * blue_zone * sky_mask * vig_y

    base_glow = sky_mask * 0.0032 * vig_y

    bg = np.zeros((h, w, 3), dtype=np.float32)
    bg[..., 0] = 0.0004 + base_glow * 0.30 + cloud_gold * 0.052 + cloud_blue * 0.007
    bg[..., 1] = 0.0008 + base_glow * 0.45 + cloud_gold * 0.033 + cloud_blue * 0.022
    bg[..., 2] = 0.0020 + base_glow * 0.95 + cloud_gold * 0.013 + cloud_blue * 0.058

    bg = cv2.GaussianBlur(bg, (0, 0), 4.0)

    # Pure dark obsidian & sapphire painterly nebula sky (no static white star specks)
    return bg


# =============================================================================
# 3D Camera & Fast Vectorized Splatting
# =============================================================================
def get_camera_params(t):
    """
    Blockbuster dynamic camera choreography:
      - Shot 1 (0.0-2.2s): Ultra-wide hyper-warp dive-in -> whip-orbit around colliding dual comets -> snap-back boom
      - Shot 2-3 (2.2-9.55s): Swoop down to heroic LOW-ANGLE UPWARD GAZE (仰视) looking majestically UP at the rising pine tree
      - Shot 4-6 (9.55-18.0s): Bolt-upright (roll=0, shift_x=0) monumental full-tree finale filling right up to the top edge!
    """
    if t < 2.2:
        # Hyper-speed dive IN (dist 8.8 -> 3.35 at t=0.95s) then explosive pull-back to 11.0 at t=2.2s!
        if t < 0.95:
            u_in = ease_out_cubic(t / 0.95)
            dist = lerp(8.8, 3.35, u_in)
            focal = lerp(470.0, 560.0, u_in)
        else:
            u_out = ease_in_out_cubic((t - 0.95) / 1.25)
            dist = lerp(3.35, 7.90, u_out ** 1.25)
            focal = lerp(560.0, 1080.0, u_out)
        # Dynamic Dutch roll during hyper-dive, levelling smoothly to 0 before tree emergence
        roll = 0.28 * math.sin(clamp(t / 1.65) * math.pi) * (1.0 - smoothstep(1.35, 2.05, t))
    elif t < 9.55:
        # Tight macro-cinema crane-up glide following the rising spiral (2.2s -> 9.55s, ZERO mid-climb pause!)
        u = clamp((t - 2.2) / 7.35)
        u_sm = 0.45 * u + 0.55 * ease_in_out_cubic(u)
        dist = lerp(7.90, 4.05, u_sm)
        focal = lerp(1080.0, 1250.0, u_sm)
        roll = 0.0  # Keep the rising Christmas tree 100% bolt-upright!
    elif t < 12.10:
        # Seamless panoramic pull-back upon crown supernova burst (dist 4.05 -> 15.1, focal 1250 -> 870)!
        u = ease_out_cubic((t - 9.55) / 2.55)
        dist = lerp(4.05, 15.10, u)
        focal = lerp(1250.0, 870.0, u)
        roll = 0.0
    else:
        # Slow, graceful zoom-in back to the monumental full-tree finale framing (12.10s -> 17.50s -> 18.0s)!
        u = ease_in_out_cubic(clamp((t - 12.10) / 5.40))
        dist = lerp(15.10, 13.75, u)
        focal = lerp(870.0, 952.0, u)
        roll = 0.0  # Strictly zero tilt in finale so the tree stands dead-vertical!

    # Sweeping hyper-orbit in Shot 1 -> steady smooth orbit during climb -> graceful 206° orbit on crown burst
    yaw_open = -1.65 + 2.25 * ease_in_out_cubic(clamp(t / 2.25))
    yaw_burst = 3.60 * ease_in_out_cubic(clamp((t - 9.55) / 5.00))
    yaw_main = t * 0.24 + yaw_burst
    yaw = lerp(yaw_open, yaw_main, smoothstep(1.35, 2.55, t))

    if t < 2.2:
        # Dive steeply upward through the rings (-0.34) -> slightly higher level gaze (+0.11) for the 2.22s shockwave
        pitch = lerp(-0.34, 0.11, ease_in_out_cubic(clamp((t - 0.15) / 2.05)))
    elif t < 9.55:
        # Gently raised early climb (keeps floor right at bottom frame at 00:03) -> heroic low-angle upward gaze (-0.34)
        u_p = clamp((t - 2.2) / 7.35)
        p_curve = (1.0 - math.exp(-(u_p ** 1.45) * 3.1)) / (1.0 - math.exp(-3.1))
        pitch = lerp(0.11, -0.34, p_curve)
    elif t < 12.10:
        # Smoothly sweep into slightly elevated panoramic hero vantage upon crown burst
        pitch = lerp(-0.34, 0.145, ease_out_cubic((t - 9.55) / 2.55))
    else:
        # Gently settle into an elevated full-tree portrait angle showcasing the concentric ocean & tree
        pitch = lerp(0.145, 0.115, ease_in_out_cubic(clamp((t - 12.10) / 5.40)))

    if t < 2.2:
        # Follow the 3 lights soaring UPWARD (0.0->1.38s) then plummeting rapidly DOWNWARD to collide (1.38->2.20s)!
        if t < 1.38:
            target_y = lerp(1.20, 4.15, ease_out_cubic(t / 1.38))
        else:
            target_y = lerp(4.15, 1.40, clamp((t - 1.38) / 0.82) ** 2.2)
        target_x = lerp(1.10, 0.0, ease_in_out_cubic(clamp(t / 1.50)))
    elif t < 9.55:
        # Seamless upward crane tracking all the way up to the close-up crown & star rings (1.40 -> 6.50, zero clipping!)
        u_ty = clamp((t - 2.2) / 7.35)
        u_ty_sm = 0.55 * u_ty + 0.45 * ease_in_out_cubic(u_ty)
        target_y = lerp(1.40, 6.72, u_ty_sm)
        target_x = 0.0
    elif t < 12.10:
        # Frame the full tree + topper + concentric floor ocean with clean top headroom from higher vantage
        target_y = lerp(6.72, 3.72, ease_out_cubic((t - 9.55) / 2.55))
        target_x = 0.0
    else:
        # Slowly settle into the elevated monumental full-tree finale framing with clean headroom above star rings
        target_y = lerp(3.72, 3.62, ease_in_out_cubic(clamp((t - 12.10) / 5.40)))
        target_x = 0.0

    # Dramatic FOV "inhale" suction -> visceral wide-angle lens BOOM at t=2.22s!
    if 1.35 <= t <= 3.35:
        inhale = smoothstep(1.35, 2.18, t) * (1.0 - smoothstep(2.18, 2.26, t))
        focal += 125.0 * inhale
        dist -= 0.85 * inhale
        if t >= 2.20:
            dt_sh = t - 2.20
            boom_env = math.exp(-dt_sh * 3.8)
            shake = math.exp(-dt_sh * 8.5)
            focal -= 145.0 * boom_env
            dist += 0.95 * (1.0 - math.exp(-dt_sh * 5.0)) * math.exp(-dt_sh * 1.4)
            roll += 0.045 * shake * math.sin(dt_sh * 48.0)
            target_y += 0.16 * shake * math.cos(dt_sh * 38.0)
    # Gentle organic breath-in & smooth wide-angle burst release at t=9.55s (no jerky snap!)
    if 8.65 <= t <= 10.55:
        inhale_cb = smoothstep(8.65, 9.52, t) * (1.0 - smoothstep(9.52, 9.64, t))
        focal += 28.0 * inhale_cb
        dist -= 0.22 * inhale_cb
        if t >= 9.54:
            dt_cb = t - 9.54
            boom_cb = math.exp(-dt_cb * 3.2)
            sh_cb = math.exp(-dt_cb * 8.0)
            focal -= 42.0 * boom_cb
            target_y += 0.07 * sh_cb * math.cos(dt_cb * 34.0)
    shift_x = 0.0  # Strictly centered horizontally for perfect symmetry!
    return dist, yaw, pitch, target_y, target_x, shift_x, focal, roll


def build_camera_basis(dist, yaw, pitch, target_y, target_x=0.0, roll=0.0):
    target = np.array([target_x, target_y, 0.0], dtype=np.float32)
    cx = target_x + dist * math.cos(pitch) * math.sin(yaw)
    cy = target_y + dist * math.sin(pitch)
    cz = dist * math.cos(pitch) * math.cos(yaw)
    cam_pos = np.array([cx, cy, cz], dtype=np.float32)

    fwd = target - cam_pos
    fwd /= max(np.linalg.norm(fwd), 1e-8)
    right = np.cross(fwd, np.array([0.0, 1.0, 0.0], dtype=np.float32))
    r_norm = np.linalg.norm(right)
    right = right / r_norm if r_norm > 1e-6 else np.array([1.0, 0.0, 0.0], dtype=np.float32)
    up = np.cross(right, fwd)

    if abs(roll) > 1e-5:
        cr, sr = math.cos(roll), math.sin(roll)
        right_r = right * cr + up * sr
        up_r = -right * sr + up * cr
        right, up = right_r, up_r

    return cam_pos, right, up, fwd


_DYN_FOCAL = [920.0]


def project_points(pts, cam_pos, right, up, fwd, shift_x=0.0, focal=None):
    if focal is None:
        focal = _DYN_FOCAL[0]
    rel = pts - cam_pos
    z = rel @ fwd
    x = rel @ right
    y = rel @ up
    valid = z > 0.35
    inv_z = np.where(valid, focal / np.maximum(z, 0.35), 0.0)
    u = WIDTH * (0.5 + shift_x) + x * inv_z
    v = HEIGHT * 0.5 - y * inv_z
    valid &= (u >= 2.0) & (u < WIDTH - 3.0) & (v >= 2.0) & (v < HEIGHT - 3.0)
    return u, v, z, valid


_K_BIG1 = np.array([
    [0.00, 0.52, 0.00],
    [0.52, 0.00, 0.52],
    [0.00, 0.52, 0.00],
], dtype=np.float32)

_K_BIG2 = np.array([
    [0.00, 0.00, 0.24, 0.00, 0.00],
    [0.00, 0.40, 0.52, 0.40, 0.00],
    [0.24, 0.52, 0.00, 0.52, 0.24],
    [0.00, 0.40, 0.52, 0.40, 0.00],
    [0.00, 0.00, 0.24, 0.00, 0.00],
], dtype=np.float32)

_K_BIG3 = np.array([
    [0.00, 0.14, 0.24, 0.14, 0.00],
    [0.14, 0.40, 0.52, 0.40, 0.14],
    [0.24, 0.52, 0.00, 0.52, 0.24],
    [0.14, 0.40, 0.52, 0.40, 0.14],
    [0.00, 0.14, 0.24, 0.14, 0.00],
], dtype=np.float32)

def _make_disc_kernel(radius, sigma):
    ax = np.arange(-radius, radius + 1, dtype=np.float32)
    xx, yy = np.meshgrid(ax, ax)
    r2 = xx * xx + yy * yy
    k = np.exp(-r2 / (2.0 * sigma * sigma)).astype(np.float32)
    k[r2 > (radius + 0.35) ** 2] = 0.0
    k[radius, radius] = 0.0  # center pixel already splatted directly
    return k


def _make_crisp_gem_kernel(radius, core_r):
    ax = np.arange(-radius, radius + 1, dtype=np.float32)
    xx, yy = np.meshgrid(ax, ax)
    r = np.sqrt(xx * xx + yy * yy)
    # Crisp, sharp anti-aliased jewel bead (flat bright gem disc + steep 1px edge, zero blurry smudge!)
    k = np.clip((core_r + 0.65 - r) / 0.85, 0.0, 1.0).astype(np.float32) * 0.72
    k[radius, radius] = 0.0  # center pixel already splatted directly (gives crisp hot gem core!)
    return k


_K_BIG4 = _make_crisp_gem_kernel(3, 1.85)
_K_BIG5 = _make_crisp_gem_kernel(3, 2.35)
_K_BIG6 = _make_crisp_gem_kernel(4, 2.95)
_K_BIG7 = _make_crisp_gem_kernel(4, 3.45)
_K_BIG8 = _make_crisp_gem_kernel(5, 4.10)


def splat_particles(canvas, u, v, colors, sizes=None):
    if len(u) == 0:
        return
    iu = np.clip(u.astype(np.int32), 0, WIDTH - 1)
    iv = np.clip(v.astype(np.int32), 0, HEIGHT - 1)
    idx_all = iv * WIDTH + iu
    n_pix = HEIGHT * WIDTH

    for c in range(3):
        canvas[..., c] += np.bincount(idx_all, weights=colors[:, c], minlength=n_pix).reshape(HEIGHT, WIDTH)

    if sizes is None:
        return

    # Fast exact convolution via cv2.filter2D (5x faster than 21 repeated bincount passes!)
    for mask, kern in (
        ((sizes > 1.35) & (sizes <= 2.20), _K_BIG1),
        ((sizes > 2.20) & (sizes <= 3.20), _K_BIG2),
        ((sizes > 3.20) & (sizes <= 4.30), _K_BIG3),
        ((sizes > 4.30) & (sizes <= 5.60), _K_BIG4),
        ((sizes > 5.60) & (sizes <= 7.00), _K_BIG5),
        ((sizes > 7.00) & (sizes <= 8.60), _K_BIG6),
        ((sizes > 8.60) & (sizes <= 10.50), _K_BIG7),
        (sizes > 10.50, _K_BIG8),
    ):
        if np.any(mask):
            idx_m = idx_all[mask]
            col_m = colors[mask]
            tmp = np.empty((HEIGHT, WIDTH, 3), dtype=np.float32)
            for c in range(3):
                tmp[..., c] = np.bincount(idx_m, weights=col_m[:, c], minlength=n_pix).reshape(HEIGHT, WIDTH)
            canvas += cv2.filter2D(tmp, -1, kern, borderType=cv2.BORDER_CONSTANT)


# =============================================================================
# Cinematic Silk-Aurora Stardust Orbital Rings (丝绸极光星尘流光环 + 景深虚化 + 引力光晕)
# =============================================================================
def draw_heavy_forged_rings(canvas, cam_pos, right, up, fwd, shift_x, t, collapse, fade):
    """
    100% Pure Particle & Soft Nebula-Mist Orbital Rings (ZERO hard cv2.line bands!):
      - Replaces all rigid vector ring lines with dense shimmering gold, sapphire & rose-pink stardust belts
      - Soft feathery volumetric mist halo along each tilted orbital plane
    """
    if fade <= 1e-3:
        return

    rng_rg = np.random.default_rng(13379)
    # (radius, band_width, tilt_x, tilt_z, speed_mult, n_pts, is_pink_ring)
    rings_spec = [
        (6.40, 0.55, 0.36, -0.22,  0.85, 1600, False),
        (4.45, 0.36, 1.04,  0.52,  1.25, 1400, False),
        (3.35, 0.32, 1.28, -0.84, -1.55, 1300, True),
        (2.35, 0.24, 0.62,  1.10,  2.10, 1000, False),
    ]

    gather_r = smoothstep(0.55, 1.65, t)
    drop_r = clamp((t - 1.78) / 0.44)
    y_ctr_r = lerp(1.85, 2.65, gather_r) - 2.40 * (drop_r ** 2.35)

    all_u, all_v, all_c, all_s = [], [], [], []
    for r_idx, (base_r, band_w, rx, rz, spd, n_pts, is_pink) in enumerate(rings_spec):
        cx, sx = math.cos(rx), math.sin(rx)
        cz, sz = math.cos(rz), math.sin(rz)
        spin = t * 0.72 * spd
        cs_y, ss_y = math.cos(spin), math.sin(spin)

        r_cur = base_r * lerp(1.0, 0.12, collapse ** 1.35)
        bw_cur = band_w * lerp(1.0, 0.35, collapse)

        th = rng_rg.uniform(0.0, 2.0 * math.pi, n_pts).astype(np.float32)
        dr = rng_rg.normal(0.0, 0.48, n_pts).astype(np.float32) * bw_cur
        dy = rng_rg.normal(0.0, 0.22, n_pts).astype(np.float32) * bw_cur
        r_p = np.maximum(0.08, r_cur + dr)
        px, py, pz = r_p * np.cos(th), dy, r_p * np.sin(th)

        y1 = py * cx - pz * sx
        z1 = py * sx + pz * cx
        x2 = px * cz - y1 * sz
        y2 = px * sz + y1 * cz
        xr = x2 * cs_y - z1 * ss_y
        zr = x2 * ss_y + z1 * cs_y
        yr = y2 * lerp(1.0, 0.14, collapse) + y_ctr_r

        pts = np.stack([xr, yr, zr], axis=-1).astype(np.float32)
        u, v, z, valid = project_points(pts, cam_pos, right, up, fwd, shift_x)
        if np.any(valid):
            comet_phase = th[valid] * 2.0 - t * (3.0 * spd) + r_idx * 1.7
            sweep = 0.32 + 0.68 * np.power(0.5 + 0.5 * np.sin(comet_phase), 2.2)
            col_arr = blue_gold_palette(th[valid] / (2.0 * math.pi) * 1.5 + r_idx * 0.32 + t * 0.08)
            if is_pink:
                col_arr = col_arr * 0.35 + np.array([[1.86, 0.72, 1.38]], dtype=np.float32) * 0.65
            atten = np.clip(12.0 / np.maximum(z[valid], 1.6), 0.45, 1.45)
            w_p = fade * 0.13 * sweep * atten * rng_rg.uniform(0.65, 1.35, int(np.sum(valid))).astype(np.float32)
            all_u.append(u[valid])
            all_v.append(v[valid])
            all_c.append((col_arr * w_p[:, None]).astype(np.float32))
            all_s.append(rng_rg.choice([2.2, 3.4, 4.8], size=int(np.sum(valid)), p=[0.55, 0.33, 0.12]).astype(np.float32))

    if all_u:
        splat_particles(canvas, np.concatenate(all_u), np.concatenate(all_v), np.concatenate(all_c), np.concatenate(all_s))


def draw_base_ripples(canvas, cam_pos, right, up, fwd, shift_x, t, alpha):
    """
    Artistic liquid-stardust floor ripples (no floor snowflake):
      - Broken, calligraphic, front-bright/back-fading champagne-gold & ice-blue silk wave arcs
    """
    if alpha <= 1e-3:
        return

    layer = np.zeros((HEIGHT, WIDTH, 3), dtype=np.float32)
    n_seg = 160
    th = np.linspace(0, 2 * np.pi, n_seg + 1, dtype=np.float32)

    # A. Organic Calligraphic Liquid-Stardust Ripple Arcs (broken, sweeping, front-luminous)
    for i in range(5):
        phase = (t * 0.22 + i / 5.0) % 1.0
        r = 2.75 + phase * 6.50
        env = (math.sin(phase * math.pi) ** 0.95) * alpha * 0.65
        if env <= 0.015:
            continue

        r_wave = r + 0.14 * np.sin(th * 3.0 - t * 1.9 + i * 1.4) + 0.07 * np.cos(th * 5.0 + t * 1.3)
        pts = np.stack([r_wave * np.cos(th), np.full_like(th, 0.02), r_wave * np.sin(th)], axis=-1).astype(np.float32)
        u, v, z, valid = project_points(pts, cam_pos, right, up, fwd, shift_x)

        z_med = float(np.median(z[valid])) if np.any(valid) else 15.0
        arc_mod = np.clip(0.25 + 0.85 * np.sin(th * 2.0 + t * 0.8 + i * 2.1) + 0.35 * np.cos(th * 3.0 - i), 0.0, 1.2)

        for k in range(n_seg):
            if valid[k] and valid[k + 1] and arc_mod[k] > 0.14:
                front_w = 1.0 if z[k] <= z_med + 0.4 else 0.18
                w_val = env * float(arc_mod[k]) * front_w
                if i % 2 == 0:
                    col = (1.28 * w_val, 0.96 * w_val, 0.44 * w_val)
                else:
                    col = (0.48 * w_val, 0.82 * w_val, 1.22 * w_val)
                thick = 2 if (arc_mod[k] > 0.88 and front_w > 0.5) else 1
                cv2.line(layer, (int(u[k]), int(v[k])), (int(u[k + 1]), int(v[k + 1])), col, thick, cv2.LINE_AA)

    # B. Soft sweeping champagne-gold & ice-blue outer aura arcs
    for r_fix, phase_off, col_fix in [
        (4.35, 0.3, (1.22, 0.92, 0.44)),
        (5.65, 2.2, (0.62, 0.88, 1.22)),
    ]:
        r_w = r_fix + 0.10 * np.sin(th * 2.0 + phase_off - t * 0.6)
        pts = np.stack([r_w * np.cos(th), np.full_like(th, 0.03), r_w * np.sin(th)], axis=-1).astype(np.float32)
        u, v, z, valid = project_points(pts, cam_pos, right, up, fwd, shift_x)
        z_med = float(np.median(z[valid])) if np.any(valid) else 15.0
        arc_m = np.clip(0.35 + 0.75 * np.cos(th * 2.0 - t * 0.5 + phase_off), 0.0, 1.1)
        for k in range(n_seg):
            if valid[k] and valid[k + 1] and arc_m[k] > 0.16:
                front_w = 1.0 if z[k] <= z_med + 0.4 else 0.15
                w_val = alpha * 0.45 * float(arc_m[k]) * front_w
                c = (col_fix[0] * w_val, col_fix[1] * w_val, col_fix[2] * w_val)
                cv2.line(layer, (int(u[k]), int(v[k])), (int(u[k + 1]), int(v[k + 1])), c, 1, cv2.LINE_AA)

    rip_glow = cv2.GaussianBlur(layer, (0, 0), 5.0)
    canvas += layer * 0.75 + rip_glow * 0.75


# =============================================================================
# Soft Atmospheric Midnight-Sapphire Shadow Core (纯星钻树极柔暗底衬，零硬边/零线条)
# =============================================================================
def draw_large_staggered_skirts(canvas, cam_pos, right, up, fwd, shift_x, t, grow_h, alpha):
    if alpha <= 1e-3 or grow_h <= 0.06:
        return
    strength = alpha * smoothstep(0.06, 0.35, grow_h)
    if strength <= 1e-3:
        return
    max_h = float(np.clip(grow_h * 0.96, 0.08, 1.0))

    # 1. Ultra-soft feathered dark-sapphire conical shadow volume growing upward with the tree
    n_seg = 40
    n_rings = 8
    th_c = np.linspace(0.0, 2.0 * math.pi, n_seg + 1, dtype=np.float32) + t * 0.25
    h_c = np.linspace(0.0, max_h, n_rings + 1, dtype=np.float32)
    TH, HH = np.meshgrid(th_c, h_c)
    RR = 2.28 * ((1.0 - HH * 0.95) ** 1.20)
    YY = 0.04 + HH * 7.34
    pts_c = np.stack([RR * np.cos(TH), YY, RR * np.sin(TH)], axis=-1).astype(np.float32)
    uf, vf, zf, valf = project_points(pts_c.reshape(-1, 3), cam_pos, right, up, fwd, shift_x)
    U = uf.reshape(n_rings + 1, n_seg + 1)
    V = vf.reshape(n_rings + 1, n_seg + 1)
    VAL = (zf > 0.5).reshape(n_rings + 1, n_seg + 1)

    core_mask = np.zeros((HEIGHT, WIDTH), dtype=np.float32)
    core_col = np.zeros((HEIGHT, WIDTH, 3), dtype=np.float32)
    for j in range(n_rings):
        for i in range(n_seg):
            if not (VAL[j, i] and VAL[j, i + 1] and VAL[j + 1, i + 1] and VAL[j + 1, i]):
                continue
            p00, p01, p10 = pts_c[j, i], pts_c[j, i + 1], pts_c[j + 1, i]
            if float(np.dot(np.cross(p10 - p00, p01 - p00), cam_pos - 0.5 * (p00 + p01))) <= 0.0:
                continue
            poly = np.array([
                [int(U[j, i]), int(V[j, i])],
                [int(U[j, i + 1]), int(V[j, i + 1])],
                [int(U[j + 1, i + 1]), int(V[j + 1, i + 1])],
                [int(U[j + 1, i]), int(V[j + 1, i])],
            ], dtype=np.int32)
            # Shaded deep sapphire-frost solid body (blocks background & back half completely!)
            mid_p = 0.5 * (p00 + p01)
            n_vec = np.cross(p10 - p00, p01 - p00)
            n_vec /= max(float(np.linalg.norm(n_vec)), 1e-6)
            v_vec = cam_pos - mid_p
            v_vec /= max(float(np.linalg.norm(v_vec)), 1e-6)
            facing = max(0.0, float(np.dot(n_vec, v_vec)))
            hf = j / float(n_rings)
            # Deep velvety midnight-obsidian inner core (pure dark shadow depth, never a flat slate-blue oval!)
            base_fade = smoothstep(0.0, 0.16, hf)
            c_body = (
                (0.0012 + 0.0022 * facing) * strength,
                (0.0024 + 0.0050 * facing) * strength,
                (0.0070 + 0.0135 * facing) * strength,
            )
            cv2.fillConvexPoly(core_col, poly, c_body, cv2.LINE_AA)
            cv2.fillConvexPoly(core_mask, poly, float(strength * 0.92 * (0.35 + 0.65 * base_fade)), cv2.LINE_AA)

    core_mask = np.clip(cv2.GaussianBlur(core_mask, (0, 0), 4.5), 0.0, 0.96)[..., None]
    core_col = cv2.GaussianBlur(core_col, (0, 0), 4.0)
    canvas[:] = canvas * (1.0 - core_mask) + core_col * core_mask

    # 2. Soft warm champagne-gold inner heart glow radiating along the central axis
    core_glow_buf = np.zeros((HEIGHT, WIDTH, 3), dtype=np.float32)
    n_ax = 20
    y_ax = np.linspace(0.35, 0.35 + 6.45 * max_h, n_ax, dtype=np.float32)
    ax_pts = np.stack([np.zeros_like(y_ax), y_ax, np.zeros_like(y_ax)], axis=-1).astype(np.float32)
    ua, va, za, vala = project_points(ax_pts, cam_pos, right, up, fwd, shift_x)
    for k in range(n_ax - 1):
        if vala[k] and vala[k + 1]:
            w_thick = max(3, int(lerp(18, 6, k / n_ax)))
            cv2.line(core_glow_buf, (int(ua[k]), int(va[k])), (int(ua[k + 1]), int(va[k + 1])),
                     (0.30 * strength, 0.20 * strength, 0.07 * strength), w_thick, cv2.LINE_AA)
    canvas += cv2.GaussianBlur(core_glow_buf, (0, 0), 18.0) * 0.72



def draw_botanical_pine_foliage(canvas, scene, cam_pos, right, up, fwd, shift_x, t, grow_h, alpha):
    """
    Renders true 3D botanical spruce/fir pine boughs (drooping spines, V-shaped lateral sub-twigs,
    and bristling pine needles) sorted back-to-front by camera depth so overhanging pine fronds cast
    authentic dark evergreen shadows over lower/inner branches — eliminating the horizontal-stripe / white-cone look!
    """
    if alpha <= 1e-3 or grow_h <= 0.01:
        return

    # Match the exact helical upward growth front of the tree particles
    # Causal twin-spiral weaving front: boughs unfurl right as the 2 counter-phased spirals sweep past their height & azimuth!
    spiral_wave = 0.085 * np.cos(2.0 * (scene.bough_th - (0.25 + scene.bough_h * 3.15 * 2.0 * math.pi + t * 1.45))) * (1.0 - smoothstep(0.88, 1.0, grow_h))
    eff_h = scene.bough_h - spiral_wave
    local_p = np.clip((grow_h + 0.12 - eff_h) / 0.26, 0.0, 1.0).astype(np.float32)
    bloom = local_p * local_p * (3.0 - 2.0 * local_p)
    active = bloom > 0.03
    if not np.any(active):
        return

    # Rotate all active 3D bough segments cleanly with the tree's slow orbit spin (t * 0.25)
    spin = t * 0.25
    cs, ss = math.cos(spin), math.sin(spin)
    a0 = scene.bough_a[active]
    b0 = scene.bough_b[active]
    bl = bloom[active]
    # Unfurl branches smoothly outward from the central spire as they bloom
    scale_r = np.power(bl, 0.72)[:, None]

    pa = np.empty_like(a0)
    pb = np.empty_like(b0)
    pa[:, 0] = (a0[:, 0] * cs - a0[:, 2] * ss) * scale_r[:, 0]
    pa[:, 1] = np.maximum(0.03, a0[:, 1] - (1.0 - bl) * 0.26)
    pa[:, 2] = (a0[:, 0] * ss + a0[:, 2] * cs) * scale_r[:, 0]
    pb[:, 0] = (b0[:, 0] * cs - b0[:, 2] * ss) * scale_r[:, 0]
    pb[:, 1] = np.maximum(0.03, b0[:, 1] - (1.0 - bl) * 0.26)
    pb[:, 2] = (b0[:, 0] * ss + b0[:, 2] * cs) * scale_r[:, 0]

    ua, va, za, vala = project_points(pa, cam_pos, right, up, fwd, shift_x)
    ub, vb, zb, valb = project_points(pb, cam_pos, right, up, fwd, shift_x)
    vis = vala & valb
    if not np.any(vis):
        return

    idx_vis = np.where(vis)[0]
    z_mid = 0.5 * (za[idx_vis] + zb[idx_vis])
    cols = scene.bough_col[active][idx_vis]
    kinds = scene.bough_kind[active][idx_vis]
    bl_v = bl[idx_vis]
    z_center = float(np.dot(np.array([0.0, 3.6, 0.0], dtype=np.float32) - cam_pos, fwd))

    # Build (M, 2, 2) int32 segment array once for ultra-fast C++ cv2.polylines depth-bucketed rendering (15x faster!)
    segs_all = np.empty((len(idx_vis), 2, 2), dtype=np.int32)
    segs_all[:, 0, 0] = np.rint(ua[idx_vis]).astype(np.int32)
    segs_all[:, 0, 1] = np.rint(va[idx_vis]).astype(np.int32)
    segs_all[:, 1, 0] = np.rint(ub[idx_vis]).astype(np.int32)
    segs_all[:, 1, 1] = np.rint(vb[idx_vis]).astype(np.int32)

    # Pass A: Solid dark-evergreen pine bough foliage buffer (alpha-blended over background for genuine dark leaf depth!)
    leaf_col = np.zeros((HEIGHT, WIDTH, 3), dtype=np.float32)
    leaf_mask = np.zeros((HEIGHT, WIDTH), dtype=np.float32)
    # Pass B: Crisp luminous frosted-spruce needle highlights (additive on top of dark pine boughs)
    frost_buf = np.zeros((HEIGHT, WIDTH, 3), dtype=np.float32)

    # 10 back-to-front depth slices -> preserves authentic painter's-algorithm occlusion at 15x C++ speed!
    z_min, z_max = float(z_mid.min()), float(z_mid.max())
    n_bins = 10
    z_edges = np.linspace(z_max + 1e-4, z_min - 1e-4, n_bins + 1)

    for b_idx in range(n_bins):
        in_bin = (z_mid <= z_edges[b_idx]) & (z_mid > z_edges[b_idx + 1])
        if not np.any(in_bin):
            continue
        z_bin_mid = 0.5 * (z_edges[b_idx] + z_edges[b_idx + 1])
        depth_shade = 1.0 if z_bin_mid <= z_center + 0.35 else 0.38
        bk_mean = float(np.mean(bl_v[in_bin])) * alpha

        # Draw back-to-front within slice: shadow spine (3) -> sub-twig pad (0) -> emerald pine needles (1) -> frosted tips (2)
        for kd, thick, m_val, c_mult, is_frost in (
            (3, 8, 0.92, depth_shade * 0.90, False),
            (0, 5, 0.88, depth_shade * 1.05, False),
            (1, 2, 0.74, depth_shade * 1.25, False),
            (2, 1, 0.00, (1.0 if z_bin_mid <= z_center + 0.55 else 0.20) * 0.68, True),
        ):
            m_k = in_bin & (kinds == kd)
            if not np.any(m_k):
                continue
            segs_k = segs_all[m_k]
            c_avg = np.mean(cols[m_k], axis=0) * (c_mult * bk_mean)
            col_t = (float(c_avg[0]), float(c_avg[1]), float(c_avg[2]))
            if is_frost:
                cv2.polylines(frost_buf, segs_k, False, col_t, thick, cv2.LINE_AA)
            else:
                cv2.polylines(leaf_col, segs_k, False, col_t, thick, cv2.LINE_AA)
                cv2.polylines(leaf_mask, segs_k, False, float(m_val * bk_mean), thick, cv2.LINE_AA)

    # Composite solid dark-spruce pine boughs cleanly over the core & background (ZERO blurry whiteout!)
    m_alpha = np.clip(leaf_mask, 0.0, 0.94)[..., None]
    canvas[:] = canvas * (1.0 - m_alpha) + leaf_col * m_alpha
    # Add crisp frosted pine-needle rim shimmer + subtle atmospheric sheen
    canvas += frost_buf * 0.58 + cv2.GaussianBlur(frost_buf, (0, 0), 1.8) * 0.24


def eval_artistic_spiral(h, phase0, turns, r_off, wave_seed, ang_spin):
    """
    Organic, calligraphic variable-pitch spiral ribbon:
      - Wide, lazy sweeping arcs around lower skirts, tightening gracefully near the apex
      - Flowing sinusoidal billowing in both radius and height so it dances around the skirts
    """
    # Non-linear pitch: sweeping wide at bottom, graceful tight flourish near top
    th = np.power(h, 0.80) * turns * 2.0 * math.pi + phase0 + ang_spin + 0.35 * np.sin(h * 5.0 + wave_seed)
    r_cone = 3.20 * ((1.0 - h * 0.93) ** 1.18)
    # Graceful outward flare right at the base (h -> 0) so the golden ribbon flows into the floor ripples!
    floor_flare = 0.85 * np.exp(-h * 14.0)
    r_wave = r_off * (1.15 - 0.55 * h) + (0.26 * (1.0 - 0.65 * h)) * np.sin(h * 9.5 + wave_seed) + floor_flare
    y_wave = (0.18 * (1.0 - 0.5 * h)) * np.cos(h * 7.8 - wave_seed * 1.3)
    r = np.maximum(r_cone + r_wave, 0.06)
    y = np.maximum(0.03, 0.10 + h * 7.34 + y_wave * np.clip(h * 6.0, 0.0, 1.0))
    return r, th, y


def draw_outer_spiral_ribbons(canvas, cam_pos, right, up, fwd, shift_x, t, grow_h, alpha):
    """
    Artistic, calligraphic multi-filament champagne-gold light ribbons that RACE UPWARD
    from base to crown during Shot 3 (with a luminous comet head) to weave the tree into existence!
    """
    strength = alpha * smoothstep(0.02, 0.16, grow_h)
    if strength <= 1e-3:
        return

    layer = np.zeros((HEIGHT, WIDTH, 3), dtype=np.float32)
    ang_spin = t * 0.25
    n_pts = 300
    h_max = float(np.clip(grow_h * 1.04, 0.04, 0.985))
    h = np.linspace(0.015, h_max, n_pts, dtype=np.float32)
    is_growing = grow_h < 0.98

    # Asymmetric artistic ribbons: 1 grand sweeping champagne-gold + 1 delicate airy counter-weave
    ribbons = [
        (0.20, 4.15, 0.22, 1.1, (1.48, 1.12, 0.46), 3, 1.00),
        (3.45, 3.35, 0.16, 2.7, (1.28, 0.96, 0.50), 2, 0.72),
    ]
    for phase0, turns, r_off, w_seed, base_col, n_threads, r_scale in ribbons:
        # Taper softly at very bottom & top + organic calligraphic swell along the arc
        taper = np.sin(h * math.pi) ** 0.35
        swell = 0.55 + 0.45 * np.sin(h * 13.0 + t * 1.4 + w_seed)

        for th_i in range(n_threads):
            th_off = (th_i - (n_threads - 1) * 0.5) * 0.045
            y_off = (th_i - (n_threads - 1) * 0.5) * 0.035 * np.sin(h * 11.0 + w_seed)
            r, th, y = eval_artistic_spiral(h, phase0 + th_off, turns, r_off, w_seed, ang_spin)
            y = y + y_off

            pts = np.stack([r * np.cos(th), y, r * np.sin(th)], axis=-1).astype(np.float32)
            u, v, z, valid = project_points(pts, cam_pos, right, up, fwd, shift_x)

            z_med = float(np.median(z[valid])) if np.any(valid) else 15.0
            is_core_thread = (th_i == n_threads // 2)
            thread_w = 1.0 if is_core_thread else 0.48

            for k in range(n_pts - 1):
                if valid[k] and valid[k + 1]:
                    front_w = 1.0 if z[k] <= z_med + 0.22 else 0.10
                    w_val = float(taper[k] * swell[k]) * front_w * thread_w * r_scale * strength
                    c = (base_col[0] * w_val, base_col[1] * w_val, base_col[2] * w_val)
                    thick = 2 if (is_core_thread and swell[k] > 0.78) else 1
                    cv2.line(layer, (int(u[k]), int(v[k])), (int(u[k + 1]), int(v[k + 1])), c, thick, cv2.LINE_AA)

    glow = cv2.GaussianBlur(layer, (0, 0), 4.2)
    canvas += layer * 0.85 + glow * 0.72

    # Bright leading comet star at the ascending tip of the primary golden ribbon while growing!
    if is_growing:
        rh_tip = np.array([h_max], dtype=np.float32)
        rt, tht, yt = eval_artistic_spiral(rh_tip, 0.20, 4.15, 0.22, 1.1, ang_spin)
        tip_pt = np.stack([rt * np.cos(tht), yt, rt * np.sin(tht)], axis=-1).astype(np.float32)
        ut, vt, zt, valt = project_points(tip_pt, cam_pos, right, up, fwd, shift_x)
        if valt[0]:
            comet_fade = smoothstep(0.02, 0.12, grow_h) * (1.0 - smoothstep(0.90, 0.99, grow_h))
            draw_diamond_star(canvas, float(ut[0]), float(vt[0]), comet_fade * 1.35, 34.0, (1.68, 1.32, 0.62), six_point=True)


# =============================================================================
# Cinematic VFX: Volumetric God Rays, Anamorphic Flares & Foreground Bokeh Snow
# =============================================================================
def draw_volumetric_god_rays(canvas, cx, cy, intensity, spread_px=420.0, t=0.0):
    """
    Soft Tyndall volumetric light shafts streaming downward/radially from apex/core
    to add real atmospheric air depth.
    """
    if intensity <= 1e-3:
        return
    pad = int(min(max(spread_px, 180), 520))
    x0, x1 = max(0, int(cx) - pad), min(WIDTH, int(cx) + pad + 1)
    y0, y1 = max(0, int(cy) - int(pad * 0.45)), min(HEIGHT, int(cy) + pad + 1)
    if x1 <= x0 or y1 <= y0:
        return

    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dx, dy = xx - cx, yy - cy
    r = np.sqrt(dx * dx + dy * dy + 1.0)
    ang = np.arctan2(dy, dx)

    # Prefer downward cone shafts (around pi/2) + subtle upper aura
    down_bias = np.power(np.clip(0.35 + 0.65 * np.sin(ang), 0.0, 1.0), 1.4)
    shafts = (
        0.45
        + 0.32 * np.cos(ang * 9.0 + t * 0.45)
        + 0.23 * np.sin(ang * 17.0 - t * 0.32)
    )
    shafts = np.power(np.clip(shafts, 0.0, 1.2), 2.0)
    radial_falloff = np.exp(-r / (spread_px * 0.58)) * (1.0 - np.exp(-r / 24.0))
    win = np.clip((pad - r) / (pad * 0.35), 0.0, 1.0)

    ray_int = shafts * down_bias * radial_falloff * win * intensity * 0.34
    canvas[y0:y1, x0:x1, 0] += ray_int * 0.85
    canvas[y0:y1, x0:x1, 1] += ray_int * 0.96
    canvas[y0:y1, x0:x1, 2] += ray_int * 1.18


def draw_anamorphic_streak(canvas, cx, cy, intensity, half_w=280.0, color=(0.55, 0.88, 1.38)):
    """
    Signature cinema anamorphic horizontal lens flare streak across bright core/orb.
    """
    if intensity <= 1e-3:
        return
    pad_x = int(min(max(half_w * 2.2, 260), WIDTH))
    pad_y = 32
    x0, x1 = max(0, int(cx) - pad_x), min(WIDTH, int(cx) + pad_x + 1)
    y0, y1 = max(0, int(cy) - pad_y), min(HEIGHT, int(cy) + pad_y + 1)
    if x1 <= x0 or y1 <= y0:
        return

    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dx, dy = np.abs(xx - cx), np.abs(yy - cy)
    win_x = np.cos(np.clip(dx / float(max(pad_x, 1)), 0.0, 1.0) * (math.pi * 0.5)) ** 2
    win_y = np.cos(np.clip(dy / float(max(pad_y, 1)), 0.0, 1.0) * (math.pi * 0.5)) ** 2
    streak = np.exp(-dy / 2.2) * np.exp(-dx / (half_w * 0.42)) * 0.65
    streak += np.exp(-dy / 6.8) * np.exp(-dx / (half_w * 0.70)) * 0.24
    val = streak * win_x * win_y * intensity
    canvas[y0:y1, x0:x1] += val[..., None] * np.array(color, dtype=np.float32).reshape(1, 1, 3)


def draw_foreground_bokeh_and_snow(canvas, scene, cam_pos, right, up, fwd, shift_x, focal, t):
    """
    Drifting crystalline snowfall + soft out-of-focus foreground bokeh orbs for 3-plane depth.
    """
    # Drifting faint white sky specks removed so the dark velvet nebula sky remains 100% spotless!

    # Out-of-focus foreground bokeh orbs (only particles close to camera z < 7.2)
    bp = scene.bokeh_pts.copy()
    bp[:, 1] = np.mod(bp[:, 1] - t * 0.24, 6.8) - 0.2
    bp[:, 0] += 0.28 * np.sin(t * 0.6 + scene.bokeh_phase)
    ub, vb, zb, valb = project_points(bp, cam_pos, right, up, fwd, shift_x, focal)
    bokeh_buf = np.zeros((HEIGHT, WIDTH, 3), dtype=np.float32)
    drew_any = False
    for idx in np.where(valb)[0]:
        zv = float(zb[idx])
        if zv < 7.8:
            near_w = smoothstep(7.8, 3.2, zv)
            rad_px = int(max(4, min(22, 6.0 + near_w * 15.0)))
            c = scene.bokeh_col[idx] * (0.14 + 0.16 * near_w)
            cv2.circle(bokeh_buf, (int(ub[idx]), int(vb[idx])), rad_px, (float(c[0]), float(c[1]), float(c[2])), -1, cv2.LINE_AA)
            drew_any = True
    if drew_any:
        canvas += cv2.GaussianBlur(bokeh_buf, (0, 0), 5.5)


# =============================================================================
# Signature Optical Effects: Diamond Star Flares & Translucent Crystal Orb
# =============================================================================
def draw_diamond_star(canvas, cx, cy, intensity, ray_len, color, six_point=True):
    if intensity <= 1e-3 or ray_len < 3.0:
        return
    pad = int(min(max(ray_len * 2.2, 24), 200))
    x0, x1 = max(0, int(cx) - pad), min(WIDTH, int(cx) + pad + 1)
    y0, y1 = max(0, int(cy) - pad), min(HEIGHT, int(cy) + pad + 1)
    if x1 <= x0 or y1 <= y0:
        return

    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dx, dy = xx - cx, yy - cy
    r2 = dx * dx + dy * dy
    r = np.sqrt(r2 + 1e-4)

    win = np.clip((pad - r) / max(pad * 0.35, 1.0), 0.0, 1.0)
    win = win * win * (3.0 - 2.0 * win)

    core = np.exp(-r2 / max(2.0 * (ray_len * 0.09) ** 2, 1.4)) * 1.25
    sw = max(0.65, ray_len * 0.022)

    spikes = (
        np.exp(-np.abs(dy) / sw) * np.exp(-np.abs(dx) / ray_len)
        + np.exp(-np.abs(dx) / sw) * np.exp(-np.abs(dy) / (ray_len * 0.92))
    ) * 0.78

    if six_point:
        d1, d2 = (dx + dy) * 0.7071, (dx - dy) * 0.7071
        spikes += (
            np.exp(-np.abs(d1) / (sw * 0.85)) * np.exp(-np.abs(d2) / (ray_len * 0.60))
            + np.exp(-np.abs(d2) / (sw * 0.85)) * np.exp(-np.abs(d1) / (ray_len * 0.60))
        ) * 0.48

    val = (core + spikes) * intensity * win
    canvas[y0:y1, x0:x1] += val[..., None] * np.array(color, dtype=np.float32).reshape(1, 1, 3)


def draw_crystal_orb_topper(canvas, cx, cy, orb_r, intensity):
    if intensity <= 1e-3 or orb_r < 2.0:
        return

    ray_max = orb_r * 6.5
    pad = int(min(max(ray_max * 1.35, 160), 360))
    x0, x1 = max(0, int(cx) - pad), min(WIDTH, int(cx) + pad + 1)
    y0, y1 = max(0, int(cy) - pad), min(HEIGHT, int(cy) + pad + 1)
    if x1 <= x0 or y1 <= y0:
        return

    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dx, dy = xx - cx, yy - cy
    r2 = dx * dx + dy * dy
    r = np.sqrt(r2 + 1e-4)
    ang = np.arctan2(dy, dx)

    win = np.clip((pad - r) / max(pad * 0.32, 1.0), 0.0, 1.0)
    win = win * win * (3.0 - 2.0 * win)

    in_sphere = r <= orb_r
    norm_r = np.clip(r / max(orb_r, 1.0), 0.0, 1.0)
    sphere_interior = np.where(in_sphere, 0.14 + 0.78 * np.power(norm_r, 3.2), 0.0)
    sphere_rim = np.exp(-((r - orb_r * 0.95) ** 2) / max((orb_r * 0.09) ** 2, 0.9)) * 2.15
    bottom_glow = np.exp(-(dx * dx + (dy - orb_r * 0.72) ** 2) / max((orb_r * 0.42) ** 2, 2.0)) * 1.35

    ray_pattern = (
        0.50
        + 0.26 * np.cos(ang * 12.0 + 0.3)
        + 0.22 * np.cos(ang * 24.0 - 0.7)
        + 0.16 * np.cos(ang * 36.0 + 1.2)
    )
    radial_rays = np.exp(-r / (orb_r * 2.2)) * np.power(np.clip(ray_pattern, 0.0, 1.5), 1.8) * 0.62

    sw = max(1.2, orb_r * 0.09)
    cross = (
        np.exp(-np.abs(dy) / sw) * np.exp(-np.abs(dx) / (orb_r * 5.2))
        + np.exp(-np.abs(dx) / sw) * np.exp(-np.abs(dy) / (orb_r * 4.2))
    ) * 0.88

    aura = np.exp(-r2 / (2.0 * (orb_r * 2.3) ** 2)) * 0.30

    orb_int = sphere_interior * intensity * win
    orb_rim = (sphere_rim + bottom_glow) * intensity * win
    rays = (radial_rays + cross + aura) * intensity * win

    canvas[y0:y1, x0:x1, 0] += orb_int * 0.68 + orb_rim * 1.15 + rays * 1.18
    canvas[y0:y1, x0:x1, 1] += orb_int * 0.90 + orb_rim * 1.06 + rays * 1.04
    canvas[y0:y1, x0:x1, 2] += orb_int * 1.32 + orb_rim * 0.98 + rays * 0.88


# =============================================================================
# Precomputed 3D Scene Data
# =============================================================================
class CrystallineTreeScene:
    def __init__(self, seed=2026):
        rng = np.random.default_rng(seed)

        # 1. Forged Ring Stardust & Shatter Cascade Particles (Shot 1 -> Shot 2 崩解星屑)
        n_ast = 7200
        self.ast_ring_id = rng.integers(0, 4, n_ast)
        th = rng.uniform(0, 2 * np.pi, n_ast).astype(np.float32)
        rad_map = np.array([6.40, 4.45, 3.35, 2.35], dtype=np.float32)
        rad = (rad_map[self.ast_ring_id] + rng.normal(0, 0.18, n_ast)).astype(np.float32)
        thick = rng.normal(0, 0.10, n_ast).astype(np.float32)
        ast_pts = np.stack([rad * np.cos(th), thick, rad * np.sin(th)], axis=-1)

        for rid, (rx, rz) in enumerate([(0.36, -0.22), (1.04, 0.52), (1.28, -0.84), (0.62, 1.10)]):
            m = self.ast_ring_id == rid
            p = ast_pts[m]
            cx, sx, cz, sz = math.cos(rx), math.sin(rx), math.cos(rz), math.sin(rz)
            y1 = p[:, 1] * cx - p[:, 2] * sx
            z1 = p[:, 1] * sx + p[:, 2] * cx
            ast_pts[m] = np.stack([p[:, 0] * cz - y1 * sz, p[:, 0] * sz + y1 * cz, z1], axis=-1)

        self.ast_pts = ast_pts
        self.ast_burst_r = rng.uniform(0.95, 1.55, n_ast).astype(np.float32)
        self.ast_burst_y = rng.normal(0.0, 0.42, n_ast).astype(np.float32)
        ast_base_col = blue_gold_palette(th / (2 * np.pi) * 1.5 + self.ast_ring_id * 0.35)
        ast_pink = rng.random(n_ast) < 0.26
        ast_base_col[ast_pink] = np.array([1.86, 0.72, 1.36], dtype=np.float32)
        self.ast_col = (ast_base_col * rng.uniform(0.60, 1.35, (n_ast, 1))).astype(np.float32)
        self.ast_size = rng.choice([3.6, 5.0], size=n_ast, p=[0.68, 0.32]).astype(np.float32)

        # High-energy champagne-gold & ice-blue pulsing core cloud (Shot 1)
        n_core = 2200
        self.core_pts = np.stack([rng.normal(0, 0.34, n_core), rng.normal(0, 0.56, n_core), rng.normal(0, 0.34, n_core)], axis=-1).astype(np.float32)
        self.core_col = (np.tile(np.array([[1.36, 1.08, 0.54]], dtype=np.float32), (n_core, 1)) * rng.uniform(0.65, 1.40, (n_core, 1))).astype(np.float32)

        # 0. Extract real 30fps musical beat & sub-bass envelope from Snigellin - Sakura Tears.flac (138.71s -> 156.71s)
        self._init_audio_beat_envelope()

        # 2. Full-Floor Surging Ocean-Wave Particle Carpet (92,000 crisp, sharp-edged large gem beads dancing to the music!)
        n_disc = 92000
        is_inner_swell = rng.random(n_disc) < 0.22
        r_disc = np.where(
            is_inner_swell,
            np.abs(rng.normal(5.2, 1.85, n_disc)).clip(0.5, 12.5),
            np.sqrt(rng.uniform(0.002, 1.0, n_disc)) * 16.5,
        ).astype(np.float32)
        self.disc_r = r_disc
        self.disc_th = rng.uniform(0, 2 * np.pi, n_disc).astype(np.float32)
        self.disc_y = rng.normal(0, 0.055, n_disc).astype(np.float32)
        self.disc_phase = rng.uniform(0, 2 * np.pi, n_disc).astype(np.float32)
        d_fade = np.clip(1.20 - r_disc / 20.5, 0.32, 1.20)
        # Distinct, clearly layered concentric Gold -> Sakura Rose-Pink -> Electric Sapphire-Blue ocean bands (no muddy color mixing!)
        # Gentle organic wave boundary (+-0.38) so each color band flows like a real luminous tide!
        r_band = r_disc + 0.38 * np.sin(self.disc_th * 2.0) + rng.normal(0.0, 0.14, n_disc).astype(np.float32)
        self.disc_col = (np.where(
            (r_band < 5.35)[:, None],
            np.array([[1.76, 1.30, 0.38]], dtype=np.float32),  # Inner Ring: Pure Champagne Gold cradling the tree
            np.where(
                (r_band < 9.55)[:, None],
                np.array([[1.92, 0.70, 1.42]], dtype=np.float32),  # Middle Ring: Pure Sakura Rose-Pink surging tide
                np.array([[0.30, 1.02, 1.92]], dtype=np.float32),  # Outer Ocean: Pure Electric Sapphire-Blue expanse
            ),
        ) * d_fade[:, None] * rng.uniform(0.62, 1.25, (n_disc, 1))).astype(np.float32)
        # Crisp faceted large gem beads (r=3..4 sharp-edged discs, zero blurry mush!)
        self.disc_size = rng.choice([5.8, 7.6], size=n_disc, p=[0.65, 0.35]).astype(np.float32)

        # 3. Rising Golden Vortex / Trunk (Shot 2)
        n_vort = 3400
        vh = rng.uniform(0.0, 1.0, n_vort).astype(np.float32)
        self.vort_h = vh
        self.vort_r = (0.32 + 1.35 * np.power(1.0 - vh, 2.2) + rng.normal(0, 0.09, n_vort)).clip(0.08, 2.5).astype(np.float32)
        self.vort_th = (vh * 5.0 * np.pi + rng.uniform(0, 2 * np.pi, n_vort)).astype(np.float32)
        self.vort_col = (np.tile(np.array([[1.36, 1.06, 0.46]], dtype=np.float32), (n_vort, 1)) * rng.uniform(0.55, 1.30, (n_vort, 1))).astype(np.float32)

        # 4. Majestic Tall Luxury Diamond-Dust & Warm-Fairy-Light Christmas Tree
        tree_h_list, tree_r_list, tree_th_list, tree_y_list, tree_col_list, tree_size_list = [], [], [], [], [], []

        # A. Ultra-Detailed Botanical 3D Nordmann Fir / Norway Spruce Foliage
        #    - 20 staggered whorls (alternating Hero Long Drooping Boughs + Recessed Inner Fill Boughs)
        #    - Solid dark-evergreen underside bough pads + feathery V-shaped sub-twigs + 5-needle terminal rosettes
        #    - Rich twilight spruce-emerald pine needles with moonlight frost-snow resting ONLY on upper/outer tips!
        bough_segs_a = []      # (N_seg, 3) segment start
        bough_segs_b = []      # (N_seg, 3) segment end
        bough_segs_h = []      # normalized height [0..1]
        bough_segs_th = []     # azimuth for helical wave sync
        bough_segs_col = []    # (N_seg, 3) RGB color
        bough_segs_kind = []   # 0 = dark-spruce underside bough shadow pad, 1 = rich spruce-emerald pine needle, 2 = snow-frosted upper needle tip, 3 = woody/deep-shadow spine

        n_whorls = 20
        for w_idx in range(n_whorls):
            tf = w_idx / float(n_whorls - 1)  # 0 bottom -> 1 crown apex
            is_hero_whorl = (w_idx % 2 == 0) or (tf > 0.78)
            y_base = lerp(0.56, 7.34, tf ** 0.96)
            # Alternating hero overhanging boughs (100% reach) and recessed inner fill boughs (80% reach) -> lush sculpted 3D depth!
            reach_scale = 1.02 if is_hero_whorl else 0.82
            # Gently tuck in the bottom-most skirt edge so no individual branches sprawl awkwardly past the conical silhouette
            base_tuck = lerp(0.84, 1.0, smoothstep(0.0, 0.16, tf))
            r_whorl = 3.24 * ((1.0 - tf * 0.91) ** 1.15) * reach_scale * base_tuck
            # Natural conifer droop: sweeping lower boughs, crisper upturned crown shoots near the apex
            droop = lerp(0.92, 0.18, tf) * (1.06 if is_hero_whorl else 0.78)
            upturn = lerp(0.20, 0.09, tf)
            n_boughs = int(round(lerp(17, 6, tf))) if is_hero_whorl else int(round(lerp(13, 5, tf)))
            ang_off = w_idx * 2.3999632  # golden angle (137.5°) -> completely organic, zero mechanical stripes

            for b_i in range(n_boughs):
                ang = ang_off + (b_i / float(n_boughs)) * 2.0 * math.pi + rng.uniform(-0.14, 0.14)
                y_b = y_base + rng.uniform(-0.14, 0.14) * (1.0 - 0.55 * tf)
                r_spread = lerp(0.04, 0.10, smoothstep(0.0, 0.30, tf))
                r_b = r_whorl * rng.uniform(1.0 - r_spread, 1.0 + r_spread)
                c_a, s_a = math.cos(ang), math.sin(ang)
                tx_a, tz_a = -s_a, c_a

                def eval_spine(u_val):
                    rr = 0.10 + r_b * u_val
                    yy = y_b - droop * (u_val ** 1.42) + upturn * (max(0.0, u_val - 0.65) / 0.35) ** 2.1
                    return np.array([rr * c_a, max(0.05, yy), rr * s_a], dtype=np.float32)

                h_bough = float(np.clip(y_b / 7.42, 0.0, 1.0))

                # 1) Thick dark-evergreen underside bough spine (casts rich dark shadow underneath each overhanging bough!)
                n_sp = 5
                sp_pts = [eval_spine(k / float(n_sp)) for k in range(n_sp + 1)]
                for k in range(n_sp):
                    # Slightly lower shadow pad spine
                    p0_sh = sp_pts[k] + np.array([0.0, -0.04, 0.0], dtype=np.float32)
                    p1_sh = sp_pts[k + 1] + np.array([0.0, -0.04, 0.0], dtype=np.float32)
                    bough_segs_a.append(p0_sh)
                    bough_segs_b.append(p1_sh)
                    bough_segs_h.append(h_bough)
                    bough_segs_th.append(ang)
                    bough_segs_col.append(np.array([0.012, 0.068, 0.088], dtype=np.float32))
                    bough_segs_kind.append(3)

                # 2) Paired forward-swept V-shaped pine sub-twigs + dense bristling needle clusters + terminal rosettes!
                n_pairs = int(round(lerp(6, 3, tf)))
                for p_i in range(n_pairs):
                    u_root = lerp(0.16, 0.90, p_i / float(max(n_pairs - 1, 1)))
                    p_root = eval_spine(u_root)
                    twig_len = r_b * lerp(0.40, 0.14, u_root) * rng.uniform(0.86, 1.14)
                    for side in (-1.0, 1.0):
                        fwd_w = 0.78
                        lat_w = 0.62 * side
                        dir_x = fwd_w * c_a + lat_w * tx_a
                        dir_z = fwd_w * s_a + lat_w * tz_a
                        dir_y = -0.22 - 0.10 * u_root + rng.uniform(-0.04, 0.06)
                        p_tip = p_root + np.array([dir_x * twig_len, dir_y * twig_len, dir_z * twig_len], dtype=np.float32)
                        p_tip[1] = max(0.04, p_tip[1])

                        # Dark velvety spruce-emerald underside pad along the sub-twig (thick opaque foliage body!)
                        bough_segs_a.append(p_root)
                        bough_segs_b.append(p_tip)
                        bough_segs_h.append(h_bough)
                        bough_segs_th.append(ang)
                        shade_u = 0.42 + 0.58 * u_root
                        bough_segs_col.append(np.array([0.020 * shade_u, 0.125 * shade_u, 0.145 * shade_u], dtype=np.float32))
                        bough_segs_kind.append(0)

                        # 6 pairs of crisp, tightly-packed spruce pine needles bristling in 3D along every sub-twig!
                        for nd_k in range(6):
                            nf = 0.12 + 0.17 * nd_k
                            p_nd0 = p_root * (1.0 - nf) + p_tip * nf
                            nd_len = twig_len * lerp(0.30, 0.18, nf)
                            for n_side in (-1.0, 1.0):
                                nd_ang = ang + side * 0.56 + n_side * 0.60 + rng.uniform(-0.14, 0.14)
                                # Upper-angled needles catch moonlight frost; lower-angled needles stay rich dark spruce green-teal!
                                is_up_needle = (nd_k >= 3) and (u_root > 0.55) and (rng.random() < 0.58)
                                nd_dy = (rng.uniform(0.06, 0.28) if is_up_needle else rng.uniform(-0.14, 0.10)) * nd_len
                                p_nd1 = p_nd0 + np.array([math.cos(nd_ang) * nd_len, nd_dy, math.sin(nd_ang) * nd_len], dtype=np.float32)
                                p_nd1[1] = max(0.04, p_nd1[1])
                                bough_segs_a.append(p_nd0)
                                bough_segs_b.append(p_nd1)
                                bough_segs_h.append(h_bough)
                                bough_segs_th.append(ang)
                                if is_up_needle and (u_root > 0.64):
                                    # Crisp snow-frosted ice-silver-blue needle tips resting on top of the outer pine shoots!
                                    bough_segs_col.append(np.array([0.36, 0.76, 1.08], dtype=np.float32) * rng.uniform(0.70, 1.18))
                                    bough_segs_kind.append(2)
                                else:
                                    # Rich, lifelike twilight spruce-emerald / midnight-pine needles (subtle warm-green & teal variation!)
                                    v_g = rng.uniform(0.75, 1.28)
                                    bough_segs_col.append(np.array([0.032 * v_g, 0.215 * v_g, 0.235 * v_g], dtype=np.float32))
                                    bough_segs_kind.append(1)

                # 3) 5-Needle Rosette Terminal Spruce Shoot right at the outer tip of the main bough (sharp iconic pine tip!)
                p_end = sp_pts[-1]
                for t_k in range(5):
                    t_ang = ang + (t_k - 2) * 0.34
                    t_fac = lerp(0.10, 0.15, tf)
                    t_len = r_b * (t_fac if t_k == 2 else t_fac * 0.78)
                    t_dy = (0.12 if t_k in (1, 2, 3) else -0.02) * t_len
                    p_t1 = p_end + np.array([math.cos(t_ang) * t_len, t_dy, math.sin(t_ang) * t_len], dtype=np.float32)
                    bough_segs_a.append(p_end)
                    bough_segs_b.append(p_t1)
                    bough_segs_h.append(h_bough)
                    bough_segs_th.append(ang)
                    if t_k in (1, 2, 3):
                        # Frosted silver-ice snow tip on upper terminal pine needles
                        bough_segs_col.append(np.array([0.48, 0.86, 1.20], dtype=np.float32))
                        bough_segs_kind.append(2)
                    else:
                        bough_segs_col.append(np.array([0.05, 0.26, 0.29], dtype=np.float32))
                        bough_segs_kind.append(1)

                # 4) Nestled warm champagne-gold fairy-light bulbs & delicate frost-dew glints tucked INSIDE this pine bough!
                pts_per_b = int(round(lerp(72, 26, tf)))
                u = np.power(rng.uniform(0.16, 1.00, pts_per_b), 0.72).astype(np.float32)
                v_width = (1.0 - 0.74 * u) * lerp(0.30, 0.40, tf)
                s = rng.uniform(-1.0, 1.0, pts_per_b).astype(np.float32)
                r_p = (0.12 + r_b * u) + rng.normal(0, 0.03, pts_per_b).astype(np.float32)
                th_p = ang + v_width * s + rng.normal(0, 0.015, pts_per_b).astype(np.float32)
                y_p = (
                    y_b
                    - droop * np.power(u, 1.42)
                    + upturn * np.power(np.maximum(u - 0.65, 0.0) / 0.35, 2.1)
                    - 0.08 * np.abs(s) * (1.0 - 0.5 * u)
                    + rng.normal(0, 0.028, pts_per_b).astype(np.float32)
                )
                y_p = np.maximum(y_p, 0.05)

                # Rich warm champagne-gold lights (36%) + rose-pink diamond specks (14%) + frosted pine needle dew (50%)
                c_pick = rng.random(pts_per_b)
                is_fairy_gold = c_pick < 0.36
                is_pink_gem   = (c_pick >= 0.36) & (c_pick < 0.50)
                is_frost_tip  = (u >= 0.68) & (~is_fairy_gold) & (~is_pink_gem)

                bright = np.where(is_fairy_gold | is_pink_gem, 0.85 + 0.55 * rng.random(pts_per_b), 0.28 + 0.55 * u) * rng.uniform(0.55, 1.18, pts_per_b)
                col_p = np.zeros((pts_per_b, 3), dtype=np.float32)
                col_p[:, 0] = np.where(is_fairy_gold, 1.74, np.where(is_pink_gem, 1.78, np.where(is_frost_tip, 0.58, 0.09))) * bright
                col_p[:, 1] = np.where(is_fairy_gold, 1.20, np.where(is_pink_gem, 0.68, np.where(is_frost_tip, 0.96, 0.38))) * bright
                col_p[:, 2] = np.where(is_fairy_gold, 0.26, np.where(is_pink_gem, 1.16, np.where(is_frost_tip, 1.35, 0.46))) * bright

                h_p = np.clip(y_p / 7.42, 0.0, 1.0).astype(np.float32)
                sz_p = np.where(is_fairy_gold | is_pink_gem, rng.choice([2.4, 3.4], size=pts_per_b, p=[0.62, 0.38]), rng.choice([1.4, 2.0], size=pts_per_b, p=[0.68, 0.32])).astype(np.float32)

                tree_h_list.append(h_p)
                tree_r_list.append(np.maximum(r_p, 0.04))
                tree_th_list.append(th_p.astype(np.float32))
                tree_y_list.append(y_p.astype(np.float32))
                tree_col_list.append(col_p)
                tree_size_list.append(sz_p)

        self.bough_a = np.asarray(bough_segs_a, dtype=np.float32)
        self.bough_b = np.asarray(bough_segs_b, dtype=np.float32)
        self.bough_h = np.asarray(bough_segs_h, dtype=np.float32)
        self.bough_th = np.asarray(bough_segs_th, dtype=np.float32)
        self.bough_col = np.asarray(bough_segs_col, dtype=np.float32)
        self.bough_kind = np.asarray(bough_segs_kind, dtype=np.int32)

        # B. Warm champagne-gold stardust wisps drifting organically off the asymmetric spiral ribbons
        n_gar = 2400
        gh = (1.0 - np.power(rng.uniform(0.01, 0.99, n_gar), 0.74)).astype(np.float32)
        g_id = rng.integers(0, 2, n_gar)
        g_phase = np.where(g_id == 0, 0.20, 3.45).astype(np.float32)
        g_turns = np.where(g_id == 0, 4.15, 3.35).astype(np.float32)
        g_roff  = np.where(g_id == 0, 0.20, 0.14).astype(np.float32)
        g_seed  = np.where(g_id == 0, 1.10, 2.70).astype(np.float32)
        g_r, g_th, g_y = eval_artistic_spiral(gh, g_phase, g_turns, g_roff, g_seed, 0.0)
        g_r = g_r + rng.normal(0, 0.045, n_gar).astype(np.float32)
        g_y = g_y + rng.normal(0, 0.04, n_gar).astype(np.float32)
        g_th = g_th + rng.normal(0, 0.03, n_gar).astype(np.float32)
        g_col = (np.tile(np.array([[1.44, 1.08, 0.44]], dtype=np.float32), (n_gar, 1)) * rng.uniform(0.50, 1.25, (n_gar, 1))).astype(np.float32)
        g_sz = rng.choice([2.0, 3.0], size=n_gar, p=[0.72, 0.28]).astype(np.float32)

        tree_h_list.append(gh)
        tree_r_list.append(g_r.astype(np.float32))
        tree_th_list.append(g_th.astype(np.float32))
        tree_y_list.append(g_y.astype(np.float32))
        tree_col_list.append(g_col)
        tree_size_list.append(g_sz)

        self.tree_h = np.concatenate(tree_h_list)
        self.tree_r = np.concatenate(tree_r_list)
        self.tree_th = np.concatenate(tree_th_list)
        self.tree_y = np.concatenate(tree_y_list)
        self.tree_col = np.concatenate(tree_col_list)
        self.tree_size = np.concatenate(tree_size_list)
        self.tree_phase = rng.uniform(0, 2 * np.pi, len(self.tree_h)).astype(np.float32)

        # 5. Luxury Rose-Pink & Champagne-Gold Faceted Sparkling Diamonds nestled on the pine foliage (92 crisp jewel glints!)
        n_flares = 92
        fh = (1.0 - np.power(rng.uniform(0.02, 0.96, n_flares), 0.62)).astype(np.float32)
        f_r_env = 3.22 * ((1.0 - fh * 0.91) ** 1.15)
        self.flare_h = fh
        self.flare_r = (f_r_env * rng.uniform(0.84, 1.03, n_flares)).astype(np.float32)
        self.flare_th = rng.uniform(0.0, 2.0 * math.pi, n_flares).astype(np.float32)
        self.flare_y = (0.36 + fh * 6.95).astype(np.float32)
        self.flare_phase = rng.uniform(0.0, 2.0 * math.pi, n_flares).astype(np.float32)
        self.flare_scale = rng.uniform(0.46, 0.92, n_flares).astype(np.float32)
        # 50% Champagne-Gold Diamonds + 50% Luxury Sakura Rose-Pink Diamonds
        diamond_palette = np.array([
            [1.82, 1.36, 0.44],  # Rich Champagne-Gold Diamond
            [1.76, 1.44, 0.72],  # Warm Pale-Gold Diamond
            [1.86, 0.66, 1.18],  # Sakura Rose-Pink Diamond
            [1.78, 0.82, 1.32],  # Soft Blush-Pink Diamond
        ], dtype=np.float32)
        self.flare_col = diamond_palette[rng.integers(0, len(diamond_palette), n_flares)]

        # 5b. Atmospheric Drifting Snowfall & Foreground Bokeh Orbs
        n_snow = 650
        self.snow_pts = np.stack([
            rng.uniform(-7.5, 7.5, n_snow),
            rng.uniform(0.0, 7.2, n_snow),
            rng.uniform(-7.5, 7.5, n_snow),
        ], axis=-1).astype(np.float32)
        self.snow_phase = rng.uniform(0, 2 * np.pi, n_snow).astype(np.float32)
        self.snow_col = (np.where(
            (rng.random(n_snow) < 0.70)[:, None],
            np.array([[0.72, 0.90, 1.24]], dtype=np.float32),
            np.array([[1.22, 0.98, 0.52]], dtype=np.float32),
        ) * rng.uniform(0.25, 0.72, (n_snow, 1))).astype(np.float32)

        n_bokeh = 55
        b_th = rng.uniform(0, 2 * np.pi, n_bokeh).astype(np.float32)
        b_r = rng.uniform(4.8, 9.8, n_bokeh).astype(np.float32)
        self.bokeh_pts = np.stack([b_r * np.cos(b_th), rng.uniform(0.2, 6.8, n_bokeh), b_r * np.sin(b_th)], axis=-1).astype(np.float32)
        self.bokeh_phase = rng.uniform(0, 2 * np.pi, n_bokeh).astype(np.float32)
        self.bokeh_col = np.where(
            (rng.random(n_bokeh) < 0.55)[:, None],
            np.array([[1.28, 0.96, 0.44]], dtype=np.float32),
            np.array([[0.48, 0.82, 1.28]], dtype=np.float32),
        ).astype(np.float32)

        # 5b2. Dense 45,000-Particle Gold, Sapphire & Rose-Pink Surging Wave Tide!
        n_wv = 45000
        n_outer = 32000
        n_inner = n_wv - n_outer
        self.wv_is_center = np.zeros(n_wv, dtype=bool)
        self.wv_is_center[n_outer:] = True

        self.wv_th = rng.uniform(0.0, 2.0 * math.pi, n_wv).astype(np.float32)
        # Outer tide spreads broadly across concentric water-wave crests (r_max 2.2 -> 10.5)
        # Inner central group starts in the middle wave zone (r_max 0.45 -> 3.6) before sweeping inward!
        r_outer = np.power(rng.uniform(0.08, 1.0, n_outer), 0.72).astype(np.float32) * 9.8 + 0.95
        r_inner = np.power(rng.uniform(0.03, 1.0, n_inner), 0.78).astype(np.float32) * 3.45 + 0.25
        self.wv_rmax = np.concatenate([r_outer, r_inner]).astype(np.float32)
        self.wv_yjit = rng.normal(0.0, 0.065, n_wv).astype(np.float32)
        self.wv_phase = rng.uniform(0.0, 2.0 * math.pi, n_wv).astype(np.float32)
        self.wv_size = rng.choice([4.6, 6.0, 7.4], size=n_wv, p=[0.52, 0.35, 0.13]).astype(np.float32)

        # Target pointed tree-spire coordinates for the central converging particles
        # Innermost particles (smaller r_inner) rise highest to sculpt the razor-sharp luminous tree tip!
        r_norm_in = np.clip((r_inner - 0.25) / 3.45, 0.0, 1.0)
        h_spire_in = np.clip(1.0 - np.power(r_norm_in, 0.85) + rng.normal(0.0, 0.06, n_inner), 0.02, 1.0).astype(np.float32)
        self.wv_spire_h = np.zeros(n_wv, dtype=np.float32)
        self.wv_spire_h[n_outer:] = h_spire_in
        self.wv_spire_r = np.zeros(n_wv, dtype=np.float32)
        # Crisp conical taper: wide fluid base (r~2.15) pinching cleanly into a sharp pointed spire tip (r~0.03)!
        # Organic slender liquid-stardust vortex plume (wide feathered splash root tapering smoothly into a swirling stardust spire, NO stiff hollow cone rim!)
        self.wv_spire_r[n_outer:] = (0.14 + 1.15 * np.power(1.0 - h_spire_in, 2.35) + rng.uniform(0.0, 0.32, n_inner) * np.power(1.0 - h_spire_in, 0.85)).astype(np.float32)

        # Luxury gold, electric sapphire & 24% rose-pink sakura wave tide palette!
        wv_pick = rng.random(n_wv)
        self.wv_col = np.where(
            (wv_pick < 0.24)[:, None],
            np.array([[1.86, 0.74, 1.36]], dtype=np.float32),  # Luminous Rose-Pink
            np.where(
                (wv_pick < 0.62)[:, None],
                np.array([[1.66, 1.24, 0.44]], dtype=np.float32),  # Champagne Gold
                np.array([[0.36, 1.04, 1.82]], dtype=np.float32),  # Electric Sapphire
            ),
        ) * rng.uniform(0.72, 1.38, (n_wv, 1)).astype(np.float32)

        # Keep lightweight suction vectors for pre-burst implosion pull (1.70s -> 2.24s)
        sh_phi = self.wv_th[:3200]
        sh_u = rng.normal(0.0, 0.20, 3200).clip(-0.6, 0.6).astype(np.float32)
        sh_sin = np.sqrt(np.maximum(1.0 - sh_u * sh_u, 0.0)).astype(np.float32)
        self.sh_dir = np.stack([sh_sin * np.cos(sh_phi), sh_u, sh_sin * np.sin(sh_phi)], axis=-1).astype(np.float32)
        self.sh_spd = rng.uniform(3.0, 12.5, 3200).astype(np.float32)
        self.sh_col = self.wv_col[:3200].copy()
        self.sh_size = self.wv_size[:3200].copy()

        # 5d. Full-Space Crown Supernova Burst Particles (6,000 fine shimmering gold & ice-blue particles blanketing the whole cosmos, then gently falling!)
        n_cb = 12000
        c_u = rng.uniform(-0.82, 1.0, n_cb).astype(np.float32)
        c_phi = rng.uniform(0.0, 2.0 * math.pi, n_cb).astype(np.float32)
        c_sin = np.sqrt(np.maximum(1.0 - c_u * c_u, 0.0)).astype(np.float32)
        # Ultra-wide panoramic 3D reach so bursting particles rapidly flood ALL 4 corners of the 16:9 frame!
        self.crown_dir = np.stack([c_sin * np.cos(c_phi) * 1.55, c_u * 0.92 + 0.14, c_sin * np.sin(c_phi) * 1.55], axis=-1).astype(np.float32)
        shell_pick = rng.random(n_cb)
        self.crown_spd = np.where(
            shell_pick < 0.55,
            rng.uniform(14.5, 27.5, n_cb),  # fast outer shockwave flooding the entire wide-angle 16:9 frame & corners
            rng.uniform(4.5, 15.0, n_cb),   # dense mid-space shimmering stardust veil with zero hollow gap
        ).astype(np.float32)
        self.crown_fall_spd = rng.uniform(0.58, 1.28, n_cb).astype(np.float32)
        self.crown_phase = rng.uniform(0.0, 2.0 * math.pi, n_cb).astype(np.float32)
        self.crown_size = rng.choice([3.6, 5.2, 7.0], size=n_cb, p=[0.54, 0.32, 0.14]).astype(np.float32)
        c_pick = rng.random(n_cb)
        col_gold = np.array([[1.62, 1.20, 0.42]], dtype=np.float32)
        col_blue = np.array([[0.42, 1.04, 1.72]], dtype=np.float32)
        col_pink = np.array([[1.82, 0.68, 1.32]], dtype=np.float32)  # Sakura Rose-Pink burst particles!
        self.crown_col = np.where(
            (c_pick < 0.38)[:, None],
            col_gold,
            np.where((c_pick < 0.72)[:, None], col_blue, col_pink),
        ) * rng.uniform(0.65, 1.38, (n_cb, 1)).astype(np.float32)

        # 6. Two Distinct Luxury Star Rings Outside the Topper Orb (One Champagne Gold, One Ice Blue)
        n_top_ring = 1300
        self.top_ring_id = rng.integers(0, 2, n_top_ring)
        tth = rng.uniform(0, 2 * np.pi, n_top_ring).astype(np.float32)
        tr = np.where(self.top_ring_id == 0, 0.795, 0.660) + rng.normal(0, 0.020, n_top_ring)
        tp = np.stack([tr * np.cos(tth), np.zeros_like(tr), tr * np.sin(tth)], axis=-1).astype(np.float32)
        for rid, (rx, rz) in enumerate([(0.44, 0.34), (-0.48, -0.36)]):
            m = self.top_ring_id == rid
            p = tp[m]
            cx, sx, cz, sz = math.cos(rx), math.sin(rx), math.cos(rz), math.sin(rz)
            y1 = p[:, 1] * cx - p[:, 2] * sx
            z1 = p[:, 1] * sx + p[:, 2] * cx
            tp[m] = np.stack([p[:, 0] * cz - y1 * sz, p[:, 0] * sz + y1 * cz, z1], axis=-1)
        self.top_ring_pts = tp
        gold_c = np.array([1.56, 1.18, 0.42], dtype=np.float32)
        blue_c = np.array([1.88, 0.72, 1.40], dtype=np.float32)  # Sakura Rose-Pink Star Ring Stardust
        self.top_ring_col = np.where(
            (self.top_ring_id == 0)[:, None], gold_c[None, :], blue_c[None, :]
        ) * rng.uniform(0.75, 1.25, (n_top_ring, 1)).astype(np.float32)
        self.top_ring_size = rng.choice([2.9, 3.9], size=n_top_ring, p=[0.68, 0.32]).astype(np.float32)

    def _init_audio_beat_envelope(self):
        """Decode exact 18s BGM slice (138.71s -> 156.71s) to extract per-frame bass & beat energy for floor wave sync!"""
        bgm_path = BGM_DEFAULT
        sr = 11025
        n_frames = TOTAL_FRAMES
        try:
            if not bgm_path:
                raise FileNotFoundError("No background music selected")
            import subprocess
            cmd = [
                "ffmpeg", "-loglevel", "error", "-ss", "138.71", "-t", "18.0",
                "-i", bgm_path, "-ac", "1", "-ar", str(sr), "-f", "f32le", "pipe:1"
            ]
            raw = subprocess.check_output(cmd)
            wav = np.frombuffer(raw, dtype=np.float32)
            hop = max(1, int(sr / FPS))
            rms_arr = np.zeros(n_frames, dtype=np.float32)
            bass_arr = np.zeros(n_frames, dtype=np.float32)
            for i in range(n_frames):
                seg = wav[i * hop : i * hop + hop * 2]
                if len(seg) < 64:
                    continue
                rms_arr[i] = float(np.sqrt(np.mean(seg * seg)))
                spec = np.abs(np.fft.rfft(seg * np.hanning(len(seg))))
                freqs = np.fft.rfftfreq(len(seg), 1.0 / sr)
                bass_mask = (freqs >= 25.0) & (freqs <= 190.0)
                bass_arr[i] = float(np.mean(spec[bass_mask])) if np.any(bass_mask) else 0.0
            # Normalize & compute crisp musical onset/beat pulse
            rms_norm = rms_arr / (np.percentile(rms_arr, 95) + 1e-6)
            bass_norm = bass_arr / (np.percentile(bass_arr, 95) + 1e-6)
            onset = np.maximum(0.0, np.diff(bass_norm, prepend=bass_norm[0]) * 2.8)
            # Smooth attack/decay envelope so waves pump organically on every beat!
            beat_env = np.zeros(n_frames, dtype=np.float32)
            cur = 0.0
            for i in range(n_frames):
                target = min(1.35, bass_norm[i] * 0.72 + onset[i] * 0.85)
                cur = max(target, cur * 0.76)
                beat_env[i] = cur
            self.audio_rms = np.clip(rms_norm, 0.0, 1.35).astype(np.float32)
            self.audio_beat = np.clip(beat_env, 0.0, 1.35).astype(np.float32)
            # Cumulative beat phase so outward ocean swells visibly surge forward faster on strong beats!
            self.audio_phase = np.cumsum(0.08 + 0.16 * self.audio_beat).astype(np.float32)
        except Exception as exc:
            if bgm_path:
                print("Audio envelope warning:", exc)
            self.audio_rms = np.full(n_frames, 0.5, dtype=np.float32)
            self.audio_beat = np.full(n_frames, 0.5, dtype=np.float32)
            self.audio_phase = np.linspace(0.0, 3.0, n_frames, dtype=np.float32)

    def get_audio_energy(self, t):
        idx = int(clamp(t / DURATION) * (TOTAL_FRAMES - 1))
        return float(self.audio_rms[idx]), float(self.audio_beat[idx]), float(self.audio_phase[idx])



def draw_singularity_shockwave(canvas, scene, cam_pos, right, up, fwd, shift_x, t):
    """
    Water-Wave Particle Tide & Central Converging Tree-Spire (1.70 - 4.55s):
      - Pre-burst (1.70-2.24s): Spiraling stardust vortex imploding into the singularity core.
      - Burst (2.20-4.55s):
          * Blazing core flash + radial god rays + anamorphic flare on the exact t=2.22s beat drop.
          * 7,500 shimmering gold & ice-blue particles erupt outward into a 3D undulating
            WATER-WAVE PARTICLE TIDE (concentric fluid wave crests, troughs, and caustic wave-ridges).
          * From t=2.55s onward, the central 3,000 particles reverse flow, sweeping inward toward
            the center axis and rising like a luminous liquid-light splash to sculpt the sharply
            pointed TREE SPIRE (树的尖顶), handing off seamlessly to the growing Christmas tree!
    """
    core_y = 0.55

    # 0. Pre-burst gravitational implosion is now driven cleanly by draw_opening_parallax_and_warp curved helical ribbons

    if not (2.18 <= t <= 9.60):
        return
    dt = max(0.0, t - 2.20)
    fade_in = smoothstep(2.18, 2.27, t)
    if fade_in <= 1e-3:
        return

    # 1. Core Impact Flash + Volumetric Radial God Rays + Cinema Anamorphic Flare (t=2.22s beat drop!)
    flash = math.exp(-((t - 2.24) / 0.28) ** 2)
    if flash > 0.01:
        uc, vc, zc, valc = project_points(np.array([[0.0, core_y, 0.0]], dtype=np.float32), cam_pos, right, up, fwd, shift_x)
        if valc[0]:
            draw_volumetric_god_rays(canvas, float(uc[0]), float(vc[0]), flash * 1.25, spread_px=560.0, t=t * 2.8)
            draw_crystal_orb_topper(canvas, float(uc[0]), float(vc[0]), 34.0 * (0.65 + 0.55 * flash), flash * 1.05)
            draw_diamond_star(canvas, float(uc[0]), float(vc[0]), flash * 1.45, 220.0 * (0.65 + 0.45 * flash), (1.15, 1.45, 1.95), six_point=True)
            draw_anamorphic_streak(canvas, float(uc[0]), float(vc[0]), flash * 1.35, half_w=580.0, color=(0.55, 1.15, 1.90))

    # 1b. EXPLOSIVE 360-deg 3D Radial Shrapnel & Energy-Streak Blast (dt = 0.00s -> 1.05s)
    # Radial straight-line shrapnel streaks removed per user request (100% pure luminous tide particles)

    # 2. Colossal 3D Luminous Plasma Tsunami Wave-Fronts tightly bonded to the surging particle wall (2.20s -> 3.25s)
    if dt <= 1.15:
        ridge_fade = fade_in * (1.0 - smoothstep(0.55, 1.10, dt))
        if ridge_fade > 1e-3:
            n_seg = 128
            th = np.linspace(0.0, 2.0 * math.pi, n_seg + 1, dtype=np.float32)
            glow_buf = np.zeros((HEIGHT, WIDTH, 3), dtype=np.float32)
            core_buf = np.zeros((HEIGHT, WIDTH, 3), dtype=np.float32)
            wave_ridges = [
                (0.00, 1.00, (0.48, 1.28, 2.15), 1.45, 1.05),  # Leading electric-sapphire tsunami crest
                (0.10, 0.82, (1.92, 1.42, 0.52), 1.35, 0.88),  # Second blazing molten-gold tidal crest
                (0.22, 0.64, (0.55, 1.28, 2.05), 1.15, 0.70),  # Third inner ice-cyan harmonic surge
                (0.34, 0.46, (1.78, 1.38, 0.68), 0.95, 0.52),  # Fourth golden rebound crest
            ]
            for delay, r_fac, col_rgb, amp, h_amp in wave_ridges:
                dt_r = max(0.0, dt - delay)
                if dt_r <= 0.01:
                    continue
                u_r = clamp(dt_r / 1.15)
                r_base = lerp(0.25, 11.2 * r_fac, 1.0 - (1.0 - u_r) ** 3.15)
                r_mod = r_base * (1.0 + 0.055 * np.sin(th * 3.0 + dt * 2.8 + delay * 6.0) + 0.032 * np.cos(th * 5.0 - dt * 3.5))
                y_crest = core_y + h_amp * math.exp(-dt_r * 1.45) * (0.68 + 0.32 * np.sin(th * 4.0 + dt * 4.2))
                pts = np.stack([r_mod * np.cos(th), np.maximum(0.08, y_crest), r_mod * np.sin(th)], axis=-1).astype(np.float32)
                u, v, z, val = project_points(pts, cam_pos, right, up, fwd, shift_x)
                env = 0.35 + 0.65 * np.power(0.5 + 0.5 * np.sin(th * 3.0 + delay * 5.0 + dt * 3.2), 1.4)
                for i in range(n_seg):
                    if val[i] and val[i + 1]:
                        b = ridge_fade * amp * float(env[i]) * smoothstep(0.0, 0.08, dt_r)
                        pA = (int(round(u[i])), int(round(v[i])))
                        pB = (int(round(u[i + 1])), int(round(v[i + 1])))
                        cv2.line(glow_buf, pA, pB, tuple(c * b * 0.62 for c in col_rgb), 7, cv2.LINE_AA)
                        cv2.line(core_buf, pA, pB, tuple(c * b * 1.15 for c in col_rgb), 2, cv2.LINE_AA)
            canvas += cv2.GaussianBlur(glow_buf, (0, 0), 6.5) * 0.92 + core_buf * 0.92

    if t <= 4.65:
        # 3. 22,500-Particle High-Impact 3D Tsunami Particle Tide!
        # Fast explosive initial surge blasting outward across the entire screen (r -> 15.2)!
        u_exp = clamp(dt / 1.32)
        e_exp = 1.0 - (1.0 - u_exp) ** 3.25
        r_wave = lerp(0.18, scene.wv_rmax * 1.48, e_exp)
        th_wave = scene.wv_th + dt * (0.65 / (1.0 + 0.22 * r_wave))

        # Towering curling 3D Tsunami Wave-Wall riding the leading shockwave front!
        r_front = lerp(0.5, 13.8, 1.0 - (1.0 - clamp(dt / 1.25)) ** 3.1)
        tsunami_band = np.exp(-((r_wave - r_front) ** 2) / 3.2) * math.exp(-dt * 0.62)
        tsunami_h = 2.35 * smoothstep(0.02, 0.16, dt) * tsunami_band * (0.72 + 0.28 * np.sin(th_wave * 5.0 - dt * 4.5))

        # Multi-harmonic 3D liquid water-wave swells behind the tsunami wall
        w_phase = r_wave * 2.15 - dt * 10.2
        crest_sin = np.sin(w_phase)
        wave_env = np.exp(-r_wave * 0.085) * math.exp(-dt * 0.34)
        y_wave = (
            core_y
            + tsunami_h
            + 1.15 * crest_sin * wave_env
            + 0.36 * np.sin(r_wave * 3.8 - dt * 14.0 + 3.0 * th_wave) * np.exp(-r_wave * 0.12) * math.exp(-dt * 0.40)
            + scene.wv_yjit * 1.35
        )
        y_wave = np.maximum(0.05, y_wave)

        pos = np.stack([r_wave * np.cos(th_wave), y_wave, r_wave * np.sin(th_wave)], axis=-1).astype(np.float32)
        outer_fade = fade_in * (1.0 - smoothstep(3.25, 4.35, t))
        part_fade = np.full(len(r_wave), outer_fade, dtype=np.float32)

        # Blazing white-gold & sapphire caustic foam boost right on the towering tsunami crest!
        crest_boost = (0.78 + 0.85 * np.clip(crest_sin * 0.5 + 0.5, 0.0, 1.0) ** 1.45) + 1.95 * tsunami_band

        u, v, z, valid = project_points(pos, cam_pos, right, up, fwd, shift_x)
        valid = valid & (part_fade > 1e-3)
        if np.any(valid):
            tw = 0.72 + 0.28 * np.sin(t * 12.0 + scene.wv_phase[valid])
            atten = np.clip(17.0 / np.maximum(z[valid], 1.4), 0.60, 1.85)
            # High-impact luminous particle tide (2x brighter at burst crest, tapering cleanly into the floor!)
            tide_gain = lerp(0.20, 0.11, smoothstep(0.65, 1.85, dt))
            col_out = scene.wv_col[valid] * (part_fade[valid] * tide_gain * tw * atten * crest_boost[valid])[:, None]
            splat_particles(canvas, u[valid], v[valid], col_out, scene.wv_size[valid])

            # 38 sparkling diamond-star sea-spray glints riding the surging tsunami wall!
            if dt <= 1.55:
                glint_fade = fade_in * (1.0 - smoothstep(0.85, 1.55, dt))
                crest_idx = np.where(valid & (tsunami_band > 0.35))[0]
                if len(crest_idx) > 0:
                    step = max(1, len(crest_idx) // 38)
                    for gi in crest_idx[::step][:38]:
                        tw_g = 0.55 + 0.45 * math.sin(t * 11.0 + float(scene.wv_phase[gi]))
                        draw_diamond_star(canvas, float(u[gi]), float(v[gi]), glint_fade * tw_g * 0.95, 19.0 * (12.0 / max(float(z[gi]), 2.5)), scene.wv_col[gi], six_point=False)

    # 4. Delicate Leading Spire-Tip Glint (soft, non-glaring jewel star guiding the rising pine crown 2.65s -> 8.85s)
    if 2.65 <= t <= 8.95:
        u_g = clamp((t - 2.65) / 6.30)
        g_sync = u_g * (1.0 - 0.15 * (1.0 - u_g) ** 2)
        tip_y = lerp(1.10, 7.52, np.clip(g_sync * 1.03 + 0.04 * (1.0 - g_sync), 0.0, 1.0))
        tip_alpha = smoothstep(2.65, 3.15, t) * (1.0 - smoothstep(8.25, 8.95, t))
        if tip_alpha > 1e-3:
            ut, vt, zt, valt = project_points(np.array([[0.0, tip_y, 0.0]], dtype=np.float32), cam_pos, right, up, fwd, shift_x)
            if valt[0]:
                # Subtle soft warm tip glow (no glaring oversized cross flare!)
                draw_crystal_orb_topper(canvas, float(ut[0]), float(vt[0]), 6.5 * (0.75 + 0.25 * tip_alpha), tip_alpha * 0.22)
                draw_diamond_star(canvas, float(ut[0]), float(vt[0]), tip_alpha * 0.38, 22.0 * (0.75 + 0.25 * tip_alpha), (1.42, 1.22, 0.72), six_point=False)


def draw_reverse_gravity_star_rain(canvas, scene, cam_pos, right, up, fwd, shift_x, t):
    """Replaced by the Water-Wave Particle Tide & Central Converging Tree Spire in draw_singularity_shockwave."""
    return


def draw_dual_weaving_meteors(canvas, cam_pos, right, up, fwd, shift_x, t, grow_h, alpha, front_half=True):
    """
    Unified, Depth-Occluded, Foliage-Hugging Twin Weaving Spirals (2.65s - 9.05s):
      - front_half=False: drawn BEFORE pine foliage so back-side loops are naturally occluded by dark spruce boughs!
      - front_half=True:  drawn AFTER pine foliage so front-side loops graze tightly across the pine needle tips!
      - Hugs the EXACT pine tree contour (zero floating gap!) with silky fine energy filaments + 1,400 shedding stardust beads
        that visually weave & pull the real pine branches into bloom!
    """
    if alpha <= 1e-3 or grow_h <= 0.005 or grow_h >= 0.998:
        return
    m_fade = smoothstep(0.005, 0.08, grow_h) * (1.0 - smoothstep(0.90, 0.998, grow_h))
    if m_fade <= 1e-3:
        return

    # Camera depth at tree center axis for crisp front/back occlusion split!
    z_center = float(np.dot(np.array([0.0, 3.6, 0.0], dtype=np.float32) - cam_pos, fwd))

    h_head = float(np.clip(grow_h * 1.03 + 0.04 * (1.0 - grow_h), 0.05, 0.998))
    h_tail = max(0.01, h_head - lerp(0.45, 0.88, grow_h))
    n_seg = 220
    h_seg = np.linspace(h_tail, h_head, n_seg, dtype=np.float32)
    s_frac = np.linspace(0.0, 1.0, n_seg, dtype=np.float32)

    # Exact pine-bough outer contour radius (hugs the pine tips tightly, ZERO floating gap!)
    r_hug = 3.24 * np.power(np.maximum(1.0 - h_seg * 0.91, 0.025), 1.15) + 0.06
    y_seg = 0.34 + h_seg * 7.12

    glow_buf = np.zeros((HEIGHT, WIDTH, 3), dtype=np.float32)
    core_buf = np.zeros((HEIGHT, WIDTH, 3), dtype=np.float32)

    # Twin opposing spirals wrapping 6.8 full lush turns around the rising tree!
    spirals = [
        (0.25,            6.80, (1.58, 1.18, 0.42), (1.75, 1.42, 0.76)),  # Champagne-Gold Silk Stream
        (0.25 + math.pi,  6.80, (0.36, 1.04, 1.72), (0.82, 1.40, 1.85)),  # Ice-Blue Silk Stream
    ]

    # Dense, soft volumetric stardust stream along the spirals (zero razor-sharp 1px wire!)
    rng_sp = np.random.default_rng(777)
    n_beads = 1350
    b_frac = np.power(rng_sp.uniform(0.0, 1.0, n_beads), 0.82).astype(np.float32)
    b_dr = rng_sp.normal(0.0, 0.14, n_beads).astype(np.float32)
    b_dy = rng_sp.normal(0.0, 0.12, n_beads).astype(np.float32)
    b_dth = rng_sp.normal(0.0, 0.12, n_beads).astype(np.float32)
    b_sz = rng_sp.choice([2.4, 3.6, 4.8], size=n_beads, p=[0.50, 0.35, 0.15]).astype(np.float32)
    b_br = rng_sp.uniform(0.60, 1.35, n_beads).astype(np.float32)

    for s_idx, (ph0, turns, t_col, h_col) in enumerate(spirals):
        th_seg = ph0 + h_seg * (turns * 2.0 * math.pi) + t * 2.45
        r_cur = r_hug + 0.08 * np.sin(h_seg * 18.0 + s_idx * 2.1 - t * 2.5)
        pts = np.stack([r_cur * np.cos(th_seg), y_seg, r_cur * np.sin(th_seg)], axis=-1).astype(np.float32)
        u, v, z, val = project_points(pts, cam_pos, right, up, fwd, shift_x)

        in_half = (z <= z_center + 0.12) if front_half else (z > z_center + 0.12)

        # Soft dreamy volumetric mist ribbon ONLY (no sharp 1px hard wire!)
        for k in range(n_seg - 1):
            if val[k] and val[k + 1] and in_half[k] and in_half[k + 1]:
                frac = (k / float(n_seg - 1)) ** 1.35
                b = m_fade * (0.14 + 0.86 * frac) * (1.0 if front_half else 0.50)
                pA = (int(round(u[k])), int(round(v[k])))
                pB = (int(round(u[k + 1])), int(round(v[k + 1])))
                cv2.line(glow_buf, pA, pB, tuple(c * b * 0.38 for c in t_col), int(max(3, 6 * frac)), cv2.LINE_AA)

        # 1,350 sparkling stardust beads locked directly onto the rising spiral ribbon!
        bh = h_tail + b_frac * (h_head - h_tail)
        shed = (1.0 - b_frac) ** 1.35
        br_r = 3.24 * np.power(np.maximum(1.0 - bh * 0.91, 0.025), 1.15) + 0.06 + b_dr * (0.35 + 1.35 * shed)
        b_th = ph0 + bh * (turns * 2.0 * math.pi) + t * 2.45 + b_dth * (0.30 + 1.05 * shed)
        b_y = np.maximum(0.06, 0.34 + bh * 7.12 + b_dy * (0.35 + 1.25 * shed))
        b_pts = np.stack([br_r * np.cos(b_th), b_y, br_r * np.sin(b_th)], axis=-1).astype(np.float32)
        ub, vb, zb, valb = project_points(b_pts, cam_pos, right, up, fwd, shift_x)
        in_half_b = (zb <= z_center + 0.18) if front_half else (zb > z_center + 0.18)
        vis_b = valb & in_half_b
        if np.any(vis_b):
            env_b = (0.20 + 0.95 * np.power(b_frac[vis_b], 1.2)) * m_fade * (0.30 if front_half else 0.14) * b_br[vis_b]
            b_col = np.array(t_col, dtype=np.float32)[None, :] * env_b[:, None]
            splat_particles(canvas, ub[vis_b], vb[vis_b], b_col, b_sz[vis_b])

        # SOFT DREAMY BLURRED ORB HEADS — ONE RICH GOLD & ONE RICH SAPPHIRE BLUE ("螺旋端头做成模糊的一蓝一金", zero harsh cross flare!)
        if val[-1]:
            is_head_front = float(z[-1]) <= z_center + 0.38
            if is_head_front == front_half:
                hu, hv, hz = float(u[-1]), float(v[-1]), float(z[-1])
                head_scale = min(1.40, 11.0 / max(hz, 2.5))
                head_op = m_fade * (1.05 if front_half else 0.65)
                # Saturated pure Gold (s_idx==0) vs pure Electric Sapphire-Blue (s_idx==1) soft blurred glow orb!
                orb_rgb = (1.88, 1.32, 0.28) if s_idx == 0 else (0.24, 1.02, 2.05)
                pad = int(min(64, max(24, 38 * head_scale)))
                x0, x1 = max(0, int(hu) - pad), min(WIDTH, int(hu) + pad + 1)
                y0, y1 = max(0, int(hv) - pad), min(HEIGHT, int(hv) + pad + 1)
                if x1 > x0 and y1 > y0:
                    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
                    r2 = (xx - hu) ** 2 + (yy - hv) ** 2
                    r_dist = np.sqrt(r2 + 1e-4)
                    # Smooth circular radial window -> 100% seamless petite round bokeh orb with ZERO square edge!
                    win_r = np.clip((pad - r_dist) / max(pad * 0.48, 1.0), 0.0, 1.0)
                    win_r = win_r * win_r * (3.0 - 2.0 * win_r)
                    sig_in = max(2.2, 4.2 * head_scale)
                    sig_out = max(5.5, 10.5 * head_scale)
                    glow_core = np.exp(-r2 / (2.0 * sig_in * sig_in)) * 0.68 * head_op
                    glow_mist = np.exp(-r2 / (2.0 * sig_out * sig_out)) * 0.36 * head_op
                    g_tot = (glow_core + glow_mist) * win_r
                    canvas[y0:y1, x0:x1, 0] += g_tot * orb_rgb[0]
                    canvas[y0:y1, x0:x1, 1] += g_tot * orb_rgb[1]
                    canvas[y0:y1, x0:x1, 2] += g_tot * orb_rgb[2]
                # Compact stardust mist puff around the petite blurred gold/blue head
                rng_hd = np.random.default_rng(900 + s_idx)
                n_hp = 55
                hp_pts = pts[-1][None, :] + rng_hd.normal(0.0, 0.09, (n_hp, 3)).astype(np.float32)
                uhp, vhp, zhp, valhp = project_points(hp_pts, cam_pos, right, up, fwd, shift_x)
                if np.any(valhp):
                    hp_c = np.tile(np.array([orb_rgb], dtype=np.float32), (int(np.sum(valhp)), 1)) * (head_op * 0.26)
                    splat_particles(canvas, uhp[valhp], vhp[valhp], hp_c, rng_hd.choice([2.4, 3.6], size=int(np.sum(valhp))).astype(np.float32))

    canvas += cv2.GaussianBlur(glow_buf, (0, 0), 6.5) * 0.85


def draw_crown_supernova_burst(canvas, scene, cam_pos, right, up, fwd, shift_x, apex_y, t):
    """
    t = 7.45s -> 11.2s: Right as the tree completes blooming at the apex, triggers a radiant
    gold & ice-blue particle supernova explosion + luminous radial streaks & shockwave halo
    while the camera pulls back dramatically!
    """
    t0 = 9.55
    if t < t0:
        return
    dt = t - t0
    fade = smoothstep(t0, t0 + 0.08, t) * (1.0 - smoothstep(15.2, 17.9, t))
    if fade <= 1e-3:
        return

    # 1. Blazing supernova flash + expanding 3D crown shockwave halo (7.45s -> 8.65s)
    flash = math.exp(-((dt - 0.06) / 0.24) ** 2)
    if flash > 0.01:
        ua, va, za, vala = project_points(np.array([[0.0, apex_y, 0.0]], dtype=np.float32), cam_pos, right, up, fwd, shift_x)
        if vala[0]:
            draw_diamond_star(canvas, float(ua[0]), float(va[0]), flash * 1.65, 175.0 * (0.7 + 0.5 * flash), (1.58, 1.32, 0.82), six_point=True)
            draw_anamorphic_streak(canvas, float(ua[0]), float(va[0]), flash * 1.40, half_w=460.0, color=(0.55, 1.05, 1.68))

    # Subtle gossamer expanding crown mist halo (ultra-delicate, never thick hula-hoops!)
    if dt <= 1.05:
        u_sw = clamp(dt / 1.02)
        e_sw = 1.0 - (1.0 - u_sw) ** 2.6
        sw_fade = (1.0 - smoothstep(0.25, 1.02, dt))
        if sw_fade > 1e-3:
            n_seg = 96
            th = np.linspace(0.0, 2.0 * math.pi, n_seg + 1, dtype=np.float32)
            glow_buf = np.zeros((HEIGHT, WIDTH, 3), dtype=np.float32)
            for r_rad, col_rgb, tilt in [
                (lerp(0.25, 5.2, e_sw), (0.45, 1.08, 1.78),  0.22),
                (lerp(0.18, 4.1, e_sw), (1.62, 1.20, 0.42), -0.24),
            ]:
                pts = np.stack([
                    r_rad * np.cos(th),
                    apex_y + r_rad * math.sin(tilt) * np.sin(th),
                    r_rad * np.sin(th) * math.cos(tilt),
                ], axis=-1).astype(np.float32)
                u, v, z, val = project_points(pts, cam_pos, right, up, fwd, shift_x)
                for i in range(n_seg):
                    if val[i] and val[i + 1]:
                        pA = (int(round(u[i])), int(round(v[i])))
                        pB = (int(round(u[i + 1])), int(round(v[i + 1])))
                        cv2.line(glow_buf, pA, pB, tuple(c * sw_fade * 0.42 for c in col_rgb), 1, cv2.LINE_AA)
            canvas += cv2.GaussianBlur(glow_buf, (0, 0), 4.5) * 0.72 + glow_buf * 0.35

    # 2. Explosive Full-Screen Gold & Ice-Blue Stardust Expansion ("迅速扩散至整个画面") -> Smooth Snowfall Cascade!
    drag = (1.0 - math.exp(-dt * 2.85)) / 1.12 + 0.075 * min(dt, 4.5)
    dist_tr = scene.crown_spd * drag
    pos = scene.crown_dir * dist_tr[:, None]

    # Smooth transition from explosive outward burst (dt < 1.2s) into gentle, graceful downward fall!
    fall_t = max(0.0, dt - 0.55)
    fall_y = scene.crown_fall_spd * (fall_t ** 1.22) * 0.72
    pos[:, 1] += apex_y - fall_y
    # Delicate shimmering air flutter while drifting downward
    flutter = smoothstep(0.9, 2.6, dt)
    pos[:, 0] += flutter * 0.24 * np.sin(t * 1.5 + scene.crown_phase)
    pos[:, 2] += flutter * 0.24 * np.cos(t * 1.3 + scene.crown_phase)

    # Smooth, graceful 3D Differential Galaxy Vortex Rotation synchronized with the gentler camera orbit
    r_xy = np.sqrt(pos[:, 0] ** 2 + pos[:, 2] ** 2) + 0.30
    omega = 1.15 + 1.25 / (0.80 + 0.24 * r_xy)
    sw_ang = dt * omega
    cs, ss = np.cos(sw_ang), np.sin(sw_ang)
    px = pos[:, 0] * cs - pos[:, 2] * ss
    pz = pos[:, 0] * ss + pos[:, 2] * cs
    pos[:, 0], pos[:, 2] = px, pz

    # Particles fade softly right as they reach the reflective floor plane (y <= 0.05)
    alive = pos[:, 1] > 0.02
    floor_fade = np.clip((pos[:, 1] - 0.02) / 0.55, 0.0, 1.0).astype(np.float32)

    u, v, z, valid = project_points(pos, cam_pos, right, up, fwd, shift_x)
    valid = valid & alive
    if np.any(valid):
        u_v, v_v, z_v = u[valid], v[valid], np.maximum(z[valid], 1.6)
        tw = 0.64 + 0.36 * np.sin(t * 9.5 + scene.crown_phase[valid])
        atten = np.clip(16.0 / z_v, 0.50, 1.45)
        cascade_env = lerp(1.30, 0.85, smoothstep(1.8, 4.5, dt))
        col_v = scene.crown_col[valid] * (fade * 0.115 * cascade_env * floor_fade[valid] * tw * atten)[:, None]
        sz_base = scene.crown_size[valid]

        # True 3D depth-scaled particle sizing ("离镜头近的粒子尺寸变大"):
        # Distant particles stay fine & crisp; mid particles scale smoothly; near-camera particles bloom into large lush bokeh orbs!
        near_mask = z_v < 10.2
        far_mask = ~near_mask

        if np.any(far_mask):
            depth_scale = np.clip((15.5 / z_v[far_mask]) ** 1.15, 0.50, 1.85)
            dyn_size = np.clip(sz_base[far_mask] * depth_scale, 2.4, 9.5)
            splat_particles(canvas, u_v[far_mask], v_v[far_mask], col_v[far_mask] * 0.92, dyn_size)

        if np.any(near_mask):
            un, vn, zn = u_v[near_mask], v_v[near_mask], z_v[near_mask]
            cn, szn = col_v[near_mask], sz_base[near_mask]
            # Refined, moderately larger & softly dimmed near-camera bokeh orbs (never oversized or glaring!)
            for idx_n in range(len(un)):
                cx, cy, cz = float(un[idx_n]), float(vn[idx_n]), float(zn[idx_n])
                rad = float(np.clip((40.0 / max(cz, 2.2)) * (szn[idx_n] / 5.2), 5.0, 16.0))
                pad = int(rad * 1.45) + 2
                x0, x1 = max(0, int(cx) - pad), min(WIDTH, int(cx) + pad + 1)
                y0, y1 = max(0, int(cy) - pad), min(HEIGHT, int(cy) + pad + 1)
                if x1 <= x0 or y1 <= y0:
                    continue
                yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
                r_dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2 + 1e-4)
                norm_r = r_dist / rad
                disc = np.clip(1.0 - norm_r * norm_r, 0.0, 1.0) ** 1.85
                halo = np.exp(-norm_r * norm_r * 2.1) * 0.32
                w_orb = (disc * 0.65 + halo) * np.clip((pad - r_dist) / max(pad * 0.35, 1.0), 0.0, 1.0)
                lum_fac = min(1.0, (6.0 / rad) ** 0.72) * 0.88
                canvas[y0:y1, x0:x1, 0] += w_orb * float(cn[idx_n, 0]) * lum_fac
                canvas[y0:y1, x0:x1, 1] += w_orb * float(cn[idx_n, 1]) * lum_fac
                canvas[y0:y1, x0:x1, 2] += w_orb * float(cn[idx_n, 2]) * lum_fac

        # Orbital motion-blur line tails removed per user request (pure sparkling swirling particles)

        # 3. Continuous Falling Faceted Sparkling Diamonds ("顶部掉落闪砖") cascading from the tree topper (9.55s -> 18.0s)!
    dia_global_fade = smoothstep(t0, t0 + 0.25, t)
    if dia_global_fade > 1e-3:
        rng_d = np.random.default_rng(202699)
        n_dia = 78
        d_th0 = rng_d.uniform(0.0, 2.0 * math.pi, n_dia).astype(np.float32)
        d_rad_out = rng_d.uniform(0.65, 5.4, n_dia).astype(np.float32)
        d_cycle = rng_d.uniform(3.4, 5.8, n_dia).astype(np.float32)
        d_delay = rng_d.uniform(0.0, 4.2, n_dia).astype(np.float32)
        d_phase = rng_d.uniform(0.0, 2.0 * math.pi, n_dia).astype(np.float32)
        d_size = rng_d.uniform(13.5, 25.0, n_dia).astype(np.float32)
        # Luxury rose-pink, champagne-gold, and pure ice-diamond white sparkling gems
        d_pick = rng_d.random(n_dia)
        d_cols = np.where(
            (d_pick < 0.36)[:, None],
            np.array([[1.78, 0.82, 1.32]], dtype=np.float32),   # Rose-Pink Diamond
            np.where(
                (d_pick < 0.74)[:, None],
                np.array([[1.75, 1.38, 0.62]], dtype=np.float32),  # Champagne-Gold Diamond
                np.array([[1.32, 1.58, 1.88]], dtype=np.float32),  # Pure Crystal-White Diamond
            ),
        )

        # Looping graceful fountain-drop from apex_y (7.56) -> outward & downward around the tree canopy
        t_eff = dt - d_delay
        active_d = t_eff >= 0.0
        if np.any(active_d):
            age = np.where(active_d, t_eff % d_cycle, 0.0)
            prog = age / d_cycle  # 0.0 (spawn at topper) -> 1.0 (near floor)
            # Graceful fountain arc outward from topper, then gentle fluttering descent
            r_d = d_rad_out * (1.0 - np.power(1.0 - prog, 2.15))
            y_d = apex_y + 0.55 * np.sin(np.minimum(prog * 3.5, 1.0) * math.pi) * (1.0 - prog) - 7.15 * np.power(prog, 1.35)
            th_d = d_th0 + prog * 1.15 + 0.14 * np.sin(t * 2.2 + d_phase)
            x_d = r_d * np.cos(th_d) + 0.16 * np.sin(t * 1.8 + d_phase)
            z_d = r_d * np.sin(th_d) + 0.16 * np.cos(t * 1.6 + d_phase)
            d_pos = np.stack([x_d, y_d, z_d], axis=-1).astype(np.float32)

            ud, vd, zd, vald = project_points(d_pos, cam_pos, right, up, fwd, shift_x)
            vald = vald & active_d & (y_d > 0.25)
            for idx in np.where(vald)[0]:
                p_i = float(prog[idx])
                env_i = smoothstep(0.0, 0.08, p_i) * (1.0 - smoothstep(0.82, 1.0, p_i))
                # Faceted gem glint twinkle (sharp sparkling flashes as the diamond tumbles!)
                tw_raw = 0.5 + 0.5 * math.sin(t * 7.2 + float(d_phase[idx]))
                tw_i = 0.42 + 0.88 * (tw_raw ** 2.2)
                sc_i = float(d_size[idx]) * (12.0 / max(float(zd[idx]), 3.0)) * (0.72 + 0.35 * tw_raw)
                # Crisp 6-point sparkling diamond star + tiny faceted white-hot gem center
                draw_diamond_star(canvas, float(ud[idx]), float(vd[idx]), dia_global_fade * env_i * tw_i * 0.92, sc_i, d_cols[idx], six_point=True)



def draw_flanking_fireworks(canvas, cam_pos, right, up, fwd, shift_x, t):
    """
    Delicate, compact 3D particle fireworks ("小范围炸开的粒子代表烟花") blooming on both
    upper-left and upper-right flanks of the Christmas tree after the crown bursts open (10.6s -> 18.0s).
    Each burst uses authentic chrysanthemum/willow physics: rapid spherical expansion + gentle gravity droop
    + 2 pure-particle glitter wake beads (zero hard lines!).
    """
    if t < 10.65:
        return

    # (t_start, side_sign [-1=left, +1=right], lat_dist, height_y, max_rad, main_rgb, core_rgb, seed)
    bursts = [
        # +30% wider, center-outward pure-radial Gold/Blue/Pink tricolor 3D fireworks in open outer upper sky!
        (10.75, -1.0, 8.35, 5.85, 2.76, (1.95, 1.48, 0.56), (1.98, 1.72, 1.15), 501),
        (11.45,  1.0, 8.55, 6.10, 2.96, (1.95, 1.48, 0.56), (1.98, 1.72, 1.15), 502),
        (12.55, -1.0, 8.65, 6.25, 2.68, (1.95, 1.48, 0.56), (1.98, 1.72, 1.15), 503),
        (13.35,  1.0, 8.25, 5.65, 2.84, (1.95, 1.48, 0.56), (1.98, 1.72, 1.15), 504),
        (14.55, -1.0, 8.10, 6.00, 2.74, (1.95, 1.48, 0.56), (1.98, 1.72, 1.15), 505),
        (15.25,  1.0, 8.20, 6.15, 2.88, (1.95, 1.48, 0.56), (1.98, 1.72, 1.15), 506),
        (16.15, -1.0, 8.05, 5.80, 2.80, (1.95, 1.48, 0.56), (1.98, 1.72, 1.15), 507),
        (16.55,  1.0, 8.25, 5.95, 2.86, (1.95, 1.48, 0.56), (1.98, 1.72, 1.15), 508),
    ]

    all_u, all_v, all_c, all_s = [], [], [], []
    for t0, side, lat_d, y0, r_max, col_main, col_core, b_seed in bursts:
        dt = t - t0
        if dt < 0.0 or dt > 1.15:
            continue

        # Anchor each firework to the current frame's upper-left/right sky plane so it NEVER sweeps across the screen when the camera orbits!
        r_horiz = np.array([right[0], 0.0, right[2]], dtype=np.float32)
        rn = float(np.linalg.norm(r_horiz))
        if rn > 1e-5:
            r_horiz /= rn
        f_horiz = np.array([fwd[0], 0.0, fwd[2]], dtype=np.float32)
        fn = float(np.linalg.norm(f_horiz))
        if fn > 1e-5:
            f_horiz /= fn
        center = r_horiz * (side * lat_d) + f_horiz * 0.45 + np.array([0.0, y0, 0.0], dtype=np.float32)

        # Soft ignition flash at burst center (0.0s -> 0.30s)
        flash = math.exp(-((dt - 0.04) / 0.14) ** 2)
        if flash > 0.02:
            uc, vc, zc, valc = project_points(center[None, :], cam_pos, right, up, fwd, shift_x)
            if valc[0]:
                cx, cy = float(uc[0]), float(vc[0])
                pad = 28
                x0, x1 = max(0, int(cx) - pad), min(WIDTH, int(cx) + pad + 1)
                y0_p, y1_p = max(0, int(cy) - pad), min(HEIGHT, int(cy) + pad + 1)
                if x1 > x0 and y1_p > y0_p:
                    yy, xx = np.mgrid[y0_p:y1_p, x0:x1].astype(np.float32)
                    r2 = (xx - cx) ** 2 + (yy - cy) ** 2
                    gf = np.exp(-r2 / (2.0 * 9.5 * 9.5)) * (flash * 0.55)
                    canvas[y0_p:y1_p, x0:x1, 0] += gf * col_core[0]
                    canvas[y0_p:y1_p, x0:x1, 1] += gf * col_core[1]
                    canvas[y0_p:y1_p, x0:x1, 2] += gf * col_core[2]

        # Generate 380 spherical center-outward particles in Gold, Ice-Blue & Sakura Pink tricolor!
        rng_f = np.random.default_rng(b_seed)
        n_p = 380
        # Fibonacci sphere + slight organic jitter for realistic center-to-all-directions explosion
        idx = np.arange(n_p, dtype=np.float32) + 0.5
        phi = np.arccos(1.0 - 2.0 * idx / n_p) + rng_f.normal(0.0, 0.06, n_p).astype(np.float32)
        theta = (math.pi * (1.0 + 5.0 ** 0.5) * idx + rng_f.normal(0.0, 0.08, n_p)).astype(np.float32)
        dirs = np.stack([np.sin(phi) * np.cos(theta), np.cos(phi), np.sin(phi) * np.sin(theta)], axis=-1).astype(np.float32)

        # Three concentric radial shells shooting out from center -> outer rim
        shell_u = rng_f.random(n_p)
        spd_scale = np.where(
            shell_u < 0.28, rng_f.uniform(0.40, 0.64, n_p),
            np.where(shell_u < 0.62, rng_f.uniform(0.68, 0.90, n_p), rng_f.uniform(0.92, 1.15, n_p))
        ).astype(np.float32)
        ph_tw = rng_f.uniform(0.0, 6.28, n_p).astype(np.float32)

        # Tricolor palette: Champagne Gold, Ice-Blue, Sakura Rose-Pink
        tri_palette = np.array([
            [1.95, 1.48, 0.54],  # Gold
            [0.52, 1.32, 2.08],  # Ice-Blue
            [1.96, 0.72, 1.44],  # Sakura Pink
        ], dtype=np.float32)
        c_idx = rng_f.integers(0, 3, size=n_p)
        c_arr = tri_palette[c_idx]

        # Rapid scatter & swift vanish envelope (pops open immediately, scatters outward & disappears cleanly by 1.10s!)
        life_fade = smoothstep(0.0, 0.05, dt) * (1.0 - smoothstep(0.32, 1.10, dt))
        if life_fade <= 1e-3:
            continue

        # Render leading spark + 2 tight glitter wake beads bursting rapidly outward from center & scattering away!
        for lag, w_lag, sz_lag in [(0.0, 1.00, 4.6), (0.032, 0.50, 3.0), (0.064, 0.22, 2.0)]:
            dt_l = dt - lag
            if dt_l <= 0.004:
                continue
            r_l = (r_max * (1.0 - math.exp(-dt_l * 5.6)) + 0.42 * dt_l) * spd_scale
            pts_l = center[None, :] + dirs * r_l[:, None]
            ul, vl, zl, vall = project_points(pts_l, cam_pos, right, up, fwd, shift_x)
            if np.any(vall):
                tw = 0.55 + 0.45 * np.sin(t * 16.0 + ph_tw[vall] + lag * 12.0)
                atten = np.clip(14.5 / np.maximum(zl[vall], 2.0), 0.55, 1.45)
                br = (life_fade * w_lag * 0.28 * tw * atten)[:, None]
                all_u.append(ul[vall])
                all_v.append(vl[vall])
                all_c.append((c_arr[vall] * br).astype(np.float32))
                all_s.append(np.full(int(np.sum(vall)), sz_lag, dtype=np.float32))

    if all_u:
        splat_particles(canvas, np.concatenate(all_u), np.concatenate(all_v), np.concatenate(all_c), np.concatenate(all_s))


def draw_top_star_rings(canvas, cam_pos, right, up, fwd, shift_x, apex_y, t, orb_alpha, front_half=True):
    """
    Draws two crisp luminous star rings (one champagne-gold, one ice-blue) orbiting outside the topper orb.
    Split into back-half (behind orb) and front-half (in front of orb) for true 3D orbital depth!
    """
    if orb_alpha <= 1e-3:
        return
    z_orb = float(np.dot(np.array([0.0, apex_y, 0.0], dtype=np.float32) - cam_pos, fwd))
    ring_specs = [
        # (radius, rx, rz, spin_speed, base_color, comet_color) — 25% smaller, refined & delicate!
        (0.795, 0.44, 0.34,  1.15, (1.58, 1.18, 0.40), (1.75, 1.48, 0.85)),   # Outer Champagne Gold Star Ring
        (0.660, -0.48, -0.36, -1.35, (1.88, 0.72, 1.40), (2.08, 1.18, 1.72)), # Inner Sakura Rose-Pink Star Ring
    ]
    n_seg = 120
    th = np.linspace(0.0, 2.0 * math.pi, n_seg, endpoint=False, dtype=np.float32)

    glow_buf = np.zeros((HEIGHT, WIDTH, 3), dtype=np.float32)
    core_buf = np.zeros((HEIGHT, WIDTH, 3), dtype=np.float32)

    for r_rad, rx, rz, spd, col_rgb, comet_rgb in ring_specs:
        p0 = np.stack([r_rad * np.cos(th), np.zeros_like(th), r_rad * np.sin(th)], axis=-1).astype(np.float32)
        cx, sx, cz, sz = math.cos(rx), math.sin(rx), math.cos(rz), math.sin(rz)
        y1 = p0[:, 1] * cx - p0[:, 2] * sx
        z1 = p0[:, 1] * sx + p0[:, 2] * cx
        p_tilt = np.stack([p0[:, 0] * cz - y1 * sz, p0[:, 0] * sz + y1 * cz, z1], axis=-1)

        spin = t * spd
        cs, ss = math.cos(spin), math.sin(spin)
        pts = np.stack([
            p_tilt[:, 0] * cs - p_tilt[:, 2] * ss,
            p_tilt[:, 1] + apex_y,
            p_tilt[:, 0] * ss + p_tilt[:, 2] * cs,
        ], axis=-1).astype(np.float32)

        u, v, z, val = project_points(pts, cam_pos, right, up, fwd, shift_x)
        # Depth split: front_half draws segments closer than the orb center; back_half draws behind
        for i in range(n_seg):
            j = (i + 1) % n_seg
            if not (val[i] and val[j]):
                continue
            z_mid = 0.5 * (float(z[i]) + float(z[j]))
            is_front = z_mid <= z_orb + 0.02
            if is_front != front_half:
                continue
            # Orbital comet-sweep brightness variation around the ring
            ang_head = (th[i] + spin * 0.4) % (2.0 * math.pi)
            comet = 0.55 + 0.65 * (0.5 + 0.5 * math.cos(ang_head)) ** 3.0
            bright = orb_alpha * comet * (1.12 if front_half else 0.75)
            pA = (int(round(u[i])), int(round(v[i])))
            pB = (int(round(u[j])), int(round(v[j])))
            cv2.line(glow_buf, pA, pB, tuple(c * bright * 0.48 for c in col_rgb), 3, cv2.LINE_AA)
            cv2.line(core_buf, pA, pB, tuple(c * bright * 1.00 for c in col_rgb), 2, cv2.LINE_AA)

        # Draw orbiting star glint on the ring if in this half
        g_idx = int(((-spin * 0.4) % (2.0 * math.pi)) / (2.0 * math.pi) * n_seg) % n_seg
        if val[g_idx]:
            is_g_front = float(z[g_idx]) <= z_orb + 0.02
            if is_g_front == front_half:
                draw_diamond_star(canvas, float(u[g_idx]), float(v[g_idx]), orb_alpha * 0.85, 12.5, comet_rgb, six_point=False)

    canvas += cv2.GaussianBlur(glow_buf, (0, 0), 2.6) * 0.68 + core_buf * 0.82



def draw_opening_parallax_and_warp(canvas, cam_pos, right, up, fwd, shift_x, t, implode, fade):
    """
    100% Volumetric Particle Stardust Rivers & Dreamy Bokeh Opening (0.0 - 2.30s, ZERO rigid vector lines!):
      1. 3 billowing 3D Milky-Way Stardust Rivers (Champagne Gold, Electric Sapphire, Sakura Rose-Pink)
         composed of 7,500 organic glowing particles swirling inward like liquid aurora galaxies!
      2. Soft out-of-focus foreground lens bokeh orbs (gold, cyan, rose-pink) gliding past the wide-angle camera
         for velvety depth-of-field parallax — zero stiff laser lines!
      3. Cascading particle waterfall trail as the gathered cluster plummets downward (1.78s -> 2.24s) to ignite the tide!
    """
    if fade <= 1e-3:
        return

    # Phase 1 (0.0->1.38s): Soar steeply UPWARD ("先向上冲"); Phase 2 (1.38->2.22s): Rapid gravity plunge & collision ("再快速坠落撞击在一起")
    rise_u = ease_out_cubic(clamp(t / 1.38))
    drop_u = clamp((t - 1.38) / 0.84)
    core_y = lerp(0.35, 5.55, rise_u) - 5.40 * (drop_u ** 2.45)

    # 1. Soft Out-of-Focus 3D Foreground Lens Bokeh Orbs (gold, sapphire, rose-pink) gliding past camera
    bk_fade = smoothstep(0.0, 0.18, t) * (1.0 - smoothstep(1.85, 2.24, t))
    if bk_fade > 1e-3:
        rng_b = np.random.default_rng(7721)
        n_bk = 85
        th_b = rng_b.uniform(0.0, 2.0 * math.pi, n_bk).astype(np.float32) + t * 0.35
        r_b = rng_b.uniform(2.4, 9.2, n_bk).astype(np.float32) * lerp(1.0, 0.35, implode ** 1.5)
        y_b = rng_b.uniform(-0.4, 4.8, n_bk).astype(np.float32)
        pts_b = np.stack([r_b * np.cos(th_b), y_b, r_b * np.sin(th_b)], axis=-1).astype(np.float32)
        ub, vb, zb, valb = project_points(pts_b, cam_pos, right, up, fwd, shift_x)
        if np.any(valb):
            bk_small = np.zeros((HEIGHT // 2, WIDTH // 2, 3), dtype=np.float32)
            col_b = blue_gold_palette(rng_b.uniform(0.0, 1.0, n_bk))
            col_b[rng_b.random(n_bk) < 0.32] = np.array([1.88, 0.74, 1.40], dtype=np.float32)
            for i in np.where(valb)[0]:
                z_i = float(zb[i])
                if z_i < 0.8 or z_i > 12.5:
                    continue
                near_fac = clamp((6.5 - z_i) / 5.4)
                rad_px = int(max(3, min(26, 4.0 + 22.0 * (near_fac ** 1.5))))
                alpha_i = bk_fade * (0.07 + 0.17 * near_fac)
                c = (float(col_b[i, 0]) * alpha_i, float(col_b[i, 1]) * alpha_i, float(col_b[i, 2]) * alpha_i)
                cv2.circle(bk_small, (int(ub[i] * 0.5), int(vb[i] * 0.5)), max(1, rad_px // 2), c, -1, cv2.LINE_AA)
            bk_blur = cv2.GaussianBlur(bk_small, (0, 0), 5.2)
            canvas += cv2.resize(bk_blur, (WIDTH, HEIGHT), interpolation=cv2.INTER_LINEAR)

    # 2. Three Billowing 3D Volumetric Stardust Rivers (7,500 organic particles — Champagne Gold, Electric Blue, Sakura Pink)
    river_fade = smoothstep(0.0, 0.15, t) * (1.0 - smoothstep(2.14, 2.26, t))
    if river_fade > 1e-3:
        rng_r = np.random.default_rng(44891)
        n_per_river = 2500
        u_col = clamp(t / 2.18)
        river_specs = [
            # (phase_offset, tilt_x, tilt_z, main_col, accent_col)
            (0.0,                 0.38,  0.30, np.array([1.72, 1.30, 0.48], dtype=np.float32), np.array([1.95, 1.65, 0.92], dtype=np.float32)),  # Champagne Gold River
            (2.0 * math.pi / 3,  -0.42, -0.28, np.array([0.42, 1.15, 1.95], dtype=np.float32), np.array([0.85, 1.55, 2.10], dtype=np.float32)),  # Electric Sapphire River
            (4.0 * math.pi / 3,   0.24, -0.46, np.array([1.88, 0.72, 1.38], dtype=np.float32), np.array([2.05, 1.15, 1.68], dtype=np.float32)),  # Sakura Rose-Pink River
        ]
        all_u, all_v, all_c, all_s = [], [], [], []
        for r_i, (ph0, tx, tz, m_col, a_col) in enumerate(river_specs):
            cx_r, sx_r = math.cos(tx), math.sin(tx)
            cz_r, sz_r = math.cos(tz), math.sin(tz)

            # Parametric position along the flowing stardust river (0=trailing mist, 1=leading comet head)
            s_param = np.power(rng_r.uniform(0.0, 1.0, n_per_river), 0.72).astype(np.float32)
            # Sample backward in time up to 0.72s so each river forms a sleek soaring & plunging comet stream!
            t_p = np.maximum(0.0, t - (1.0 - s_param) * 0.72)
            u_p = np.clip(t_p / 2.20, 0.0, 1.0)
            # Soar upward in an ascending wide-to-mid helix (0->1.38s), then converge sharply into head-on collision (1.38->2.22s)!
            r_p_rise = np.clip(t_p / 1.38, 0.0, 1.0)
            r_p_rise_e = 1.0 - np.power(1.0 - r_p_rise, 3.0)
            d_p = np.clip((t_p - 1.38) / 0.84, 0.0, 1.0)
            r_base = lerp(4.8, 2.0, r_p_rise_e) * (1.0 - np.power(d_p, 1.75)) + 0.06
            th_p = ph0 + t_p * 3.8 + 4.8 * np.power(d_p, 1.9)

            # Organic billowing ribbon width (tight glowing head, wispy stardust tail)
            spread = (0.12 + 0.56 * np.power(1.0 - s_param, 1.35)) * lerp(1.0, 0.34, d_p)
            dr = rng_r.normal(0.0, 1.0, n_per_river).astype(np.float32) * spread
            dy = rng_r.normal(0.0, 0.55, n_per_river).astype(np.float32) * spread
            dth = rng_r.normal(0.0, 0.09, n_per_river).astype(np.float32) * (1.2 - 0.6 * s_param)

            r_cur = np.maximum(0.04, r_base + dr)
            px = r_cur * np.cos(th_p + dth)
            py = 0.28 * np.sin(th_p * 2.0) * (1.0 - d_p) + dy
            pz = r_cur * np.sin(th_p + dth)

            # Subtle tilt during ascent, straightening vertically during the rapid downward plunge & collision!
            tilt_mix = (1.0 - np.power(d_p, 1.2)) * 0.55
            y1 = py * cx_r - pz * sx_r
            z1 = py * sx_r + pz * cx_r
            x2 = px * (1.0 - tilt_mix) + (px * cz_r - y1 * sz_r) * tilt_mix
            y2 = py * (1.0 - tilt_mix) + (px * sz_r + y1 * cz_r) * tilt_mix
            z1 = pz * (1.0 - tilt_mix) + z1 * tilt_mix

            # Steep upward surge (0.35 -> 5.55) followed by rapid plummet (5.55 -> 0.15) to slam together!
            y_ctr = lerp(0.35, 5.55, r_p_rise_e) - 5.40 * np.power(d_p, 2.45)

            pts_r = np.stack([x2, y2 + y_ctr, z1], axis=-1).astype(np.float32)
            ur, vr, zr, valr = project_points(pts_r, cam_pos, right, up, fwd, shift_x)
            if np.any(valr):
                s_v = s_param[valr]
                tw = 0.68 + 0.32 * np.sin(t * 9.0 + rng_r.uniform(0.0, 6.28, int(np.sum(valr))))
                atten = np.clip(11.0 / np.maximum(zr[valr], 1.6), 0.45, 1.45)
                # Head glows bright pearl-accent; wispy tail glows saturated gold/blue/pink!
                mix_a = np.power(s_v, 3.2)[:, None]
                c_base = m_col[None, :] * (1.0 - mix_a) + a_col[None, :] * mix_a
                bright = river_fade * (0.045 + 0.165 * np.power(s_v, 1.55)) * tw * atten
                all_u.append(ur[valr])
                all_v.append(vr[valr])
                all_c.append((c_base * bright[:, None]).astype(np.float32))
                all_s.append(rng_r.choice([2.4, 3.8, 5.4], size=int(np.sum(valr)), p=[0.55, 0.33, 0.12]).astype(np.float32))

            # Luminous comet head leading each soaring & plunging stardust river
            r_hd = lerp(4.8, 2.0, rise_u) * (1.0 - (drop_u ** 1.75)) + 0.06
            th_hd = ph0 + t * 3.8 + 4.8 * (drop_u ** 1.9)
            hx, hy, hz_l = r_hd * math.cos(th_hd), 0.28 * math.sin(th_hd * 2.0) * (1.0 - drop_u), r_hd * math.sin(th_hd)
            t_m = (1.0 - (drop_u ** 1.2)) * 0.55
            hy1 = hy * cx_r - hz_l * sx_r
            hz1_t = hy * sx_r + hz_l * cx_r
            hx2 = hx * (1.0 - t_m) + (hx * cz_r - hy1 * sz_r) * t_m
            hy2 = hy * (1.0 - t_m) + (hx * sz_r + hy1 * cz_r) * t_m
            hz1 = hz_l * (1.0 - t_m) + hz1_t * t_m
            uhd, vhd, zhd, valhd = project_points(np.array([[hx2, hy2 + core_y, hz1]], dtype=np.float32), cam_pos, right, up, fwd, shift_x)
            if valhd[0]:
                hsz = min(56.0, max(18.0, 32.0 * (8.5 / max(float(zhd[0]), 2.0)) * (0.85 + 0.40 * u_col)))
                draw_diamond_star(canvas, float(uhd[0]), float(vhd[0]), river_fade * (0.72 + 0.38 * u_col), hsz, tuple(float(x) for x in a_col), six_point=True)

        if all_u:
            splat_particles(canvas, np.concatenate(all_u), np.concatenate(all_v), np.concatenate(all_c), np.concatenate(all_s))

    # 3. Soft Cascading Stardust Waterfall Trail during the 1.78s -> 2.24s Vertical Plummet (pure particles, zero stiff lines!)
    if 1.38 <= t <= 2.26:
        drop_alpha = smoothstep(1.78, 1.90, t) * (1.0 - smoothstep(2.18, 2.26, t))
        if drop_alpha > 1e-3:
            rng_d = np.random.default_rng(6612)
            n_dp = 900
            frac_d = rng_d.uniform(0.0, 1.0, n_dp).astype(np.float32)
            y_top_tr = min(2.85, core_y + 2.25 * drop_u)
            yd = lerp(core_y, y_top_tr, frac_d)
            rad_d = (0.08 + 0.38 * frac_d) * rng_d.uniform(0.1, 1.0, n_dp).astype(np.float32)
            thd = rng_d.uniform(0.0, 2.0 * math.pi, n_dp).astype(np.float32)
            pts_d = np.stack([rad_d * np.cos(thd), yd, rad_d * np.sin(thd)], axis=-1).astype(np.float32)
            ud, vd, zd, vald = project_points(pts_d, cam_pos, right, up, fwd, shift_x)
            if np.any(vald):
                dp_pick = rng_d.random(int(np.sum(vald)))
                dp_col = np.where(
                    (dp_pick < 0.34)[:, None],
                    np.array([[1.92, 0.78, 1.44]], dtype=np.float32),
                    np.where(
                        (dp_pick < 0.68)[:, None],
                        np.array([[1.78, 1.38, 0.62]], dtype=np.float32),
                        np.array([[0.58, 1.28, 2.05]], dtype=np.float32),
                    ),
                ) * (drop_alpha * (0.28 * (1.0 - frac_d[vald]) ** 0.7))[:, None]
                splat_particles(canvas, ud[vald], vd[vald], dp_col, rng_d.choice([2.8, 4.2], size=int(np.sum(vald))).astype(np.float32))



def draw_background_star_diamonds(canvas, yaw, pitch, t):
    """
    Pure round, cross-free celestial stars organically embedded in the 360-degree rotating cosmic sky dome:
      - ZERO cross/starburst rays ("背景里的星辰不需要十字光辉") — pure soft round star cores + gentle nebula halos
      - Extra scattered stars on the right side ("同时右侧加一些星辰") + subtle faint 360° starfield
      - Locked 1:1 to the 1.15x 360° sky-dome rotation so the background unmistakably sweeps past during camera spin!
    """
    # (u_frac, v_frac, core_r, color_rgb, aura_rad, base_alpha, twinkle_speed, phase)
    # 3 gentle stars on the left + 6 scattered stars on the right + subtle deep-sky companions around the 360° dome
    star_specs = [
        # Reduced by ~30% (13 -> 9 wisps) for cleaner dark-sky breathing room while keeping richer right-side presence
        # Left sky (2 soft wisps)
        (0.09, 0.18, 2.8, (1.30, 1.06, 0.64), 24.0, 0.38, 1.8, 0.4),   # Warm Champagne Gold
        (0.21, 0.48, 3.0, (1.34, 0.72, 1.16), 26.0, 0.36, 1.5, 2.8),   # Soft Sakura Rose
        # Right sky (4 scattered wisps)
        (0.74, 0.15, 2.6, (0.60, 0.98, 1.46), 22.0, 0.36, 2.2, 4.1),   # Upper-Right Ice-Blue
        (0.91, 0.26, 3.1, (1.22, 1.32, 1.52), 28.0, 0.40, 1.6, 0.6),   # Mid-Far-Right Crystal-White
        (0.78, 0.39, 2.5, (1.36, 0.74, 1.18), 22.0, 0.35, 2.6, 3.4),   # Mid-Inner-Right Sakura Rose
        (0.87, 0.54, 2.7, (1.30, 1.04, 0.60), 24.0, 0.34, 2.1, 2.6),   # Lower-Right Champagne Gold
        # Mid-dome wisps (3 wisps revealed smoothly during 360° sky-dome orbit)
        (0.38, 0.16, 2.4, (1.24, 1.32, 1.48), 20.0, 0.30, 2.0, 1.1),
        (0.56, 0.22, 2.5, (1.32, 1.05, 0.62), 22.0, 0.32, 1.7, 3.7),
        (0.45, 0.42, 2.3, (0.62, 1.00, 1.46), 20.0, 0.28, 2.3, 4.5),
    ]
    sky_alpha = smoothstep(2.2, 3.6, t)
    if sky_alpha <= 1e-3:
        return

    # True 1.15x 360° sky-dome rotation locked 1:1 with the scrolling nebula background!
    pan_frac = (yaw / (2.0 * math.pi)) * 1.15
    pitch_shift = pitch * 0.12

    for u_f, v_f, core_r, col_rgb, aura_r, b_alpha, spd, ph in star_specs:
        cx = ((u_f + pan_frac) % 1.0) * WIDTH
        cy = (v_f + pitch_shift) * HEIGHT
        if cy < -30 or cy > HEIGHT * 0.74:
            continue
        horizon_fade = 1.0 - smoothstep(HEIGHT * 0.55, HEIGHT * 0.73, cy)
        tw = 0.68 + 0.32 * (0.5 + 0.5 * math.sin(t * spd + ph)) ** 1.4
        a = sky_alpha * b_alpha * tw * horizon_fade

        # Delicate, petite irregular nebula-glow wisps (ZERO solid center dot, compact non-circular silhouettes!)
        pad = int(aura_r * 1.45) + 6
        x0, x1 = max(0, int(cx) - pad), min(WIDTH, int(cx) + pad + 1)
        y0, y1 = max(0, int(cy) - pad), min(HEIGHT, int(cy) + pad + 1)
        if x1 > x0 and y1 > y0:
            yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
            dx0 = xx - cx
            dy0 = yy - cy
            rng_sh = np.random.default_rng(int(u_f * 10000) + int(v_f * 1000) + 17)
            g_tot = np.zeros_like(dx0, dtype=np.float32)
            # 2 compact, gently offset, smooth tilted elliptical mist veils -> petite organic glow with no harsh center dot
            for lb in range(2):
                ox = float(rng_sh.uniform(-aura_r * 0.12, aura_r * 0.12))
                oy = float(rng_sh.uniform(-aura_r * 0.10, aura_r * 0.10))
                ang = float(rng_sh.uniform(0.0, math.pi))
                ca, sa = math.cos(ang), math.sin(ang)
                lx = (dx0 - ox) * ca + (dy0 - oy) * sa
                ly = -(dx0 - ox) * sa + (dy0 - oy) * ca
                sx_l = max(4.5, aura_r * float(rng_sh.uniform(0.36, 0.56)))
                sy_l = max(2.6, sx_l / float(rng_sh.uniform(1.35, 2.25)))
                e_r2 = (lx / sx_l) ** 2 + (ly / sy_l) ** 2
                # Flat-topped whisper-soft nebula tint: NO bright center peak!
                w_lb = float(rng_sh.uniform(0.032, 0.048))
                g_tot += np.power(np.exp(-0.42 * e_r2), 0.72) * (a * w_lb)
            # Softly compress peak with tanh so the middle NEVER forms a bright hotspot
            cap = max(1e-4, a * 0.052)
            g_tot = np.tanh(g_tot / cap) * cap
            r_bound = np.sqrt(dx0 * dx0 + dy0 * dy0 + 1e-4)
            win_b = np.clip((pad - r_bound) / max(pad * 0.42, 1.0), 0.0, 1.0)
            g_tot *= win_b * win_b * (3.0 - 2.0 * win_b)
            canvas[y0:y1, x0:x1, 0] += g_tot * col_rgb[0]
            canvas[y0:y1, x0:x1, 1] += g_tot * col_rgb[1]
            canvas[y0:y1, x0:x1, 2] += g_tot * col_rgb[2]

    # Subtle distant round pinpoint stars scattered around the 360° dome to accentuate sky-dome motion during orbit!
    rng_bg = np.random.default_rng(778899)
    n_micro = 26
    mu = ((rng_bg.uniform(0.0, 1.0, n_micro) + pan_frac) % 1.0) * WIDTH
    mv = (rng_bg.uniform(0.04, 0.64, n_micro) + pitch_shift) * HEIGHT
    m_ok = (mv >= 2.0) & (mv < HEIGHT * 0.68)
    if np.any(m_ok):
        m_tw = (0.55 + 0.45 * np.sin(t * rng_bg.uniform(1.5, 3.5, n_micro) + rng_bg.uniform(0, 6.28, n_micro))).astype(np.float32)
        m_col = np.array([0.85, 0.92, 1.15], dtype=np.float32)[None, :] * (sky_alpha * 0.065 * m_tw[m_ok])[:, None]
        splat_particles(canvas, mu[m_ok].astype(np.float32), mv[m_ok].astype(np.float32), m_col, np.full(int(np.sum(m_ok)), 2.2, dtype=np.float32))


# =============================================================================
# Post-Processing: Multi-Scale Optical Bloom + ACES Filmic Tone Mapping
# =============================================================================
def apply_bloom_and_tonemap(hdr):
    bright = np.maximum(hdr - 0.52, 0.0)
    b1 = cv2.GaussianBlur(cv2.resize(bright, (WIDTH // 2, HEIGHT // 2), interpolation=cv2.INTER_LINEAR), (0, 0), 3.0)
    b2 = cv2.GaussianBlur(cv2.resize(b1, (WIDTH // 4, HEIGHT // 4), interpolation=cv2.INTER_LINEAR), (0, 0), 5.2)
    b3 = cv2.GaussianBlur(cv2.resize(b2, (WIDTH // 8, HEIGHT // 8), interpolation=cv2.INTER_LINEAR), (0, 0), 8.0)

    bloom = (
        cv2.resize(b1, (WIDTH, HEIGHT), interpolation=cv2.INTER_LINEAR) * 0.34
        + cv2.resize(b2, (WIDTH, HEIGHT), interpolation=cv2.INTER_LINEAR) * 0.22
        + cv2.resize(b3, (WIDTH, HEIGHT), interpolation=cv2.INTER_LINEAR) * 0.14
    )
    x = np.maximum(hdr + bloom, 0.0)
    a, b, c, d, e = 2.51, 0.03, 2.43, 0.59, 0.14
    mapped = np.clip((x * (a * x + b)) / (x * (c * x + d) + e), 0.0, 1.0)
    srgb = np.clip(np.power(mapped, 1.0 / 2.2) * 255.0, 0, 255).astype(np.uint8)
    # Subtle cinema lens chromatic aberration near outer edges (1.5px radial shift on R & B)
    r_ch = cv2.resize(srgb[..., 0], (WIDTH + 4, HEIGHT + 2), interpolation=cv2.INTER_LINEAR)[1:HEIGHT + 1, 2:WIDTH + 2]
    b_ch = cv2.resize(srgb[..., 2], (WIDTH - 4, HEIGHT - 2), interpolation=cv2.INTER_LINEAR)
    b_pad = np.pad(b_ch, ((1, 1), (2, 2)), mode="edge")
    srgb[..., 0] = (srgb[..., 0].astype(np.uint16) * 2 + r_ch.astype(np.uint16)) // 3
    srgb[..., 2] = (srgb[..., 2].astype(np.uint16) * 2 + b_pad.astype(np.uint16)) // 3
    return srgb


# =============================================================================
# Main Frame Renderer
# =============================================================================

_GREETING_CACHE = {}

def draw_christmas_greeting(srgb: np.ndarray, t: float) -> np.ndarray:
    """
    Renders a refined, luminous champagne-gold bilingual Christmas greeting fading in gracefully
    at the finale (14.8s -> 18.0s): "Merry Christmas" + "愿你圣诞快乐 · 星河长明".
    """
    alpha = smoothstep(14.8, 16.0, t)
    if alpha <= 1e-3:
        return srgb

    if "layer" not in _GREETING_CACHE:
        from PIL import Image, ImageDraw, ImageFont
        w_t, h_t = WIDTH, 150
        img_txt = Image.new("RGBA", (w_t, h_t), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img_txt)
        def _load_font(candidates, size):
            for path, idx in candidates:
                if os.path.exists(path):
                    try:
                        return ImageFont.truetype(path, size, index=idx)
                    except Exception:
                        pass
            return ImageFont.load_default()

        font_en = _load_font([
            ("/usr/share/fonts/truetype/remy-style-packs/CormorantGaramond-Bold.ttf", 0),
            ("C:/Windows/Fonts/georgiab.ttf", 0),
            ("C:/Windows/Fonts/timesbd.ttf", 0),
            ("/System/Library/Fonts/Supplemental/Georgia Bold.ttf", 0),
            ("/System/Library/Fonts/Times.ttc", 1),
            ("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", 0),
        ], 46)
        font_zh = _load_font([
            ("/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc", 2),
            ("C:/Windows/Fonts/msyhbd.ttc", 0),
            ("C:/Windows/Fonts/simsun.ttc", 0),
            ("/System/Library/Fonts/STHeiti Medium.ttc", 0),
            ("/System/Library/Fonts/Songti.ttc", 0),
            ("/System/Library/Fonts/PingFang.ttc", 0),
            ("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", 2),
        ], 28)

        line1 = "M e r r y   C h r i s t m a s"
        line2 = "愿 你 圣 诞 快 乐  ·  星 河 长 明"

        b1 = draw.textbbox((0, 0), line1, font=font_en)
        w1, h1 = b1[2] - b1[0], b1[3] - b1[1]
        x1 = (w_t - w1) // 2
        y1 = 16

        b2 = draw.textbbox((0, 0), line2, font=font_zh)
        w2, h2 = b2[2] - b2[0], b2[3] - b2[1]
        x2 = (w_t - w2) // 2
        y2 = y1 + h1 + 18

        # Draw crisp champagne-ivory foreground letters
        draw.text((x1, y1), line1, font=font_en, fill=(255, 248, 224, 255))
        draw.text((x2, y2), line2, font=font_zh, fill=(255, 242, 206, 255))

        arr = np.array(img_txt, dtype=np.float32) / 255.0
        txt_rgb = arr[..., :3]
        txt_a = arr[..., 3]
        glow_a = cv2.GaussianBlur(txt_a, (0, 0), 6.5)
        shad_a = cv2.GaussianBlur(txt_a, (0, 0), 12.0)
        # Soft horizontal-centered dark velvet scrim behind the greeting for effortless 10/10 cinema legibility!
        yy_s, xx_s = np.mgrid[0:h_t, 0:w_t].astype(np.float32)
        nx_s = (xx_s - w_t * 0.5) / (w_t * 0.34)
        ny_s = (yy_s - h_t * 0.48) / (h_t * 0.46)
        scrim = np.exp(-(nx_s * nx_s + ny_s * ny_s) * 1.45).astype(np.float32)
        _GREETING_CACHE["layer"] = (txt_rgb, txt_a, glow_a, shad_a, scrim, h_t)

    txt_rgb, txt_a, glow_a, shad_a, scrim, h_t = _GREETING_CACHE["layer"]
    # Gentle upward float (12px -> 0px) as it fades in
    y_off = int(round((1.0 - ease_out_cubic(clamp((t - 14.8) / 1.3))) * 12.0))
    y0 = HEIGHT - h_t - 14 + y_off
    y1 = min(HEIGHT, y0 + h_t)
    src_h = y1 - y0
    if src_h <= 0:
        return srgb

    out = srgb.astype(np.float32) / 255.0
    roi = out[y0:y1, :, :]
    sc = scrim[:src_h, :, None] * (alpha * 0.58)
    sh = shad_a[:src_h, :, None] * (alpha * 0.85)
    gl = glow_a[:src_h, :, None] * (alpha * 0.65)
    ta = txt_a[:src_h, :, None] * alpha
    tr = txt_rgb[:src_h, :, :]

    # 1. Soft radial velvet scrim + crisp drop-shadow behind text
    roi = roi * (1.0 - sc) * (1.0 - sh)
    # 2. Warm champagne-gold optical glow
    gold_gl = np.array([[[1.00, 0.78, 0.36]]], dtype=np.float32)
    roi = np.clip(roi + gl * gold_gl, 0.0, 1.0)
    # 3. Crisp luminous champagne-ivory foreground letters
    roi = roi * (1.0 - ta) + tr * ta
    out[y0:y1, :, :] = roi
    return np.clip(out * 255.0, 0, 255).astype(np.uint8)


def render_frame_at_time(t, scene: CrystallineTreeScene, bg_base: np.ndarray):
    dist, yaw, pitch, target_y, target_x, shift_x, focal, roll = get_camera_params(t)
    _DYN_FOCAL[0] = focal
    cam_pos, right, up, fwd = build_camera_basis(dist, yaw, pitch, target_y, target_x, roll)
    # Differential-speed parallax (差速感) after crown supernova burst (t > 9.55s):
    # Sky, floor ocean & burst particles orbit at 100% camera speed while the tree body turns at ~48% speed!
    if t > 9.55:
        yaw_burst_t = 3.60 * ease_in_out_cubic(clamp((t - 9.55) / 5.00))
        yaw_tree = yaw - 0.52 * yaw_burst_t - 0.12 * (t - 9.55)
        cam_pos_t, right_t, up_t, fwd_t = build_camera_basis(dist, yaw_tree, pitch, target_y, target_x, roll)
    else:
        cam_pos_t, right_t, up_t, fwd_t = cam_pos, right, up, fwd

    pan_x = int((yaw / (2 * math.pi)) * WIDTH * 1.15) % WIDTH
    hdr = np.roll(bg_base, pan_x, axis=1).copy()
    draw_background_star_diamonds(hdr, yaw, pitch, t)

    # Plan A Beat 1 (0.0 - 2.45s): Macro Ring Glide -> Rapid Gravitational Implosion into Singularity Core!
    if t < 2.55:
        implode = smoothstep(1.25, 2.22, t)
        ring_fade = 1.0 - smoothstep(2.05, 2.28, t)
        core_fade = 1.0 - smoothstep(2.25, 2.52, t)

        # 3-Beat Choreography: Rings converge HIGH (y=2.60) -> PLUMMET straight down (1.78s->2.22s) -> Slam & Re-Explode!
        gather_u = smoothstep(0.65, 1.72, t)
        drop_u = clamp((t - 1.78) / 0.44)
        core_y = lerp(1.85, 2.65, gather_u) - 2.40 * (drop_u ** 2.35)
        core_p = scene.core_pts.copy() * lerp(1.0, 0.35, implode)
        core_p[:, 1] += core_y
        u, v, z, valid = project_points(core_p, cam_pos, right, up, fwd, shift_x)
        splat_particles(hdr, u[valid], v[valid], scene.core_col[valid] * (core_fade * 0.42 * (1.0 + 0.40 * implode)))

        uc, vc, zc, valc = project_points(np.array([[0.0, core_y, 0.0]], dtype=np.float32), cam_pos, right, up, fwd, shift_x)
        if valc[0] and core_fade > 1e-3:
            pulse_c = 0.86 + 0.10 * math.sin(t * 7.0) + 0.40 * (implode ** 2.0)
            c_rad = min(24.0, max(8.0, 14.5 * (10.0 / max(float(zc[0]), 2.8)) * lerp(1.0, 0.65, implode)))
            draw_crystal_orb_topper(hdr, float(uc[0]), float(vc[0]), c_rad, core_fade * pulse_c * 0.36)
            draw_diamond_star(hdr, float(uc[0]), float(vc[0]), core_fade * pulse_c * 0.45, c_rad * 2.9, (1.42, 1.16, 0.58), six_point=True)
            draw_anamorphic_streak(hdr, float(uc[0]), float(vc[0]), core_fade * pulse_c * 0.36, half_w=185.0, color=(0.55, 0.88, 1.38))
            # Vertical drop stardust waterfall is rendered organically in draw_opening_parallax_and_warp!

        # Orbital rings accelerate & implode violently inward toward the singularity core!
        if ring_fade > 1e-3:
            draw_heavy_forged_rings(hdr, cam_pos, right, up, fwd, shift_x, t + 0.65 * (t ** 1.5), implode, ring_fade)

        # Foreground 3D lens-bokeh parallax & high-speed gravitational warp-in streaks!
        draw_opening_parallax_and_warp(hdr, cam_pos, right, up, fwd, shift_x, t, implode, ring_fade)

        # Ring stardust spirals into the singularity & dissolves cleanly into warp streaks (zero flat oval blob at 00:02!)
        ast_fade = ring_fade * (1.0 - smoothstep(1.55, 2.08, t))
        if ast_fade > 1e-3:
            spin = t * (0.78 + 2.4 * implode)
            cs, ss = math.cos(spin), math.sin(spin)
            p = scene.ast_pts.copy()
            x_r = p[:, 0] * cs - p[:, 2] * ss
            z_r = p[:, 0] * ss + p[:, 2] * cs
            scale_r = lerp(1.0, 0.12, implode ** 1.45)
            y_r = lerp(p[:, 1] + 1.75, 0.35, implode ** 1.2)
            pts = np.stack([x_r * scale_r, y_r, z_r * scale_r], axis=-1).astype(np.float32)
            u, v, z, valid = project_points(pts, cam_pos, right, up, fwd, shift_x)
            splat_particles(hdr, u[valid], v[valid], scene.ast_col[valid] * (ast_fade * 0.16), scene.ast_size[valid])

    # Plan A Beat 2 (2.18 - 3.68s): Singularity Flash-Burst + Expanding Ice-Blue & Gold Shockwave Ring!
    draw_singularity_shockwave(hdr, scene, cam_pos, right, up, fwd, shift_x, t)

    # Plan A Beat 3 (2.35 - 5.70s): Zero-Gravity Freeze -> Reverse-Gravity Starlight Waterfall Shooting Skyward!
    draw_reverse_gravity_star_rain(hdr, scene, cam_pos, right, up, fwd, shift_x, t)

    # Shots 2-6 (2.15 - 18.0s): Luminous Floor Disc Ignited by the Shockwave!
    disc_alpha = smoothstep(2.15, 2.75, t)
    if disc_alpha > 1e-3:
        draw_base_ripples(hdr, cam_pos, right, up, fwd, shift_x, t, disc_alpha)

        th = scene.disc_th + t * (0.22 / (1.0 + scene.disc_r * 0.22))
        r_scale = lerp(0.78, 1.0, smoothstep(1.8, 2.9, t))
        r_d = scene.disc_r * r_scale
        # Audio-Reactive 3D Surging Ocean-Wave Swells pulsing & dancing in exact sync with Sakura Tears!
        aud_rms, aud_beat, aud_phase = scene.get_audio_energy(t)
        swell_phase = r_d * 1.38 - (t * 2.40 + aud_phase * 0.95) + 0.55 * np.sin(th * 2.0 + t * 0.55)
        swell_sin = np.sin(swell_phase)
        sec_swell = np.sin(r_d * 2.45 - (t * 3.80 + aud_phase * 1.35) + 3.0 * th)
        r_env = np.clip((r_d - 0.8) / 2.2, 0.15, 1.0) * np.exp(-r_d * 0.042)
        # Wave amplitude surges dramatically taller on every bass hit & chorus beat!
        beat_amp = 0.26 + 0.56 * aud_beat
        y_swell = np.maximum(0.02, 0.20 + scene.disc_y + (beat_amp * swell_sin + (0.12 + 0.22 * aud_rms) * sec_swell) * r_env)
        pts = np.stack([r_d * np.cos(th), y_swell, r_d * np.sin(th)], axis=-1).astype(np.float32)
        u, v, z, valid = project_points(pts, cam_pos, right, up, fwd, shift_x)
        # Wave crests pulse & gleam brighter right on the musical beat!
        crest_shimmer = (0.52 + 0.95 * np.power(np.clip(swell_sin[valid] * 0.5 + 0.5, 0.0, 1.0), 1.45)) * (0.72 + 0.78 * aud_beat)
        tw = 0.78 + 0.22 * np.sin(t * 4.2 + scene.disc_phase[valid])
        atten = np.clip(16.0 / np.maximum(z[valid], 1.5), 0.48, 1.42)
        splat_particles(hdr, u[valid], v[valid], scene.disc_col[valid] * (disc_alpha * 0.042 * crest_shimmer * tw * atten)[:, None], scene.disc_size[valid])



    # Shots 2b-6 (2.65 - 18.0s): Seamless Emergence — Water-Wave Spire Morphs Directly into Real Pine Tree Pulled Up by Twin Spirals!
    if t >= 2.65:
        # Smooth continuous upward pull (2.65s -> 9.55s, 6.90s majestic rise) synced with the rising spire & twin spirals!
        u_gh = clamp((t - 2.65) / 6.30)
        grow_h = u_gh * (1.0 - 0.15 * (1.0 - u_gh) ** 2)
        canopy_alpha = smoothstep(2.65, 3.45, t)

        # Helical spiral-wave growth front (no flat horizontal cut!):
        #   - Behind grow_h: boughs unfurl outward into lush solid evergreen tiers
        #   - Ahead of grow_h: particles funnel inward into a graceful pointed stardust vortex spire reaching skyward!
        spiral_wave = 0.075 * np.sin(scene.tree_th - t * 3.6 + scene.tree_h * 9.0) * (1.0 - smoothstep(0.88, 1.0, grow_h))
        eff_h = scene.tree_h - spiral_wave
        local_p = np.clip((grow_h + 0.22 - eff_h) / 0.42, 0.0, 1.0).astype(np.float32)
        bloom = local_p * local_p * (3.0 - 2.0 * local_p)
        active = local_p > 0.01

        # Taper the leading un-bloomed particles smoothly inward toward the central axis -> pointed luminous vortex spire!
        swirl_lag = (1.0 - bloom) * 2.40
        th_cur = scene.tree_th + t * 0.25 - swirl_lag
        spire_pinch = np.power(bloom, 0.68)
        r_cur = scene.tree_r * spire_pinch
        y_cur = np.maximum(0.02, scene.tree_y - (1.0 - bloom) * 0.28)
        tree_pos = np.stack([r_cur * np.cos(th_cur), y_cur, r_cur * np.sin(th_cur)], axis=-1).astype(np.float32)

        refl_alpha = smoothstep(9.8, 12.0, t) * 0.32
        if refl_alpha > 1e-3:
            refl_pos = tree_pos[::2].copy()
            refl_pos[:, 1] = -refl_pos[:, 1] * 0.58 - 0.10
            refl_pos[:, 0] += 0.10 * np.sin(refl_pos[:, 1] * 8.0 + t * 3.2)
            ur, vr, zr, valr = project_points(refl_pos, cam_pos_t, right_t, up_t, fwd_t, shift_x)
            if np.any(valr):
                fade_y = np.clip(1.0 - np.abs(refl_pos[valr, 1]) / 3.4, 0.0, 1.0)
                splat_particles(hdr, ur[valr], vr[valr], scene.tree_col[::2][valr] * (refl_alpha * fade_y)[:, None])

        # Back-half of twin weaving spirals (naturally occluded behind the dark pine boughs!)
        draw_dual_weaving_meteors(hdr, cam_pos_t, right_t, up_t, fwd_t, shift_x, t, grow_h, canopy_alpha, front_half=False)
        # Draw deep solid inner occluding trunk/shadow core + real depth-sorted 3D botanical spruce/fir pine boughs!
        draw_large_staggered_skirts(hdr, cam_pos_t, right_t, up_t, fwd_t, shift_x, t, grow_h, canopy_alpha)
        draw_botanical_pine_foliage(hdr, scene, cam_pos_t, right_t, up_t, fwd_t, shift_x, t, grow_h, canopy_alpha)

        # Render crisp nestled warm golden fairy lights & frost-dew sparkles tucked along the actual pine boughs (zero whiteout blur!)
        u, v, z, valid = project_points(tree_pos, cam_pos_t, right_t, up_t, fwd_t, shift_x)
        valid = valid & active
        if np.any(valid):
            tw = 0.72 + 0.28 * np.sin(t * 7.5 + scene.tree_phase[valid])
            atten = np.clip(16.0 / np.maximum(z[valid], 1.5), 0.55, 1.40)
            z_center = float(np.dot(np.array([0.0, target_y, 0.0], dtype=np.float32) - cam_pos_t, fwd_t))
            z_rel = z[valid] - z_center
            front_occ = np.where(z_rel <= 0.45, 1.08, 0.08)

            # Luminous warm-gold ignition edge right at the rising growth front!
            front_glow = np.exp(-((scene.tree_h[valid] - grow_h) ** 2) / 0.008) * (1.0 - smoothstep(0.92, 1.0, grow_h))
            # Upward-sweeping breathing energy wave once formed
            wave_phase = (t * 0.42) % 1.15
            wave_pulse = np.exp(-((scene.tree_h[valid] - wave_phase) ** 2) / 0.018) * smoothstep(0.85, 1.0, grow_h)
            e_boost = front_glow * 1.10 + wave_pulse * 0.85
            wave_tint = np.stack([1.0 + 0.60 * e_boost, 1.0 + 0.38 * e_boost, 1.0 + 0.10 * e_boost], axis=-1).astype(np.float32)

            p_alpha = canopy_alpha * bloom[valid] * 0.44 * tw * atten * front_occ
            p_col = scene.tree_col[valid] * wave_tint * p_alpha[:, None]

            foliage_buf = np.zeros((HEIGHT, WIDTH, 3), dtype=np.float32)
            splat_particles(foliage_buf, u[valid], v[valid], p_col, scene.tree_size[valid])
            hdr += np.minimum(foliage_buf * 0.62, 1.55) + np.minimum(cv2.GaussianBlur(foliage_buf, (0, 0), 2.2) * 0.16, 0.28)

        # Draw calligraphic champagne-gold spiral ribbons racing upward with the growth front!
        draw_outer_spiral_ribbons(hdr, cam_pos_t, right_t, up_t, fwd_t, shift_x, t, grow_h, canopy_alpha * smoothstep(0.45, 0.92, grow_h) * 0.78)
        draw_dual_weaving_meteors(hdr, cam_pos_t, right_t, up_t, fwd_t, shift_x, t, grow_h, canopy_alpha, front_half=True)

        # Rose-Pink & Champagne-Gold faceted sparkling diamonds ignite progressively on the front-facing pine boughs!
        f_local = np.clip((grow_h + 0.04 - scene.flare_h) / 0.18, 0.0, 1.0).astype(np.float32)
        if np.any(f_local > 0.05):
            f_th = scene.flare_th + t * 0.25
            f_pos = np.stack([scene.flare_r * np.cos(f_th), scene.flare_y, scene.flare_r * np.sin(f_th)], axis=-1).astype(np.float32)
            uf, vf, zf, valf = project_points(f_pos, cam_pos_t, right_t, up_t, fwd_t, shift_x)
            z_ctr_f = float(np.dot(np.array([0.0, target_y, 0.0], dtype=np.float32) - cam_pos_t, fwd_t))
            front_f = zf <= z_ctr_f + 0.42
            for idx in np.where(valf & front_f & (f_local > 0.05))[0]:
                tw_s = 0.5 + 0.5 * math.sin(t * 5.8 + float(scene.flare_phase[idx]))
                tw_f = 0.34 + 0.66 * (tw_s ** 1.85)
                rlen = float(scene.flare_scale[idx]) * (21.5 * (14.8 / max(float(zf[idx]), 3.0))) * (0.68 + 0.42 * tw_f)
                draw_diamond_star(hdr, float(uf[idx]), float(vf[idx]), float(f_local[idx]) * (0.62 + 0.72 * tw_f), rlen, scene.flare_col[idx], six_point=True)

    # Shots 4-6 (7.2 - 18.0s): Translucent Crystal Orb Tree-Topper + Two Gold & Blue Outer Star Rings
    orb_alpha = smoothstep(8.35, 9.45, t)
    if orb_alpha > 1e-3:
        apex_y = 7.46
        ua, va, za, vala = project_points(np.array([[0.0, apex_y, 0.0]], dtype=np.float32), cam_pos, right, up, fwd, shift_x)

        # Back-half of the gold & blue star rings + stardust particles (co-rotating slowly with tree body!)
        draw_top_star_rings(hdr, cam_pos_t, right_t, up_t, fwd_t, shift_x, apex_y, t, orb_alpha, front_half=False)
        spin_top = t * 1.15
        ct, st = math.cos(spin_top), math.sin(spin_top)
        tp = scene.top_ring_pts.copy()
        tr_pts = np.stack([tp[:, 0] * ct - tp[:, 2] * st, tp[:, 1] + apex_y, tp[:, 0] * st + tp[:, 2] * ct], axis=-1)
        ut, vt, zt, valt = project_points(tr_pts, cam_pos_t, right_t, up_t, fwd_t, shift_x)
        splat_particles(hdr, ut[valt], vt[valt], scene.top_ring_col[valt] * (orb_alpha * 0.22), scene.top_ring_size[valt])

        if vala[0]:
            orb_r = max(5.0, 12.4 * (15.0 / max(float(za[0]), 3.5)) * orb_alpha)
            pulse = 0.94 + 0.06 * math.sin(t * 4.5)
            # Delicate, low-glare crystal pearl topper (reduced brightness so dual star rings & upper needles stay razor-sharp!)
            draw_volumetric_god_rays(hdr, float(ua[0]), float(va[0]), orb_alpha * pulse * 0.22, spread_px=250.0, t=t)
            draw_crystal_orb_topper(hdr, float(ua[0]), float(va[0]), orb_r, orb_alpha * pulse * 0.28)
            draw_anamorphic_streak(hdr, float(ua[0]), float(va[0]), orb_alpha * pulse * 0.16, half_w=165.0, color=(0.58, 0.88, 1.32))

        # Front-half of the gold & blue star rings wrapping cleanly in front of the orb!
        draw_top_star_rings(hdr, cam_pos_t, right_t, up_t, fwd_t, shift_x, apex_y, t, orb_alpha, front_half=True)
        # Crown Supernova Gold & Ice-Blue Particle Explosion at t=7.45s (synchronized with dramatic camera pull-back!)
        draw_crown_supernova_burst(hdr, scene, cam_pos, right, up, fwd, shift_x, apex_y, t)
        draw_flanking_fireworks(hdr, cam_pos, right, up, fwd, shift_x, t)

    draw_foreground_bokeh_and_snow(hdr, scene, cam_pos, right, up, fwd, shift_x, focal, t)
    srgb = apply_bloom_and_tonemap(hdr)
    if t >= 14.8:
        srgb = draw_christmas_greeting(srgb, t)
    return srgb


def build_storyboard_preview():
    t0 = time.time()
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    bg_base = generate_reference_nebula_bg()
    scene = CrystallineTreeScene(seed=2026)

    shots = [
        (0.45, "Shot 1 (0-2s): Low-Angle Macro & Star Rings"),
        (2.58, "Shot 2a (2.2-3.2s): Water-Wave Particle Tide"),
        (4.10, "Shot 2b (2.7-4.8s): Hugging Spirals Weave Pine"),
        (6.80, "Shot 3 (3.5-9.5s): Twin Spirals Pulling Pine Tree"),
        (10.55, "Shot 4 (9.5-12.6s): Full-Space Burst & Fall"),
        (15.8, "Shot 5-6 (12.6-18s): Hero Pine Tree Finale"),
    ]

    pw, ph = 640, 360
    grid = np.zeros((ph * 2, pw * 3, 3), dtype=np.uint8)

    for idx, (ts, label) in enumerate(shots):
        rgb = render_frame_at_time(ts, scene, bg_base)
        thumb = cv2.resize(rgb, (pw, ph), interpolation=cv2.INTER_AREA)
        overlay = thumb.copy()
        cv2.rectangle(overlay, (0, 0), (pw, 38), (4, 8, 18), -1)
        thumb = cv2.addWeighted(overlay, 0.68, thumb, 0.32, 0)
        cv2.putText(thumb, label, (14, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.70, (245, 228, 185), 2, cv2.LINE_AA)
        r, c = divmod(idx, 3)
        grid[r * ph:(r + 1) * ph, c * pw:(c + 1) * pw] = thumb

    grid[ph - 1:ph + 1, :] = (32, 42, 62)
    grid[:, pw - 1:pw + 1] = (32, 42, 62)
    grid[:, 2 * pw - 1:2 * pw + 1] = (32, 42, 62)

    cv2.imwrite(STORYBOARD_PNG, cv2.cvtColor(grid, cv2.COLOR_RGB2BGR))
    print(f"Dark-sky & large-skirt v2.6 storyboard saved in {time.time() - t0:.1f}s -> {os.path.abspath(STORYBOARD_PNG)}")



def _find_default_bgm():
    for name in ("bgm.flac", "bgm.mp3", "bgm.wav", "Snigellin - Sakura Tears.flac"):
        p = os.path.join(OUTPUT_DIR, name)
        if os.path.exists(p):
            return p
    return ""

BGM_DEFAULT = _find_default_bgm()
OUTPUT_MP4 = os.path.join(OUTPUT_DIR, "cosmic_christmas_tree.mp4")


def render_full_video(bgm_path=BGM_DEFAULT, bgm_start=138.71, out_mp4=OUTPUT_MP4):
    import subprocess
    t0 = time.time()
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    bg_base = generate_reference_nebula_bg()
    scene = CrystallineTreeScene(seed=2026)

    has_bgm = bgm_path and os.path.exists(bgm_path)
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{WIDTH}x{HEIGHT}", "-pix_fmt", "rgb24", "-r", str(FPS),
        "-i", "-",
    ]
    if has_bgm:
        cmd += ["-ss", f"{bgm_start:.2f}", "-t", f"{DURATION:.2f}", "-i", bgm_path]
        cmd += [
            "-map", "0:v:0", "-map", "1:a:0",
            "-af", f"volume=1.15,alimiter=limit=0.98,afade=t=in:st=0:d=0.35,afade=t=out:st={DURATION - 1.5:.2f}:d=1.5",
            "-c:a", "aac", "-b:a", "192k", "-shortest",
        ]
    cmd += [
        "-c:v", "libx264", "-preset", "fast", "-crf", "17",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        out_mp4,
    ]

    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    for f_idx in range(TOTAL_FRAMES):
        t = f_idx / float(FPS)
        rgb = render_frame_at_time(t, scene, bg_base)
        proc.stdin.write(rgb.tobytes())
        if (f_idx + 1) % 60 == 0 or f_idx == TOTAL_FRAMES - 1:
            print(f"Rendered {f_idx + 1}/{TOTAL_FRAMES} frames ({(f_idx + 1) / TOTAL_FRAMES * 100:.0f}%) - {time.time() - t0:.1f}s", flush=True)

    proc.stdin.close()
    stderr_out = proc.stderr.read().decode("utf-8", errors="ignore")
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"ffmpeg failed (code {ret}): {stderr_out[-800:]}")
    print(f"Full 18s HD video rendered in {time.time() - t0:.1f}s -> {out_mp4}", flush=True)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Cosmic Christmas Tree 3D Procedural Video Renderer")
    parser.add_argument("--preview", action="store_true", help="Render 6-frame storyboard preview (~4s)")
    parser.add_argument("--bgm", type=str, default=BGM_DEFAULT, help="Path to BGM audio file (.flac/.mp3/.wav)")
    parser.add_argument("--bgm-start", type=float, default=138.71, help="BGM start offset in seconds")
    parser.add_argument("--out", type=str, default=OUTPUT_MP4, help="Output MP4 file path")
    args = parser.parse_args()
    if args.bgm:
        BGM_DEFAULT = args.bgm
    if args.preview:
        build_storyboard_preview()
    else:
        render_full_video(bgm_path=args.bgm, bgm_start=args.bgm_start, out_mp4=args.out)
