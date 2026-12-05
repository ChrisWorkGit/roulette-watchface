#!/usr/bin/env python3
"""
Play Store listing asset generator for the Roulette Watch Face.

Generates Play-Console-compliant graphics into store-assets/play-store/:
- app_icon_512x512.png         (512x512, 32-bit PNG, full-bleed square)
- feature_graphic_1024x500.png (1024x500, 24-bit RGB PNG, no alpha)
- wear-os/wear_01..06.png      (450x450, 1:1, 24-bit RGB PNG, NO frame, NO alpha, NO extra text)
- phone-de/01..04.png          (1080x1920, 9:16, 24-bit RGB PNG, German showcase cards)
- phone-en/01..04.png          (1080x1920, 9:16, 24-bit RGB PNG, English showcase cards)
"""

import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT_DIR = Path(__file__).resolve().parent.parent
DRAWABLE_DIR = ROOT_DIR / "watchface" / "src" / "main" / "res" / "drawable"
STORE_DIR = ROOT_DIR / "store-assets" / "play-store"
WEAR_DIR = STORE_DIR / "wear-os"
PHONE_DE_DIR = STORE_DIR / "phone-de"
PHONE_EN_DIR = STORE_DIR / "phone-en"

FONT_BOLD_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_SERIF_BOLD_PATH = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"

CANVAS = 450

# Exact 4 color themes from watchface.xml (accent, steps, primary_text, low_batt)
THEMES = {
    "gold": ((230, 194, 96), (16, 185, 129), (255, 248, 231), (220, 38, 38)),
    "emerald": ((245, 208, 97), (52, 211, 153), (236, 253, 245), (239, 68, 68)),
    "ruby": ((242, 166, 141), (245, 158, 11), (255, 245, 240), (239, 68, 68)),
    "platinum": ((226, 232, 240), (56, 189, 248), (255, 255, 255), (96, 165, 250)),
}


def load_font(path: str, size: int) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def tint_icon(icon_path: Path, rgb: tuple[int, int, int], size: int = 16) -> Image.Image:
    ic = Image.open(icon_path).convert("RGBA").resize((size, size), Image.Resampling.LANCZOS)
    tinted = Image.new("RGBA", (size, size), (*rgb, 255))
    tinted.putalpha(ic.getchannel("A"))
    return tinted


def extract_webp_frame(webp_path: Path, frame_idx: int) -> Image.Image:
    im = Image.open(webp_path)
    idx = frame_idx if frame_idx >= 0 else im.n_frames + frame_idx
    im.seek(idx)
    return im.convert("RGBA")


def render_watch_screen(
    theme_key: str,
    wheel_img: Image.Image | None = None,
    time_str: str = "10:09",
    date_str: str = "DO 3. DEZ",
    steps: int = 7420,
    battery: int = 84,
    charging: bool = False,
    second_angle_deg: float = 60.0,
    show_hint: bool = True,
    ambient: bool = False,
) -> Image.Image:
    """Render an authentic 450x450 Wear OS Roulette screenshot on pure black (no transparency)."""
    accent, steps_col, text_col, alert_col = THEMES[theme_key]
    img = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 255))

    if ambient:
        d = ImageDraw.Draw(img)
        ring_col = (*accent, 160)
        d.ellipse([37, 37, 413, 413], outline=ring_col, width=2)
        d.ellipse([139, 139, 311, 311], outline=ring_col, width=2)

        f_date = load_font(FONT_BOLD_PATH, 14)
        d.text((225, 165), date_str, font=f_date, fill=(*accent, 175), anchor="mm")

        f_time = load_font(FONT_BOLD_PATH, 46)
        d.text((225, 211), time_str, font=f_time, fill=(*text_col, 235), anchor="mm")

        f_hud = load_font(FONT_BOLD_PATH, 15)
        st_ic = tint_icon(DRAWABLE_DIR / "icon_steps.png", steps_col, 16)
        st_ic.putalpha(st_ic.getchannel("A").point(lambda v: int(v * 0.6)))
        img.alpha_composite(st_ic, (154, 256))
        d.text((174, 264), str(steps), font=f_hud, fill=(*text_col, 160), anchor="lm")

        b_ic_file = "icon_bolt.png" if charging else "icon_battery.png"
        b_col = steps_col if charging else accent
        ba_ic = tint_icon(DRAWABLE_DIR / b_ic_file, b_col, 16)
        ba_ic.putalpha(ba_ic.getchannel("A").point(lambda v: int(v * 0.6)))
        img.alpha_composite(ba_ic, (230, 256))
        d.text((250, 264), f"{battery}%", font=f_hud, fill=(*text_col, 160), anchor="lm")

        return img.convert("RGB")

    # 1. Luxury Mahogany & Gold Outer Bezel
    bezel = Image.open(DRAWABLE_DIR / "bezel_bg.png").convert("RGBA")
    img.alpha_composite(bezel)

    # 2. European Roulette Wheel (380x380 centered at 35, 35)
    if wheel_img is None:
        wheel_img = extract_webp_frame(DRAWABLE_DIR / "spin_17_black.webp", -1)
    w_scaled = wheel_img.resize((380, 380), Image.Resampling.LANCZOS)
    img.alpha_composite(w_scaled, (35, 35))

    # 3. Outer Bezel Telemetry Arcs: Steps (Left: WFF 215..325 -> PIL 125..235) & Battery (Right: WFF 35..145 -> PIL -55..55)
    arc_layer = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    ad = ImageDraw.Draw(arc_layer)
    bbox = [225 - 208, 225 - 208, 225 + 208, 225 + 208]

    step_pct = min(100.0, max(0.0, steps / 100.0))
    batt_pct = min(100.0, max(0.0, float(battery)))

    ad.arc(bbox, start=125, end=235, fill=(230, 194, 96, 60), width=7)
    ad.arc(bbox, start=125, end=125 + step_pct * 1.1, fill=(*steps_col, 255), width=7)

    ad.arc(bbox, start=-55, end=55, fill=(230, 194, 96, 60), width=7)
    batt_arc_col = accent if battery > 20 else alert_col
    ad.arc(bbox, start=55 - batt_pct * 1.1, end=55, fill=(*batt_arc_col, 255), width=7)

    img.alpha_composite(arc_layer)

    # 4. Center Turret Medallion (x=137..313, y=137..313)
    med = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    md = ImageDraw.Draw(med)
    md.ellipse([139, 139, 311, 311], fill=(12, 16, 14, 245), outline=(*accent, 255), width=3)
    md.ellipse([145, 145, 305, 305], outline=(230, 194, 96, 85), width=1)
    md.line([(171, 246), (279, 246)], fill=(230, 194, 96, 102), width=1)
    img.alpha_composite(med)

    d = ImageDraw.Draw(img)

    # 5. Orbiting Seconds Marker along center rim (R = 85)
    rad = math.radians(second_angle_deg - 90.0)
    sx = 225 + 85 * math.cos(rad)
    sy = 225 + 85 * math.sin(rad)
    d.ellipse([sx - 4, sy - 4, sx + 4, sy + 4], fill=(*text_col, 255))

    # 6. Date, Digital Time, Steps, Battery & SPIN hint
    f_date = load_font(FONT_BOLD_PATH, 14)
    d.text((225, 165), date_str, font=f_date, fill=(*accent, 255), anchor="mm")

    f_time = load_font(FONT_BOLD_PATH, 46)
    d.text((225, 211), time_str, font=f_time, fill=(*text_col, 255), anchor="mm")

    f_hud = load_font(FONT_BOLD_PATH, 15)
    img.alpha_composite(tint_icon(DRAWABLE_DIR / "icon_steps.png", steps_col, 16), (154, 256))
    d.text((174, 264), str(steps), font=f_hud, fill=(*text_col, 255), anchor="lm")

    b_ic_file = "icon_bolt.png" if charging else "icon_battery.png"
    b_col = steps_col if charging else accent
    img.alpha_composite(tint_icon(DRAWABLE_DIR / b_ic_file, b_col, 16), (230, 256))
    d.text((250, 264), f"{battery}%", font=f_hud, fill=(*text_col, 255), anchor="lm")

    if show_hint:
        f_hint = load_font(FONT_BOLD_PATH, 11)
        d.text((225, 289), "SPIN", font=f_hint, fill=(*accent, 240), anchor="mm")

    # Pure black corners outside 450px watch circle (Wear OS Play Store compliant)
    mask = Image.new("L", (CANVAS, CANVAS), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, CANVAS - 1, CANVAS - 1], fill=255)
    out = Image.new("RGB", (CANVAS, CANVAS), (0, 0, 0))
    out.paste(img.convert("RGB"), (0, 0), mask)
    return out


def make_circular_watch_cutout(screen_rgb: Image.Image, target_size: int) -> Image.Image:
    """Create a clean circular RGBA watch dial cutout with soft drop shadow for showcase cards."""
    ss = 2
    s = target_size * ss
    dial = screen_rgb.convert("RGBA").resize((s, s), Image.Resampling.LANCZOS)
    mask = Image.new("L", (s, s), 0)
    ImageDraw.Draw(mask).ellipse([2, 2, s - 3, s - 3], fill=255)

    pad = int(s * 0.06)
    canvas = Image.new("RGBA", (s + pad * 2, s + pad * 2), (0, 0, 0, 0))

    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).ellipse(
        [pad - 4, pad + 10, pad + s + 4, pad + s + 18],
        fill=(0, 0, 0, 180),
    )
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=pad * 0.42))
    canvas.alpha_composite(shadow)

    d = ImageDraw.Draw(canvas)
    d.ellipse([pad - 6, pad - 6, pad + s + 6, pad + s + 6], fill=(24, 18, 14, 255), outline=(212, 174, 88, 200), width=4)
    canvas.paste(dial, (pad, pad), mask)
    return canvas.resize((target_size + int(target_size * 0.12), target_size + int(target_size * 0.12)), Image.Resampling.LANCZOS)


def make_luxury_bg(w: int, h: int) -> Image.Image:
    """Create a rich dark mahogany-emerald luxury casino vignette background."""
    sw, sh = w // 4, h // 4
    small = Image.new("RGB", (sw, sh), (8, 10, 9))
    px = small.load()
    cx, cy = sw * 0.5, sh * 0.45
    max_d = math.hypot(sw * 0.65, sh * 0.65)
    for y in range(sh):
        for x in range(sw):
            d = math.hypot(x - cx, y - cy) / max_d
            g = max(0.0, 1.0 - d ** 1.35)
            r = int(14 + 34 * g)
            gr = int(10 + 20 * g)
            b = int(8 + 14 * g)
            px[x, y] = (r, gr, b)
    bg = small.resize((w, h), Image.Resampling.BICUBIC).convert("RGBA")

    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    orbs = [
        (0.14, 0.18, 0.18, (230, 184, 72, 26)),
        (0.86, 0.24, 0.22, (16, 150, 92, 26)),
        (0.82, 0.80, 0.20, (230, 184, 72, 22)),
        (0.18, 0.78, 0.18, (176, 30, 42, 22)),
    ]
    for fx, fy, fr, col in orbs:
        ox, oy, rr = w * fx, h * fy, min(w, h) * fr
        gd.ellipse([ox - rr, oy - rr, ox + rr, oy + rr], fill=col)
    glow = glow.filter(ImageFilter.GaussianBlur(radius=min(w, h) * 0.08))
    bg.alpha_composite(glow)
    return bg


def generate_app_icon_512() -> None:
    """Generate 512x512 32-bit PNG Play Store App Icon (full-bleed mahogany square)."""
    S = 512
    img = make_luxury_bg(S, S)
    fg_path = ROOT_DIR / "watchface" / "src" / "main" / "res" / "mipmap-xxxhdpi" / "ic_launcher_foreground.png"
    fg = Image.open(fg_path).convert("RGBA")
    pad = (432 - 304) // 2
    cropped = fg.crop((pad, pad, 432 - pad, 432 - pad)).resize((436, 436), Image.Resampling.LANCZOS)
    img.alpha_composite(cropped, ((S - 436) // 2, (S - 436) // 2))
    img.save(STORE_DIR / "app_icon_512x512.png", "PNG", optimize=True)


def generate_feature_graphic(gold_watch: Image.Image, green_watch: Image.Image) -> None:
    """Generate 1024x500 24-bit RGB PNG Play Store Feature Graphic (no alpha)."""
    W, H = 1024, 500
    bg = make_luxury_bg(W, H)
    d = ImageDraw.Draw(bg)

    d.rounded_rectangle([20, 20, W - 21, H - 21], radius=24, outline=(230, 194, 96, 85), width=2)

    f_kicker = load_font(FONT_BOLD_PATH, 18)
    f_title = load_font(FONT_SERIF_BOLD_PATH, 68)
    f_sub = load_font(FONT_BOLD_PATH, 22)
    f_pill = load_font(FONT_BOLD_PATH, 14)

    tx = 64
    d.text((tx, 132), "WEAR OS 5+ WATCH FACE", font=f_kicker, fill=(230, 194, 96, 235), anchor="lm")
    d.text((tx, 212), "ROULETTE", font=f_title, fill=(248, 216, 128, 255), anchor="lm")
    d.text((tx, 290), "Interactive European Roulette Wheel", font=f_sub, fill=(242, 234, 224, 235), anchor="lm")

    pills = [
        ("TAP & WAKE SPIN", (230, 194, 96)),
        ("STEPS & BATTERY", (16, 185, 129)),
        ("4 THEMES", (242, 166, 141)),
    ]
    px = tx
    for label, col in pills:
        tw = int(d.textlength(label, font=f_pill))
        pw = tw + 22
        d.rounded_rectangle([px, 344, px + pw, 378], radius=17, fill=(24, 18, 16, 220), outline=(*col, 210), width=2)
        d.text((px + pw / 2.0, 361), label, font=f_pill, fill=(255, 248, 236, 255), anchor="mm")
        px += pw + 10

    w_back = make_circular_watch_cutout(green_watch, 272)
    bg.alpha_composite(w_back, (844 - w_back.width // 2, H // 2 - w_back.height // 2 - 8))

    w_main = make_circular_watch_cutout(gold_watch, 344)
    bg.alpha_composite(w_main, (718 - w_main.width // 2, H // 2 - w_main.height // 2))

    bg.convert("RGB").save(STORE_DIR / "feature_graphic_1024x500.png", "PNG", optimize=True)


def generate_phone_cards(out_dir: Path, screens: dict[str, Image.Image], lang: str) -> None:
    """Generate 4 cohesive 1080x1920 9:16 RGB showcase screenshots (DE & EN, trademark-free)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    W, H = 1080, 1920

    copy = {
        "de": [
            ("01_hero_roulette.png", "ROULETTE WATCH FACE", "EUROPÄISCHES\nROULETTE-RAD", "37 Fächer (0–36), Mahagoni-Lünette,\nLive-Uhrzeit, Schritte & Akku für Wear OS 5+"),
            ("02_spin_aktion.png", "INTERAKTIVER SPIN", "TIPPEN &\nAUFWECKEN", "Gegenläufiges Rad & hüpfende Kugel mit\n8 abwechslungsreichen Ergebnissen inkl. Grün 0"),
            ("03_farbstile.png", "ANPASSBAR AUF DER UHR", "4 LUXUS-\nFARBSTILE", "Klassik Gold · Imperial Smaragd\nKarmesin Rubin · Mitternacht Platin"),
            ("04_schritte_akku_aod.png", "SMART & SPARSAM", "SCHRITTE, AKKU\n& ALWAYS-ON", "Äußere Fortschrittsbögen, Lade-Anzeige\nund OLED-schonendes Gold-Wireframe AOD"),
        ],
        "en": [
            ("01_hero_roulette.png", "ROULETTE WATCH FACE", "EUROPEAN\nROULETTE WHEEL", "37 pockets (0–36), mahogany bezel,\nlive time, steps & battery for Wear OS 5+"),
            ("02_spin_action.png", "INTERACTIVE SPIN", "TAP & WAKE\nSPIN ACTION", "Counter-rotating wheel & ivory ball bounce\nwith 8 varied outcomes including Green 0"),
            ("03_color_themes.png", "CUSTOMIZE ON WATCH", "4 LUXURY\nCOLOR THEMES", "Classic Gold · Imperial Emerald\nCrimson Ruby · Midnight Platinum"),
            ("04_steps_battery_aod.png", "SMART & EFFICIENT", "STEPS, BATTERY\n& ALWAYS-ON", "Outer bezel gauges, charging indicator,\nand battery-friendly gold wireframe AOD"),
        ],
    }[lang]

    f_kicker = load_font(FONT_BOLD_PATH, 32)
    f_head = load_font(FONT_SERIF_BOLD_PATH, 84)
    f_sub = load_font(FONT_REG_PATH, 34)
    f_cap = load_font(FONT_BOLD_PATH, 28)

    def draw_header(bg: Image.Image, kicker: str, head: str, sub: str) -> None:
        d = ImageDraw.Draw(bg)
        d.text((W // 2, 130), kicker, font=f_kicker, fill=(230, 194, 96, 235), anchor="mm")
        d.rounded_rectangle([W // 2 - 48, 168, W // 2 + 48, 174], radius=3, fill=(230, 194, 96, 210))
        d.multiline_text((W // 2, 290), head, font=f_head, fill=(255, 248, 232, 255), anchor="mm", align="center", spacing=14)
        d.multiline_text((W // 2, 470), sub, font=f_sub, fill=(224, 214, 206, 220), anchor="mm", align="center", spacing=12)

    # Card 1: Hero
    bg1 = make_luxury_bg(W, H)
    draw_header(bg1, *copy[0][1:])
    hero = make_circular_watch_cutout(screens["gold"], 820)
    bg1.alpha_composite(hero, ((W - hero.width) // 2, 660))
    d1 = ImageDraw.Draw(bg1)
    d1.text((W // 2, 1785), "Watch Face Format v2 · 12h / 24h", font=f_cap, fill=(230, 194, 96, 190), anchor="mm")
    bg1.convert("RGB").save(out_dir / copy[0][0], "PNG", optimize=True)

    # Card 2: Spin Action (Green 0 mid-spin)
    bg2 = make_luxury_bg(W, H)
    draw_header(bg2, *copy[1][1:])
    spin_cut = make_circular_watch_cutout(screens["spin"], 820)
    bg2.alpha_composite(spin_cut, ((W - spin_cut.width) // 2, 660))
    d2 = ImageDraw.Draw(bg2)
    foot2 = "8 Animated Spins · Optional Spin on Wake" if lang == "en" else "8 animierte Spins · Spin beim Aufwecken abschaltbar"
    d2.text((W // 2, 1785), foot2, font=f_cap, fill=(230, 194, 96, 190), anchor="mm")
    bg2.convert("RGB").save(out_dir / copy[1][0], "PNG", optimize=True)

    # Card 3: 4 Themes 2x2 Grid
    bg3 = make_luxury_bg(W, H)
    draw_header(bg3, *copy[2][1:])
    theme_grid = [
        ("gold", "Klassik Gold" if lang == "de" else "Classic Gold", 285, 865),
        ("emerald", "Imperial Smaragd" if lang == "de" else "Imperial Emerald", 795, 865),
        ("ruby", "Karmesin Rubin" if lang == "de" else "Crimson Ruby", 285, 1415),
        ("platinum", "Mitternacht Platin" if lang == "de" else "Midnight Platinum", 795, 1415),
    ]
    for tkey, label, cx, cy in theme_grid:
        cut = make_circular_watch_cutout(screens[tkey], 410)
        bg3.alpha_composite(cut, (cx - cut.width // 2, cy - cut.height // 2))
        d3 = ImageDraw.Draw(bg3)
        d3.text((cx, cy + 252), label, font=f_cap, fill=(255, 244, 220, 235), anchor="mm")
    bg3.convert("RGB").save(out_dir / copy[2][0], "PNG", optimize=True)

    # Card 4: Steps/Battery + AOD Showcase
    bg4 = make_luxury_bg(W, H)
    draw_header(bg4, *copy[3][1:])
    act_cut = make_circular_watch_cutout(screens["emerald"], 510)
    aod_cut = make_circular_watch_cutout(screens["aod"], 510)
    bg4.alpha_composite(act_cut, (310 - act_cut.width // 2, 910 - act_cut.height // 2))
    bg4.alpha_composite(aod_cut, (765 - aod_cut.width // 2, 1390 - aod_cut.height // 2))
    d4 = ImageDraw.Draw(bg4)
    lbl_act = "AKTIV · LADE-ANZEIGE" if lang == "de" else "ACTIVE · CHARGING"
    lbl_aod = "ALWAYS-ON DISPLAY (AOD)"
    d4.text((310, 1222), lbl_act, font=f_cap, fill=(255, 244, 220, 225), anchor="mm")
    d4.text((765, 1702), lbl_aod, font=f_cap, fill=(230, 194, 96, 225), anchor="mm")
    bg4.convert("RGB").save(out_dir / copy[3][0], "PNG", optimize=True)


def main() -> None:
    WEAR_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Generating Play Store assets for Roulette into {STORE_DIR} ...")

    w_17 = extract_webp_frame(DRAWABLE_DIR / "spin_17_black.webp", -1)
    w_spin_mid = extract_webp_frame(DRAWABLE_DIR / "spin_00_green.webp", 10)
    w_00 = extract_webp_frame(DRAWABLE_DIR / "spin_00_green.webp", -1)
    w_07 = extract_webp_frame(DRAWABLE_DIR / "spin_07_red.webp", -1)
    w_32 = extract_webp_frame(DRAWABLE_DIR / "spin_32_red.webp", -1)

    screens = {
        "gold": render_watch_screen("gold", w_17, time_str="10:09", date_str="DO 3. DEZ", steps=7420, battery=84, second_angle_deg=60),
        "spin": render_watch_screen("gold", w_spin_mid, time_str="10:09", date_str="DO 3. DEZ", steps=7420, battery=84, second_angle_deg=140),
        "emerald": render_watch_screen("emerald", w_00, time_str="14:25", date_str="FR 4. DEZ", steps=9150, battery=92, charging=True, second_angle_deg=210),
        "ruby": render_watch_screen("ruby", w_07, time_str="20:42", date_str="SA 5. DEZ", steps=6280, battery=68, second_angle_deg=310),
        "platinum": render_watch_screen("platinum", w_32, time_str="08:15", date_str="SO 6. DEZ", steps=4120, battery=18, second_angle_deg=20),
        "aod": render_watch_screen("gold", None, time_str="10:09", date_str="DO 3. DEZ", steps=7420, battery=84, ambient=True),
    }

    wear_files = [
        ("wear_01_classic_gold.png", screens["gold"]),
        ("wear_02_spin_action.png", screens["spin"]),
        ("wear_03_imperial_emerald.png", screens["emerald"]),
        ("wear_04_crimson_ruby.png", screens["ruby"]),
        ("wear_05_midnight_platinum.png", screens["platinum"]),
        ("wear_06_always_on_aod.png", screens["aod"]),
    ]
    for fname, im in wear_files:
        im.save(WEAR_DIR / fname, "PNG", optimize=True)
        print(f"  ✓ wear-os/{fname} ({im.size[0]}x{im.size[1]}, {im.mode})")

    generate_app_icon_512()
    print("  ✓ app_icon_512x512.png (512x512, RGBA)")

    generate_feature_graphic(screens["gold"], screens["emerald"])
    print("  ✓ feature_graphic_1024x500.png (1024x500, RGB)")

    generate_phone_cards(PHONE_DE_DIR, screens, "de")
    print("  ✓ phone-de/01..04 (1080x1920, RGB)")
    generate_phone_cards(PHONE_EN_DIR, screens, "en")
    print("  ✓ phone-en/01..04 (1080x1920, RGB)")


if __name__ == "__main__":
    main()
