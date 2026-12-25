#!/usr/bin/env python3
"""
Watch Dash — Asset Generator (Geometry Dash authentic style)

Generates crisp, 4x-supersampled, compact PNG sprites in src/common/img/:
  - icon.png (192x192 app icon)
  - logo.png (360x72 arcade "WATCH DASH" logo)
  - menu_bg.png (432x257 crisp tiled GD blue geometric background)
  - cube_<skin>_0..11.png (5 skins x 12 pre-rotated 34x34 PNGs, 30° step)
  - skin_preview_<skin>.png (5 x 48x48 crisp showcase icons for Icon Kit)
  - ship_0..4.png (5 pitched angles: -24°, -12°, 0°, +12°, +24°, 40x32)
  - spike_full_0..3.png, spike_short_0..1.png, spike_mini_0..1.png
  - portal_ship_0.png, portal_ship_1.png, portal_cube_0.png
  - coin_0.png, coin_1.png, coin_slot_empty.png, coin_slot_full.png

If assets_raw/ contains matching override PNG files (e.g. cube_classic.png,
spike.png, ship.png, coin.png, logo.png, icon.png), those are resized & used!
"""

import os
import math
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "src", "common", "img")
RAW = os.path.join(ROOT, "assets_raw")
os.makedirs(OUT, exist_ok=True)

SKINS = {
    "classic": {"top": (255, 224, 24), "bot": (255, 138, 0), "accent": (0, 245, 255), "out": (12, 12, 16)},
    "neon":    {"top": (120, 255, 48), "bot": (18, 196, 12), "accent": (0, 240, 255), "out": (8, 22, 10)},
    "fire":    {"top": (255, 92, 32),  "bot": (212, 18, 38), "accent": (255, 232, 64), "out": (24, 6, 8)},
    "ice":     {"top": (72, 238, 255), "bot": (12, 118, 255),"accent": (255, 255, 255), "out": (8, 22, 48)},
    "void":    {"top": (214, 96, 255), "bot": (106, 20, 212),"accent": (255, 86, 216), "out": (18, 8, 34)},
}


def save_opt(img, filename):
    path = os.path.join(OUT, filename)
    img.save(path, format="PNG", optimize=True)


def raw_override(name):
    p = os.path.join(RAW, name)
    if os.path.isfile(p):
        return Image.open(p).convert("RGBA")
    return None


def make_vgrad(w, h, c_top, c_bot):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = img.load()
    for y in range(h):
        t = y / max(1, h - 1)
        r = int(c_top[0] + (c_bot[0] - c_top[0]) * t)
        g = int(c_top[1] + (c_bot[1] - c_top[1]) * t)
        b = int(c_top[2] + (c_bot[2] - c_top[2]) * t)
        for x in range(w):
            px[x, y] = (r, g, b, 255)
    return img


def draw_cube_master(skin_id, size=144):
    """Draw a high-res glossy classic GD cube face."""
    ov = raw_override(f"cube_{skin_id}.png")
    if ov is not None:
        return ov.resize((size, size), Image.Resampling.LANCZOS)

    sk = SKINS[skin_id]
    s = size
    pad = int(s * 0.03)
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Outer thick black border
    draw.rectangle([pad, pad, s - pad - 1, s - pad - 1], fill=sk["out"])

    # Gradient body inset
    b1 = int(s * 0.11)
    bw = s - b1 * 2
    grad = make_vgrad(bw, bw, sk["top"], sk["bot"])
    img.paste(grad, (b1, b1))

    # Inner bevel shine (top strip)
    draw = ImageDraw.Draw(img)
    shine_h = int(s * 0.10)
    draw.rectangle([b1, b1, s - b1 - 1, b1 + shine_h], fill=(255, 255, 255, 78))

    # Subtle bottom shadow bevel
    draw.rectangle([b1, s - b1 - int(s * 0.08), s - b1 - 1, s - b1 - 1], fill=(0, 0, 0, 56))

    # Inner dark recess square frame for classic GD depth
    ir = int(s * 0.18)
    lw = max(2, int(s * 0.025))
    draw.rectangle([ir, ir, s - ir - 1, s - ir - 1], outline=(0, 0, 0, 90), width=lw)

    # Left & Right eyes (turquoise/accent squares with black outline)
    ew = int(s * 0.21)
    eh = int(s * 0.21)
    ey = int(s * 0.26)
    ex1 = int(s * 0.21)
    ex2 = s - ex1 - ew
    ol = max(3, int(s * 0.04))
    for ex in (ex1, ex2):
        draw.rectangle([ex - ol, ey - ol, ex + ew + ol, ey + eh + ol], fill=sk["out"])
        draw.rectangle([ex, ey, ex + ew, ey + eh], fill=sk["accent"])
        # Eye specular dot
        draw.rectangle([ex + 3, ey + 3, ex + int(ew * 0.36), ey + int(eh * 0.34)], fill=(255, 255, 255, 190))

    # Wide classic GD visor-mouth bar
    mx1 = int(s * 0.18)
    mx2 = s - mx1
    my1 = int(s * 0.61)
    my2 = int(s * 0.77)
    draw.rectangle([mx1 - ol, my1 - ol, mx2 + ol, my2 + ol], fill=sk["out"])
    draw.rectangle([mx1, my1, mx2, my2], fill=sk["accent"])
    # Gloss strip on mouth
    draw.rectangle([mx1, my1, mx2, my1 + int((my2 - my1) * 0.35)], fill=(255, 255, 255, 115))

    return img


def generate_cubes():
    # Render on 34x34 canvas so a 24x24 cube rotated 45° never clips (24*sqrt(2)=33.94)
    canvas_hi = 136
    cube_hi = 96  # 24/34 * 136 = 96
    for skin_id in SKINS:
        master = draw_cube_master(skin_id, cube_hi)
        # Showcase preview (48x48 crisp unrotated)
        prev = master.resize((48, 48), Image.Resampling.LANCZOS)
        save_opt(prev, f"skin_preview_{skin_id}.png")

        # 12 pre-rotated frames covering full 360° (30° step)
        for i in range(12):
            deg = -i * 30  # clockwise spin as cube moves right
            pad_img = Image.new("RGBA", (canvas_hi, canvas_hi), (0, 0, 0, 0))
            off = (canvas_hi - cube_hi) // 2
            pad_img.paste(master, (off, off))
            rot = pad_img.rotate(deg, resample=Image.Resampling.BICUBIC, expand=False)
            final = rot.resize((34, 34), Image.Resampling.LANCZOS)
            save_opt(final, f"cube_{skin_id}_{i}.png")


def draw_ship_master(w=160, h=128):
    ov = raw_override("ship.png")
    if ov is not None:
        return ov.resize((w, h), Image.Resampling.LANCZOS)

    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Rear thruster flame (warm cyan-orange tip)
    d.polygon([(14, 62), (38, 50), (38, 76)], fill=(255, 190, 20, 240))
    d.polygon([(22, 63), (38, 56), (38, 70)], fill=(255, 250, 170, 255))

    # Rear nozzle
    d.rectangle([34, 48, 52, 78], fill=(15, 16, 22))
    d.rectangle([38, 52, 50, 74], fill=(95, 108, 128))

    # Top cockpit dome (cyan glass with black outline)
    d.ellipse([60, 24, 114, 72], fill=(12, 12, 18))
    d.ellipse([66, 30, 108, 66], fill=(0, 238, 255))
    d.ellipse([74, 34, 96, 48], fill=(195, 255, 255, 220))

    # Upper tail fin
    d.polygon([(42, 46), (52, 24), (74, 48)], fill=(12, 12, 18))
    d.polygon([(48, 46), (54, 32), (68, 48)], fill=(255, 154, 0))

    # Main hull wing (glossy yellow-orange iconic GD ship)
    hull_out = [(38, 54), (108, 44), (148, 64), (118, 86), (48, 88), (36, 74)]
    hull_in = [(44, 58), (106, 50), (138, 64), (114, 80), (52, 82), (42, 72)]
    d.polygon(hull_out, fill=(12, 12, 18))
    d.polygon(hull_in, fill=(255, 212, 22))
    # Lower shaded hull stripe
    d.polygon([(44, 68), (134, 66), (114, 80), (52, 82)], fill=(242, 130, 0))
    # Hull highlight line
    d.line([(50, 58), (106, 52), (128, 61)], fill=(255, 252, 180), width=4)

    # Bottom landing skid
    d.rounded_rectangle([54, 80, 108, 98], radius=7, fill=(12, 12, 18))
    d.rounded_rectangle([60, 84, 102, 93], radius=4, fill=(0, 232, 255))

    return img


def generate_ship():
    master = draw_ship_master(160, 128)
    angles = [24, 12, 0, -12, -24]  # PIL CCW: +24 tilts nose up, -24 tilts nose down
    for idx, deg in enumerate(angles):
        rot = master.rotate(deg, resample=Image.Resampling.BICUBIC, expand=False)
        final = rot.resize((40, 32), Image.Resampling.LANCZOS)
        save_opt(final, f"ship_{idx}.png")


def draw_spike(out_w, out_h, aspect_hi=4, short=False):
    ov = raw_override("spike.png")
    if ov is not None and not short:
        return ov.resize((out_w, out_h), Image.Resampling.LANCZOS)

    w, h = out_w * aspect_hi, out_h * aspect_hi
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    # Triangle gradient fill (black -> deep cobalt blue bottom)
    grad = make_vgrad(w, h, (8, 12, 28), (18, 56, 152))

    # Crisp triangle mask (outer white border + inner dark-blue gradient)
    mask_outer = Image.new("L", (w, h), 0)
    mo = ImageDraw.Draw(mask_outer)
    pad = int(aspect_hi * 0.5)
    apex = (w // 2, pad)
    bl = (pad, h - pad)
    br = (w - pad, h - pad)
    mo.polygon([apex, bl, br], fill=255)

    # White outline polygon
    d = ImageDraw.Draw(img)
    d.polygon([apex, bl, br], fill=(255, 255, 255, 255))

    # Inner dark-blue spike triangle inset sharply
    inset_x = max(5, int(w * 0.105))
    inset_top = max(8, int(h * (0.24 if short else 0.19)))
    inset_bot = max(5, int(h * (0.14 if short else 0.08)))
    mask_in = Image.new("L", (w, h), 0)
    mi = ImageDraw.Draw(mask_in)
    mi.polygon([(w // 2, inset_top), (inset_x, h - inset_bot), (w - inset_x, h - inset_bot)], fill=255)
    img.paste(grad, (0, 0), mask_in)

    # Subtle glossy inner ridge (gives classic GD razor sheen)
    d = ImageDraw.Draw(img)
    d.line([(w // 2, inset_top + 4), (w // 2 + int(w * 0.06), h - inset_bot - 4)],
           fill=(80, 145, 255, 110), width=max(2, aspect_hi))

    return img.resize((out_w, out_h), Image.Resampling.LANCZOS)


def generate_spikes():
    # Full spike 24x24 (0=up, 1=down, 2=right, 3=left)
    sp_full = draw_spike(24, 24, 4, short=False)
    save_opt(sp_full, "spike_full_0.png")
    save_opt(sp_full.transpose(Image.Transpose.FLIP_TOP_BOTTOM), "spike_full_1.png")
    save_opt(sp_full.rotate(-90, expand=False), "spike_full_2.png")
    save_opt(sp_full.rotate(90, expand=False), "spike_full_3.png")

    # Short wide spike 24x12 (0=up, 1=down)
    sp_short = draw_spike(24, 12, 4, short=True)
    save_opt(sp_short, "spike_short_0.png")
    save_opt(sp_short.transpose(Image.Transpose.FLIP_TOP_BOTTOM), "spike_short_1.png")

    # Mini spike 16x16 (0=up, 1=down)
    sp_mini = draw_spike(16, 16, 4, short=False)
    save_opt(sp_mini, "spike_mini_0.png")
    save_opt(sp_mini.transpose(Image.Transpose.FLIP_TOP_BOTTOM), "spike_mini_1.png")


def draw_portal(w, h, outer_rgb, inner_rgb, core_rgb):
    sw, sh = w * 4, h * 4
    img = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Outer dark outline ring
    d.ellipse([6, 6, sw - 7, sh - 7], fill=(10, 10, 18, 255))
    # Bright neon ring
    d.ellipse([14, 14, sw - 15, sh - 15], fill=outer_rgb + (255,))
    # Mid ring glow
    d.ellipse([26, 26, sw - 27, sh - 27], fill=inner_rgb + (255,))
    # White energy inner core
    d.ellipse([38, 42, sw - 39, sh - 43], fill=core_rgb + (255,))
    # Tiny dark void slit inside portal
    d.ellipse([48, 66, sw - 49, sh - 67], fill=(22, 12, 34, 210))
    # Top/bottom energy sparks
    d.ellipse([sw // 2 - 14, 16, sw // 2 + 14, 34], fill=(255, 255, 255, 215))
    d.ellipse([sw // 2 - 14, sh - 34, sw // 2 + 14, sh - 16], fill=(255, 255, 255, 215))
    # Side bevel chevrons
    d.ellipse([16, sh // 2 - 36, 30, sh // 2 + 36], fill=(255, 255, 255, 195))

    return img.resize((w, h), Image.Resampling.LANCZOS)


def generate_portals():
    # Ship portal: magenta/pink
    ps = draw_portal(28, 72, (215, 28, 255), (255, 118, 255), (255, 232, 255))
    save_opt(ps, "portal_ship_0.png")
    save_opt(ps.rotate(90, expand=True), "portal_ship_1.png")

    # Cube portal: vibrant green
    pc = draw_portal(28, 72, (28, 212, 38), (112, 255, 108), (232, 255, 232))
    save_opt(pc, "portal_cube_0.png")


def draw_coin(size=24, width_scale=1.0, empty=False):
    ov = raw_override("coin.png")
    if ov is not None and not empty and width_scale == 1.0:
        return ov.resize((size, size), Image.Resampling.LANCZOS)

    s = size * 4
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    cw = int((s - 8) * width_scale)
    x0 = (s - cw) // 2
    x1 = x0 + cw

    if empty:
        d.ellipse([x0, 4, x1, s - 5], fill=(16, 22, 48, 190), outline=(120, 145, 200, 190), width=6)
        d.ellipse([x0 + 14, 18, x1 - 14, s - 19], outline=(70, 90, 140, 150), width=4)
        return img.resize((size, size), Image.Resampling.LANCZOS)

    # Thick dark rim
    d.ellipse([x0, 4, x1, s - 5], fill=(42, 24, 0, 255))
    # Outer gold ring
    d.ellipse([x0 + 6, 10, x1 - 6, s - 11], fill=(255, 208, 0, 255))
    # Inner amber bevel
    d.ellipse([x0 + 14, 18, x1 - 14, s - 19], fill=(214, 128, 0, 255))
    # Center shiny gold face
    d.ellipse([x0 + 19, 23, x1 - 19, s - 24], fill=(255, 228, 56, 255))

    # Crisp 5-point star emblem in center
    cx, cy = s / 2, s / 2
    rx = cw * 0.24
    ry = (s - 12) * 0.24
    pts = []
    for k in range(10):
        ang = -math.pi / 2 + k * math.pi / 5
        r_f = 1.0 if k % 2 == 0 else 0.45
        pts.append((cx + math.cos(ang) * rx * r_f, cy + math.sin(ang) * ry * r_f))
    d.polygon(pts, fill=(140, 74, 0, 230))
    # White gleam arc top-left
    d.arc([x0 + 12, 16, x1 - 12, s - 17], start=205, end=275, fill=(255, 255, 220, 220), width=5)

    return img.resize((size, size), Image.Resampling.LANCZOS)


def generate_coins():
    save_opt(draw_coin(24, 1.0, False), "coin_0.png")
    save_opt(draw_coin(24, 0.72, False), "coin_1.png")
    save_opt(draw_coin(22, 1.0, False), "coin_slot_full.png")
    save_opt(draw_coin(22, 1.0, True), "coin_slot_empty.png")


def generate_menu_bg():
    """Rich classic GD royal-blue tiled grid backdrop for Menu / UI (432x514)."""
    w, h = 432, 514
    img = make_vgrad(w, h, (28, 86, 232), (10, 28, 126))
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # Big faint GD geometric square tiles (proper alpha compositing!)
    tile = 72
    for gy in range(0, 412, tile):
        for gx in range(0, w, tile):
            is_light = (gx // tile + gy // tile) % 2 == 0
            fill = (160, 210, 255, 22) if is_light else (0, 12, 48, 30)
            d.rectangle([gx + 2, gy + 2, gx + tile - 3, gy + tile - 3],
                        fill=fill,
                        outline=(110, 175, 255, 48), width=2)
            # Inner square motif
            d.rectangle([gx + 14, gy + 14, gx + tile - 15, gy + tile - 15],
                        outline=(135, 195, 255, 26), width=1)

    # Soft radial horizon glow above ground line
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for r in range(0, 64, 4):
        alpha = max(0, 42 - r // 2)
        gd.rectangle([0, 412 - r, w, 412], fill=(64, 196, 255, alpha // 4))
    ov = Image.alpha_composite(ov, glow)

    # Lower horizon ground silhouette
    d = ImageDraw.Draw(ov)
    d.rectangle([0, 412, w, h], fill=(7, 20, 92, 255))
    for gx in range(0, w, 54):
        d.rectangle([gx, 412, gx + 54, 466], outline=(42, 102, 228, 150), width=2)
        d.rectangle([gx + 8, 420, gx + 46, 458], fill=(12, 36, 138, 255), outline=(64, 140, 255, 110), width=1)
        d.rectangle([gx, 466, gx + 54, h], outline=(38, 86, 198, 120), width=2)
    # Bright white GD ground line
    d.line([(0, 412), (w, 412)], fill=(235, 248, 255, 255), width=3)

    img = Image.alpha_composite(img, ov)
    # Downscale to 216x257 8-bit RGBA (222 KB decoded RGBA vs 888 KB at 432x514)
    # so Redmi Watch 5/6 stays safely under its 390 KB image-decode ceiling.
    small = img.resize((216, 257), Image.Resampling.LANCZOS).convert("RGBA")
    save_opt(small, "menu_bg.png")


def generate_logo():
    ov = raw_override("logo.png")
    if ov is not None:
        save_opt(ov.resize((360, 72), Image.Resampling.LANCZOS), "logo.png")
        return

    w, h = 720, 144
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Load bold system font if available
    font = None
    for fp in [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]:
        if os.path.isfile(fp):
            font = ImageFont.truetype(fp, 86)
            break
    if font is None:
        font = ImageFont.load_default()

    text = "WATCH DASH"
    bbox = d.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx = (w - tw) // 2
    ty = (h - th) // 2 - bbox[1] - 4

    # Thick drop shadow
    d.text((tx + 4, ty + 8), text, font=font, fill=(6, 12, 32, 230), stroke_width=14, stroke_fill=(6, 12, 32, 230))
    # Main stroke outline
    d.text((tx, ty), text, font=font, fill=(255, 210, 0, 255), stroke_width=10, stroke_fill=(16, 16, 22, 255))

    # Gradient fill clipped to letters
    mask = Image.new("L", (w, h), 0)
    md = ImageDraw.Draw(mask)
    md.text((tx, ty), text, font=font, fill=255)
    grad = make_vgrad(w, h, (255, 248, 92), (255, 134, 0))
    img.paste(grad, (0, 0), mask)

    # Subtle glossy upper sheen band composited properly over letters
    sheen_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    smask = Image.new("L", (w, h), 0)
    smd = ImageDraw.Draw(smask)
    smd.text((tx, ty), text, font=font, fill=72)
    smd.rectangle([0, int(h * 0.48), w, h], fill=0)
    white_img = Image.new("RGBA", (w, h), (255, 255, 255, 255))
    sheen_layer.paste(white_img, (0, 0), smask)
    img = Image.alpha_composite(img, sheen_layer)

    # Decorative cyan accent underline bar
    accent_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ad = ImageDraw.Draw(accent_layer)
    ad.line([(tx + 8, h - 16), (tx + tw - 8, h - 16)], fill=(0, 242, 255, 235), width=6)
    img = Image.alpha_composite(img, accent_layer)

    save_opt(img.resize((360, 72), Image.Resampling.LANCZOS), "logo.png")


def generate_icon():
    ov = raw_override("icon.png")
    if ov is not None:
        save_opt(ov.resize((192, 192), Image.Resampling.LANCZOS).convert("RGBA"), "icon.png")
        return

    s = 192
    img = make_vgrad(s, s, (28, 108, 255), (10, 26, 128))
    d = ImageDraw.Draw(img)

    # Subtle diagonal grid lines
    ov_l = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov_l)
    for i in range(-s, s * 2, 48):
        od.line([(i, 0), (i + s, s)], fill=(90, 165, 255, 50), width=3)
    od.rounded_rectangle([4, 4, s - 5, s - 5], radius=34, outline=(0, 230, 255, 215), width=6)
    img = Image.alpha_composite(img, ov_l)

    # Heroic tilted classic cube in center
    cube = draw_cube_master("classic", 116)
    cube_rot = cube.rotate(10, resample=Image.Resampling.BICUBIC, expand=True)
    px = (s - cube_rot.width) // 2
    py = (s - cube_rot.height) // 2 - 4
    img.paste(cube_rot, (px, py), cube_rot)

    # Apply rounded-square alpha mask and keep 8-bit RGBA (colorType=6)
    mask = Image.new("L", (s, s), 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle([0, 0, s - 1, s - 1], radius=36, fill=255)
    img.putalpha(mask)

    save_opt(img.convert("RGBA"), "icon.png")


def main():
    generate_cubes()
    generate_ship()
    generate_spikes()
    generate_portals()
    generate_coins()
    generate_menu_bg()
    generate_logo()
    generate_icon()
    files = sorted(f for f in os.listdir(OUT) if f.endswith(".png"))
    total_bytes = sum(os.path.getsize(os.path.join(OUT, f)) for f in files)
    print(f"[generate-assets] Generated {len(files)} PNG files in src/common/img/ ({total_bytes / 1024:.1f} KB total)")


if __name__ == "__main__":
    main()
