#!/usr/bin/env python3
"""
Watch Dash v2.0 — Asset Generator (Geometry Dash authentic style)

Generates crisp, 4x-supersampled, 8-bit RGBA PNG sprites in src/common/img/:
  - icon.png (192x192 8-bit RGBA app icon with rounded corners)
  - logo.png (320x64 glossy arcade "WATCH DASH" logo, 82 KB RGBA)
  - cube_<skin>_0..11.png (5 skins x 12 pre-rotated 34x34 PNGs, 30° step)
  - skin_preview_<skin>.png (5 x 48x48 crisp showcase icons)
  - ship_0..4.png (5 pitched angles: -24°, -12°, 0°, +12°, +24°, 40x32)
  - spike_full_<0|1>_<1..4>.png (clustered 1..4 wide! 3x fewer LVGL image widgets!)
  - spike_full_2_1.png, spike_full_3_1.png (sideways)
  - spike_short_<0|1>_<1..4>.png, spike_mini_<0|1>_<1..4>.png
  - pit_0.png, pit_1.png (96x12 crisp white-outlined sawtooth hazard strips)
  - portal_ship_0.png, portal_ship_1.png, portal_cube_0.png
  - coin_0.png, coin_1.png, coin_slot_empty.png, coin_slot_full.png
  - ui_play.png, ui_gear.png, ui_back.png, ui_pause.png (crisp vector-like PNG icons)

Removes obsolete blurry menu_bg.png (Main Menu uses sharp native <div> geometric tiles).
Supports optional overrides from assets_raw/.
"""

import os
import math
from PIL import Image, ImageDraw, ImageFont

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
    img.convert("RGBA").save(path, format="PNG", optimize=True)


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
    ov = raw_override(f"cube_{skin_id}.png")
    if ov is not None:
        return ov.resize((size, size), Image.Resampling.LANCZOS)

    sk = SKINS[skin_id]
    s = size
    pad = int(s * 0.03)
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    draw.rectangle([pad, pad, s - pad - 1, s - pad - 1], fill=sk["out"])

    b1 = int(s * 0.11)
    bw = s - b1 * 2
    img.paste(make_vgrad(bw, bw, sk["top"], sk["bot"]), (b1, b1))

    ov_l = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov_l)
    od.rectangle([b1, b1, s - b1 - 1, b1 + int(s * 0.10)], fill=(255, 255, 255, 82))
    od.rectangle([b1, s - b1 - int(s * 0.08), s - b1 - 1, s - b1 - 1], fill=(0, 0, 0, 60))
    ir = int(s * 0.18)
    od.rectangle([ir, ir, s - ir - 1, s - ir - 1], outline=(0, 0, 0, 88), width=max(2, int(s * 0.025)))
    img = Image.alpha_composite(img, ov_l)

    draw = ImageDraw.Draw(img)
    ew = int(s * 0.21)
    eh = int(s * 0.21)
    ey = int(s * 0.26)
    ex1 = int(s * 0.21)
    ex2 = s - ex1 - ew
    ol = max(3, int(s * 0.04))
    for ex in (ex1, ex2):
        draw.rectangle([ex - ol, ey - ol, ex + ew + ol, ey + eh + ol], fill=sk["out"])
        draw.rectangle([ex, ey, ex + ew, ey + eh], fill=sk["accent"])
        draw.rectangle([ex + 3, ey + 3, ex + int(ew * 0.36), ey + int(eh * 0.34)], fill=(255, 255, 255, 220))

    mx1 = int(s * 0.18)
    mx2 = s - mx1
    my1 = int(s * 0.61)
    my2 = int(s * 0.77)
    draw.rectangle([mx1 - ol, my1 - ol, mx2 + ol, my2 + ol], fill=sk["out"])
    draw.rectangle([mx1, my1, mx2, my2], fill=sk["accent"])
    ov_m = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    ImageDraw.Draw(ov_m).rectangle([mx1, my1, mx2, my1 + int((my2 - my1) * 0.35)], fill=(255, 255, 255, 115))
    img = Image.alpha_composite(img, ov_m)

    return img


def generate_cubes():
    canvas_hi = 136
    cube_hi = 96
    for skin_id in SKINS:
        master = draw_cube_master(skin_id, cube_hi)
        save_opt(master.resize((48, 48), Image.Resampling.LANCZOS), f"skin_preview_{skin_id}.png")
        for i in range(12):
            deg = -i * 30
            pad_img = Image.new("RGBA", (canvas_hi, canvas_hi), (0, 0, 0, 0))
            off = (canvas_hi - cube_hi) // 2
            pad_img.paste(master, (off, off))
            rot = pad_img.rotate(deg, resample=Image.Resampling.BICUBIC, expand=False)
            save_opt(rot.resize((34, 34), Image.Resampling.LANCZOS), f"cube_{skin_id}_{i}.png")


def draw_ship_master(w=160, h=128):
    ov = raw_override("ship.png")
    if ov is not None:
        return ov.resize((w, h), Image.Resampling.LANCZOS)

    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.polygon([(14, 62), (38, 50), (38, 76)], fill=(255, 190, 20, 240))
    d.polygon([(22, 63), (38, 56), (38, 70)], fill=(255, 250, 170, 255))
    d.rectangle([34, 48, 52, 78], fill=(15, 16, 22))
    d.rectangle([38, 52, 50, 74], fill=(95, 108, 128))
    d.ellipse([60, 24, 114, 72], fill=(12, 12, 18))
    d.ellipse([66, 30, 108, 66], fill=(0, 238, 255))
    d.ellipse([74, 34, 96, 48], fill=(195, 255, 255, 220))
    d.polygon([(42, 46), (52, 24), (74, 48)], fill=(12, 12, 18))
    d.polygon([(48, 46), (54, 32), (68, 48)], fill=(255, 154, 0))
    hull_out = [(38, 54), (108, 44), (148, 64), (118, 86), (48, 88), (36, 74)]
    hull_in = [(44, 58), (106, 50), (138, 64), (114, 80), (52, 82), (42, 72)]
    d.polygon(hull_out, fill=(12, 12, 18))
    d.polygon(hull_in, fill=(255, 212, 22))
    d.polygon([(44, 68), (134, 66), (114, 80), (52, 82)], fill=(242, 130, 0))
    d.line([(50, 58), (106, 52), (128, 61)], fill=(255, 252, 180), width=4)
    d.rounded_rectangle([54, 80, 108, 98], radius=7, fill=(12, 12, 18))
    d.rounded_rectangle([60, 84, 102, 93], radius=4, fill=(0, 232, 255))
    return img


def generate_ship():
    master = draw_ship_master(160, 128)
    for idx, deg in enumerate([24, 12, 0, -12, -24]):
        rot = master.rotate(deg, resample=Image.Resampling.BICUBIC, expand=False)
        save_opt(rot.resize((40, 32), Image.Resampling.LANCZOS), f"ship_{idx}.png")


def draw_spike(out_w, out_h, aspect_hi=4, short=False):
    ov = raw_override("spike.png")
    if ov is not None and not short:
        return ov.resize((out_w, out_h), Image.Resampling.LANCZOS)

    w, h = out_w * aspect_hi, out_h * aspect_hi
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    grad = make_vgrad(w, h, (8, 12, 28), (22, 68, 185))
    pad = int(aspect_hi * 0.5)
    apex = (w // 2, pad)
    bl = (pad, h - pad)
    br = (w - pad, h - pad)
    d = ImageDraw.Draw(img)
    d.polygon([apex, bl, br], fill=(255, 255, 255, 255))

    inset_x = max(5, int(w * 0.115))
    inset_top = max(8, int(h * (0.25 if short else 0.19)))
    inset_bot = max(5, int(h * (0.14 if short else 0.08)))
    mask_in = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask_in).polygon([(w // 2, inset_top), (inset_x, h - inset_bot), (w - inset_x, h - inset_bot)], fill=255)
    img.paste(grad, (0, 0), mask_in)

    ov_r = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(ov_r).line(
        [(w // 2, inset_top + 4), (w // 2 + int(w * 0.06), h - inset_bot - 4)],
        fill=(110, 185, 255, 130), width=max(2, aspect_hi)
    )
    img = Image.alpha_composite(img, ov_r)
    return img.resize((out_w, out_h), Image.Resampling.LANCZOS)


def make_cluster(single, cell_w, cell_h, count):
    strip = Image.new("RGBA", (cell_w * count, cell_h), (0, 0, 0, 0))
    ox = (cell_w - single.width) // 2
    oy = (cell_h - single.height) // 2
    for i in range(count):
        strip.paste(single, (i * cell_w + ox, oy), single)
    return strip


def generate_spikes():
    sp_full = draw_spike(24, 24, 4, short=False)
    sp_full_dn = sp_full.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    for c in range(1, 5):
        save_opt(make_cluster(sp_full, 24, 24, c), f"spike_full_0_{c}.png")
        save_opt(make_cluster(sp_full_dn, 24, 24, c), f"spike_full_1_{c}.png")
    save_opt(sp_full.rotate(-90, expand=False), "spike_full_2_1.png")
    save_opt(sp_full.rotate(90, expand=False), "spike_full_3_1.png")

    sp_short = draw_spike(24, 12, 4, short=True)
    sp_short_dn = sp_short.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    for c in range(1, 5):
        save_opt(make_cluster(sp_short, 24, 12, c), f"spike_short_0_{c}.png")
        save_opt(make_cluster(sp_short_dn, 24, 12, c), f"spike_short_1_{c}.png")

    sp_mini = draw_spike(16, 16, 4, short=False)
    sp_mini_dn = sp_mini.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    for c in range(1, 5):
        save_opt(make_cluster(sp_mini, 24, 16, c), f"spike_mini_0_{c}.png")
        save_opt(make_cluster(sp_mini_dn, 24, 16, c), f"spike_mini_1_{c}.png")

    # Crisp white-outlined dark sawtooth pit spikes (96x12, 8 sharp teeth per strip)
    tw, th = 96 * 4, 12 * 4
    pit = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    pd = ImageDraw.Draw(pit)
    teeth = 8
    step = tw // teeth
    for i in range(teeth):
        x0 = i * step
        pd.polygon([(x0, th - 1), (x0 + step // 2, 2), (x0 + step - 1, th - 1)], fill=(255, 255, 255, 255))
        pd.polygon([(x0 + 6, th - 1), (x0 + step // 2, 12), (x0 + step - 7, th - 1)], fill=(18, 28, 72, 255))
    pit_up = pit.resize((96, 12), Image.Resampling.LANCZOS)
    save_opt(pit_up, "pit_0.png")
    save_opt(pit_up.transpose(Image.Transpose.FLIP_TOP_BOTTOM), "pit_1.png")


def draw_portal(w, h, outer_rgb, inner_rgb, core_rgb):
    sw, sh = w * 4, h * 4
    img = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([6, 6, sw - 7, sh - 7], fill=(10, 10, 18, 255))
    d.ellipse([14, 14, sw - 15, sh - 15], fill=outer_rgb + (255,))
    d.ellipse([26, 26, sw - 27, sh - 27], fill=inner_rgb + (255,))
    d.ellipse([38, 42, sw - 39, sh - 43], fill=core_rgb + (255,))
    d.ellipse([48, 66, sw - 49, sh - 67], fill=(22, 12, 34, 210))
    d.ellipse([sw // 2 - 14, 16, sw // 2 + 14, 34], fill=(255, 255, 255, 215))
    d.ellipse([sw // 2 - 14, sh - 34, sw // 2 + 14, sh - 16], fill=(255, 255, 255, 215))
    return img.resize((w, h), Image.Resampling.LANCZOS)


def generate_portals():
    ps = draw_portal(28, 72, (215, 28, 255), (255, 118, 255), (255, 232, 255))
    save_opt(ps, "portal_ship_0.png")
    save_opt(ps.rotate(90, expand=True), "portal_ship_1.png")
    save_opt(draw_portal(28, 72, (28, 212, 38), (112, 255, 108), (232, 255, 232)), "portal_cube_0.png")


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

    d.ellipse([x0, 4, x1, s - 5], fill=(42, 24, 0, 255))
    d.ellipse([x0 + 6, 10, x1 - 6, s - 11], fill=(255, 208, 0, 255))
    d.ellipse([x0 + 14, 18, x1 - 14, s - 19], fill=(214, 128, 0, 255))
    d.ellipse([x0 + 19, 23, x1 - 19, s - 24], fill=(255, 228, 56, 255))
    cx, cy = s / 2, s / 2
    rx, ry = cw * 0.24, (s - 12) * 0.24
    pts = []
    for k in range(10):
        ang = -math.pi / 2 + k * math.pi / 5
        rf = 1.0 if k % 2 == 0 else 0.45
        pts.append((cx + math.cos(ang) * rx * rf, cy + math.sin(ang) * ry * rf))
    d.polygon(pts, fill=(140, 74, 0, 230))
    d.arc([x0 + 12, 16, x1 - 12, s - 17], start=205, end=275, fill=(255, 255, 220, 220), width=5)
    return img.resize((size, size), Image.Resampling.LANCZOS)


def generate_coins():
    save_opt(draw_coin(24, 1.0, False), "coin_0.png")
    save_opt(draw_coin(24, 0.72, False), "coin_1.png")
    save_opt(draw_coin(22, 1.0, False), "coin_slot_full.png")
    save_opt(draw_coin(22, 1.0, True), "coin_slot_empty.png")


def generate_ui_icons():
    # Play triangle (36x36)
    s = 144
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.polygon([(26, 16), (126, 72), (26, 128)], fill=(12, 34, 16, 240))
    d.polygon([(34, 28), (110, 72), (34, 116)], fill=(255, 255, 255, 255))
    save_opt(im.resize((36, 36), Image.Resampling.LANCZOS), "ui_play.png")

    # Crisp GD-style Gear icon (32x32, square teeth)
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    cx = cy = s // 2
    for i in range(8):
        tooth = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        td = ImageDraw.Draw(tooth)
        td.rounded_rectangle([cx - 14, 10, cx + 14, 48], radius=4, fill=(255, 222, 64, 255), outline=(18, 16, 10, 255), width=5)
        tooth = tooth.rotate(i * 45, resample=Image.Resampling.BICUBIC)
        im = Image.alpha_composite(im, tooth)
    d = ImageDraw.Draw(im)
    d.ellipse([26, 26, s - 26, s - 26], fill=(255, 222, 64, 255), outline=(18, 16, 10, 255), width=6)
    d.ellipse([48, 48, s - 48, s - 48], fill=(0, 143, 212, 255), outline=(18, 16, 10, 255), width=6)
    save_opt(im.resize((32, 32), Image.Resampling.LANCZOS), "ui_gear.png")

    # Back chevron (28x28)
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.line([(94, 26), (46, 72), (94, 118)], fill=(255, 255, 255, 255), width=20, joint="curve")
    save_opt(im.resize((28, 28), Image.Resampling.LANCZOS), "ui_back.png")

    # Pause bars (24x24)
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([28, 22, 60, 122], radius=10, fill=(255, 255, 255, 255))
    d.rounded_rectangle([84, 22, 116, 122], radius=10, fill=(255, 255, 255, 255))
    save_opt(im.resize((24, 24), Image.Resampling.LANCZOS), "ui_pause.png")


def generate_logo():
    ov = raw_override("logo.png")
    if ov is not None:
        save_opt(ov.resize((320, 64), Image.Resampling.LANCZOS), "logo.png")
        return

    w, h = 640, 128
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    font = None
    for fp in [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]:
        if os.path.isfile(fp):
            font = ImageFont.truetype(fp, 76)
            break
    if font is None:
        font = ImageFont.load_default()

    text = "WATCH DASH"
    bbox = d.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx = (w - tw) // 2
    ty = (h - th) // 2 - bbox[1] - 4

    d.text((tx + 4, ty + 7), text, font=font, fill=(6, 12, 32, 235), stroke_width=13, stroke_fill=(6, 12, 32, 235))
    d.text((tx, ty), text, font=font, fill=(255, 210, 0, 255), stroke_width=9, stroke_fill=(14, 14, 20, 255))

    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).text((tx, ty), text, font=font, fill=255)
    img.paste(make_vgrad(w, h, (255, 248, 92), (255, 134, 0)), (0, 0), mask)

    sheen = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sm = Image.new("L", (w, h), 0)
    smd = ImageDraw.Draw(sm)
    smd.text((tx, ty), text, font=font, fill=70)
    smd.rectangle([0, int(h * 0.48), w, h], fill=0)
    sheen.paste(Image.new("RGBA", (w, h), (255, 255, 255, 255)), (0, 0), sm)
    img = Image.alpha_composite(img, sheen)

    acc = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(acc).line([(tx + 8, h - 14), (tx + tw - 8, h - 14)], fill=(0, 242, 255, 240), width=5)
    img = Image.alpha_composite(img, acc)

    save_opt(img.resize((320, 64), Image.Resampling.LANCZOS), "logo.png")


def generate_icon():
    ov = raw_override("icon.png")
    if ov is not None:
        save_opt(ov.resize((192, 192), Image.Resampling.LANCZOS), "icon.png")
        return

    s = 192
    img = make_vgrad(s, s, (28, 108, 255), (10, 26, 128))
    ov_l = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov_l)
    for i in range(-s, s * 2, 48):
        od.line([(i, 0), (i + s, s)], fill=(90, 165, 255, 50), width=3)
    od.rounded_rectangle([4, 4, s - 5, s - 5], radius=34, outline=(0, 230, 255, 215), width=6)
    img = Image.alpha_composite(img, ov_l)

    cube = draw_cube_master("classic", 116).rotate(10, resample=Image.Resampling.BICUBIC, expand=True)
    img.paste(cube, ((s - cube.width) // 2, (s - cube.height) // 2 - 4), cube)

    mask = Image.new("L", (s, s), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, s - 1, s - 1], radius=36, fill=255)
    img.putalpha(mask)
    save_opt(img, "icon.png")


def main():
    # Remove old obsolete sprites (unclustered spikes / blurry menu_bg)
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
    print(f"[generate-assets] Generated {len(files)} RGBA PNG files ({total_bytes / 1024:.1f} KB total)")


if __name__ == "__main__":
    main()
