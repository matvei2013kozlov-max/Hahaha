#!/usr/bin/env python3
"""
Watch Dash — Strict Redmi Watch 5 / 6 RPK Archive Verifier

Verifies every known firmware install/boot constraint:
  - Size < 25 MB and entry count <= 4,100
  - R1 tail alignment: len(raw) % 16 == 1
  - Valid RPK Sig Block 42 before ZIP Central Directory
  - ZIP CRC-32 integrity & META-INF/CERT inner SHA-256 hash.json check
  - ALL binary PNGs (and assets) stored with ZIP_STORED (no inflate spike)
  - manifest.json fields valid, config.debug is not True
  - icon.png exact format (192x192, 8-bit, RGBA colorType=6)
  - Every PNG decoded RGBA <= 390,000 B (Watch 5 single-image limit)
  - Menu screen combined RGBA <= 390,000 B
"""

import io
import os
import sys
import json
import struct
import hashlib
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")
SRC_IMG = os.path.join(ROOT, "src", "common", "img")
SRC_MANIFEST = os.path.join(ROOT, "src", "manifest.json")


def fail(msg):
    print(f"[FAIL] {msg}")
    sys.exit(1)


def main():
    if not os.path.isdir(DIST):
        fail("dist/ directory not found. Run npm run build first.")

    src_m = json.loads(open(SRC_MANIFEST, encoding="utf-8").read())
    target_name = f"{src_m['package']}.debug.{src_m['versionName']}.rpk"
    rpk_path = os.path.join(DIST, target_name)
    if not os.path.isfile(rpk_path):
        rpks = sorted(f for f in os.listdir(DIST) if f.endswith(".rpk"))
        if not rpks:
            fail("No .rpk file found in dist/.")
        rpk_path = os.path.join(DIST, rpks[0])

    raw = open(rpk_path, "rb").read()
    size_bytes = len(raw)
    print("=== Watch Dash RPK Verifier (Strict RW5/6) ===")
    print(f"File   : {rpk_path}")
    print(f"Size   : {size_bytes:,} bytes ({size_bytes / 1024:.1f} KB) | len%16 = {size_bytes % 16}")

    if size_bytes <= 0 or size_bytes >= 25_000_000:
        fail(f"RPK size out of bounds: {size_bytes}")
    if size_bytes % 16 != 1:
        fail(f"Expected R1 alignment len%16 == 1, got {size_bytes % 16}")

    eocd = raw.rfind(b"PK\x05\x06")
    if eocd < 0:
        fail("ZIP EOCD footer missing")
    central = struct.unpack_from("<I", raw, eocd + 16)[0]
    if raw[central - 16:central] != b"RPK Sig Block 42":
        fail("Missing 'RPK Sig Block 42' signature magic")
    print("[OK]   R1 tail alignment (len%16==1) & RPK Sig Block 42 verified")

    with zipfile.ZipFile(rpk_path, "r") as zf:
        bad = zf.testzip()
        if bad is not None:
            fail(f"Corrupt ZIP entry: {bad}")

        infos = [i for i in zf.infolist() if not i.is_dir()]
        if len(infos) > 4100:
            fail(f"Too many ZIP entries: {len(infos)}")
        names = [i.filename for i in infos]
        if len(set(names)) != len(names):
            fail("Duplicate ZIP entries detected")

        deflated = [i.filename for i in infos if i.compress_type != zipfile.ZIP_STORED]
        if deflated:
            fail(f"Non-STORED entries found ({len(deflated)}): {deflated[:8]}")
        print(f"[OK]   {len(infos)} files, 100% ZIP_STORED (0 deflated), CRC-32 passed")

        # Verify META-INF/CERT inner hash.json SHA-256 digests
        if "META-INF/CERT" not in names:
            fail("META-INF/CERT missing")
        cert_zip = zipfile.ZipFile(io.BytesIO(zf.read("META-INF/CERT")))
        hash_doc = json.loads(cert_zip.read("hash.json").decode("utf-8"))
        digests = hash_doc.get("digests", {})
        for name, expected_hex in digests.items():
            actual_hex = hashlib.sha256(zf.read(name)).hexdigest()
            if actual_hex != expected_hex:
                fail(f"SHA-256 digest mismatch in META-INF/CERT for {name}")
        print(f"[OK]   META-INF/CERT SHA-256 verified for {len(digests)} entries")

        if "manifest.json" not in names:
            fail("manifest.json missing inside .rpk")
        manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
        if manifest.get("config", {}).get("debug") is True:
            fail("manifest.config.debug is true (must compile in prod mode)")
        print(
            f"[OK]   Manifest: {manifest.get('package')} v{manifest.get('versionName')} "
            f"(code {manifest.get('versionCode')}), designWidth={manifest.get('config', {}).get('designWidth')}, debug={manifest.get('config', {}).get('debug', False)}"
        )

        # Verify icon.png is 192x192 8-bit RGBA (colorType=6)
        icon_bytes = zf.read("common/img/icon.png")
        if icon_bytes[:8] != b"\x89PNG\r\n\x1a\n":
            fail("icon.png invalid PNG signature")
        iw, ih, ibits, ict = struct.unpack_from(">IIBB", icon_bytes, 16)
        if (iw, ih, ibits, ict) != (192, 192, 8, 6):
            fail(f"icon.png must be (192,192,8,6) RGBA, got {(iw, ih, ibits, ict)}")
        print("[OK]   icon.png is 192x192 8-bit RGBA (colorType=6)")

        # Verify ALL PNGs exist & stay <= 390,000 B decoded RGBA
        expected_pngs = sorted(f for f in os.listdir(SRC_IMG) if f.endswith(".png"))
        rgba_map = {}
        for fn in expected_pngs:
            rel = f"common/img/{fn}"
            if rel not in names:
                fail(f"Missing PNG in .rpk: {rel}")
            b = zf.read(rel)
            if b[:8] != b"\x89PNG\r\n\x1a\n":
                fail(f"Invalid PNG header: {rel}")
            w, h, bits, ct = struct.unpack_from(">IIBB", b, 16)
            rgba = w * h * 4
            rgba_map[fn] = rgba
            if rgba > 390_000:
                fail(f"{rel} decoded RGBA {rgba:,}B exceeds 390,000B Watch 5 limit")
            if ct not in (3, 6):
                fail(f"{rel} expected PNG8 (colorType=3) or 8-bit RGBA (colorType=6), got {ct}")

        menu_rgba = (
            rgba_map["logo.png"]
            + rgba_map["cube_classic_0.png"]
            + rgba_map["skin_preview_classic.png"]
            + rgba_map["ui_play_lg.png"]
            + rgba_map["ui_gear_lg.png"]
            + rgba_map["ground_bevel.png"]
        )
        if menu_rgba > 390_000:
            fail(f"Menu screen combined RGBA {menu_rgba:,}B exceeds 390,000B")
        png8_count = sum(
            1 for fn in expected_pngs
            if struct.unpack_from(">B", zf.read(f"common/img/{fn}"), 25)[0] == 3
        )
        print(
            f"[OK]   All {len(expected_pngs)} PNGs valid & <= 390 KB "
            f"(PNG8={png8_count}, RGBA={len(expected_pngs) - png8_count}, logo={rgba_map['logo.png']:,}B, menu_total={menu_rgba:,}B)"
        )

        # Report compiled JS sizes
        for jn in sorted(n for n in names if n.endswith(".js")):
            print(f"[OK]   JS bundle: {jn} ({len(zf.read(jn)):,} bytes)")


if __name__ == "__main__":
    main()
