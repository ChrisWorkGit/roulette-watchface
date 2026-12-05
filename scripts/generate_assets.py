#!/usr/bin/env python3
"""
Asset generator for the Roulette Watch Face (Wear OS 5+ WFF).

Generates:
- High-resolution static bezel/bowl (bezel_bg.png, 450x450)
- Static idle wheel thumbnail (roulette_idle.png, 320x320)
- 8 distinct European Roulette spin animations (spin_*.webp, 320x320 animated WebP)
- Minimalist tintable HUD icons (icon_steps.png, icon_battery.png, icon_bolt.png)
- Watch face picker preview (preview.png, 450x450)
"""

import math
import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# Authentic European Single-Zero Roulette Wheel Sequence (clockwise starting at 0)
EUROPEAN_WHEEL = [
    0, 32, 15, 19, 4, 21, 2, 25, 17, 34, 6, 27, 13, 36, 11, 30, 8, 23, 10,
    5, 24, 16, 33, 1, 20, 14, 31, 9, 22, 18, 29, 7, 28, 12, 35, 3, 26
]

RED_NUMBERS = {
    1, 3, 5, 7, 9, 12, 14, 16, 18, 19, 21, 23, 25, 27, 30, 32, 34, 36
}

# 8 balanced spin outcomes (Green 0, Red, Black, Low/High, Even/Odd)
# Tuple: (filename_stem, winning_number, target_top_offset_deg, wheel_spins, ball_spins)
SPIN_OUTCOMES = [
    ("spin_00_green", 0,    0.0, 1.25, 3.0),
    ("spin_17_black", 17, -10.0, 1.35, 3.2),
    ("spin_07_red",   7,   10.0, 1.20, 2.9),
    ("spin_32_red",   32,  -6.0, 1.30, 3.1),
    ("spin_26_black", 26,   8.0, 1.40, 3.3),
    ("spin_23_red",   23, -14.0, 1.25, 3.0),
    ("spin_08_black", 8,   14.0, 1.35, 3.2),
    ("spin_14_red",   14,  -4.0, 1.28, 3.1),
]

FONT_BOLD_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_SERIF_BOLD_PATH = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"

RES_DIR = Path(__file__).resolve().parent.parent / "watchface" / "src" / "main" / "res"
OUT_DIR = RES_DIR / "drawable"

# Animation parameters tuned for silky smoothness & WFF <= 100 MB active memory budget
ANIM_SIZE = 300         # Rendered at 2x (600) and downsampled with LANCZOS -> razor sharp
ANIM_FRAMES = 26        # 26 frames @ ~13 FPS (75ms/frame) -> ~1.95s spin + 400ms settle hold
FRAME_DURATION_MS = 70  # Smooth ~14.3 FPS


def load_font(path: str, size: int) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def pocket_color(num: int) -> tuple[int, int, int]:
    if num == 0:
        return (14, 134, 68)     # Rich casino emerald
    if num in RED_NUMBERS:
        return (182, 26, 36)     # Classic crimson red
    return (20, 22, 27)          # Deep obsidian black


def pocket_color_inner(num: int) -> tuple[int, int, int]:
    if num == 0:
        return (9, 98, 49)
    if num in RED_NUMBERS:
        return (132, 17, 25)
    return (11, 13, 17)


def draw_bezel_bg(out_path: Path) -> None:
    """Render 450x450 luxury mahogany & gold outer roulette bowl + deflectors (4x supersampled)."""
    scale = 4
    S = 450 * scale
    cx = cy = S // 2
    img = Image.new("RGBA", (S, S), (0, 0, 0, 255))
    draw = ImageDraw.Draw(img)

    # Full circular black background + mahogany outer casing gradient via concentric rings
    max_r = int(225 * scale)
    for r in range(max_r, int(172 * scale), -2):
        t = (r - 172 * scale) / (53 * scale)  # 0 inner -> 1 outer
        # Mahogany wood tone: darker at edges, richer warm chestnut in mid-bezel
        bell = math.sin(t * math.pi)
        cr = int(16 + 44 * bell)
        cg = int(8 + 18 * bell)
        cb = int(6 + 10 * bell)
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(cr, cg, cb, 255))

    # Recessed dark interior cavity behind the roulette wheel
    cav_r = int(188 * scale)
    draw.ellipse([cx - cav_r, cy - cav_r, cx + cav_r, cy + cav_r], fill=(10, 9, 11, 255))

    # Subtle outer metallic champagne-gold bezel hairline rings
    def ring(radius_px: float, width_px: float, color: tuple[int, int, int, int]):
        rr = int(radius_px * scale)
        ww = max(1, int(width_px * scale))
        draw.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=color, width=ww)

    ring(223.5, 2.5, (148, 114, 48, 255))
    ring(221.5, 1.5, (238, 206, 126, 255))
    ring(219.8, 1.0, (92, 68, 24, 255))

    # Inner bowl rim framing the animated roulette wheel (R = 190)
    ring(193.0, 2.5, (72, 50, 18, 255))
    ring(191.0, 2.5, (218, 180, 92, 255))
    ring(189.0, 1.5, (124, 92, 34, 255))

    # Ball track groove shading inside the rim (R = 176..189)
    for r in range(int(188 * scale), int(173 * scale), -2):
        t = (r - 173 * scale) / (15 * scale)
        v = int(20 + 26 * (1.0 - abs(t - 0.5) * 2))
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(v + 12, v + 4, v, 255))

    # 8 uniformly tangential diamond brass deflectors along the wood rim (R = 199)
    for i in range(8):
        angle_deg = i * 45.0 + 22.5  # Symmetric around 12 o'clock & clear of cardinal axes
        rad = math.radians(angle_deg - 90.0)
        dist = 199.0 * scale
        dx = cx + dist * math.cos(rad)
        dy = cy + dist * math.sin(rad)

        # Uniform tangential orientation along the mahogany channel
        long_axis = 7.4 * scale
        short_axis = 3.0 * scale
        tx, ty = -math.sin(rad), math.cos(rad)
        rx, ry = math.cos(rad), math.sin(rad)

        pts = [
            (dx + tx * long_axis, dy + ty * long_axis),
            (dx + rx * short_axis, dy + ry * short_axis),
            (dx - tx * long_axis, dy - ty * long_axis),
            (dx - rx * short_axis, dy - ry * short_axis),
        ]
        # Drop shadow
        shadow_pts = [(x + 1.2 * scale, y + 1.5 * scale) for x, y in pts]
        draw.polygon(shadow_pts, fill=(0, 0, 0, 170))
        # Gold body
        draw.polygon(pts, fill=(214, 174, 82, 255))
        # Highlight facet (outer half catches top-rim light symmetrically)
        hl_pts = [pts[0], pts[1], pts[2], (dx, dy)]
        draw.polygon(hl_pts, fill=(250, 228, 158, 220))

    # Subtle 12 o'clock golden crown pointer on the outer bezel
    crown_pts = [
        (cx, int(186 * scale)),
        (cx - int(6.5 * scale), int(174 * scale)),
        (cx + int(6.5 * scale), int(174 * scale)),
    ]
    # Actually place the pointer at top rim pointing inward at R = 190..201
    crown_pts = [
        (cx, int(33 * scale)),
        (cx - int(6.0 * scale), int(23 * scale)),
        (cx + int(6.0 * scale), int(23 * scale)),
    ]
    draw.polygon(crown_pts, fill=(244, 212, 124, 255))
    draw.polygon(
        [
            (cx, int(31 * scale)),
            (cx - int(3.5 * scale), int(24.5 * scale)),
            (cx + int(3.5 * scale), int(24.5 * scale)),
        ],
        fill=(255, 242, 194, 255),
    )

    final = img.resize((450, 450), Image.Resampling.LANCZOS)
    final.save(out_path, "PNG", optimize=True)


def render_base_wheel(wheel_px: int, highlight_index: int | None = None, glow_alpha: float = 0.0) -> Image.Image:
    """
    Render an ultra-crisp European Roulette wheel centered in a square canvas of size wheel_px x wheel_px.
    Angle 0 places pocket 0 (Green) centered at 12 o'clock (-90 deg in standard math coords).
    """
    S = wheel_px
    cx = cy = S / 2.0
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    n_pockets = len(EUROPEAN_WHEEL)
    step_deg = 360.0 / n_pockets

    # Radii proportional to S (wheel_px maps to 380px on the 450x450 watch face -> R_full = 0.5*S = 190px)
    r_outer_rim = S * 0.468      # ~178px on watch face (leaves outer 12px for ball track!)
    r_num_outer = S * 0.456      # outer edge of number band
    r_num_inner = S * 0.365      # inner edge of number band / outer edge of pocket well
    r_pocket_in = S * 0.278      # inner edge of pocket well
    r_cone_out  = S * 0.276      # brass inner cone
    r_hub_cut   = S * 0.220      # covered by center watch dial

    # Outer brass rim of rotor
    draw.ellipse(
        [cx - r_outer_rim, cy - r_outer_rim, cx + r_outer_rim, cy + r_outer_rim],
        fill=(186, 146, 62, 255),
    )

    # Draw 37 colored sectors (outer number band + deeper inner pocket well)
    for idx, num in enumerate(EUROPEAN_WHEEL):
        start_deg = -90.0 + (idx - 0.5) * step_deg
        end_deg = -90.0 + (idx + 0.5) * step_deg

        # Outer number band color
        c_outer = pocket_color(num)
        c_inner = pocket_color_inner(num)

        if highlight_index == idx and glow_alpha > 0.01:
            # Blend warmly toward bright gold highlight on the winning pocket!
            g = glow_alpha * 0.55
            c_outer = (
                min(255, int(c_outer[0] * (1 - g) + 255 * g)),
                min(255, int(c_outer[1] * (1 - g) + 218 * g)),
                min(255, int(c_outer[2] * (1 - g) + 95 * g)),
            )
            c_inner = (
                min(255, int(c_inner[0] * (1 - g) + 245 * g)),
                min(255, int(c_inner[1] * (1 - g) + 195 * g)),
                min(255, int(c_inner[2] * (1 - g) + 70 * g)),
            )

        draw.pieslice(
            [cx - r_num_outer, cy - r_num_outer, cx + r_num_outer, cy + r_num_outer],
            start=start_deg, end=end_deg, fill=(*c_outer, 255),
        )
        draw.pieslice(
            [cx - r_num_inner, cy - r_num_inner, cx + r_num_inner, cy + r_num_inner],
            start=start_deg, end=end_deg, fill=(*c_inner, 255),
        )

    # Highlight winning pocket border glow
    if highlight_index is not None and glow_alpha > 0.01:
        start_deg = -90.0 + (highlight_index - 0.5) * step_deg
        end_deg = -90.0 + (highlight_index + 0.5) * step_deg
        ga = int(255 * min(1.0, glow_alpha))
        draw.arc(
            [cx - r_num_outer, cy - r_num_outer, cx + r_num_outer, cy + r_num_outer],
            start=start_deg, end=end_deg, fill=(255, 224, 110, ga), width=max(2, int(S * 0.011)),
        )

    # Metallic gold radial frets between all 37 pockets
    fret_w = max(1, int(S * 0.0042))
    for idx in range(n_pockets):
        edge_deg = -90.0 + (idx - 0.5) * step_deg
        rad = math.radians(edge_deg)
        x1 = cx + r_pocket_in * math.cos(rad)
        y1 = cy + r_pocket_in * math.sin(rad)
        x2 = cx + r_num_outer * math.cos(rad)
        y2 = cy + r_num_outer * math.sin(rad)
        draw.line([(x1, y1), (x2, y2)], fill=(214, 176, 88, 255), width=fret_w)

    # Concentric gold separator rings
    ring_w = max(1, int(S * 0.0055))
    draw.ellipse(
        [cx - r_num_outer, cy - r_num_outer, cx + r_num_outer, cy + r_num_outer],
        outline=(236, 198, 108, 255), width=ring_w,
    )
    draw.ellipse(
        [cx - r_num_inner, cy - r_num_inner, cx + r_num_inner, cy + r_num_inner],
        outline=(220, 180, 90, 255), width=max(1, int(S * 0.005)),
    )
    draw.ellipse(
        [cx - r_pocket_in, cy - r_pocket_in, cx + r_pocket_in, cy + r_pocket_in],
        outline=(232, 194, 102, 255), width=ring_w,
    )

    # Inner brass cone + 4 decorative roulette turret spokes peeking out around the center dial
    draw.ellipse(
        [cx - r_cone_out, cy - r_cone_out, cx + r_cone_out, cy + r_cone_out],
        fill=(62, 46, 18, 255),
    )
    for r_step in range(int(r_cone_out), int(r_hub_cut), -2):
        t = (r_step - r_hub_cut) / max(1.0, (r_cone_out - r_hub_cut))
        cr = int(92 + 96 * t)
        cg = int(68 + 78 * t)
        cb = int(24 + 36 * t)
        draw.ellipse([cx - r_step, cy - r_step, cx + r_step, cy + r_step], fill=(cr, cg, cb, 255))

    # 4 sculpted gold turret cross-arms (gives dramatic visual sense of wheel rotation!)
    arm_w = max(2, int(S * 0.016))
    knob_r = max(3, int(S * 0.018))
    for i in range(4):
        rad = math.radians(i * 90.0 + 45.0)
        x1 = cx + r_hub_cut * 0.9 * math.cos(rad)
        y1 = cy + r_hub_cut * 0.9 * math.sin(rad)
        x2 = cx + (r_cone_out * 0.96) * math.cos(rad)
        y2 = cy + (r_cone_out * 0.96) * math.sin(rad)
        draw.line([(x1, y1), (x2, y2)], fill=(246, 214, 128, 255), width=arm_w)
        draw.ellipse(
            [x2 - knob_r, y2 - knob_r, x2 + knob_r, y2 + knob_r],
            fill=(255, 234, 166, 255),
            outline=(130, 96, 30, 255),
            width=max(1, int(S * 0.003)),
        )

    # Radially oriented crisp white/gold roulette numbers in the outer number band
    font_size = max(10, int(S * 0.042))
    font = load_font(FONT_BOLD_PATH, font_size)
    r_text = (r_num_outer + r_num_inner) * 0.505

    for idx, num in enumerate(EUROPEAN_WHEEL):
        angle_deg = idx * step_deg  # 0 is at 12 o'clock
        rad = math.radians(angle_deg - 90.0)
        label = str(num)

        # Render label on a small temporary patch, rotate cleanly, and alpha-composite
        patch_s = int(font_size * 2.4)
        patch = Image.new("RGBA", (patch_s, patch_s), (0, 0, 0, 0))
        pdraw = ImageDraw.Draw(patch)
        bbox = pdraw.textbbox((0, 0), label, font=font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        tx = (patch_s - tw) / 2.0 - bbox[0]
        ty = (patch_s - th) / 2.0 - bbox[1]

        txt_col = (255, 248, 224, 255)
        if highlight_index == idx and glow_alpha > 0.2:
            txt_col = (255, 255, 255, 255)

        # Tiny dark outline for ultra-crisp readability on tiny watch screens
        pdraw.text((tx + 1, ty + 1), label, font=font, fill=(0, 0, 0, 190))
        pdraw.text((tx, ty), label, font=font, fill=txt_col)

        # PIL rotate is counter-clockwise, so -angle_deg aligns radially outward
        rotated = patch.rotate(-angle_deg, resample=Image.Resampling.BICUBIC, expand=False)
        px = int(round(cx + r_text * math.cos(rad) - patch_s / 2.0))
        py = int(round(cy + r_text * math.sin(rad) - patch_s / 2.0))
        img.alpha_composite(rotated, (px, py))

    return img


def draw_ivory_ball(frame: Image.Image, bx: float, by: float, radius: float, trail_pts: list[tuple[float, float]] | None = None) -> None:
    """Draw a 3D specular ivory roulette ball with soft drop shadow and optional subtle motion trail."""
    draw = ImageDraw.Draw(frame)

    if trail_pts:
        n = len(trail_pts)
        for i, (tx, ty) in enumerate(trail_pts):
            frac = (i + 1) / (n + 1)
            tr = radius * (0.45 + 0.45 * frac)
            alpha = int(85 * frac)
            draw.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=(255, 248, 228, alpha))

    # Drop shadow
    so = radius * 0.28
    draw.ellipse(
        [bx - radius + so, by - radius + so, bx + radius + so, by + radius + so],
        fill=(0, 0, 0, 165),
    )

    # Ivory base sphere
    draw.ellipse(
        [bx - radius, by - radius, bx + radius, by + radius],
        fill=(224, 218, 200, 255),
        outline=(128, 120, 102, 255),
        width=max(1, int(radius * 0.14)),
    )

    # Mid bright tone
    r2 = radius * 0.78
    off2 = radius * 0.12
    draw.ellipse(
        [bx - r2 - off2, by - r2 - off2, bx + r2 - off2, by + r2 - off2],
        fill=(252, 250, 242, 255),
    )

    # Specular gleam
    r3 = radius * 0.34
    off3 = radius * 0.30
    draw.ellipse(
        [bx - r3 - off3, by - r3 - off3, bx + r3 - off3, by + r3 - off3],
        fill=(255, 255, 255, 255),
    )


def ease_out_cubic(t: float) -> float:
    return 1.0 - (1.0 - t) ** 3


def ease_out_quart(t: float) -> float:
    return 1.0 - (1.0 - t) ** 4


def generate_spin_animation(
    stem: str,
    winning_num: int,
    target_top_offset_deg: float,
    wheel_spins: float,
    ball_spins: float,
    base_wheel_hi: Image.Image,
) -> Image.Image:
    """
    Generate an animated WebP of a full roulette spin landing cleanly on winning_num.
    Returns the final settled frame (at ANIM_SIZE) for inspection/preview.
    """
    S = base_wheel_hi.width  # 2x supersampled (e.g. 600)
    cx = cy = S / 2.0
    n_pockets = len(EUROPEAN_WHEEL)
    step_deg = 360.0 / n_pockets
    win_idx = EUROPEAN_WHEEL.index(winning_num)

    # Wheel pocket angle when wheel_angle == 0: pocket win_idx is at (win_idx * step_deg) clockwise from 12 o'clock.
    # We want at t=1.0: (wheel_end_deg + win_idx * step_deg) % 360 == target_top_offset_deg % 360
    desired_mod = (target_top_offset_deg - win_idx * step_deg) % 360.0
    wheel_start_deg = 0.0
    wheel_end_deg = math.floor(wheel_spins) * 360.0 + desired_mod
    if wheel_end_deg < wheel_spins * 360.0 - 180.0:
        wheel_end_deg += 360.0

    # Ball spins counter-clockwise (decreasing angle) and drops into pocket at t_drop = 0.74
    t_drop = 0.72
    t_settle = 0.86
    wheel_at_drop = wheel_start_deg + (wheel_end_deg - wheel_start_deg) * ease_out_cubic(t_drop)
    pocket_world_at_drop = wheel_at_drop + win_idx * step_deg

    # Start ball near 12 o'clock on the outer track and whip counter-clockwise to meet pocket_world_at_drop
    ball_end_drop = pocket_world_at_drop
    ball_start_deg = ball_end_drop + ball_spins * 360.0

    r_track = S * 0.484
    r_pocket_seat = S * 0.322
    ball_radius = S * 0.025

    # Pre-render highlighted wheel for the final settle glow
    glow_wheel_hi = render_base_wheel(S, highlight_index=win_idx, glow_alpha=1.0)

    frames: list[Image.Image] = []
    durations: list[int] = []
    prev_ball_positions: list[tuple[float, float]] = []

    for f in range(ANIM_FRAMES):
        t = f / (ANIM_FRAMES - 1)

        # Wheel rotation (clockwise)
        w_angle = wheel_start_deg + (wheel_end_deg - wheel_start_deg) * ease_out_cubic(t)
        pocket_world_deg = w_angle + win_idx * step_deg

        # Blend in winning pocket golden glow during settle phase
        if t < t_settle:
            wheel_layer = base_wheel_hi
        else:
            gt = (t - t_settle) / (1.0 - t_settle)
            wheel_layer = Image.blend(base_wheel_hi, glow_wheel_hi, gt)

        # PIL rotate uses CCW positive, so -w_angle rotates clockwise
        frame = wheel_layer.rotate(-w_angle, resample=Image.Resampling.BICUBIC, expand=False)

        # Ball position calculation
        if t <= t_drop:
            u = t / t_drop
            # Fast counter-clockwise spin decelerating smoothly
            b_angle = ball_start_deg + (ball_end_drop - ball_start_deg) * ease_out_quart(u)
            if u < 0.68:
                b_radius = r_track
            else:
                # Spiral inward across the number band toward the pocket
                drop_u = (u - 0.68) / 0.32
                b_radius = r_track - (r_track - r_pocket_seat) * (drop_u ** 1.7)
            trail = prev_ball_positions[-3:] if u < 0.85 else prev_ball_positions[-1:]
        elif t <= t_settle:
            # Realistic micro-bounce inside the winning pocket before locking in!
            bu = (t - t_drop) / (t_settle - t_drop)
            bounce = abs(math.sin(bu * math.pi * 1.5)) * (1.0 - bu)
            b_angle = pocket_world_deg + math.sin(bu * math.pi * 2.0) * (1.0 - bu) * 3.8
            b_radius = r_pocket_seat + bounce * (S * 0.032)
            trail = None
        else:
            # Locked inside the winning pocket riding smoothly with the wheel!
            b_angle = pocket_world_deg
            b_radius = r_pocket_seat
            trail = None

        brad = math.radians(b_angle - 90.0)
        bx = cx + b_radius * math.cos(brad)
        by = cy + b_radius * math.sin(brad)

        draw_ivory_ball(frame, bx, by, ball_radius, trail_pts=trail)
        prev_ball_positions.append((bx, by))

        small = frame.resize((ANIM_SIZE, ANIM_SIZE), Image.Resampling.LANCZOS)
        frames.append(small)
        # Hold the last frame slightly longer so the transition feels crisp
        durations.append(FRAME_DURATION_MS if f < ANIM_FRAMES - 1 else 260)

    out_path = OUT_DIR / f"{stem}.webp"
    frames[0].save(
        out_path,
        format="WEBP",
        save_all=True,
        append_images=frames[1:],
        duration=durations,
        loop=1,
        quality=84,
        method=4,
    )
    return frames[-1]


def draw_icon_steps(out_path: Path) -> None:
    """Render a crisp 48x48 tintable white footsteps icon (4x supersampled)."""
    S = 192
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    col = (255, 255, 255, 255)

    # Left shoe print (slightly higher)
    d.ellipse([44, 34, 86, 104], fill=col)
    d.ellipse([50, 112, 82, 144], fill=col)
    # Right shoe print (slightly lower)
    d.ellipse([106, 56, 148, 126], fill=col)
    d.ellipse([110, 134, 142, 166], fill=col)

    img.resize((48, 48), Image.Resampling.LANCZOS).save(out_path, "PNG", optimize=True)


def draw_icon_battery(out_path: Path) -> None:
    """Render a crisp 48x48 tintable white battery icon (4x supersampled)."""
    S = 192
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    col = (255, 255, 255, 255)

    # Battery body
    d.rounded_rectangle([24, 58, 154, 134], radius=16, outline=col, width=12)
    # Positive terminal nub
    d.rounded_rectangle([156, 80, 172, 112], radius=6, fill=col)
    # Inner charge bars
    d.rounded_rectangle([42, 76, 136, 116], radius=6, fill=col)

    img.resize((48, 48), Image.Resampling.LANCZOS).save(out_path, "PNG", optimize=True)


def draw_icon_bolt(out_path: Path) -> None:
    """Render a crisp 48x48 tintable white charging bolt icon."""
    S = 192
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pts = [(112, 22), (52, 104), (96, 104), (80, 170), (144, 84), (100, 84)]
    d.polygon(pts, fill=(255, 255, 255, 255))
    img.resize((48, 48), Image.Resampling.LANCZOS).save(out_path, "PNG", optimize=True)


def draw_preview(bezel_path: Path, settled_wheel: Image.Image, out_path: Path) -> None:
    """Compose an accurate 450x450 watch face picker preview image."""
    img = Image.open(bezel_path).convert("RGBA")
    wheel_scaled = settled_wheel.resize((380, 380), Image.Resampling.LANCZOS)
    img.alpha_composite(wheel_scaled, (35, 35))

    draw = ImageDraw.Draw(img)
    cx = cy = 225

    # Telemetry arcs on outer bezel (Steps left: 215->325 deg, Battery right: 35->145 deg)
    # PIL arc uses 0 deg = 3 o'clock, so WFF_angle - 90 = PIL_angle
    arc_box = [17, 17, 433, 433]
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)
    # Translucent track arcs
    odraw.arc(arc_box, start=215 - 90, end=325 - 90, fill=(230, 194, 96, 62), width=7)
    odraw.arc(arc_box, start=35 - 90, end=145 - 90, fill=(230, 194, 96, 62), width=7)
    # Active Steps arc (74% of 110 deg = 81 deg)
    odraw.arc(arc_box, start=215 - 90, end=215 - 90 + 81, fill=(16, 185, 129, 255), width=7)
    # Active Battery arc (84% of 110 deg = 92 deg from bottom-right upward)
    odraw.arc(arc_box, start=145 - 90 - 92, end=145 - 90, fill=(230, 194, 96, 255), width=7)

    # Center luxury turret medallion (R = 86)
    r_dial = 86
    odraw.ellipse([cx - r_dial, cy - r_dial, cx + r_dial, cy + r_dial], fill=(12, 16, 14, 245))
    odraw.ellipse([cx - r_dial, cy - r_dial, cx + r_dial, cy + r_dial], outline=(230, 194, 96, 255), width=3)
    r_in = 80
    odraw.ellipse([cx - r_in, cy - r_in, cx + r_in, cy + r_in], outline=(230, 194, 96, 85), width=1)
    # Subtle gold divider
    odraw.line([(171, 246), (279, 246)], fill=(230, 194, 96, 102), width=1)
    # Orbiting second marker dot at ~10 seconds (60 deg)
    sec_rad = math.radians(60 - 90)
    sx = cx + 85 * math.cos(sec_rad)
    sy = cy + 85 * math.sin(sec_rad)
    odraw.ellipse([sx - 4, sy - 4, sx + 4, sy + 4], fill=(255, 248, 231, 255))

    img = Image.alpha_composite(img, overlay)
    draw = ImageDraw.Draw(img)

    # Fonts
    f_date = load_font(FONT_BOLD_PATH, 14)
    f_time = load_font(FONT_BOLD_PATH, 44)
    f_stat = load_font(FONT_BOLD_PATH, 15)
    f_sub  = load_font(FONT_BOLD_PATH, 11)

    # Date
    draw.text((cx, 165), "DO 3. DEZ", font=f_date, fill=(230, 194, 96, 255), anchor="mm")
    # Time
    draw.text((cx, 215), "10:09", font=f_time, fill=(255, 248, 231, 255), anchor="mm")

    # Steps & Battery inside bottom half of center dial
    steps_icon = Image.open(OUT_DIR / "icon_steps.png").convert("RGBA").resize((16, 16), Image.Resampling.LANCZOS)
    batt_icon = Image.open(OUT_DIR / "icon_battery.png").convert("RGBA").resize((16, 16), Image.Resampling.LANCZOS)

    # Tint icons
    def tint(icon: Image.Image, rgb: tuple[int, int, int]) -> Image.Image:
        r, g, b, a = icon.split()
        solid = Image.new("RGBA", icon.size, (*rgb, 255))
        solid.putalpha(a)
        return solid

    img.alpha_composite(tint(steps_icon, (16, 185, 129)), (158, 256))
    draw.text((178, 264), "7420", font=f_stat, fill=(236, 253, 245, 255), anchor="lm")

    img.alpha_composite(tint(batt_icon, (230, 194, 96)), (233, 256))
    draw.text((253, 264), "84%", font=f_stat, fill=(255, 248, 231, 255), anchor="lm")

    draw.text((cx, 289), "SPIN", font=f_sub, fill=(230, 194, 96, 190), anchor="mm")

    img.save(out_path, "PNG", optimize=True)


def draw_app_icons(bezel_path: Path, base_wheel_hi: Image.Image) -> None:
    """Render APK/Play-Store launcher icons (adaptive foreground + legacy square & round mipmaps)."""
    S = 512
    cx = cy = S // 2

    # Base circular roulette bezel with transparent corners
    bezel = Image.open(bezel_path).convert("RGBA").resize((S, S), Image.Resampling.LANCZOS)
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).ellipse([2, 2, S - 3, S - 3], fill=255)
    wheel_disc = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    wheel_disc.paste(bezel, (0, 0), mask)

    # Composite crisp European roulette wheel
    wheel_sz = int(S * 0.84)
    wheel_img = base_wheel_hi.resize((wheel_sz, wheel_sz), Image.Resampling.LANCZOS)
    offset = (S - wheel_sz) // 2
    wheel_disc.alpha_composite(wheel_img, (offset, offset))

    # Sculpted champagne-gold central roulette turret & 4 cross-spokes
    tdraw = ImageDraw.Draw(wheel_disc)
    r_hub_outer = int(S * 0.215)
    for r in range(r_hub_outer, 0, -1):
        t = r / float(r_hub_outer)
        # Gleaming metallic brass gradient from bright gold center to warm bronze edge
        highlight = math.pow(1.0 - t, 0.7)
        cr = int(96 + 152 * highlight)
        cg = int(72 + 132 * highlight)
        cb = int(26 + 74 * highlight)
        tdraw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(cr, cg, cb, 255))

    # Subtle outer bevel ring on the turret base
    tdraw.ellipse(
        [cx - r_hub_outer, cy - r_hub_outer, cx + r_hub_outer, cy + r_hub_outer],
        outline=(252, 224, 140, 255),
        width=4,
    )

    # 4 polished turret arms & end-knobs
    arm_len = int(S * 0.165)
    knob_r = int(S * 0.028)
    for i in range(4):
        rad = math.radians(i * 90.0 + 45.0)
        x2 = cx + arm_len * math.cos(rad)
        y2 = cy + arm_len * math.sin(rad)
        # Drop shadow
        tdraw.line([(cx + 2, cy + 3), (x2 + 2, y2 + 3)], fill=(20, 12, 6, 150), width=12)
        # Gold spoke
        tdraw.line([(cx, cy), (x2, y2)], fill=(248, 218, 134, 255), width=10)
        tdraw.ellipse(
            [x2 - knob_r, y2 - knob_r, x2 + knob_r, y2 + knob_r],
            fill=(255, 238, 178, 255),
            outline=(140, 102, 32, 255),
            width=3,
        )

    # Central finial cap
    cap_r = int(S * 0.068)
    tdraw.ellipse(
        [cx - cap_r, cy - cap_r, cx + cap_r, cy + cap_r],
        fill=(255, 234, 168, 255),
        outline=(152, 112, 38, 255),
        width=4,
    )
    inner_cap_r = int(S * 0.032)
    tdraw.ellipse(
        [cx - inner_cap_r, cy - inner_cap_r, cx + inner_cap_r, cy + inner_cap_r],
        fill=(255, 248, 220, 255),
    )

    # Glossy ivory roulette ball resting prominently on green 0 (12 o'clock)
    draw_ivory_ball(wheel_disc, float(cx), float(cy - S * 0.275), S * 0.044)

    # 1. Adaptive icon foreground (432x432 in mipmap-xxxhdpi, wheel inside 68% safe zone)
    fg_size = 432
    fg_wheel_sz = 294
    fg_img = Image.new("RGBA", (fg_size, fg_size), (0, 0, 0, 0))
    fg_wheel = wheel_disc.resize((fg_wheel_sz, fg_wheel_sz), Image.Resampling.LANCZOS)
    fg_off = (fg_size - fg_wheel_sz) // 2
    fg_img.alpha_composite(fg_wheel, (fg_off, fg_off))
    xxxhdpi_dir = RES_DIR / "mipmap-xxxhdpi"
    xxxhdpi_dir.mkdir(parents=True, exist_ok=True)
    fg_img.save(xxxhdpi_dir / "ic_launcher_foreground.png", "PNG", optimize=True)

    # 2. Legacy square & round mipmap icons across standard Android densities
    densities = [
        ("mipmap-mdpi", 48),
        ("mipmap-hdpi", 72),
        ("mipmap-xhdpi", 96),
        ("mipmap-xxhdpi", 144),
        ("mipmap-xxxhdpi", 192),
    ]
    for folder, px in densities:
        d = RES_DIR / folder
        d.mkdir(parents=True, exist_ok=True)

        # Round icon (transparent outside circle)
        round_icon = wheel_disc.resize((px, px), Image.Resampling.LANCZOS)
        round_icon.save(d / "ic_launcher_round.png", "PNG", optimize=True)

        # Square icon on deep mahogany background
        sq_icon = Image.new("RGBA", (px, px), (18, 11, 9, 255))
        inner_px = max(1, int(round(px * 0.90)))
        sq_wheel = wheel_disc.resize((inner_px, inner_px), Image.Resampling.LANCZOS)
        pad = (px - inner_px) // 2
        sq_icon.alpha_composite(sq_wheel, (pad, pad))
        sq_icon.save(d / "ic_launcher.png", "PNG", optimize=True)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Generating Roulette Watch Face assets into {OUT_DIR} ...")

    bezel_path = OUT_DIR / "bezel_bg.png"
    draw_bezel_bg(bezel_path)
    print("  ✓ bezel_bg.png (450x450)")

    draw_icon_steps(OUT_DIR / "icon_steps.png")
    draw_icon_battery(OUT_DIR / "icon_battery.png")
    draw_icon_bolt(OUT_DIR / "icon_bolt.png")
    print("  ✓ icon_steps.png, icon_battery.png, icon_bolt.png")

    hi_size = ANIM_SIZE * 2
    base_wheel_hi = render_base_wheel(hi_size)

    # Create static idle thumbnail with ball resting cleanly at pocket 0 (12 o'clock)
    idle_hi = base_wheel_hi.copy()
    draw_ivory_ball(idle_hi, hi_size / 2.0, hi_size / 2.0 - hi_size * 0.322, hi_size * 0.025)
    idle_img = idle_hi.resize((ANIM_SIZE, ANIM_SIZE), Image.Resampling.LANCZOS)
    idle_img.save(OUT_DIR / "roulette_idle.png", "PNG", optimize=True)
    print(f"  ✓ roulette_idle.png ({ANIM_SIZE}x{ANIM_SIZE})")

    preview_wheel = idle_img
    total_webp_bytes = 0
    for stem, win_num, top_off, w_spins, b_spins in SPIN_OUTCOMES:
        settled = generate_spin_animation(stem, win_num, top_off, w_spins, b_spins, base_wheel_hi)
        sz = (OUT_DIR / f"{stem}.webp").stat().st_size
        total_webp_bytes += sz
        print(f"  ✓ {stem}.webp (lands on {win_num}, {ANIM_FRAMES} frames, {sz / 1024:.1f} KB)")
        if win_num == 17:
            preview_wheel = settled

    draw_preview(bezel_path, preview_wheel, OUT_DIR / "preview.png")
    print(f"  ✓ preview.png (450x450) | Total animated WebP disk size: {total_webp_bytes / 1024:.1f} KB")

    draw_app_icons(bezel_path, base_wheel_hi)
    print("  ✓ ic_launcher & ic_launcher_round (mdpi..xxxhdpi + adaptive foreground)")


if __name__ == "__main__":
    main()
