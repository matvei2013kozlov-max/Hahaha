#!/usr/bin/env python3
"""
Watch Dash v4.0 — Authentic Original Geometry Dash 1.0 Asset Generator (30 px / block, PNG8)

Built specifically for Redmi Watch 5 / 6 (Xiaomi Vela OS / LVGL):
  - icon.png stays strictly 192x192 8-bit RGBA (colorType=6) for watch installer safety.
  - ALL gameplay & UI sprites use 1:1 native pixel sizes + PNG8 indexed palette with crisp tRNS alpha
    (explicitly recommended by Xiaomi Vela business.md to boost framerate and reduce RAM cache pressure).
  - Authentic original GD Cube #1 (Lime #7DFF00 + Cyan #00FFFF), Gold Logo cube, Demon, Frost, Shadow.
  - Authentic GD 1.0 Stereo Madness spikes (deep black-to-cobalt gradient, crisp white rim),
    sawtooth pits (1, 2, 4, 8-cell wide native strips to halve widget count!),
    classic GD ship, glowing energy portals, gold secret coins, and beveled groundSquare_01 tile strip.
"""

import os
import re
import math
import json
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "src", "common", "img")
RAW = os.path.join(ROOT, "assets_raw")
os.makedirs(OUT, exist_ok=True)

CELL = 30  # 1 GD block = 30 px (SCALE = 1.0 — 1:1 GD world units, 31% fewer px than v3.0!)

# Skin IDs preserved for save compatibility; colors & styles modeled after classic GD icons!
SKINS = {
    # Authentic GD default Cube #1 (Stereo Madness starter: Lime Green + Cyan!)
    "classic": {"p1": (125, 255, 0),  "p2": (0, 255, 255),  "shade": (76, 188, 0),   "out": (0, 0, 0),   "style": "gd1"},
    # Authentic GD icon / logo Gold + Cyan
    "neon":    {"p1": (255, 224, 16), "p2": (0, 248, 255),  "shade": (224, 146, 0),  "out": (0, 0, 0),   "style": "gd1"},
    # GD Demon Crimson + Yellow
    "fire":    {"p1": (255, 42, 42),  "p2": (255, 232, 36), "shade": (176, 16, 28),  "out": (0, 0, 0),   "style": "gd2"},
    # GD Frost White + Cyan
    "ice":     {"p1": (244, 252, 255),"p2": (0, 208, 255),  "shade": (176, 214, 240),"out": (0, 0, 0),   "style": "gd1"},
    # GD Shadow Violet + Pink
    "void":    {"p1": (156, 44, 255), "p2": (255, 76, 220), "shade": (92, 16, 176),  "out": (0, 0, 0),   "style": "gd2"},
}


def save_png8(img, filename, max_colors=64):
    """Save strict 8-bit RGBA (colorType=6) — matches proven working v1.0.1/v2.0.0/v3.0.0 RW5 format.
    (PNG8 ct=3 with short PLTE/tRNS caused a freeze/reboot on Redmi Watch 5 in v4.0.0.)"""
    save_rgba(img, filename)


def save_rgba(img, filename):
    """Save strict 8-bit RGBA (colorType=6) — required for watch app launcher icon.png."""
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


def draw_cube_master(skin_id, size=120):
    """Authentic original Geometry Dash Cube #1 (square outer rim, iconic square eyes, wide grin bar)."""
    ov = raw_override(f"cube_{skin_id}.png")
    if ov is not None:
        return ov.resize((size, size), Image.Resampling.LANCZOS)

    sk = SKINS[skin_id]
    s = size
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Thick crisp GD outer black outline
    d.rectangle([0, 0, s - 1, s - 1], fill=sk["out"] + (255,))

    # Primary color body (flat authentic GD 1.0 look with subtle top/bottom shading)
    b = max(4, int(s * 0.085))
    d.rectangle([b, b, s - b - 1, s - b - 1], fill=sk["p1"] + (255,))

    # Crisp bottom bevel strip (gives subtle depth matching GD 1.0 Cube #1)
    d.rectangle([b, s - b - int(s * 0.10), s - b - 1, s - b - 1], fill=sk["shade"] + (255,))
    # Bright crisp top edge highlight
    ov_l = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov_l)
    od.rectangle([b, b, s - b - 1, b + int(s * 0.075)], fill=(255, 255, 255, 110))
    img = Image.alpha_composite(img, ov_l)

    d = ImageDraw.Draw(img)
    ol = max(3, int(s * 0.055))

    if sk["style"] == "gd1":
        # Authentic GD Cube #1: two crisp cyan square eyes + iconic wide horizontal grin bar
        ew = int(s * 0.18)
        eh = int(s * 0.18)
        ey = int(s * 0.25)
        ex1 = int(s * 0.22)
        ex2 = s - ex1 - ew
        for ex in (ex1, ex2):
            d.rectangle([ex - ol, ey - ol, ex + ew + ol - 1, ey + eh + ol - 1], fill=(0, 0, 0, 255))
            d.rectangle([ex, ey, ex + ew - 1, ey + eh - 1], fill=sk["p2"] + (255,))

        mx1 = int(s * 0.18)
        mx2 = s - mx1 - 1
        my1 = int(s * 0.62)
        my2 = int(s * 0.77)
        d.rectangle([mx1 - ol, my1 - ol, mx2 + ol, my2 + ol], fill=(0, 0, 0, 255))
        d.rectangle([mx1, my1, mx2, my2], fill=sk["p2"] + (255,))
    else:
        # Authentic GD alternate angular cube (angry slanted brows + crisp square core)
        ey = int(s * 0.24)
        ew = int(s * 0.20)
        eh = int(s * 0.18)
        ex1 = int(s * 0.19)
        ex2 = s - ex1 - ew
        for ex in (ex1, ex2):
            d.rectangle([ex - ol, ey - ol, ex + ew + ol - 1, ey + eh + ol - 1], fill=(0, 0, 0, 255))
            d.rectangle([ex, ey, ex + ew - 1, ey + eh - 1], fill=sk["p2"] + (255,))
        # Center diamond/stepped grin
        mx1 = int(s * 0.20)
        mx2 = s - mx1 - 1
        my1 = int(s * 0.60)
        my2 = int(s * 0.76)
        d.rectangle([mx1 - ol, my1 - ol, mx2 + ol, my2 + ol], fill=(0, 0, 0, 255))
        d.rectangle([mx1, my1, mx2, my2], fill=sk["p2"] + (255,))
        d.rectangle([s // 2 - int(s * 0.08), my1 - ol, s // 2 + int(s * 0.08), my1 + int(s * 0.03)], fill=(0, 0, 0, 255))

    return img


def generate_cubes():
    # Exact 30x30 cube inside 44x44 canvas (30 * sqrt(2) = 42.43 <= 44!)
    # 8 pre-rotated frames (45° step) stay warm inside LVGL's image cache!
    canvas_hi = 176
    cube_hi = 120  # 30/44 * 176 = 120
    for skin_id in SKINS:
        master = draw_cube_master(skin_id, cube_hi)
        save_png8(master.resize((52, 52), Image.Resampling.LANCZOS), f"skin_preview_{skin_id}.png", 64)
        for i in range(8):
            deg = -i * 45
            pad_img = Image.new("RGBA", (canvas_hi, canvas_hi), (0, 0, 0, 0))
            off = (canvas_hi - cube_hi) // 2
            pad_img.paste(master, (off, off))
            rot = pad_img.rotate(deg, resample=Image.Resampling.BICUBIC, expand=False)
            save_png8(rot.resize((44, 44), Image.Resampling.LANCZOS), f"cube_{skin_id}_{i}.png", 64)


def draw_ship_master(w=184, h=144):
    """Authentic GD classic ship_01 (Lime primary + Cyan cockpit/skid, black outline)."""
    ov = raw_override("ship.png")
    if ov is not None:
        return ov.resize((w, h), Image.Resampling.LANCZOS)

    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Bright jet exhaust flame
    d.polygon([(10, 72), (44, 54), (44, 90)], fill=(255, 160, 0, 255))
    d.polygon([(22, 72), (44, 62), (44, 82)], fill=(255, 248, 120, 255))
    # Rear booster nozzle
    d.rectangle([40, 56, 62, 88], fill=(0, 0, 0, 255))
    d.rectangle([46, 62, 58, 82], fill=(104, 120, 144, 255))
    # Cyan cockpit dome
    d.ellipse([68, 24, 130, 82], fill=(0, 0, 0, 255))
    d.ellipse([76, 32, 122, 74], fill=(0, 252, 255, 255))
    d.ellipse([86, 38, 108, 52], fill=(225, 255, 255, 255))
    # Classic angular tail fin
    d.polygon([(48, 54), (62, 24), (88, 56)], fill=(0, 0, 0, 255))
    d.polygon([(56, 54), (64, 34), (80, 56)], fill=(125, 255, 0, 255))
    # Classic sleek hull (GD Lime primary with lower shading)
    hull_out = [(44, 60), (124, 48), (174, 72), (138, 98), (54, 100), (40, 84)]
    hull_in  = [(52, 66), (122, 56), (160, 72), (132, 90), (60, 92), (48, 80)]
    d.polygon(hull_out, fill=(0, 0, 0, 255))
    d.polygon(hull_in, fill=(125, 255, 0, 255))
    d.polygon([(52, 78), (156, 75), (132, 90), (60, 92)], fill=(70, 184, 0, 255))
    d.line([(60, 66), (122, 59), (148, 70)], fill=(235, 255, 195, 255), width=4)
    # Bottom cyan runner skid
    d.rounded_rectangle([62, 92, 124, 114], radius=7, fill=(0, 0, 0, 255))
    d.rounded_rectangle([69, 98, 117, 108], radius=4, fill=(0, 248, 255, 255))
    return img


def generate_ship():
    master = draw_ship_master(184, 144)
    for idx, deg in enumerate([24, 12, 0, -12, -24]):
        rot = master.rotate(deg, resample=Image.Resampling.BICUBIC, expand=False)
        save_png8(rot.resize((46, 36), Image.Resampling.LANCZOS), f"ship_{idx}.png", 64)


def draw_spike(out_w, out_h, aspect_hi=4, short=False):
    """Authentic original GD 1.0 Stereo Madness spike (pure black body -> deep blue edge + crisp white rim)."""
    ov = raw_override("spike.png")
    if ov is not None and not short:
        return ov.resize((out_w, out_h), Image.Resampling.LANCZOS)

    w, h = out_w * aspect_hi, out_h * aspect_hi
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    # Authentic GD 1.0 dark black core fading slightly into cool slate-blue at bottom
    grad = make_vgrad(w, h, (0, 0, 0), (14, 40, 112))
    pad = max(1, int(aspect_hi * 0.35))
    d = ImageDraw.Draw(img)
    d.polygon([(w // 2, pad), (pad, h - pad), (w - pad, h - pad)], fill=(255, 255, 255, 255))

    ix = max(6, int(w * 0.12))
    it = max(9, int(h * (0.26 if short else 0.19)))
    ib = max(5, int(h * (0.14 if short else 0.08)))
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).polygon([(w // 2, it), (ix, h - ib), (w - ix, h - ib)], fill=255)
    img.paste(grad, (0, 0), mask)

    # Crisp subtle vertical bevel sheen matching classic spike_01
    ov_r = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(ov_r).line(
        [(w // 2, it + 4), (w // 2 + int(w * 0.04), h - ib - 4)],
        fill=(140, 185, 255, 115), width=max(2, aspect_hi - 1)
    )
    return Image.alpha_composite(img, ov_r).resize((out_w, out_h), Image.Resampling.LANCZOS)


def make_cluster(single, cell_w, cell_h, count):
    strip = Image.new("RGBA", (cell_w * count, cell_h), (0, 0, 0, 0))
    ox = (cell_w - single.width) // 2
    oy = (cell_h - single.height) // 2
    for i in range(count):
        strip.paste(single, (i * cell_w + ox, oy), single)
    return strip


MAX_SPIKE_CLUSTER = 16  # matches tools/import-gmd.js: one wide sprite per spike row


def generate_spikes():
    full = draw_spike(CELL, CELL, 4, short=False)
    full_dn = full.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    short = draw_spike(CELL, 15, 4, short=True)
    short_dn = short.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    mini = draw_spike(20, 20, 4, short=False)
    mini_dn = mini.transpose(Image.Transpose.FLIP_TOP_BOTTOM)

    # All cluster widths 1..16 cells: long spike rows render as ONE image, not 2-4.
    for c in range(1, MAX_SPIKE_CLUSTER + 1):
        save_png8(make_cluster(full, CELL, CELL, c), f"spike_full_0_{c}.png", 48)
        save_png8(make_cluster(full_dn, CELL, CELL, c), f"spike_full_1_{c}.png", 48)
        save_png8(make_cluster(short, CELL, 15, c), f"spike_short_0_{c}.png", 48)
        save_png8(make_cluster(short_dn, CELL, 15, c), f"spike_short_1_{c}.png", 48)
        save_png8(make_cluster(mini, CELL, 20, c), f"spike_mini_0_{c}.png", 48)
        save_png8(make_cluster(mini_dn, CELL, 20, c), f"spike_mini_1_{c}.png", 48)
    save_png8(full.rotate(-90, expand=False), "spike_full_2_1.png", 48)
    save_png8(full.rotate(90, expand=False), "spike_full_3_1.png", 48)

    # 1:1 native sawtooth pit strips for 1, 2, 4, 8 cells (30/60/120/240 x 12 px)
    tw1, th = CELL * 4, 12 * 4
    tooth = Image.new("RGBA", (tw1, th), (0, 0, 0, 0))
    pd = ImageDraw.Draw(tooth)
    teeth = 3
    step = tw1 // teeth
    for i in range(teeth):
        x0 = i * step
        pd.polygon([(x0, th - 1), (x0 + step // 2, 2), (x0 + step - 1, th - 1)], fill=(255, 255, 255, 255))
        pd.polygon([(x0 + 6, th - 1), (x0 + step // 2, 12), (x0 + step - 7, th - 1)], fill=(4, 8, 26, 255))
    tooth_up = tooth.resize((CELL, 12), Image.Resampling.LANCZOS)
    tooth_dn = tooth_up.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    for c in (1, 2, 4, 8):
        save_png8(make_cluster(tooth_up, CELL, 12, c), f"pit_0_{c}.png", 32)
        save_png8(make_cluster(tooth_dn, CELL, 12, c), f"pit_1_{c}.png", 32)

    return {
        (0, 0): full, (0, 1): full_dn,
        (1, 0): short, (1, 1): short_dn,
        (2, 0): mini, (2, 1): mini_dn,
    }


def generate_spike_combos(glyphs):
    """Render pre-composited multi-spike combo sprites listed in src/common/levels.js.
    One wide sprite replaces several overlapping blended <image> nodes in dense sections.
    """
    levels_path = os.path.join(ROOT, "src", "common", "levels.js")
    if not os.path.isfile(levels_path):
        return 0
    text = open(levels_path, encoding="utf-8").read()
    m = re.search(r"export const SPIKE_COMBOS = (\{.*?\});", text)
    if not m:
        return 0
    combos = json.loads(m.group(1))
    count = 0
    for li, lvl_id in enumerate(["stereo_madness", "spike_practice"]):
        for ci, combo in enumerate(combos.get(lvl_id, [])):
            w, h = int(combo["w"]), int(combo["h"])
            img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            for g in combo["glyphs"]:
                gx, gy, kind, flip = int(g[0]), int(g[1]), int(g[2]), int(g[3])
                glyph = glyphs.get((kind, 1 if flip == 1 else 0))
                if glyph is None:
                    continue
                ox = (CELL - glyph.width) // 2 if kind == 2 else 0
                img.paste(glyph, (gx + ox, gy), glyph)
            save_png8(img, f"scombo_{li}_{ci}.png", 48)
            count += 1
    return count

    # 1:1 native sawtooth pit strips for 1, 2, 4, 8 cells (30/60/120/240 x 12 px)
    # Including 8-cell wide strips halves the active pit <image> count on long Stereo Madness pits!
    tw1, th = CELL * 4, 12 * 4
    tooth = Image.new("RGBA", (tw1, th), (0, 0, 0, 0))
    pd = ImageDraw.Draw(tooth)
    teeth = 3
    step = tw1 // teeth
    for i in range(teeth):
        x0 = i * step
        pd.polygon([(x0, th - 1), (x0 + step // 2, 2), (x0 + step - 1, th - 1)], fill=(255, 255, 255, 255))
        pd.polygon([(x0 + 6, th - 1), (x0 + step // 2, 12), (x0 + step - 7, th - 1)], fill=(4, 8, 26, 255))
    tooth_up = tooth.resize((CELL, 12), Image.Resampling.LANCZOS)
    tooth_dn = tooth_up.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    for c in (1, 2, 4, 8):
        save_png8(make_cluster(tooth_up, CELL, 12, c), f"pit_0_{c}.png", 32)
        save_png8(make_cluster(tooth_dn, CELL, 12, c), f"pit_1_{c}.png", 32)


def generate_ground_bevel():
    """Authentic GD groundSquare_01 tiled beveled square pattern (432x86 transparent PNG8).
    Static overlay over zone-colored ground <div>: auto-tints blue->purple->pink with 0ms/frame!"""
    w, h = 432, 86
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    tile = 72
    for row in range(2):
        for col in range(w // tile):
            x0 = col * tile + 4
            y0 = row * tile + 6
            x1 = x0 + tile - 8
            y1 = min(h - 2, y0 + tile - 10)
            if y1 <= y0:
                continue
            # Dark outer chamfered groove + subtle inner GD bevel
            d.rounded_rectangle([x0, y0, x1, y1], radius=6, fill=(0, 0, 0, 68), outline=(0, 0, 0, 110), width=2)
            if y1 - y0 > 18:
                d.rounded_rectangle([x0 + 8, y0 + 8, x1 - 8, y1 - 8], radius=4, fill=(0, 0, 0, 42))
                d.line([(x0 + 6, y0 + 4), (x1 - 6, y0 + 4)], fill=(255, 255, 255, 48), width=2)
    # Subtle bottom gradient vignette so floor feels grounded like real GD
    vig = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = vig.load()
    for y in range(h):
        a = int((y / max(1, h - 1)) * 105)
        for x in range(w):
            px[x, y] = (0, 0, 0, a)
    img = Image.alpha_composite(img, vig)
    save_png8(img, "ground_bevel.png", 32)


def draw_portal(w, h, outer_rgb, inner_rgb, core_rgb):
    sw, sh = w * 4, h * 4
    img = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([6, 6, sw - 7, sh - 7], fill=(0, 0, 0, 255))
    d.ellipse([16, 16, sw - 17, sh - 17], fill=outer_rgb + (255,))
    d.ellipse([30, 30, sw - 31, sh - 31], fill=inner_rgb + (255,))
    d.ellipse([44, 48, sw - 45, sh - 49], fill=core_rgb + (255,))
    d.ellipse([56, 72, sw - 57, sh - 73], fill=(16, 8, 28, 230))
    d.ellipse([sw // 2 - 15, 16, sw // 2 + 15, 36], fill=(255, 255, 255, 235))
    d.ellipse([sw // 2 - 15, sh - 36, sw // 2 + 15, sh - 16], fill=(255, 255, 255, 235))
    return img.resize((w, h), Image.Resampling.LANCZOS)


def generate_portals():
    ps = draw_portal(34, 90, (224, 24, 255), (255, 118, 255), (255, 238, 255))
    save_png8(ps, "portal_ship_0.png", 48)
    save_png8(ps.rotate(90, expand=True), "portal_ship_1.png", 48)
    save_png8(draw_portal(34, 90, (24, 224, 38), (118, 255, 108), (235, 255, 235)), "portal_cube_0.png", 48)


def draw_coin(size=28, width_scale=1.0, empty=False):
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
        d.ellipse([x0, 4, x1, s - 5], fill=(12, 18, 42, 220), outline=(140, 175, 230, 220), width=7)
        d.ellipse([x0 + 16, 20, x1 - 16, s - 21], outline=(78, 102, 160, 180), width=5)
        return img.resize((size, size), Image.Resampling.LANCZOS)

    d.ellipse([x0, 4, x1, s - 5], fill=(32, 18, 0, 255))
    d.ellipse([x0 + 7, 11, x1 - 7, s - 12], fill=(255, 218, 0, 255))
    d.ellipse([x0 + 15, 19, x1 - 15, s - 20], fill=(214, 122, 0, 255))
    d.ellipse([x0 + 22, 26, x1 - 22, s - 27], fill=(255, 236, 72, 255))
    cx, cy = s / 2, s / 2
    rx, ry = cw * 0.25, (s - 14) * 0.25
    pts = []
    for k in range(10):
        ang = -math.pi / 2 + k * math.pi / 5
        rf = 1.0 if k % 2 == 0 else 0.45
        pts.append((cx + math.cos(ang) * rx * rf, cy + math.sin(ang) * ry * rf))
    d.polygon(pts, fill=(138, 68, 0, 255))
    d.arc([x0 + 14, 18, x1 - 14, s - 19], start=205, end=275, fill=(255, 255, 225, 240), width=6)
    return img.resize((size, size), Image.Resampling.LANCZOS)


def generate_coins():
    save_png8(draw_coin(28, 1.0, False), "coin_0.png", 48)
    save_png8(draw_coin(28, 0.72, False), "coin_1.png", 48)
    save_png8(draw_coin(22, 1.0, False), "coin_slot_full.png", 48)
    save_png8(draw_coin(22, 1.0, True), "coin_slot_empty.png", 32)


def generate_ui_icons():
    s = 256
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.polygon([(58, 30), (222, 128), (58, 226)], fill=(10, 20, 8, 255))
    d.polygon([(74, 52), (194, 128), (74, 204)], fill=(255, 236, 48, 255))
    d.polygon([(82, 66), (178, 128), (82, 190)], fill=(255, 255, 255, 255))
    ov = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    ImageDraw.Draw(ov).polygon([(82, 66), (178, 128), (82, 128)], fill=(255, 255, 210, 120))
    im = Image.alpha_composite(im, ov)
    save_png8(im.resize((64, 64), Image.Resampling.LANCZOS), "ui_play_lg.png", 48)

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
    save_png8(im.resize((54, 54), Image.Resampling.LANCZOS), "ui_gear_lg.png", 48)

    s2 = 112
    im = Image.new("RGBA", (s2, s2), (0, 0, 0, 0))
    ImageDraw.Draw(im).line([(74, 20), (36, 56), (74, 92)], fill=(255, 255, 255, 255), width=16, joint="curve")
    save_png8(im.resize((28, 28), Image.Resampling.LANCZOS), "ui_back.png", 16)

    im = Image.new("RGBA", (s2, s2), (0, 0, 0, 0))
    pd = ImageDraw.Draw(im)
    pd.rounded_rectangle([22, 18, 46, 94], radius=8, fill=(255, 255, 255, 255))
    pd.rounded_rectangle([66, 18, 90, 94], radius=8, fill=(255, 255, 255, 255))
    save_png8(im.resize((22, 22), Image.Resampling.LANCZOS), "ui_pause.png", 16)


def generate_logo():
    ov = raw_override("logo.png")
    if ov is not None:
        save_png8(ov.resize((360, 88), Image.Resampling.LANCZOS), "logo.png", 64)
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

    text = "WATCH DASH"
    bbox = d.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx = (w - tw) // 2
    ty = (h - th) // 2 - bbox[1] - 6

    for off in range(14, 0, -2):
        d.text((tx + off // 2, ty + off), text, font=font, fill=(6, 12, 24, 255), stroke_width=14, stroke_fill=(6, 12, 24, 255))
    d.text((tx, ty), text, font=font, fill=(140, 255, 0, 255), stroke_width=12, stroke_fill=(12, 16, 18, 255))

    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).text((tx, ty), text, font=font, fill=255)
    grad = make_vgrad(w, h, (255, 250, 56), (62, 224, 0))
    img.paste(grad, (0, 0), mask)

    sheen = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sm = Image.new("L", (w, h), 0)
    smd = ImageDraw.Draw(sm)
    smd.text((tx, ty), text, font=font, fill=105)
    smd.rectangle([0, int(h * 0.45), w, h], fill=0)
    sheen.paste(Image.new("RGBA", (w, h), (255, 255, 255, 255)), (0, 0), sm)
    img = Image.alpha_composite(img, sheen)

    save_png8(img.resize((360, 88), Image.Resampling.LANCZOS), "logo.png", 64)


def generate_icon():
    """Launcher icon: authentic GD Cube #1 (Lime+Cyan) on vivid GD blue, strict 192x192 8-bit RGBA."""
    ov = raw_override("icon.png")
    if ov is not None:
        save_rgba(ov.resize((192, 192), Image.Resampling.LANCZOS), "icon.png")
        return

    s = 192
    img = make_vgrad(s, s, (0, 124, 255), (0, 52, 188))
    ov_l = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov_l)
    for i in range(-s, s * 2, 48):
        od.line([(i, 0), (i + s, s)], fill=(120, 200, 255, 55), width=4)
    od.rounded_rectangle([4, 4, s - 5, s - 5], radius=34, outline=(255, 232, 48, 235), width=7)
    img = Image.alpha_composite(img, ov_l)
    cube = draw_cube_master("classic", 114).rotate(10, resample=Image.Resampling.BICUBIC, expand=True)
    img.paste(cube, ((s - cube.width) // 2, (s - cube.height) // 2 - 2), cube)
    mask = Image.new("L", (s, s), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, s - 1, s - 1], radius=36, fill=255)
    img.putalpha(mask)
    save_rgba(img, "icon.png")


def main():
    for fn in os.listdir(OUT):
        if fn.endswith(".png"):
            os.remove(os.path.join(OUT, fn))
    generate_cubes()
    generate_ship()
    spike_glyphs = generate_spikes()
    combo_count = generate_spike_combos(spike_glyphs)
    generate_portals()
    generate_coins()
    generate_ui_icons()
    generate_logo()
    generate_icon()
    files = sorted(f for f in os.listdir(OUT) if f.endswith(".png"))
    total_bytes = sum(os.path.getsize(os.path.join(OUT, f)) for f in files)
    print(f"[generate-assets] Generated {len(files)} strict 8-bit RGBA PNG files ({combo_count} spike combo sprites, {total_bytes / 1024:.1f} KB total)")


if __name__ == "__main__":
    main()
