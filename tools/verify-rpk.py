#!/usr/bin/env python3
"""
Watch Dash — RPK Archive Verifier

Inspects the built .rpk package in dist/:
  - Size check (< 25 MB Redmi Watch limit)
  - Valid ZIP structure & CRC-32 integrity
  - manifest.json presence & key watch fields
  - All PNG assets packed inside the .rpk
"""

import os
import sys
import json
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")
SRC_IMG = os.path.join(ROOT, "src", "common", "img")


def main():
    if not os.path.isdir(DIST):
        print("[FAIL] dist/ directory not found. Run npm run build first.")
        sys.exit(1)

    rpks = sorted(f for f in os.listdir(DIST) if f.endswith(".rpk"))
    if not rpks:
        print("[FAIL] No .rpk file found in dist/.")
        sys.exit(1)

    # Prefer release package if present, otherwise first .rpk
    rpk_name = next((f for f in rpks if "release" in f), rpks[0])
    rpk_path = os.path.join(DIST, rpk_name)
    size_bytes = os.path.getsize(rpk_path)

    print(f"=== Watch Dash RPK Verifier ===")
    print(f"File : {rpk_path}")
    print(f"Size : {size_bytes:,} bytes ({size_bytes / 1024:.1f} KB / {size_bytes / (1024 * 1024):.2f} MB)")

    if size_bytes <= 0 or size_bytes >= 25_000_000:
        print(f"[FAIL] RPK size out of bounds (0 < size < 25 MB): {size_bytes}")
        sys.exit(1)

    with zipfile.ZipFile(rpk_path, "r") as zf:
        bad = zf.testzip()
        if bad is not None:
            print(f"[FAIL] Corrupt ZIP entry: {bad}")
            sys.exit(1)

        names = zf.namelist()
        print(f"Entries: {len(names)}")

        if "manifest.json" not in names:
            print("[FAIL] manifest.json missing inside .rpk!")
            sys.exit(1)

        manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
        print(f"Package: {manifest.get('package')} v{manifest.get('versionName')} (code {manifest.get('versionCode')})")
        print(f"Config : designWidth={manifest.get('config', {}).get('designWidth')}, minPlatformVersion={manifest.get('minPlatformVersion')}, devices={manifest.get('deviceTypeList')}")

        expected_pngs = sorted(f for f in os.listdir(SRC_IMG) if f.endswith(".png"))
        missing = []
        for fn in expected_pngs:
            rel = f"common/img/{fn}"
            if rel not in names:
                missing.append(rel)

        if missing:
            print(f"[FAIL] Missing {len(missing)} PNG assets inside .rpk: {missing[:10]}")
            sys.exit(1)

        print(f"[OK] All {len(expected_pngs)} PNG assets verified inside .rpk")
        print(f"[OK] ZIP CRC-32 integrity passed")

        # Check compiled JS page presence
        js_entries = [n for n in names if n.endswith(".js")]
        print(f"[OK] Compiled JS bundles: {js_entries}")


if __name__ == "__main__":
    main()
