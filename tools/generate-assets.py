#!/usr/bin/env python3
"""
Watch Dash v3.0 — Authentic Geometry Dash 1:1 Native Asset Generator (36 px / block)

Every sprite matches its EXACT runtime pixel dimensions (ZERO LVGL runtime scaling!):
  - icon.png (192x192 8-bit RGBA)
  - logo.png (360x88 authentic GD green-to-gold 3D beveled arcade logo!)
  - cube_<skin>_0..11.png (5 skins x 12 pre-rotated 52x52 PNGs, 36x36 cube inside)
  - skin_preview_<skin>.png (5 x 56x56 showcase icons)
  - ship_0..4.png (54x42 pitched rocket ship)
  - spike_full_<0|1>_<1..4>.png (36*c x 36), spike_full_2_1 / 3_1 (36x36)
  - spike_short_<0|1>_<1..4>.png (36*c x 18)
  - spike_mini_<0|1>_<1..4>.png (36*c x 24)
  - pit_<0|1>_<1..4>.png (36*c x 14 sharp white-outlined sawtooth teeth, 1:1 native!)
  - portal_ship_0.png (40x108), portal_ship_1.png (108x40), portal_cube_0.png (40x108)
  - coin_0.png, coin_1.png (34x34), coin_slot_full.png, coin_slot_empty.png (24x24)
  - ui_play_lg.png (64x64), ui_gear_lg.png (54x54), ui_back.png (28x28), ui_pause.png (22x22)
"""

import os
import math
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "src", "common", "img")
RAW = os.path.join(ROOT, "assets_raw")
os.makedirs(OUT, exist_ok=True)

CELL = 36  # 1 GD block = 36 px (SCALE = 1.2)

SKINS = {
    "classic": {"top": (255, 232, 24), "bot": (255, 134, 0), "accent": (0, 248, 255), "out": (10, 10, 14)},
    "neon":    {"top": (128, 255, 42), "bot": (16, 198, 12), "accent": (0, 244, 255), "out": (8, 20, 10)},
    "fire":    {"top": (255, 96, 30),  "bot": (214, 16, 36), "accent": (255, 236, 64), "out": (24, 6, 8)},
    "ice":     {"top": (84, 242, 255), "bot": (10, 118, 255),"accent": (255, 255, 255), "out": (8, 20, 48)},
    "void":    {"top": (222, 98, 255), "bot": (106, 18, 218),"accent": (255, 86, 218), "out": (18, 8, 34)},
}


def save_opt(img, filename):
    img.convert("RGBA").save(os.path.join(OUT, filename), format="PNG", optimize=True)


def raw_override(name):
    p = os.path.join(RAW, name)
    return Image.open(p).convert("RGBA") if os.path.isfile(p) else None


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
    ov = raw_override(f"cube_{skin_id}.png")
    if ov is not None:
        return ov.resize((size, size), Image.Resampling.LANCZOS)

    sk = SKINS[skin_id]
    s = size
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Outer thick black border
    d.rectangle([0, 0, s - 1, s - 1], fill=sk["out"])

    # Vibrant gradient body
    b1 = int(s * 0.09)
    bw = s - b1 * 2
    img.paste(make_vgrad(bw, bw, sk["top"], sk["bot"]), (b1, b1))

    # Glossy top highlight & bottom bevel shadow
    ov_l = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov_l)
    od.rectangle([b1, b1, s - b1 - 1, b1 + int(s * 0.11)], fill=(255, 255, 255, 92))
    od.rectangle([b1, s - b1 - int(s * 0.09), s - b1 - 1, s - b1 - 1], fill=(0, 0, 0, 62))
    ir = int(s * 0.16)
    od.rectangle([ir, ir, s - ir - 1, s - ir - 1], outline=(0, 0, 0, 72), width=max(2, int(s * 0.02)))
    img = Image.alpha_composite(img, ov_l)

    d = ImageDraw.Draw(img)
    ew = int(s * 0.22)
    eh = int(s * 0.22)
    ey = int(s * 0.24)
    ex1 = int(s * 0.20)
    ex2 = s - ex1 - ew
    ol = max(3, int(s * 0.042))
    for ex in (ex1, ex2):
        d.rectangle([ex - ol, ey - ol, ex + ew + ol, ey + eh + ol], fill=sk["out"])
        d.rectangle([ex, ey, ex + ew, ey + eh], fill=sk["accent"])
        d.rectangle([ex + 4, ey + 4, ex + int(ew * 0.36), ey + int(eh * 0.34)], fill=(255, 255, 255, 225))

    mx1 = int(s * 0.17)
    mx2 = s - mx1
    my1 = int(s * 0.60)
    my2 = int(s * 0.78)
    d.rectangle([mx1 - ol, my1 - ol, mx2 + ol, my2 + ol], fill=sk["out"])
    d.rectangle([mx1, my1, mx2, my2], fill=sk["accent"])
    ov_m = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    ImageDraw.Draw(ov_m).rectangle([mx1, my1, mx2, my1 + int((my2 - my1) * 0.35)], fill=(255, 255, 255, 125))
    img = Image.alpha_composite(img, ov_m)
    return img


def generate_cubes():
    # Exact 36x36 cube inside 52x52 canvas (36 * sqrt(2) = 50.91 <= 52!)
    canvas_hi = 208
    cube_hi = 144  # 36/52 * 208 = 144
    for skin_id in SKINS:
        master = draw_cube_master(skin_id, cube_hi)
        save_opt(master.resize((56, 56), Image.Resampling.LANCZOS), f"skin_preview_{skin_id}.png")
        for i in range(12):
            deg = -i * 30
            pad_img = Image.new("RGBA", (canvas_hi, canvas_hi), (0, 0, 0, 0))
            off = (canvas_hi - cube_hi) // 2
            pad_img.paste(master, (off, off))
            rot = pad_img.rotate(deg, resample=Image.Resampling.BICUBIC, expand=False)
            save_opt(rot.resize((52, 52), Image.Resampling.LANCZOS), f"cube_{skin_id}_{i}.png")


def draw_ship_master(w=216, h=168):
    ov = raw_override("ship.png")
    if ov is not None:
        return ov.resize((w, h), Image.Resampling.LANCZOS)

    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Bright animated-style jet flame
    d.polygon([(14, 84), (52, 64), (52, 104)], fill=(255, 170, 12, 245))
    d.polygon([(26, 84), (52, 72), (52, 96)], fill=(255, 250, 165, 255))
    # Rear exhaust nozzle
    d.rectangle([48, 64, 72, 104], fill=(12, 12, 18))
    d.rectangle([54, 70, 68, 98], fill=(104, 120, 146))
    # Glowing cyan cockpit dome
    d.ellipse([82, 32, 152, 96], fill=(10, 10, 16))
    d.ellipse([90, 40, 144, 88], fill=(0, 244, 255))
    d.ellipse([102, 46, 128, 64], fill=(210, 255, 255, 235))
    # Tail fin
    d.polygon([(56, 62), (72, 30), (102, 64)], fill=(10, 10, 16))
    d.polygon([(64, 62), (74, 40), (94, 64)], fill=(255, 148, 0))
    # Main glossy yellow-orange wing hull
    hull_out = [(52, 72), (144, 58), (202, 84), (160, 114), (64, 116), (48, 98)]
    hull_in = [(60, 78), (142, 66), (188, 84), (154, 106), (70, 108), (56, 94)]
    d.polygon(hull_out, fill=(10, 10, 16))
    d.polygon(hull_in, fill=(255, 224, 24))
    d.polygon([(60, 91), (184, 88), (154, 106), (70, 108)], fill=(246, 126, 0))
    d.line([(68, 78), (142, 69), (174, 81)], fill=(255, 254, 198), width=5)
    # Bottom cyan landing skid
    d.rounded_rectangle([74, 106, 146, 130], radius=9, fill=(10, 10, 16))
    d.rounded_rectangle([82, 112, 138, 124], radius=5, fill=(0, 238, 255))
    return img


def generate_ship():
    master = draw_ship_master(216, 168)
    for idx, deg in enumerate([24, 12, 0, -12, -24]):
        rot = master.rotate(deg, resample=Image.Resampling.BICUBIC, expand=False)
        save_opt(rot.resize((54, 42), Image.Resampling.LANCZOS), f"ship_{idx}.png")


def draw_spike(out_w, out_h, aspect_hi=4, short=False):
    ov = raw_override("spike.png")
    if ov is not None and not short:
        return ov.resize((out_w, out_h), Image.Resampling.LANCZOS)

    w, h = out_w * aspect_hi, out_h * aspect_hi
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    grad = make_vgrad(w, h, (6, 8, 22), (24, 82, 220))
    pad = int(aspect_hi * 0.5)
    d = ImageDraw.Draw(img)
    d.polygon([(w // 2, pad), (pad, h - pad), (w - pad, h - pad)], fill=(255, 255, 255, 255))

    ix = max(6, int(w * 0.11))
    it = max(9, int(h * (0.24 if short else 0.175)))
    ib = max(6, int(h * (0.14 if short else 0.08)))
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).polygon([(w // 2, it), (ix, h - ib), (w - ix, h - ib)], fill=255)
    img.paste(grad, (0, 0), mask)

    # Sharp glossy center edge highlight
    ov_r = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(ov_r).line(
        [(w // 2, it + 4), (w // 2 + int(w * 0.05), h - ib - 4)],
        fill=(130, 200, 255, 145), width=max(2, aspect_hi)
    )
    return Image.alpha_composite(img, ov_r).resize((out_w, out_h), Image.Resampling.LANCZOS)


def make_cluster(single, cell_w, cell_h, count):
    strip = Image.new("RGBA", (cell_w * count, cell_h), (0, 0, 0, 0))
    ox = (cell_w - single.width) // 2
    oy = (cell_h - single.height) // 2
    for i in range(count):
        strip.paste(single, (i * cell_w + ox, oy), single)
    return strip


def generate_spikes():
    sp_full = draw_spike(CELL, CELL, 4, short=False)
    sp_full_dn = sp_full.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    for c in range(1, 5):
        save_opt(make_cluster(sp_full, CELL, CELL, c), f"spike_full_0_{c}.png")
        save_opt(make_cluster(sp_full_dn, CELL, CELL, c), f"spike_full_1_{c}.png")
    save_opt(sp_full.rotate(-90, expand=False), "spike_full_2_1.png")
    save_opt(sp_full.rotate(90, expand=False), "spike_full_3_1.png")

    sp_short = draw_spike(CELL, 18, 4, short=True)
    sp_short_dn = sp_short.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    for c in range(1, 5):
        save_opt(make_cluster(sp_short, CELL, 18, c), f"spike_short_0_{c}.png")
        save_opt(make_cluster(sp_short_dn, CELL, 18, c), f"spike_short_1_{c}.png")

    sp_mini = draw_spike(24, 24, 4, short=False)
    sp_mini_dn = sp_mini.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    for c in range(1, 5):
        save_opt(make_cluster(sp_mini, CELL, 24, c), f"spike_mini_0_{c}.png")
        save_opt(make_cluster(sp_mini_dn, CELL, 24, c), f"spike_mini_1_{c}.png")

    # 1:1 native sawtooth pit strips for 1, 2, 3, 4 cells (ZERO runtime stretching!)
    tw1, th = CELL * 4, 14 * 4
    tooth = Image.new("RGBA", (tw1, th), (0, 0, 0, 0))
    pd = ImageDraw.Draw(tooth)
    teeth = 3
    step = tw1 // teeth
    for i in range(teeth):
        x0 = i * step
        pd.polygon([(x0, th - 1), (x0 + step // 2, 2), (x0 + step - 1, th - 1)], fill=(255, 255, 255, 255))
        pd.polygon([(x0 + 7, th - 1), (x0 + step // 2, 13), (x0 + step - 8, th - 1)], fill=(10, 18, 52, 255))
    tooth_up = tooth.resize((CELL, 14), Image.Resampling.LANCZOS)
    tooth_dn = tooth_up.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    for c in (1, 2, 3, 4):
        save_opt(make_cluster(tooth_up, CELL, 14, c), f"pit_0_{c}.png")
        save_opt(make_cluster(tooth_dn, CELL, 14, c), f"pit_1_{c}.png")


def draw_portal(w, h, outer_rgb, inner_rgb, core_rgb):
    sw, sh = w * 4, h * 4
    img = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([6, 6, sw - 7, sh - 7], fill=(10, 10, 18, 255))
    d.ellipse([18, 18, sw - 19, sh - 19], fill=outer_rgb + (255,))
    d.ellipse([34, 34, sw - 35, sh - 35], fill=inner_rgb + (255,))
    d.ellipse([52, 56, sw - 53, sh - 57], fill=core_rgb + (255,))
    d.ellipse([66, 86, sw - 67, sh - 87], fill=(20, 10, 32, 215))
    d.ellipse([sw // 2 - 18, 20, sw // 2 + 18, 42], fill=(255, 255, 255, 225))
    d.ellipse([sw // 2 - 18, sh - 42, sw // 2 + 18, sh - 20], fill=(255, 255, 255, 225))
    return img.resize((w, h), Image.Resampling.LANCZOS)


def generate_portals():
    ps = draw_portal(40, 108, (224, 24, 255), (255, 118, 255), (255, 236, 255))
    save_opt(ps, "portal_ship_0.png")
    save_opt(ps.rotate(90, expand=True), "portal_ship_1.png")
    save_opt(draw_portal(40, 108, (24, 220, 38), (118, 255, 108), (235, 255, 235)), "portal_cube_0.png")


def draw_coin(size=34, width_scale=1.0, empty=False):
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
        d.ellipse([x0, 4, x1, s - 5], fill=(16, 22, 48, 210), outline=(140, 175, 230, 210), width=7)
        d.ellipse([x0 + 16, 20, x1 - 16, s - 21], outline=(78, 102, 160, 160), width=5)
        return img.resize((size, size), Image.Resampling.LANCZOS)

    d.ellipse([x0, 4, x1, s - 5], fill=(42, 24, 0, 255))
    d.ellipse([x0 + 7, 11, x1 - 7, s - 12], fill=(255, 216, 0, 255))
    d.ellipse([x0 + 17, 21, x1 - 17, s - 22], fill=(218, 128, 0, 255))
    d.ellipse([x0 + 24, 28, x1 - 24, s - 29], fill=(255, 234, 64, 255))
    cx, cy = s / 2, s / 2
    rx, ry = cw * 0.25, (s - 14) * 0.25
    pts = []
    for k in range(10):
        ang = -math.pi / 2 + k * math.pi / 5
        rf = 1.0 if k % 2 == 0 else 0.45
        pts.append((cx + math.cos(ang) * rx * rf, cy + math.sin(ang) * ry * rf))
    d.polygon(pts, fill=(142, 72, 0, 240))
    d.arc([x0 + 14, 18, x1 - 14, s - 19], start=205, end=275, fill=(255, 255, 225, 230), width=6)
    return img.resize((size, size), Image.Resampling.LANCZOS)


def generate_coins():
    save_opt(draw_coin(34, 1.0, False), "coin_0.png")
    save_opt(draw_coin(34, 0.72, False), "coin_1.png")
    save_opt(draw_coin(24, 1.0, False), "coin_slot_full.png")
    save_opt(draw_coin(24, 1.0, True), "coin_slot_empty.png")


def generate_ui_icons():
    # Big glossy Play triangle (64x64) for iconic GD center Play button
    s = 256
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.polygon([(58, 30), (222, 128), (58, 226)], fill=(12, 24, 8, 255))
    d.polygon([(74, 52), (194, 128), (74, 204)], fill=(255, 236, 48, 255))
    d.polygon([(82, 66), (178, 128), (82, 190)], fill=(255, 255, 255, 255))
    ov = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    ImageDraw.Draw(ov).polygon([(82, 66), (178, 128), (82, 128)], fill=(255, 255, 210, 120))
    im = Image.alpha_composite(im, ov)
    save_opt(im.resize((64, 64), Image.Resampling.LANCZOS), "ui_play_lg.png")

    # Chunky GD metallic-gold Gear icon (54x54) for right Settings button
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    cx = cy = s // 2
    for i in range(8):
        tooth = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        td = ImageDraw.Draw(tooth)
        td.rounded_rectangle([cx - 24, 18, cx + 24, 86], radius=8, fill=(255, 228, 60, 255), outline=(14, 14, 18, 255), width=10)
        tooth = tooth.rotate(i * 45, resample=Image.Resampling.BICUBIC)
        im = Image.alpha_composite(im, tooth)
    d = ImageDraw.Draw(im)
    d.ellipse([48, 48, s - 48, s - 48], fill=(255, 228, 60, 255), outline=(14, 14, 18, 255), width=10)
    d.ellipse([86, 86, s - 86, s - 86], fill=(0, 168, 240, 255), outline=(14, 14, 18, 255), width=10)
    save_opt(im.resize((54, 54), Image.Resampling.LANCZOS), "ui_gear_lg.png")

    # Back chevron (28x28)
    s2 = 112
    im = Image.new("RGBA", (s2, s2), (0, 0, 0, 0))
    ImageDraw.Draw(im).line([(74, 20), (36, 56), (74, 92)], fill=(255, 255, 255, 255), width=16, joint="curve")
    save_opt(im.resize((28, 28), Image.Resampling.LANCZOS), "ui_back.png")

    # Pause bars (22x22)
    im = Image.new("RGBA", (s2, s2), (0, 0, 0, 0))
    pd = ImageDraw.Draw(im)
    pd.rounded_rectangle([22, 18, 46, 94], radius=8, fill=(255, 255, 255, 255))
    pd.rounded_rectangle([66, 18, 90, 94], radius=8, fill=(255, 255, 255, 255))
    save_opt(im.resize((22, 22), Image.Resampling.LANCZOS), "ui_pause.png")


def generate_logo():
    """Authentic Geometry Dash green-to-yellow chunky 3D extruded title logo (360x88)."""
    ov = raw_override("logo.png")
    if ov is not None:
        save_opt(ov.resize((360, 88), Image.Resampling.LANCZOS), "logo.png")
        return

    w, h = 720, 176
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    font = None
    for fp in [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]:
        if os.path.isfile(fp):
            font = ImageFont.truetype(fp, 92)
            break
    if font is None:
        font = ImageFont.load_default()

    # Two stacked punchy words like real GEOMETRY / DASH!
    text = "WATCH DASH"
    bbox = d.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx = (w - tw) // 2
    ty = (h - th) // 2 - bbox[1] - 6

    # 3D extruded black bevel shadow
    for off in range(14, 0, -2):
        d.text((tx + off // 2, ty + off), text, font=font, fill=(6, 12, 24, 255), stroke_width=14, stroke_fill=(6, 12, 24, 255))

    # Crisp dark outline
    d.text((tx, ty), text, font=font, fill=(140, 255, 0, 255), stroke_width=12, stroke_fill=(12, 16, 18, 255))

    # Iconic GD yellow-lime-green vertical gradient fill
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).text((tx, ty), text, font=font, fill=255)
    grad = make_vgrad(w, h, (255, 250, 56), (62, 224, 0))
    img.paste(grad, (0, 0), mask)

    # Bright glossy top sheen band
    sheen = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sm = Image.new("L", (w, h), 0)
    smd = ImageDraw.Draw(sm)
    smd.text((tx, ty), text, font=font, fill=105)
    smd.rectangle([0, int(h * 0.45), w, h], fill=0)
    sheen.paste(Image.new("RGBA", (w, h), (255, 255, 255, 255)), (0, 0), sm)
    img = Image.alpha_composite(img, sheen)

    save_opt(img.resize((360, 88), Image.Resampling.LANCZOS), "logo.png")


def generate_icon():
    ov = raw_override("icon.png")
    if ov is not None:
        save_opt(ov.resize((192, 192), Image.Resampling.LANCZOS), "icon.png")
        return

    s = 192
    img = make_vgrad(s, s, (0, 124, 255), (0, 52, 188))
    ov_l = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov_l)
    for i in range(-s, s * 2, 48):
        od.line([(i, 0), (i + s, s)], fill=(120, 200, 255, 55), width=4)
    od.rounded_rectangle([4, 4, s - 5, s - 5], radius=34, outline=(255, 232, 48, 235), width=7)
    img = Image.alpha_composite(img, ov_l)
    cube = draw_cube_master("classic", 118).rotate(10, resample=Image.Resampling.BICUBIC, expand=True)
    img.paste(cube, ((s - cube.width) // 2, (s - cube.height) // 2 - 4), cube)
    mask = Image.new("L", (s, s), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, s - 1, s - 1], radius=36, fill=255)
    img.putalpha(mask)
    save_opt(img, "icon.png")


def main():
    for fn in os.listdir(OUT):
        if fn.endswith(".png"):
            os.remove(os.path.join(OUT, fn))
    generate_cubes()
    generate_ship()
    generate_spikes()
    generate_portals()
    generate_coins()
    generate_ui_icons()
    generate_logo()
    generate_icon()
    files = sorted(f for f in os.listdir(OUT) if f.endswith(".png"))
    total_bytes = sum(os.path.getsize(os.path.join(OUT, f)) for f in files)
    print(f"[generate-assets] Generated {len(files)} 1:1 native RGBA PNG files ({total_bytes / 1024:.1f} KB total)")


if __name__ == "__main__":
    main()
