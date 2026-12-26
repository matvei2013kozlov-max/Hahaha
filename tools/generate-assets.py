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
import hashlib
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "src", "common", "img")
RAW = os.path.join(ROOT, "assets_raw")
# Bake-only sprites (spikes, pits, combos, portals) are never shipped in the RPK:
# the world tile baker composites them into tiles. They live in build/bake_tmp.
BAKE = os.path.join(ROOT, "build", "bake_tmp")
os.makedirs(OUT, exist_ok=True)
os.makedirs(BAKE, exist_ok=True)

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


def save_png8(img, filename, max_colors=64, out_dir=None):
    """Save strict 8-bit RGBA (colorType=6) — matches proven working v1.0.1/v2.0.0/v3.0.0 RW5 format.
    (PNG8 ct=3 with short PLTE/tRNS caused a freeze/reboot on Redmi Watch 5 in v4.0.0.)"""
    save_rgba(img, filename, out_dir)


def save_rgba(img, filename, out_dir=None):
    """Save strict 8-bit RGBA (colorType=6) — required for watch app launcher icon.png."""
    img.convert("RGBA").save(os.path.join(out_dir or OUT, filename), format="PNG", optimize=True)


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


def generate_spikes(out_dir=BAKE):
    full = draw_spike(CELL, CELL, 4, short=False)
    full_dn = full.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    short = draw_spike(CELL, 15, 4, short=True)
    short_dn = short.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    mini = draw_spike(20, 20, 4, short=False)
    mini_dn = mini.transpose(Image.Transpose.FLIP_TOP_BOTTOM)

    # All cluster widths 1..16 cells (bake sources only).
    for c in range(1, MAX_SPIKE_CLUSTER + 1):
        save_png8(make_cluster(full, CELL, CELL, c), f"spike_full_0_{c}.png", 48, out_dir)
        save_png8(make_cluster(full_dn, CELL, CELL, c), f"spike_full_1_{c}.png", 48, out_dir)
        save_png8(make_cluster(short, CELL, 15, c), f"spike_short_0_{c}.png", 48, out_dir)
        save_png8(make_cluster(short_dn, CELL, 15, c), f"spike_short_1_{c}.png", 48, out_dir)
        save_png8(make_cluster(mini, CELL, 20, c), f"spike_mini_0_{c}.png", 48, out_dir)
        save_png8(make_cluster(mini_dn, CELL, 20, c), f"spike_mini_1_{c}.png", 48, out_dir)
    save_png8(full.rotate(-90, expand=False), "spike_full_2_1.png", 48, out_dir)
    save_png8(full.rotate(90, expand=False), "spike_full_3_1.png", 48, out_dir)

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
    # Every width 1..32 cells: one long pit hazard = ONE sprite, never split into 4 pieces.
    for c in range(1, 33):
        save_png8(make_cluster(tooth_up, CELL, 12, c), f"pit_0_{c}.png", 32, out_dir)
        save_png8(make_cluster(tooth_dn, CELL, 12, c), f"pit_1_{c}.png", 32, out_dir)

    return {
        (0, 0): full, (0, 1): full_dn,
        (1, 0): short, (1, 1): short_dn,
        (2, 0): mini, (2, 1): mini_dn,
    }


def generate_spike_combos(glyphs, out_dir=BAKE):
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
            save_png8(img, f"scombo_{li}_{ci}.png", 48, out_dir)
            count += 1
    return count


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


def generate_portals(out_dir=BAKE):
    ps = draw_portal(34, 90, (224, 24, 255), (255, 118, 255), (255, 238, 255))
    save_png8(ps, "portal_ship_0.png", 48, out_dir)
    save_png8(ps.rotate(90, expand=True), "portal_ship_1.png", 48, out_dir)
    save_png8(draw_portal(34, 90, (24, 224, 38), (118, 255, 108), (235, 255, 235)), "portal_cube_0.png", 48, out_dir)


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

    # Pink GD-style back triangle with white rim (matches the watch GD look)
    s2 = 112
    im = Image.new("RGBA", (s2, s2), (0, 0, 0, 0))
    ImageDraw.Draw(im).polygon([(86, 10), (20, 56), (86, 102)], fill=(255, 255, 255, 255))
    ImageDraw.Draw(im).polygon([(78, 24), (36, 56), (78, 88)], fill=(255, 76, 172, 255))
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


def draw_diff_face(fill, angry=False):
    """GD-style difficulty face badge (44x44): black rim, colored face, eyes + smile."""
    s = 176
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([4, 4, s - 5, s - 5], fill=(8, 10, 18, 255))
    d.ellipse([18, 18, s - 19, s - 19], fill=fill + (255,))
    d.ellipse([54, 58, 74, 84], fill=(8, 10, 18, 255))
    d.ellipse([102, 58, 122, 84], fill=(8, 10, 18, 255))
    if angry:
        d.line([(46, 46), (80, 56)], fill=(8, 10, 18, 255), width=10)
        d.line([(96, 56), (130, 46)], fill=(8, 10, 18, 255), width=10)
        d.rectangle([56, 112, 120, 130], fill=(8, 10, 18, 255))
    else:
        d.arc([50, 86, 126, 146], start=20, end=160, fill=(8, 10, 18, 255), width=12)
    return im.resize((44, 44), Image.Resampling.LANCZOS)


def generate_difficulty_faces():
    save_png8(draw_diff_face((84, 200, 255), angry=False), "diff_easy.png", 32)
    save_png8(draw_diff_face((255, 214, 58), angry=True), "diff_normal.png", 32)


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


FLOOR_Y = 398
TILE_W = 150            # horizontal tile cell (5 GD cells)
TILE_MAX_AREA = 30000   # <= 120,000 B decoded RGBA per tile (keeps decode hitches + RAM small)
TILE_BAND_GAP = 24      # empty rows >= 24 split one cell into separate tiles (no baked sky waste)


def hex_to_rgb(h):
    return (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16))


def boost_bg(hex_color):
    if hex_color == "#283eff":
        return "#0066ff"
    if hex_color == "#0013c8":
        return "#0038b8"
    return hex_color


def _rect_clipped(draw, tw, th, x0, y0, x1, y1, color):
    ix0 = 0 if x0 < 0 else x0
    iy0 = 0 if y0 < 0 else y0
    ix1 = tw if x1 > tw else x1
    iy1 = th if y1 > th else y1
    if ix1 > ix0 and iy1 > iy0:
        draw.rectangle([ix0, iy0, ix1 - 1, iy1 - 1], fill=color)


def make_level_tiles(ops):
    """Split draw ops into tight opaque rectangles:
    - 150 px horizontal cells
    - vertical bands split at >= 24 px empty rows (no baked sky between far apart objects)
    - horizontal tightening inside the cell (tile width = op span)
    - tall bands split so every tile decodes to <= 120 KB RGBA
    Returns sorted list of (x0, y0, x1, y1)."""
    tiles = []
    if not ops:
        return tiles
    min_ti = min(o[0] for o in ops) // TILE_W
    max_ti = max(o[2] - 1 for o in ops) // TILE_W
    for ti in range(min_ti, max_ti + 1):
        tx0 = ti * TILE_W
        tx1 = tx0 + TILE_W
        tops = [o for o in ops if o[0] < tx1 and o[2] > tx0]
        if not tops:
            continue
        ymin = min(o[1] for o in tops)
        ymax = min(FLOOR_Y, max(o[3] for o in tops))
        rows = set()
        for o in tops:
            for y in range(o[1], min(o[3], FLOOR_Y)):
                rows.add(y)
        bands = []
        y = ymin
        while y < ymax:
            if y in rows:
                s = y
                e = y
                gap = 0
                yy = y
                while yy < ymax:
                    if yy in rows:
                        e = yy
                        gap = 0
                    else:
                        gap += 1
                        if gap >= TILE_BAND_GAP:
                            break
                    yy += 1
                bands.append((s, e + 1))
                y = yy
            else:
                y += 1
        for (by0, by1) in bands:
            bops = [o for o in tops if o[1] < by1 and o[3] > by0]
            if not bops:
                continue
            # Snap tile edges to the 30 px GD grid (inside the 150 px cell): identical
            # block pieces at different x positions then hash to the SAME full-res PNG.
            bx0 = max(tx0, (max(tx0, min(o[0] for o in bops)) // CELL) * CELL)
            bx1 = min(tx1, ((min(tx1, max(o[2] for o in bops)) + CELL - 1) // CELL) * CELL)
            if bx1 <= bx0:
                continue
            maxh = max(1, TILE_MAX_AREA // (bx1 - bx0))
            h = by1 - by0
            n = max(1, (h + maxh - 1) // maxh)
            step = (h + n - 1) // n
            yy = by0
            while yy < by1:
                y2 = min(by1, yy + step)
                tiles.append((bx0, yy, bx1, y2))
                yy = y2
    tiles.sort(key=lambda t: (t[0], t[1]))
    return tiles


def generate_tiles():
    """Bake solids, pits, spikes and portals into tight TRANSPARENT tiles (sky, grid and
    deco are drawn by the page). Identical tiles are deduplicated into one PNG and the
    same file is reused in every colour zone: the RPK ships ~200 tile images instead
    of 2100, and the decoded image memory stays small. Deco rectangles are plain divs
    at runtime (zero image memory)."""
    geom_path = os.path.join(ROOT, "tools", "level_geometry.json")
    if not os.path.isfile(geom_path):
        return 0, 0
    data = json.load(open(geom_path, encoding="utf-8"))
    sprite_cache = {}

    def spr(name):
        if name not in sprite_cache:
            path = os.path.join(BAKE, name)
            if not os.path.isfile(path):
                path = os.path.join(OUT, name)
            sprite_cache[name] = Image.open(path).convert("RGBA")
        return sprite_cache[name]

    files = []
    file_index = {}
    levels_meta = []
    unique_count = 0
    calls = [0, 0]
    max_bytes = 0
    for li, lvl in enumerate(data["levels"]):
        # Draw ops in original (unclipped) pixel coords: (x0, y0, x1, y1, kind, payload)
        # Screen y = FLOOR_Y - worldY at camY = 0.
        ops = []
        for i in range(0, len(lvl["solids"]), 5):
            x, y, w, h, kd = lvl["solids"][i:i + 5]
            ops.append((int(round(x)), int(round(FLOOR_Y - (y + h))), int(round(x + w)), int(round(FLOOR_Y - y)), "solid", int(kd)))
        # deco is NOT baked (large uniform rectangles -> cheap divs in the page)
        pits = lvl["pits"]
        for i in range(0, len(pits), 5):
            px0, py0, pw, ph, flip = pits[i:i + 5]
            cells = max(1, int(round(pw / 30)))
            x = px0
            flip = 1 if flip == 1 else 0
            while cells > 0:
                c = 32 if cells > 32 else cells
                gy0 = int(round(FLOOR_Y - (py0 + 12)))
                ops.append((int(round(x)), gy0, int(round(x)) + c * 30, gy0 + 12, "sprite", f"pit_{flip}_{c}.png"))
                x += c * 30
                cells -= c
        sd = lvl["spikeDraw"]
        for i in range(0, len(sd), 8):
            left, topw, w, h, kind, flip, count, combo = sd[i:i + 8]
            if combo >= 0:
                name = f"scombo_{li}_{int(combo)}.png"
            else:
                if kind == 1:
                    name = f"spike_short_{1 if flip == 1 else 0}_{int(count)}.png"
                elif kind == 2:
                    name = f"spike_mini_{1 if flip == 1 else 0}_{int(count)}.png"
                elif flip == 2:
                    name = "spike_full_2_1.png"
                elif flip == 3:
                    name = "spike_full_3_1.png"
                else:
                    name = f"spike_full_{1 if flip == 1 else 0}_{int(count)}.png"
            gy0 = int(round(FLOOR_Y - topw))
            ops.append((int(round(left)), gy0, int(round(left)) + int(round(w)), gy0 + int(round(h)), "sprite", name))
        portals = lvl["portals"]
        for i in range(0, len(portals), 4):
            ptx, pty, mode, horiz = portals[i:i + 4]
            sw = 90 if horiz else 34
            sh = 34 if horiz else 90
            if mode == 1:
                name = "portal_ship_1.png" if horiz else "portal_ship_0.png"
            else:
                name = "portal_cube_0.png"
            gx0 = int(round(ptx - sw / 2))
            gy0 = int(round(FLOOR_Y - pty - sh / 2))
            ops.append((gx0, gy0, gx0 + sw, gy0 + sh, "sprite", name))
        # Nothing below the floor line is ever visible
        ops = [o for o in ops if o[1] < FLOOR_Y and o[2] > o[0] and o[3] > o[1]]

        tiles = make_level_tiles(ops)
        flat_meta = []
        for (bx0, by0, bx1, by1) in tiles:
            tw = bx1 - bx0
            th = by1 - by0
            if th <= 0 or tw * th * 4 > 160000:
                continue
            tile_ops = [o for o in ops if o[0] < bx1 and o[2] > bx0 and o[1] < by1 and o[3] > by0]
            if not tile_ops:
                continue
            img = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
            d = ImageDraw.Draw(img)
            for o in tile_ops:
                ox0 = o[0] - bx0
                oy0 = o[1] - by0
                ox1 = o[2] - bx0
                oy1 = o[3] - by0
                if o[4] == "solid":
                    kd = o[5]
                    bg = (12, 32, 88) if kd == 1 else ((2, 4, 10) if kd == 2 else (1, 3, 10))
                    bc = (158, 244, 255) if kd == 1 else ((84, 136, 255) if kd == 2 else (255, 255, 255))
                    _rect_clipped(d, tw, th, ox0, oy0, ox1, oy1, bg + (255,))
                    _rect_clipped(d, tw, th, ox0, oy0, ox1, oy0 + 2, bc + (255,))
                    _rect_clipped(d, tw, th, ox0, oy1 - 2, ox1, oy1, bc + (255,))
                    _rect_clipped(d, tw, th, ox0, oy0, ox0 + 2, oy1, bc + (255,))
                    _rect_clipped(d, tw, th, ox1 - 2, oy0, ox1, oy1, bc + (255,))
                else:
                    s = spr(o[5])
                    dx0 = max(ox0, 0)
                    dy0 = max(oy0, 0)
                    dx1 = min(ox1, tw)
                    dy1 = min(oy1, th)
                    if dx1 <= dx0 or dy1 <= dy0:
                        continue
                    sx0 = dx0 - ox0
                    sy0 = dy0 - oy0
                    sx1 = min(s.width, sx0 + (dx1 - dx0))
                    sy1 = min(s.height, sy0 + (dy1 - dy0))
                    if sx1 <= sx0 or sy1 <= sy0:
                        continue
                    crop = s.crop((sx0, sy0, sx1, sy1))
                    img.paste(crop, (dx0, dy0), crop)
            # Native 1:1 PNG: the image is drawn pixel-for-pixel with NO LVGL zoom
            # (no scaled image transform buffers in the image cache). Grid-snapped
            # edges + content hashing keep the number of unique full-res PNGs low.
            key = hashlib.sha1(img.tobytes()).hexdigest() + f"_{tw}_{th}"
            idx = file_index.get(key)
            if idx is None:
                idx = len(files)
                name = f"tile_{idx}.png"
                save_png8(img, name, 64)
                files.append(name)
                file_index[key] = idx
                unique_count += 1
                if tw * th * 4 > max_bytes:
                    max_bytes = tw * th * 4
            flat_meta.extend([bx0, tw, by0, th, idx])
            calls[0] += 1
        levels_meta.append(flat_meta)
        print(f"[bake] {lvl['id']}: {len(flat_meta) // 5} tile placements")

    tiles_js = (
        "// AUTO-GENERATED by tools/generate-assets.py — transparent deduplicated world tiles\n"
        "// levels stride 5: [x, w, yTop, h, imgIdx]  (file: files[imgIdx])\n"
        "/* eslint-disable */\n"
        f"export const LEVEL_TILES = {json.dumps({'files': files, 'levels': levels_meta})};\n"
    )
    open(os.path.join(ROOT, "src", "common", "tiles.js"), "w", encoding="utf-8").write(tiles_js)
    print(f"[bake] {calls[0]} tile placements, {unique_count} unique tile PNGs, max decoded RGBA = {max_bytes // 1024} KB")
    return calls[0], unique_count


def main():
    for fn in os.listdir(OUT):
        if fn.endswith(".png"):
            os.remove(os.path.join(OUT, fn))
    for fn in os.listdir(BAKE):
        if fn.endswith(".png"):
            os.remove(os.path.join(BAKE, fn))
    generate_cubes()
    generate_ship()
    spike_glyphs = generate_spikes(BAKE)
    combo_count = generate_spike_combos(spike_glyphs, BAKE)
    generate_portals(BAKE)
    generate_coins()
    generate_ui_icons()
    generate_logo()
    generate_icon()
    generate_difficulty_faces()
    # 1x1 transparent PNG: swapped into pooled <image> widgets when they are hidden so
    # the decoded world-tile bitmap can be released instead of piling up in memory.
    save_png8(Image.new("RGBA", (1, 1), (0, 0, 0, 0)), "blank.png", 2)
    tile_count, zones_count = generate_tiles()
    files = sorted(f for f in os.listdir(OUT) if f.endswith(".png"))
    total_bytes = sum(os.path.getsize(os.path.join(OUT, f)) for f in files)
    print(f"[generate-assets] Generated {len(files)} strict 8-bit RGBA PNG files ({combo_count} spike combos baked, {tile_count} tile placements / {zones_count} unique tile files, {total_bytes / 1024:.1f} KB total)")


if __name__ == "__main__":
    main()
