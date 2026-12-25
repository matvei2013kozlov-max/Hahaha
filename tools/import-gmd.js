#!/usr/bin/env node
/**
 * Watch Dash — Geometry Dash .gmd / .txt Level Importer
 *
 * Parses real Geometry Dash .gmd (XML plist -> k4 -> Base64 -> Gzip -> kS38/pairs)
 * or raw .txt level strings, maps native numeric IDs, drops heavy decor, merges
 * adjacent horizontal blocks/slabs/pit-spikes (chunking), sorts strictly by X,
 * and emits compact flat numeric arrays in src/common/levels.js.
 *
 * Usage:
 *   node tools/import-gmd.js [path/to/level.gmd|level.txt] [--name "Level Name"]
 */
'use strict';

const fs = require('fs');
const path = require('path');
const zlib = require('zlib');

const ROOT = path.resolve(__dirname, '..');
const RAW_DIR = path.join(ROOT, 'levels_raw');
const OUT_FILE = path.join(ROOT, 'src', 'common', 'levels.js');

// Native Geometry Dash object ID classification
const SOLID_FULL_IDS = new Set([1, 2, 3, 4, 6, 7, 83, 84, 467, 468, 469, 470, 471, 472, 473, 474]);
const SOLID_DECO_IDS = new Set([5]); // square_05_001: dark filled interior, non-solid in GD (crucial for Coin 3 fake walls!)
const SOLID_SLAB_IDS = new Set([40, 62, 65, 66, 68, 195, 196]); // half-height 30x15 solid platforms
const SPIKE_FULL_IDS = new Set([8]);
const SPIKE_SHORT_IDS = new Set([39]);
const SPIKE_MINI_IDS = new Set([103]);
const PIT_SPIKE_IDS = new Set([9]); // pit_01_001 ground/ceiling flat spike hazard
const PORTAL_CUBE_IDS = new Set([12]);
const PORTAL_SHIP_IDS = new Set([13]);
const COIN_IDS = new Set([142]);
const COLOR_BG_IDS = new Set([29]);
const COLOR_GROUND_IDS = new Set([30]);
// Known heavy decoration/transition IDs dropped intentionally for watch RAM/FPS
const DROPPED_DECO_IDS = new Set([15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 41, 54]);

const GRID = 30; // 1 Geometry Dash block = 30 GD units
const MAX_SPIKE_CLUSTER = 16; // merge up to 16 adjacent same-type spikes into ONE sprite (480x30 px)

function unescapeXml(str) {
  return String(str)
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/&quot;/g, '"')
    .replace(/&apos;/g, "'")
    .replace(/&amp;/g, '&');
}

function rgbToHex(r, g, b) {
  const clamp = (v) => Math.max(0, Math.min(255, Math.round(Number(v) || 0)));
  return (
    '#' +
    clamp(r).toString(16).padStart(2, '0') +
    clamp(g).toString(16).padStart(2, '0') +
    clamp(b).toString(16).padStart(2, '0')
  );
}

/**
 * Extracts level string (k4) and metadata from .gmd XML plist or raw .txt.
 */
function readLevelFile(filePath) {
  let content = fs.readFileSync(filePath, 'utf8');
  content = content.replace(/^\uFEFF/, '').replace(/\0+$/, '').trim();

  let meta = {
    name: path.basename(filePath, path.extname(filePath)).replace(/_/g, ' '),
    creator: 'RobTop',
    source: path.relative(ROOT, filePath),
  };

  let levelDataStr = content;
  if (content.startsWith('<?xml') || content.includes('<plist') || content.includes('<k>k4</k>') || content.includes('<key>k4</key>')) {
    const k4Match =
      content.match(/<k>\s*k4\s*<\/k>\s*<s>([\s\S]*?)<\/s>/i) ||
      content.match(/<key>\s*k4\s*<\/key>\s*<string>([\s\S]*?)<\/string>/i);
    if (!k4Match) {
      throw new Error(`No k4 level string found in XML/GMD file: ${filePath}`);
    }
    levelDataStr = unescapeXml(k4Match[1]).trim();

    const nameMatch =
      content.match(/<k>\s*k2\s*<\/k>\s*<s>([\s\S]*?)<\/s>/i) ||
      content.match(/<key>\s*k2\s*<\/key>\s*<string>([\s\S]*?)<\/string>/i);
    if (nameMatch) meta.name = unescapeXml(nameMatch[1]).trim();

    const creatorMatch =
      content.match(/<k>\s*k5\s*<\/k>\s*<s>([\s\S]*?)<\/s>/i) ||
      content.match(/<key>\s*k5\s*<\/key>\s*<string>([\s\S]*?)<\/string>/i);
    if (creatorMatch) meta.creator = unescapeXml(creatorMatch[1]).trim();
  }

  return { meta, levelDataStr };
}

/**
 * Decodes GD level string (URL-safe/standard Base64 + Gzip, or plain text).
 */
function decodeLevelString(rawStr) {
  const s = String(rawStr || '').trim();
  if (!s) throw new Error('Empty level string');

  // Already decompressed (starts with kS or numeric key,value;)
  if (s.startsWith('kS') || s.startsWith('kA') || /^1,\d+,/.test(s)) {
    return s;
  }

  // Base64 (URL-safe or standard) -> gunzip / inflate
  let b64 = s.replace(/-/g, '+').replace(/_/g, '/').replace(/\s+/g, '');
  while (b64.length % 4 !== 0) b64 += '=';
  const buf = Buffer.from(b64, 'base64');

  // Try gzip first, then zlib inflate, then raw deflate
  try {
    return zlib.gunzipSync(buf).toString('utf8');
  } catch (e1) {
    try {
      return zlib.inflateSync(buf).toString('utf8');
    } catch (e2) {
      throw new Error(`Failed to decompress GD level string (not valid gzip/zlib): ${e1.message}`);
    }
  }
}

/**
 * Parses GD header colors from kS29/kS30 (legacy 1.x) or kS38 (2.0+ pipe-separated).
 */
function parseHeaderColors(headerStr) {
  let bg = '#283eff';
  let g = '#0013c8';
  const parts = String(headerStr || '').split(',');
  for (let i = 0; i + 1 < parts.length; i += 2) {
    const k = parts[i];
    const v = parts[i + 1];
    if (k === 'kS29' || k === 'kS30') {
      const m = {};
      const segs = v.split('_');
      for (let j = 0; j + 1 < segs.length; j += 2) m[segs[j]] = Number(segs[j + 1]);
      if (Number.isFinite(m['1']) && Number.isFinite(m['2']) && Number.isFinite(m['3'])) {
        const hex = rgbToHex(m['1'], m['2'], m['3']);
        if (k === 'kS29') bg = hex;
        if (k === 'kS30') g = hex;
      }
    } else if (k === 'kS38' && v) {
      const channels = v.split('|');
      for (const ch of channels) {
        if (!ch) continue;
        const m = {};
        const segs = ch.split('_');
        for (let j = 0; j + 1 < segs.length; j += 2) m[segs[j]] = Number(segs[j + 1]);
        if (m['6'] === 1000) bg = rgbToHex(m['1'], m['2'], m['3']);
        if (m['6'] === 1001) g = rgbToHex(m['1'], m['2'], m['3']);
      }
    }
  }
  return { bg, g };
}

/**
 * Horizontal segment chunking for aligned rectangles: { x, y, w, h, kind }.
 * Merges consecutive segments that share same y, h, kind and touch horizontally.
 */
function chunkHorizontal(rects) {
  if (rects.length === 0) return [];
  rects.sort((a, b) => a.kind - b.kind || a.y - b.y || a.h - b.h || a.x - b.x);
  const out = [];
  let cur = { ...rects[0] };
  for (let i = 1; i < rects.length; i++) {
    const r = rects[i];
    if (
      r.kind === cur.kind &&
      Math.abs(r.y - cur.y) <= 1.0 &&
      Math.abs(r.h - cur.h) <= 1.0 &&
      r.x <= cur.x + cur.w + 1.5
    ) {
      const newRight = Math.max(cur.x + cur.w, r.x + r.w);
      cur.w = newRight - cur.x;
    } else {
      out.push(cur);
      cur = { ...r };
    }
  }
  out.push(cur);
  // Deduplicate exact overlaps & sort strictly by X
  out.sort((a, b) => a.x - b.x || a.y - b.y);
  return out;
}

/**
 * Optional vertical chunking pass for interior deco blocks (ID 5) to cut count further.
 */
function chunkRectangles2D(rects) {
  const horiz = chunkHorizontal(rects);
  if (horiz.length === 0) return [];
  // Merge identical X and W segments stacked vertically
  horiz.sort((a, b) => a.kind - b.kind || a.x - b.x || a.w - b.w || a.y - b.y);
  const out = [];
  let cur = { ...horiz[0] };
  for (let i = 1; i < horiz.length; i++) {
    const r = horiz[i];
    if (
      r.kind === cur.kind &&
      Math.abs(r.x - cur.x) <= 1.0 &&
      Math.abs(r.w - cur.w) <= 1.0 &&
      r.y <= cur.y + cur.h + 1.5
    ) {
      const newTop = Math.max(cur.y + cur.h, r.y + r.h);
      cur.h = newTop - cur.y;
    } else {
      out.push(cur);
      cur = { ...r };
    }
  }
  out.push(cur);
  out.sort((a, b) => a.x - b.x || a.y - b.y);
  return out;
}

function getFlipCode(rot, flipY) {
  const norm = ((Math.round(Number(rot) || 0) % 360) + 360) % 360;
  if (norm === 180 || flipY === 1) return 1; // upside-down
  if (norm === 90) return 2; // pointing right
  if (norm === 270) return 3; // pointing left
  return 0; // upright
}

function round1(n) {
  return Math.round(n * 10) / 10;
}

function importLevel(filePath, overrideName) {
  const { meta, levelDataStr } = readLevelFile(filePath);
  if (overrideName) meta.name = overrideName;

  const decoded = decodeLevelString(levelDataStr);
  const parts = decoded.split(';');
  const headerColors = parseHeaderColors(parts[0]);

  const rawSolids = [];
  const rawDeco = [];
  const rawPits = [];
  const spikes = [];
  const portals = [];
  const coins = [];
  const bgZones = [{ x: 0, bg: headerColors.bg, g: headerColors.g }];

  const stats = {
    rawTotal: 0,
    rawSolidFull: 0,
    rawSolidDeco: 0,
    rawSolidSlab: 0,
    rawSpikeFull: 0,
    rawSpikeShort: 0,
    rawSpikeMini: 0,
    rawPitSpike: 0,
    rawPortals: 0,
    rawCoins: 0,
    rawColorTriggers: 0,
    droppedDecor: 0,
    droppedUnknown: 0,
  };

  let curBg = headerColors.bg;
  let curG = headerColors.g;
  const colorEvents = [];
  let maxObjX = 0;

  for (let i = 1; i < parts.length; i++) {
    const seg = parts[i].trim();
    if (!seg) continue;
    const kv = seg.split(',');
    const o = {};
    for (let j = 0; j + 1 < kv.length; j += 2) {
      o[kv[j]] = kv[j + 1];
    }

    const id = parseInt(o['1'], 10);
    const x = parseFloat(o['2']);
    const y = parseFloat(o['3']);
    if (!Number.isFinite(id) || !Number.isFinite(x) || !Number.isFinite(y)) continue;

    stats.rawTotal++;
    if (x > maxObjX) maxObjX = x;

    const flipY = parseInt(o['5'], 10) === 1 ? 1 : 0;
    const rot = parseFloat(o['6']) || 0;

    if (SOLID_FULL_IDS.has(id)) {
      stats.rawSolidFull++;
      // kind: 0 = full solid block (outlined GD block)
      rawSolids.push({ x: x - GRID / 2, y: y - GRID / 2, w: GRID, h: GRID, kind: 0 });
    } else if (SOLID_SLAB_IDS.has(id)) {
      stats.rawSolidSlab++;
      // half-height 30x15 slab (id 40 plank, 62/65 black slab)
      const kind = id === 40 ? 1 : 2;
      rawSolids.push({ x: x - GRID / 2, y: y - 7.5, w: GRID, h: 15, kind });
    } else if (SOLID_DECO_IDS.has(id)) {
      stats.rawSolidDeco++;
      // visual-only interior filler (non-colliding so Coin 3 secret wall works!)
      rawDeco.push({ x: x - GRID / 2, y: y - GRID / 2, w: GRID, h: GRID, kind: 0 });
    } else if (PIT_SPIKE_IDS.has(id)) {
      stats.rawPitSpike++;
      // Flat hazard strip sitting on ground (flip=0) or under ceiling (flip=1)
      const flip = getFlipCode(rot, flipY) === 1 ? 1 : 0;
      const pitY = flip === 1 ? y - 10 : Math.max(0, y - 2);
      rawPits.push({ x: x - GRID / 2, y: pitY, w: GRID, h: 12, kind: flip });
    } else if (SPIKE_FULL_IDS.has(id)) {
      stats.rawSpikeFull++;
      // kind 0 = normal 30x30 spike
      spikes.push([round1(x), round1(y), 0, getFlipCode(rot, flipY)]);
    } else if (SPIKE_SHORT_IDS.has(id)) {
      stats.rawSpikeShort++;
      // kind 1 = short wide 30x14 spike
      spikes.push([round1(x), round1(y), 1, getFlipCode(rot, flipY)]);
    } else if (SPIKE_MINI_IDS.has(id)) {
      stats.rawSpikeMini++;
      // kind 2 = mini 20x19 spike
      spikes.push([round1(x), round1(y), 2, getFlipCode(rot, flipY)]);
    } else if (PORTAL_CUBE_IDS.has(id)) {
      stats.rawPortals++;
      const horiz = Math.abs(Math.round(rot)) % 180 === 90 ? 1 : 0;
      portals.push([round1(x), round1(y), 0, horiz]); // type 0 = Cube
    } else if (PORTAL_SHIP_IDS.has(id)) {
      stats.rawPortals++;
      const horiz = Math.abs(Math.round(rot)) % 180 === 90 ? 1 : 0;
      portals.push([round1(x), round1(y), 1, horiz]); // type 1 = Ship
    } else if (COIN_IDS.has(id)) {
      stats.rawCoins++;
      const coinNum = parseInt(o['12'], 10);
      coins.push([round1(x), round1(y), Number.isFinite(coinNum) ? coinNum - 1 : coins.length]);
    } else if (COLOR_BG_IDS.has(id) || COLOR_GROUND_IDS.has(id)) {
      stats.rawColorTriggers++;
      const hex = rgbToHex(o['7'], o['8'], o['9']);
      colorEvents.push({ x: round1(x), isBg: COLOR_BG_IDS.has(id), hex });
    } else if (DROPPED_DECO_IDS.has(id)) {
      stats.droppedDecor++;
    } else {
      stats.droppedUnknown++;
    }
  }

  // Build simplified color zones sorted by X
  colorEvents.sort((a, b) => a.x - b.x);
  for (const ev of colorEvents) {
    if (ev.isBg) curBg = ev.hex;
    else curG = ev.hex;
    const last = bgZones[bgZones.length - 1];
    if (last && Math.abs(ev.x - last.x) < 40) {
      last.bg = curBg;
      last.g = curG;
    } else {
      bgZones.push({ x: ev.x, bg: curBg, g: curG });
    }
  }

  // Chunk platforms (horizontal + vertical columns!), filler blocks, and pit-spike strips
  const solids = chunkRectangles2D(rawSolids);
  const deco = chunkRectangles2D(rawDeco);
  const pits = chunkHorizontal(rawPits);

  // Deduplicate exact duplicate spikes & cluster consecutive identical spikes (up to 16 wide)
  const spikeObjs = [];
  const seenSp = new Set();
  for (const sp of spikes) {
    const key = `${sp[0]}_${sp[1]}_${sp[2]}_${sp[3]}`;
    if (seenSp.has(key)) continue;
    seenSp.add(key);
    spikeObjs.push({ x: sp[0], y: sp[1], kind: sp[2], flip: sp[3] });
  }
  spikeObjs.sort((a, b) => a.kind - b.kind || a.flip - b.flip || a.y - b.y || a.x - b.x);
  const spikeClusters = [];
  for (const sp of spikeObjs) {
    const last = spikeClusters[spikeClusters.length - 1];
    if (
      last &&
      last.kind === sp.kind &&
      last.flip === sp.flip &&
      Math.abs(last.y - sp.y) <= 1.0 &&
      last.flip !== 2 &&
      last.flip !== 3 &&
      last.count < MAX_SPIKE_CLUSTER &&
      Math.abs(sp.x - (last.x + (last.count - 1) * GRID) - GRID) <= 2.0
    ) {
      last.count++;
    } else {
      spikeClusters.push({ ...sp, count: 1 });
    }
  }
  spikeClusters.sort((a, b) => a.x - b.x || a.y - b.y);

  // Group nearby spike clusters of the same flip direction into composite
  // "combo" sprites (e.g. alternating full+mini spike gauntlets) so a dense
  // spike section renders as 1-2 images instead of 5-8 blended <image> nodes.
  const MAX_COMBO_CELLS = 10; // 300 px wide max
  const MAX_COMBO_GAP = 90;   // allow two empty 30 GD cells between clusters
  const MAX_COMBO_DY = 32;    // cluster vertical centers must be close
  function spikeHeight(kind) { return kind === 1 ? 15 : (kind === 2 ? 20 : 30); }
  function buildGroups(list) {
    const groups = [];
    let cur = null;
    for (const cl of list) {
      const cellL = cl.x - GRID / 2;
      const cellR = cellL + cl.count * GRID;
      if (cl.flip === 2 || cl.flip === 3) {
        groups.push({ clusters: [cl], left: cellL, right: cellR, refY: cl.y, cells: cl.count });
        cur = null;
        continue;
      }
      if (
        cur &&
        cur.flip === cl.flip &&
        cellL - cur.right <= MAX_COMBO_GAP + 0.01 &&
        Math.abs(cur.refY - cl.y) <= MAX_COMBO_DY &&
        (cur.cells + cl.count) <= MAX_COMBO_CELLS &&
        (Math.max(cur.right, cellR) - cur.left) <= MAX_COMBO_CELLS * GRID + 0.01
      ) {
        cur.clusters.push(cl);
        cur.right = Math.max(cur.right, cellR);
        cur.cells += cl.count;
      } else {
        cur = { flip: cl.flip, clusters: [cl], left: cellL, right: cellR, refY: cl.y, cells: cl.count };
        groups.push(cur);
      }
    }
    return groups;
  }
  // IMPORTANT: group each flip direction SEPARATELY, otherwise floor + ceiling
  // spikes alternating in X reset the current group on every cluster.
  const rawGroups = buildGroups(spikeClusters.filter((c) => c.flip === 0))
    .concat(buildGroups(spikeClusters.filter((c) => c.flip === 1)))
    .concat(spikeClusters.filter((c) => c.flip === 2 || c.flip === 3).map((c) => ({
      clusters: [c], left: c.x - GRID / 2, right: c.x - GRID / 2 + c.count * GRID, refY: c.y, cells: c.count,
    })));
  rawGroups.sort((a, b) => a.left - b.left || a.clusters[0].y - b.clusters[0].y);

  const spikeCombos = [];
  const flatSpikeDraw = [];
  for (const g of rawGroups) {
    if (g.clusters.length === 1) {
      const cl = g.clusters[0];
      const sh = spikeHeight(cl.kind);
      flatSpikeDraw.push(
        round1(cl.x - GRID / 2), round1(cl.y + sh / 2), cl.count * GRID, sh, cl.kind, cl.flip, cl.count, -1
      );
      continue;
    }
    let top = -Infinity, bottom = Infinity;
    for (const cl of g.clusters) {
      const sh = spikeHeight(cl.kind);
      top = Math.max(top, cl.y + sh / 2);
      bottom = Math.min(bottom, cl.y - sh / 2);
    }
    const w = Math.round(g.right - g.left);
    const h = Math.round(top - bottom);
    const glyphs = [];
    for (const cl of g.clusters) {
      const sh = spikeHeight(cl.kind);
      const gy = Math.round(top - (cl.y + sh / 2));
      for (let k = 0; k < cl.count; k++) {
        const gx = Math.round((cl.x - GRID / 2 + k * GRID) - g.left);
        glyphs.push([gx, gy, cl.kind, cl.flip]);
      }
    }
    const comboId = spikeCombos.length;
    spikeCombos.push({ w, h, glyphs });
    flatSpikeDraw.push(round1(g.left), round1(top), w, h, 0, g.flip, g.cells, comboId);
  }

  portals.sort((a, b) => a[0] - b[0]);
  coins.sort((a, b) => a[0] - b[0]);
  // Normalize coin indices 0..N-1 in X order
  for (let i = 0; i < coins.length; i++) coins[i][2] = i;

  // Finish line placed slightly after last object (GD Stereo Madness ends ~900 units after last coin/wall -> 26650)
  const finishX = Math.max(round1(maxObjX + 240), 1200);

  // Pack into ultra-compact flat numeric arrays for zero GC and small bundle size
  const flatSolids = [];
  for (const s of solids) {
    flatSolids.push(round1(s.x), round1(s.y), round1(s.w), round1(s.h), s.kind);
  }
  const flatDeco = [];
  for (const d of deco) {
    flatDeco.push(round1(d.x), round1(d.y), round1(d.w), round1(d.h));
  }
  const flatPits = [];
  for (const p of pits) {
    flatPits.push(round1(p.x), round1(p.y), round1(p.w), round1(p.h), p.kind);
  }
  const flatSpikes = [];
  for (const sp of spikeClusters) {
    flatSpikes.push(sp.x, sp.y, sp.kind, sp.flip, sp.count);
  }
  const flatPortals = [];
  for (const pt of portals) {
    flatPortals.push(pt[0], pt[1], pt[2], pt[3]);
  }
  const flatCoins = [];
  for (const c of coins) {
    flatCoins.push(c[0], c[1], c[2]);
  }
  const flatColors = [];
  for (const z of bgZones) {
    flatColors.push(round1(z.x), z.bg, z.g);
  }

  return {
    id: 'stereo_madness',
    name: meta.name,
    creator: meta.creator,
    difficulty: 'EASY',
    stars: 1,
    source: meta.source,
    finishX,
    stats: {
      ...stats,
      chunkedSolids: solids.length,
      chunkedDeco: deco.length,
      chunkedPits: pits.length,
      spikes: spikes.length,
      spikeClusters: spikeClusters.length,
      portals: portals.length,
      coins: coins.length,
      colorZones: bgZones.length,
    },
    // Flat stride arrays:
    // solids stride 5: [x, y, w, h, kind] (kind: 0=block, 1=plank slab, 2=black slab)
    // deco   stride 4: [x, y, w, h]       (non-solid visual filler)
    // pits   stride 5: [x, y, w, h, flip] (hazard flat ground/ceiling spikes)
    // spikes stride 5: [x, y, kind, flip, count] (kind: 0=full, 1=short, 2=mini; count: 1..16)
    // spikeDraw stride 8: [left, topWorld, w, h, kind, flip, cells, comboId] (comboId -1 = cluster sprite)
    // portals stride 4:[x, y, mode, horiz](mode: 0=cube, 1=ship; horiz: 0/1)
    // coins  stride 3: [x, y, idx]
    // colors stride 3: [x, bgHex, groundHex]
    solids: flatSolids,
    deco: flatDeco,
    pits: flatPits,
    spikes: flatSpikes,
    spikeDraw: flatSpikeDraw,
    spikeCombos,
    portals: flatPortals,
    coins: flatCoins,
    colors: flatColors,
  };
}

/**
 * Built-in short level for quick FPS & physics testing ("Spike Practice").
 * Covers single spike, double spike, triple spike, step platforms, ship tunnel, and 3 coins.
 */
function buildSpikePractice() {
  const solids = [
    // Step staircase
    960, 0, 120, 30, 0,
    1140, 0, 120, 60, 0,
    1320, 0, 90, 90, 0,
    // Ship tunnel ceiling + floor pillars
    1980, 0, 120, 60, 0,
    1980, 210, 120, 90, 0,
    2280, 0, 120, 120, 0,
    2280, 240, 120, 60, 0,
    2580, 0, 90, 60, 0,
    2580, 180, 90, 120, 0,
    // Final platform run
    3000, 0, 180, 30, 0,
  ];
  const deco = [
    1140, 0, 120, 30,
    1320, 0, 90, 60,
  ];
  const pits = [
    1080, 0, 60, 12, 0,
    1260, 0, 60, 12, 0,
  ];
  // Stride 5: [x, y, kind, flip, count]
  const spikes = [
    420, 15, 0, 0, 1,   // Single
    690, 15, 0, 0, 2,   // Double
    1195, 75, 2, 0, 1,  // Mini on slab
    1545, 15, 0, 0, 3,  // Triple
    2340, 135, 0, 0, 1, // Ship hazard
    3100, 36, 1, 0, 1,  // Final short
    3130, 45, 0, 0, 1,  // Final full
  ];
  const portals = [
    1770, 105, 1, 0, // Ship
    2790, 105, 0, 0, // Cube
  ];
  const coinObjs = [
    [1365, 155, 0],
    [2340, 195, 1],
    [3315, 95, 2],
  ];
  const flatCoins = [];
  for (const c of coinObjs) flatCoins.push(c[0], c[1], c[2]);
  const flatSpikeDraw = [];
  for (let i = 0; i < spikes.length; i += 5) {
    const y = spikes[i + 1], kind = spikes[i + 2], flip = spikes[i + 3], count = spikes[i + 4];
    const sh = kind === 1 ? 15 : (kind === 2 ? 20 : 30);
    flatSpikeDraw.push(spikes[i] - 15, y + sh / 2, count * 30, sh, kind, flip, count, -1);
  }

  return {
    id: 'spike_practice',
    name: 'Spike Practice',
    creator: 'Watch Dash',
    difficulty: 'TEST',
    stars: 0,
    source: 'built-in',
    finishX: 3560,
    solids,
    deco,
    pits,
    spikes,
    spikeDraw: flatSpikeDraw,
    spikeCombos: [],
    portals,
    coins: flatCoins,
    colors: [
      0, '#1748c4', '#081b6e',
      1770, '#5a1496', '#2a084e',
      2790, '#0f6a8a', '#062d42',
    ],
  };
}

function resolveInputPath() {
  const args = process.argv.slice(2);
  let inputPath = null;
  let overrideName = null;
  for (let i = 0; i < args.length; i++) {
    if (args[i] === '--name' && args[i + 1]) {
      overrideName = args[++i];
    } else if (!args[i].startsWith('--') && !inputPath) {
      inputPath = path.resolve(process.cwd(), args[i]);
    }
  }
  if (inputPath) return { inputPath, overrideName };

  // Priority: stereo_madness.gmd -> any .gmd in levels_raw/ or root -> stereo_madness.txt
  const candidates = [
    path.join(RAW_DIR, 'stereo_madness.gmd'),
    path.join(ROOT, 'stereo_madness.gmd'),
    path.join(RAW_DIR, 'stereo_madness.txt'),
  ];
  for (const c of candidates) {
    if (fs.existsSync(c)) return { inputPath: c, overrideName };
  }
  if (fs.existsSync(RAW_DIR)) {
    const found = fs.readdirSync(RAW_DIR).find((f) => /\.(gmd|txt)$/i.test(f));
    if (found) return { inputPath: path.join(RAW_DIR, found), overrideName };
  }
  throw new Error('No .gmd or .txt level file found. Place stereo_madness.gmd in levels_raw/ or pass a path.');
}

function main() {
  const { inputPath, overrideName } = resolveInputPath();
  console.log(`[import-gmd] Reading: ${inputPath}`);

  const mainLevel = importLevel(inputPath, overrideName);
  const practiceLevel = buildSpikePractice();

  const comboMap = JSON.stringify({
    stereo_madness: mainLevel.spikeCombos,
    spike_practice: practiceLevel.spikeCombos,
  });
  const header = `// AUTO-GENERATED by tools/import-gmd.js — DO NOT EDIT MANUALLY
// Source: ${mainLevel.source}
// Strides:
//   solids [x,y,w,h,kind]  deco [x,y,w,h]  pits [x,y,w,h,flip]
//   spikes [x,y,kind,flip,count] spikeDraw [left,top,w,h,kind,flip,cells,comboId]
//   portals [x,y,mode,horiz]  coins [x,y,idx]  colors [x,bgHex,groundHex]
// SPIKE_COMBOS: pre-rendered composite spike sprites (glyphs [dx,dy,kind,flip]) -> scombo_<level>_<id>.png
/* eslint-disable */
export const SPIKE_COMBOS = ${comboMap};

export const LEVEL_META = [
  { id: 'stereo_madness', name: ${JSON.stringify(mainLevel.name)}, diff: 'EASY 1★', creator: ${JSON.stringify(mainLevel.creator)}, finishX: ${mainLevel.finishX}, coins: ${mainLevel.coins.length / 3} },
  { id: 'spike_practice', name: 'Spike Practice', diff: 'TEST', creator: 'Watch Dash', finishX: ${practiceLevel.finishX}, coins: ${practiceLevel.coins.length / 3} }
];

export const LEVELS = [
  {
    id: 'stereo_madness',
    name: ${JSON.stringify(mainLevel.name)},
    finishX: ${mainLevel.finishX},
    solids: ${JSON.stringify(mainLevel.solids)},
    deco: ${JSON.stringify(mainLevel.deco)},
    pits: ${JSON.stringify(mainLevel.pits)},
    spikes: ${JSON.stringify(mainLevel.spikes)},
    spikeDraw: ${JSON.stringify(mainLevel.spikeDraw)},
    portals: ${JSON.stringify(mainLevel.portals)},
    coins: ${JSON.stringify(mainLevel.coins)},
    colors: ${JSON.stringify(mainLevel.colors)}
  },
  {
    id: 'spike_practice',
    name: 'Spike Practice',
    finishX: ${practiceLevel.finishX},
    solids: ${JSON.stringify(practiceLevel.solids)},
    deco: ${JSON.stringify(practiceLevel.deco)},
    pits: ${JSON.stringify(practiceLevel.pits)},
    spikes: ${JSON.stringify(practiceLevel.spikes)},
    spikeDraw: ${JSON.stringify(practiceLevel.spikeDraw)},
    portals: ${JSON.stringify(practiceLevel.portals)},
    coins: ${JSON.stringify(practiceLevel.coins)},
    colors: ${JSON.stringify(practiceLevel.colors)}
  }
];
`;

  fs.mkdirSync(path.dirname(OUT_FILE), { recursive: true });
  fs.writeFileSync(OUT_FILE, header, 'utf8');

  // Geometry dump for the tile baker (tools/generate-assets.py) -> opaque scrolling world tiles.
  const geomOut = path.join(ROOT, 'tools', 'level_geometry.json');
  fs.writeFileSync(
    geomOut,
    JSON.stringify({
      levels: [mainLevel, practiceLevel].map((l) => ({
        id: l.id,
        finishX: l.finishX,
        solids: l.solids,
        deco: l.deco,
        pits: l.pits,
        spikeDraw: l.spikeDraw,
        spikeCombos: l.spikeCombos,
        portals: l.portals,
        colors: l.colors,
      })),
      spikeCombos: { stereo_madness: mainLevel.spikeCombos, spike_practice: practiceLevel.spikeCombos },
    }),
    'utf8'
  );

  const st = mainLevel.stats;
  const outSize = fs.statSync(OUT_FILE).size;
  console.log(`[import-gmd] Imported "${mainLevel.name}" by ${mainLevel.creator}`);
  console.log(`  Raw objects total : ${st.rawTotal}`);
  console.log(`  Solid blocks      : ${st.rawSolidFull} full + ${st.rawSolidSlab} slab -> ${st.chunkedSolids} chunked rects`);
  console.log(`  Interior deco (5) : ${st.rawSolidDeco} -> ${st.chunkedDeco} chunked rects (non-solid)`);
  console.log(`  Pit spikes (9)    : ${st.rawPitSpike} -> ${st.chunkedPits} chunked strips`);
  const comboCount = mainLevel.spikeCombos.length;
  const comboGlyphs = mainLevel.spikeCombos.reduce((a, c) => a + c.glyphs.length, 0);
  console.log(`  Spikes (8/39/103) : ${st.rawSpikeFull} full, ${st.rawSpikeShort} short, ${st.rawSpikeMini} mini (${st.spikes} raw -> ${st.spikeClusters} clusters -> ${mainLevel.spikeDraw.length / 8} render groups, ${comboCount} combo sprites covering ${comboGlyphs} spikes)`);
  console.log(`  Portals (12/13)   : ${st.portals}`);
  console.log(`  Secret coins (142): ${st.coins}`);
  console.log(`  Color zones       : ${st.colorZones} (from ${st.rawColorTriggers} triggers)`);
  console.log(`  Dropped decor     : ${st.droppedDecor} (+ ${st.droppedUnknown} other)`);
  console.log(`  Finish X          : ${mainLevel.finishX} GD units`);
  console.log(`[import-gmd] Wrote ${path.relative(ROOT, OUT_FILE)} (${(outSize / 1024).toFixed(1)} KB)`);
}

main();
