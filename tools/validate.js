#!/usr/bin/env node
/**
 * Watch Dash — Project & Level Validator
 *
 * Checks:
 *  1. src/manifest.json structure for Xiaomi Vela OS (432x514, minPlatformVersion, watch, system.storage)
 *  2. All levels in src/common/levels.js: finite coords (no NaN/Infinity), sorted by X,
 *     valid strides, portals present, finishX valid, detailed stats summary
 *  3. All image paths referenced in src/ exist in src/common/img/
 *  4. No forbidden / unsupported Vela OS / browser APIs in src/
 *  5. Optional dt-independence physics verification across 10/15/20/25/30 FPS
 */
'use strict';

const fs = require('fs');
const path = require('path');

const ROOT = path.resolve(__dirname, '..');
const SRC = path.join(ROOT, 'src');

const errors = [];
const warnings = [];

function err(msg) { errors.push(msg); console.error(`  [FAIL] ${msg}`); }
function warn(msg) { warnings.push(msg); console.warn(`  [WARN] ${msg}`); }
function ok(msg) { console.log(`  [OK]   ${msg}`); }

function walkFiles(dir, exts) {
  const results = [];
  if (!fs.existsSync(dir)) return results;
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, e.name);
    if (e.isDirectory()) results.push(...walkFiles(full, exts));
    else if (exts.some((ext) => e.name.toLowerCase().endsWith(ext))) results.push(full);
  }
  return results;
}

function loadLevelsModule() {
  const levelsPath = path.join(SRC, 'common', 'levels.js');
  if (!fs.existsSync(levelsPath)) {
    err('src/common/levels.js not found (run npm run import first)');
    return null;
  }
  const code = fs.readFileSync(levelsPath, 'utf8')
    .replace(/export\s+const\s+/g, 'const ');
  const fn = new Function(`${code}\nreturn { LEVEL_META, LEVELS };`);
  return fn();
}

function checkManifest() {
  console.log('\n1. Checking src/manifest.json...');
  const mp = path.join(SRC, 'manifest.json');
  if (!fs.existsSync(mp)) { err('Missing src/manifest.json'); return; }
  const m = JSON.parse(fs.readFileSync(mp, 'utf8'));

  if (!m.package || typeof m.package !== 'string') err('manifest.package missing');
  if (!m.name) err('manifest.name missing');
  if (m.config?.designWidth !== 432) err(`manifest.config.designWidth must be 432, got ${m.config?.designWidth}`);
  else ok('designWidth = 432');
  if ((m.minPlatformVersion || 0) < 1000) err(`manifest.minPlatformVersion must be >= 1000, got ${m.minPlatformVersion}`);
  else ok(`minPlatformVersion = ${m.minPlatformVersion}`);
  if (!Array.isArray(m.deviceTypeList) || !m.deviceTypeList.includes('watch')) err('manifest.deviceTypeList must include "watch"');
  else ok(`deviceTypeList = ${JSON.stringify(m.deviceTypeList)}`);
  const hasStorage = Array.isArray(m.features) && m.features.some((f) => f.name === 'system.storage');
  if (!hasStorage) err('manifest.features must declare system.storage');
  else ok('features declares system.storage');
  if (m.icon) {
    const iconDisk = path.join(SRC, m.icon.replace(/^\//, ''));
    if (!fs.existsSync(iconDisk)) err(`manifest.icon not found: ${m.icon}`);
    else ok(`icon exists: ${m.icon}`);
  } else err('manifest.icon missing');
}

function checkNumericArray(arr, stride, label, checkSortedX) {
  if (!Array.isArray(arr)) { err(`${label}: not an array`); return; }
  if (arr.length % stride !== 0) err(`${label}: length ${arr.length} not divisible by stride ${stride}`);
  let prevX = -Infinity;
  for (let i = 0; i < arr.length; i += stride) {
    for (let k = 0; k < stride; k++) {
      const v = arr[i + k];
      if (typeof v !== 'number' || !Number.isFinite(v)) {
        err(`${label}[${i + k}] invalid number: ${v}`);
        return;
      }
    }
    if (checkSortedX) {
      if (arr[i] < prevX - 0.001) {
        err(`${label} not sorted by X at index ${i}: ${arr[i]} < ${prevX}`);
        return;
      }
      prevX = arr[i];
    }
  }
}

function checkLevels() {
  console.log('\n2. Checking levels in src/common/levels.js...');
  const mod = loadLevelsModule();
  if (!mod) return;
  const { LEVELS } = mod;
  if (!Array.isArray(LEVELS) || LEVELS.length === 0) {
    err('LEVELS array is empty');
    return;
  }

  for (const lvl of LEVELS) {
    console.log(`\n  Level: "${lvl.name}" (${lvl.id})`);
    if (!Number.isFinite(lvl.finishX) || lvl.finishX <= 500) {
      err(`${lvl.id}: invalid finishX=${lvl.finishX}`);
    }
    checkNumericArray(lvl.solids, 5, `${lvl.id}.solids`, true);
    checkNumericArray(lvl.deco, 4, `${lvl.id}.deco`, true);
    checkNumericArray(lvl.pits, 5, `${lvl.id}.pits`, true);
    checkNumericArray(lvl.spikes, 5, `${lvl.id}.spikes`, true);
    checkNumericArray(lvl.spikeDraw, 8, `${lvl.id}.spikeDraw`, true);
    checkNumericArray(lvl.portals, 4, `${lvl.id}.portals`, true);
    checkNumericArray(lvl.coins, 3, `${lvl.id}.coins`, true);

    if (!Array.isArray(lvl.colors) || lvl.colors.length % 3 !== 0) {
      err(`${lvl.id}.colors stride mismatch`);
    } else {
      for (let i = 0; i < lvl.colors.length; i += 3) {
        if (!Number.isFinite(lvl.colors[i])) err(`${lvl.id}.colors[${i}] invalid X`);
        if (!/^#[0-9a-fA-F]{6}$/.test(lvl.colors[i + 1])) err(`${lvl.id}.colors[${i + 1}] bad hex`);
        if (!/^#[0-9a-fA-F]{6}$/.test(lvl.colors[i + 2])) err(`${lvl.id}.colors[${i + 2}] bad hex`);
      }
    }

    const portalCount = lvl.portals.length / 4;
    if (portalCount === 0) err(`${lvl.id}: no portals found`);
    let shipPortals = 0, cubePortals = 0;
    for (let i = 0; i < lvl.portals.length; i += 4) {
      if (lvl.portals[i + 2] === 1) shipPortals++;
      else if (lvl.portals[i + 2] === 0) cubePortals++;
    }

    const solidCount = lvl.solids.length / 5;
    const decoCount = lvl.deco.length / 4;
    const pitCount = lvl.pits.length / 5;
    const spikeClusterCount = lvl.spikes.length / 5;
    let totalSpikes = 0;
    for (let i = 0; i < lvl.spikes.length; i += 5) {
      totalSpikes += lvl.spikes[i + 4];
      if (lvl.spikes[i] > lvl.finishX) warn(`${lvl.id}: spike cluster at X=${lvl.spikes[i]} past finishX=${lvl.finishX}`);
    }
    const coinCount = lvl.coins.length / 3;
    const zoneCount = lvl.colors.length / 3;

    for (let i = 0; i < lvl.coins.length; i += 3) {
      if (lvl.coins[i] > lvl.finishX) err(`${lvl.id}: coin at X=${lvl.coins[i]} past finishX=${lvl.finishX}`);
    }

    ok(`finishX=${lvl.finishX} | solids=${solidCount} chunks | deco=${decoCount} chunks | pits=${pitCount} strips | spikes=${totalSpikes} (${spikeClusterCount} clusters) | portals=${portalCount} (ship=${shipPortals}, cube=${cubePortals}) | coins=${coinCount} | zones=${zoneCount}`);
  }
}

function checkForbiddenApis() {
  console.log('\n3. Scanning src/ for forbidden Vela OS / browser APIs...');
  const forbidden = [
    { re: /<canvas\b/i, name: '<canvas> tag (unsupported on Redmi Watch 5 LVGL)' },
    { re: /\bcreateLinearGradient\b/, name: 'createLinearGradient()' },
    { re: /\bquadraticCurveTo\b/, name: 'quadraticCurveTo()' },
    { re: /\bbezierCurveTo\b/, name: 'bezierCurveTo()' },
    { re: /\brequestAnimationFrame\b/, name: 'requestAnimationFrame()' },
    { re: /\bsetInterval\b/, name: 'setInterval() (must use setTimeout loop)' },
    { re: /\btransform\s*:\s*rotate/i, name: 'CSS transform: rotate(...) (use pre-rotated PNG frames)' },
    { re: /\blocalStorage\b/, name: 'localStorage (use @system.storage)' },
    { re: /\bdocument\./, name: 'document.* DOM API' },
    { re: /\bwindow\./, name: 'window.* browser API' },
    { re: /\bAudioContext\b/, name: 'Web Audio API' },
    { re: /\bImage\s*\(/, name: 'new Image() browser constructor' },
  ];

  const files = walkFiles(SRC, ['.ux', '.js']);
  let found = 0;
  for (const f of files) {
    if (f.endsWith('levels.js')) continue;
    const raw = fs.readFileSync(f, 'utf8');
    const clean = raw
      .replace(/<!--[\s\S]*?-->/g, '')
      .replace(/\/\*[\s\S]*?\*\//g, '')
      .replace(/(^|[^:])\/\/.*$/gm, '$1');
    for (const rule of forbidden) {
      if (rule.re.test(clean)) {
        err(`${path.relative(ROOT, f)}: forbidden API -> ${rule.name}`);
        found++;
      }
    }
  }
  if (found === 0) ok(`Clean across ${files.length} source files (no forbidden APIs)`);
}

function checkImageAssets() {
  console.log('\n4. Checking image references and PNG assets...');
  const files = walkFiles(SRC, ['.ux', '.js']);
  const refs = new Set();
  const re = /\/common\/img\/[A-Za-z0-9_.\-/]+\.png/g;
  for (const f of files) {
    if (f.endsWith('levels.js')) continue;
    const text = fs.readFileSync(f, 'utf8');
    let m;
    while ((m = re.exec(text)) !== null) refs.add(m[0]);
  }
  if (refs.size === 0) warn('No /common/img/*.png references found yet');
  let missing = 0;
  for (const r of [...refs].sort()) {
    const disk = path.join(SRC, r.replace(/^\//, ''));
    if (!fs.existsSync(disk)) {
      err(`Broken image reference: ${r}`);
      missing++;
    }
  }
  // Check dynamic cube frames (5 skins x 8), ship frames (5), spike clusters, 1/2/4/8 pit teeth, ground bevel, UI icons
  const skins = ['classic', 'neon', 'fire', 'ice', 'void'];
  for (const sk of skins) {
    for (let i = 0; i < 8; i++) {
      const p = `/common/img/cube_${sk}_${i}.png`;
      if (!fs.existsSync(path.join(SRC, p.replace(/^\//, '')))) { err(`Missing cube frame: ${p}`); missing++; }
    }
  }
  for (let i = 0; i < 5; i++) {
    const p = `/common/img/ship_${i}.png`;
    if (!fs.existsSync(path.join(SRC, p.replace(/^\//, '')))) { err(`Missing ship frame: ${p}`); missing++; }
  }
  // Spike/pit/combo sprites are bake-only (build/bake_tmp), composited into world tiles.
  const levelsText = fs.readFileSync(path.join(SRC, 'common', 'levels.js'), 'utf8');
  const cm = levelsText.match(/export const SPIKE_COMBOS = (\{[\s\S]*?\});/);
  if (cm) {
    const combos = JSON.parse(cm[1]);
    ['stereo_madness', 'spike_practice'].forEach((lid, li) => {
      const list = combos[lid] || [];
      for (let ci = 0; ci < list.length; ci++) {
        const p = `common/img/scombo_${li}_${ci}.png`;
        if (!list[ci] || !(list[ci].w > 0) || !(list[ci].h > 0) || !Array.isArray(list[ci].glyphs)) {
          err(`Invalid spike combo metadata: ${lid}[${ci}]`);
        }
      }
    });
  } else {
    err('SPIKE_COMBOS missing in src/common/levels.js');
  }
  // World layout: solids are plain divs, spikes/pits/portals are 1:1 PNG sprites
  const tilesPath = path.join(SRC, 'common', 'tiles.js');
  if (!fs.existsSync(tilesPath)) {
    err('Missing src/common/tiles.js (run npm run assets)');
  } else {
    const tm = fs.readFileSync(tilesPath, 'utf8').match(/export const LEVEL_WORLD = (\{[\s\S]*?\});/);
    if (!tm) {
      err('LEVEL_WORLD missing in src/common/tiles.js');
    } else {
      const T = JSON.parse(tm[1]);
      const dims = {};
      if (!Array.isArray(T.files) || T.files.length === 0) {
        err('LEVEL_WORLD.files missing or empty');
      } else {
        for (const f of T.files) {
          const p = `common/img/${f}`;
          const disk = path.join(SRC, p);
          if (!fs.existsSync(disk)) { err(`Missing sprite: ${p}`); missing++; continue; }
          const head = fs.readFileSync(disk);
          if (head.readUInt32BE(16) * head.readUInt32BE(20) * 4 > 390000) {
            err(`Sprite ${f} decoded RGBA exceeds 390000B`);
          }
          dims[f] = [head.readUInt32BE(16), head.readUInt32BE(20)];
        }
        for (const f of T.files) {
          if (f.startsWith('tile_')) err(`Baked world tile still shipped: ${f} (solids must be divs)`);
        }
      }
      if (!Array.isArray(T.levels) || T.levels.length === 0) {
        err('LEVEL_WORLD.levels missing');
      } else {
        for (let li = 0; li < T.levels.length; li++) {
          const lv = T.levels[li];
          for (const kind of ['solids', 'spikes', 'pits', 'portals']) {
            const arr = lv && lv[kind];
            if (!Array.isArray(arr) || arr.length % 5 !== 0) { err(`LEVEL_WORLD[${li}].${kind} stride mismatch`); continue; }
            let prevX = -Infinity;
            for (let i = 0; i < arr.length; i += 5) {
              const [x, y, w, h, id] = arr.slice(i, i + 5);
              if (![x, y, w, h, id].every(Number.isFinite)) { err(`LEVEL_WORLD[${li}].${kind}[${i}] invalid number`); break; }
              if (x < prevX) { err(`LEVEL_WORLD[${li}].${kind} not sorted at ${x}`); break; }
              prevX = x;
              if (kind === 'solids') {
                if (!(id === 0 || id === 1 || id === 2)) { err(`Solid ${li}[${i}] bad kind ${id}`); break; }
                continue;
              }
              if (!(id >= 0 && id < T.files.length)) { err(`LEVEL_WORLD[${li}].${kind}[${i}] sprite id ${id} out of range`); break; }
              if (w * h > 60000) { err(`Sprite ${T.files[id]} decoded RGBA ${w * h} px > 60000 cap`); break; }
              const d = dims[T.files[id]];
              if (d && (d[0] !== w || d[1] !== h)) { err(`Sprite ${T.files[id]} not 1:1: metadata ${w}x${h}, PNG ${d[0]}x${d[1]}`); break; }
            }
          }
        }
      }
    }
  }
  for (const extra of ['ui_play_lg.png', 'ui_gear_lg.png', 'ui_back.png', 'ui_pause.png', 'logo.png', 'diff_easy.png', 'diff_normal.png']) {
    if (!fs.existsSync(path.join(SRC, 'common', 'img', extra))) { err(`Missing asset: ${extra}`); missing++; }
  }
  if (missing === 0) ok(`All ${refs.size} static refs + 40 cubes + 5 ships + 1:1 world sprites + UI icons + difficulty faces exist`);
}

function checkPhysicsDeterminism() {
  const enginePath = path.join(SRC, 'common', 'engine.js');
  if (!fs.existsSync(enginePath)) {
    console.log('\n5. Skipping physics test (src/common/engine.js not written yet)');
    return;
  }
  console.log('\n5. Verifying dt-independent physics across 10/15/20/25/30 FPS...');
  const code = fs.readFileSync(enginePath, 'utf8')
    .replace(/import\s+[\s\S]*?from\s+['"][^'"]+['"];?/g, '')
    .replace(/export\s+function\s+/g, 'function ')
    .replace(/export\s+const\s+/g, 'const ');
  const levelsMod = loadLevelsModule();
  if (!levelsMod) return;
  const fn = new Function('LEVELS', `${code}\nreturn { createState, stepSimulation, resetRun };`);
  const eng = fn(levelsMod.LEVELS);

  const results = [];
  const totalTime = 0.6; // Exact multiple of 1/10, 1/15, 1/20, 1/25, 1/30
  for (const fps of [10, 15, 20, 25, 30]) {
    const st = eng.createState(1); // Spike Practice (no obstacle until x=420)
    eng.resetRun(st, false);
    const dt = 1 / fps;
    let peakY = 0;
    let landX = 0;
    let leftGround = false;
    // Trigger jump immediately and simulate exact totalTime
    st.hold = true;
    const steps = Math.round(totalTime * fps);
    for (let i = 0; i < steps; i++) {
      eng.stepSimulation(st, dt);
      if (st.py > peakY) peakY = st.py;
      if (st.py > 5) leftGround = true;
      if (leftGround && st.onGround && landX === 0) {
        landX = st.px;
        st.hold = false;
      }
      if (st.dead) break;
    }
    results.push({ fps, peakY: +peakY.toFixed(2), endX: +st.px.toFixed(2), dead: st.dead });
  }
  const ref = results[results.length - 1];
  let okAll = true;
  for (const r of results) {
    const dy = Math.abs(r.peakY - ref.peakY);
    const dx = Math.abs(r.endX - ref.endX);
    if (dy > 0.5 || dx > 0.5) {
      err(`FPS drift at ${r.fps} FPS: peakY=${r.peakY} (ref ${ref.peakY}), endX=${r.endX} (ref ${ref.endX})`);
      okAll = false;
    }
  }
  if (okAll) {
    ok(`Jump peakY=${ref.peakY} GD units, endX=${ref.endX} identical across 10/15/20/25/30 FPS (Δ < 0.5u)`);
  }
  // Ship thrust test at exact T=0.6s
  const shipRes = [];
  for (const fps of [10, 15, 20, 25, 30]) {
    const st = eng.createState(1);
    eng.resetRun(st, false);
    st.mode = 1; // Ship
    st.py = 60;
    st.onGround = false;
    st.hold = true;
    const dt = 1 / fps;
    const steps = Math.round(totalTime * fps);
    for (let i = 0; i < steps; i++) eng.stepSimulation(st, dt);
    shipRes.push({ fps, y: +st.py.toFixed(2), x: +st.px.toFixed(2) });
  }
  const sref = shipRes[shipRes.length - 1];
  const shipOk = shipRes.every((r) => Math.abs(r.y - sref.y) < 0.5 && Math.abs(r.x - sref.x) < 0.5);
  if (shipOk) {
    ok(`Ship climb Y=${sref.y} GD units, X=${sref.x} identical across 10/15/20/25/30 FPS`);
  } else {
    err(`Ship climb drift: ${JSON.stringify(shipRes)}`);
  }
}

function main() {
  console.log('=== Watch Dash Validator ===');
  checkManifest();
  checkLevels();
  checkForbiddenApis();
  checkImageAssets();
  checkPhysicsDeterminism();
  console.log(`\nSummary: ${errors.length} error(s), ${warnings.length} warning(s)`);
  if (errors.length > 0) process.exit(1);
}

main();
