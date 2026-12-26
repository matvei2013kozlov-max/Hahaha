// Watch Dash v4.0 — 1:1 GD scale (30px/block) dt-independent physics engine
// Optimized for Redmi Watch 5 / 6 LVGL partial-dirty rendering & image cache warmth.
import { LEVELS } from './levels.js';

export const VIEW_W = 432;
export const FLOOR_Y = 398;
export const SCALE = 1.0; // 30 GD units -> 30 px (1:1 classic GD, 31% fewer px than v3.0, 1.44x larger than v2.0!)
export const PLAYER_SCREEN_X = 80;
export const PLAYER_SIZE = 30;

const SPEED_X = 311.58;
const CUBE_GRAV = -2820;
const CUBE_JUMP_V = 624;
const SHIP_GRAV = -960;
const SHIP_THRUST = 1120;
const SHIP_MAX_V = 365;
const SHIP_MIN_V = -380;
const FIXED_DT = 1 / 60;
const MAX_FRAME_DT = 0.1;
const AUTO_CP_DIST = 1800;
const JUMP_BUF_SEC = 0.12;

function adjustHex(hex, delta) {
  if (!hex || hex.length !== 7) return '#2868ff';
  const r = Math.max(0, Math.min(255, parseInt(hex.slice(1, 3), 16) + delta));
  const g = Math.max(0, Math.min(255, parseInt(hex.slice(3, 5), 16) + delta));
  const b = Math.max(0, Math.min(255, parseInt(hex.slice(5, 7), 16) + delta));
  return (
    '#' +
    r.toString(16).padStart(2, '0') +
    g.toString(16).padStart(2, '0') +
    b.toString(16).padStart(2, '0')
  );
}

// Brighten muted level-header colors into vibrant OLED Geometry Dash palette
function boostColor(hex, isBg) {
  if (hex === '#283eff') return isBg ? '#0066ff' : '#0038b8';
  if (hex === '#0013c8') return '#0038b8';
  return hex;
}

export function createState(levelIdx) {
  const lvl = LEVELS[levelIdx] || LEVELS[0];
  const bg = boostColor(lvl.colors[1] || '#0066ff', true);
  const g = boostColor(lvl.colors[2] || '#0038b8', false);
  return {
    levelIdx: levelIdx || 0,
    level: lvl,
    px: 0,
    py: 0,
    vy: 0,
    camY: 0,
    onGround: true,
    mode: 0,
    shipCeil: 300,
    rotDeg: 0,
    hold: false,
    jumpBuf: 0,
    dead: false,
    deathTimer: 0,
    won: false,
    practice: false,
    autoCp: true,
    attempts: 1,
    jumps: 0,
    runCoins: [false, false, false],
    checkpoints: [],
    lastAutoCpX: 0,
    acc: 0,
    cSolid: 0,
    cDeco: 0,
    cPit: 0,
    cSpike: 0,
    cSDraw: 0,
    cPortal: 0,
    cCoin: 0,
    cColor: 0,
    bgColor: bg,
    bgGridColor: adjustHex(bg, 24),
    groundColor: g,
    groundSeamColor: adjustHex(g, 32),
    colorDirty: true,
    animTime: 0,
  };
}

export function seekCursors(st, minX) {
  const lvl = st.level;
  let i = 0;
  while (i < lvl.solids.length && lvl.solids[i] + lvl.solids[i + 2] < minX) i += 5;
  st.cSolid = i;

  i = 0;
  while (i < lvl.deco.length && lvl.deco[i] + lvl.deco[i + 2] < minX) i += 4;
  st.cDeco = i;

  i = 0;
  while (i < lvl.pits.length && lvl.pits[i] + lvl.pits[i + 2] < minX) i += 5;
  st.cPit = i;

  i = 0;
  while (i < lvl.spikes.length && lvl.spikes[i] + (lvl.spikes[i + 4] - 1) * 30 + 24 < minX) i += 5;
  st.cSpike = i;

  i = 0;
  while (i < lvl.spikeDraw.length && lvl.spikeDraw[i] + lvl.spikeDraw[i + 2] < minX) i += 8;
  st.cSDraw = i;

  i = 0;
  while (i < lvl.portals.length && lvl.portals[i] + 45 < minX) i += 4;
  st.cPortal = i;

  i = 0;
  while (i < lvl.coins.length && lvl.coins[i] + 24 < minX) i += 3;
  st.cCoin = i;

  let zi = 0;
  while (zi + 3 < lvl.colors.length && lvl.colors[zi + 3] <= st.px) zi += 3;
  st.cColor = zi;
  applyColorZone(st, zi);
}

function applyColorZone(st, zi) {
  const cols = st.level.colors;
  const bg = boostColor(cols[zi + 1] || '#0066ff', true);
  const g = boostColor(cols[zi + 2] || '#0038b8', false);
  if (bg !== st.bgColor || g !== st.groundColor) {
    st.bgColor = bg;
    st.bgGridColor = adjustHex(bg, 24);
    st.groundColor = g;
    st.groundSeamColor = adjustHex(g, 32);
    st.colorDirty = true;
  }
}

export function resetRun(st, keepPracticeCps) {
  st.dead = false;
  st.deathTimer = 0;
  st.won = false;
  st.acc = 0;
  st.jumpBuf = 0;

  if (keepPracticeCps && st.practice && st.checkpoints.length > 0) {
    const cp = st.checkpoints[st.checkpoints.length - 1];
    st.px = cp.px;
    st.py = cp.py;
    st.vy = cp.vy;
    st.mode = cp.mode;
    st.shipCeil = cp.shipCeil;
    st.rotDeg = cp.rotDeg;
    st.onGround = cp.onGround;
    st.runCoins[0] = cp.coins[0];
    st.runCoins[1] = cp.coins[1];
    st.runCoins[2] = cp.coins[2];
    st.lastAutoCpX = cp.px;
    st.camY = Math.max(0, Math.min(200, cp.py - 165));
  } else {
    st.px = 0;
    st.py = 0;
    st.vy = 0;
    st.camY = 0;
    st.mode = 0;
    st.shipCeil = 300;
    st.rotDeg = 0;
    st.onGround = true;
    st.runCoins[0] = false;
    st.runCoins[1] = false;
    st.runCoins[2] = false;
    if (!keepPracticeCps) {
      st.checkpoints = [];
      st.attempts = 1;
      st.jumps = 0;
    }
    st.lastAutoCpX = 0;
  }
  const camX = st.px - PLAYER_SCREEN_X / SCALE;
  seekCursors(st, camX - 40);
  st.colorDirty = true;
}

export function queueJump(st) {
  st.jumpBuf = JUMP_BUF_SEC;
}

export function addCheckpoint(st) {
  if (!st.practice || st.dead || st.won) return false;
  st.checkpoints.push({
    px: st.px,
    py: st.py,
    vy: st.vy,
    mode: st.mode,
    shipCeil: st.shipCeil,
    rotDeg: st.rotDeg,
    onGround: st.onGround,
    coins: [st.runCoins[0], st.runCoins[1], st.runCoins[2]],
  });
  st.lastAutoCpX = st.px;
  if (st.checkpoints.length > 24) st.checkpoints.shift();
  return true;
}

export function removeCheckpoint(st) {
  if (!st.practice || st.checkpoints.length === 0) return false;
  st.checkpoints.pop();
  return true;
}

function killPlayer(st) {
  if (st.dead || st.won) return;
  st.dead = true;
  st.deathTimer = 0.20;
  st.attempts++;
}

function stepFixed(st, dt) {
  const lvl = st.level;
  const prevX = st.px;
  const prevY = st.py;

  st.px += SPEED_X * dt;
  st.animTime += dt;
  if (st.jumpBuf > 0) st.jumpBuf = Math.max(0, st.jumpBuf - dt);

  const cols = lvl.colors;
  while (st.cColor + 3 < cols.length && cols[st.cColor + 3] <= st.px) {
    st.cColor += 3;
    applyColorZone(st, st.cColor);
  }

  if (st.mode === 0) {
    if ((st.hold || st.jumpBuf > 0) && st.onGround) {
      st.vy = CUBE_JUMP_V;
      st.onGround = false;
      st.jumpBuf = 0;
      st.jumps++;
    }
    st.vy += CUBE_GRAV * dt;
    if (st.vy < -920) st.vy = -920;
    st.py += st.vy * dt;
    st.onGround = false;
  } else {
    st.jumpBuf = 0;
    st.vy += (st.hold ? SHIP_THRUST : SHIP_GRAV) * dt;
    if (st.vy > SHIP_MAX_V) st.vy = SHIP_MAX_V;
    if (st.vy < SHIP_MIN_V) st.vy = SHIP_MIN_V;
    st.py += st.vy * dt;
    st.onGround = false;
  }

  if (st.py <= 0) {
    st.py = 0;
    if (st.vy < 0) st.vy = 0;
    if (st.mode === 0) st.onGround = true;
  }

  if (st.mode === 1 && st.py + PLAYER_SIZE > st.shipCeil) {
    st.py = st.shipCeil - PLAYER_SIZE;
    if (st.vy > 0) st.vy = 0;
  }

  // Smooth vertical camera follow when jumping high or flying in Coin 3 corridor
  const targetCamY = Math.max(0, Math.min(200, st.py - 155));
  st.camY += (targetCamY - st.camY) * Math.min(1, dt * 8);

  const camLeft = st.px - PLAYER_SCREEN_X / SCALE - 60;
  while (st.cSolid < lvl.solids.length && lvl.solids[st.cSolid] + lvl.solids[st.cSolid + 2] < camLeft) st.cSolid += 5;
  while (st.cDeco < lvl.deco.length && lvl.deco[st.cDeco] + lvl.deco[st.cDeco + 2] < camLeft) st.cDeco += 4;
  while (st.cPit < lvl.pits.length && lvl.pits[st.cPit] + lvl.pits[st.cPit + 2] < camLeft) st.cPit += 5;
  while (st.cSpike < lvl.spikes.length && lvl.spikes[st.cSpike] + (lvl.spikes[st.cSpike + 4] - 1) * 30 + 24 < camLeft) st.cSpike += 5;
  while (st.cSDraw < lvl.spikeDraw.length && lvl.spikeDraw[st.cSDraw] + lvl.spikeDraw[st.cSDraw + 2] < camLeft) st.cSDraw += 8;
  while (st.cPortal < lvl.portals.length && lvl.portals[st.cPortal] + 45 < camLeft) st.cPortal += 4;
  while (st.cCoin < lvl.coins.length && lvl.coins[st.cCoin] + 24 < camLeft) st.cCoin += 3;

  const pL = st.px + 2;
  const pR = st.px + PLAYER_SIZE - 2;
  const pB = st.py;
  const pT = st.py + PLAYER_SIZE;

  const portals = lvl.portals;
  for (let i = st.cPortal; i < portals.length; i += 4) {
    const ptX = portals[i];
    if (ptX - 45 > pR) break;
    const ptY = portals[i + 1];
    const ptMode = portals[i + 2];
    const ptHoriz = portals[i + 3];
    const halfW = ptHoriz ? 45 : 18;
    const halfH = ptHoriz ? 24 : 60;
    if (pR > ptX - halfW && pL < ptX + halfW && pT > ptY - halfH && pB < ptY + halfH) {
      if (ptMode === 1) {
        if (st.mode !== 1) {
          st.mode = 1;
          st.onGround = false;
          st.vy = st.vy * 0.45;
          st.rotDeg = 0;
        }
        const targetCeil = ptHoriz ? Math.max(420, ptY + 105) : Math.max(300, Math.min(330, ptY + 150));
        if (targetCeil > st.shipCeil) st.shipCeil = targetCeil;
      } else if (ptMode === 0 && st.mode !== 0) {
        st.mode = 0;
        st.shipCeil = 300;
      }
    }
  }

  const solids = lvl.solids;
  for (let i = st.cSolid; i < solids.length; i += 5) {
    const bx = solids[i];
    if (bx > pR) break;
    const bw = solids[i + 2];
    if (bx + bw < pL) continue;
    const by = solids[i + 1];
    const bh = solids[i + 3];
    const bTop = by + bh;

    if (pT <= by + 1 || pB >= bTop - 1) continue;

    if (prevY >= bTop - 12 && st.vy <= 10) {
      st.py = bTop;
      st.vy = 0;
      if (st.mode === 0) st.onGround = true;
      continue;
    }

    if (st.mode === 1 && prevY + PLAYER_SIZE <= by + 12 && st.vy >= -10) {
      st.py = by - PLAYER_SIZE;
      st.vy = 0;
      continue;
    }

    if (prevX + PLAYER_SIZE - 2 <= bx + 10) {
      killPlayer(st);
      return;
    }
    if (st.mode === 0 && prevY + PLAYER_SIZE <= by + 10) {
      killPlayer(st);
      return;
    }
  }

  const hL = st.px + 6;
  const hR = st.px + PLAYER_SIZE - 6;
  const hB = st.py + 5;
  const hT = st.py + PLAYER_SIZE - 5;

  const pits = lvl.pits;
  for (let i = st.cPit; i < pits.length; i += 5) {
    const px0 = pits[i];
    if (px0 > hR) break;
    const pw = pits[i + 2];
    if (px0 + pw < hL) continue;
    const py0 = pits[i + 1];
    const ph = pits[i + 3];
    if (hR > px0 + 3 && hL < px0 + pw - 3 && hT > py0 + 1 && hB < py0 + ph - 2) {
      killPlayer(st);
      return;
    }
  }

  const spikes = lvl.spikes;
  for (let i = st.cSpike; i < spikes.length; i += 5) {
    const baseX = spikes[i];
    if (baseX - 12 > hR) break;
    const count = spikes[i + 4];
    if (baseX + (count - 1) * 30 + 12 < hL) continue;

    const sy = spikes[i + 1];
    const kind = spikes[i + 2];
    const flip = spikes[i + 3];

    let sB, sT, hw;
    if (kind === 0) {
      hw = 3.5;
      if (flip === 1) { sB = sy - 2; sT = sy + 11; }
      else if (flip === 2 || flip === 3) { sB = sy - 3.5; sT = sy + 3.5; hw = 11; }
      else { sB = sy - 11; sT = sy + 2; }
    } else if (kind === 1) {
      hw = 4;
      sB = flip === 1 ? sy - 2 : sy - 5;
      sT = flip === 1 ? sy + 5 : sy + 2;
    } else {
      hw = 3;
      sB = flip === 1 ? sy - 2 : sy - 6;
      sT = flip === 1 ? sy + 6 : sy + 2;
    }

    if (hT <= sB || hB >= sT) continue;
    for (let k = 0; k < count; k++) {
      const sx = baseX + k * 30;
      const sL = flip === 2 ? sx - 11 : flip === 3 ? sx - 2 : sx - hw;
      const sR = flip === 2 ? sx + 2 : flip === 3 ? sx + 11 : sx + hw;
      if (hR > sL && hL < sR) {
        killPlayer(st);
        return;
      }
    }
  }

  const coins = lvl.coins;
  for (let i = st.cCoin; i < coins.length; i += 3) {
    const cx = coins[i];
    if (cx - 26 > pR) break;
    const cy = coins[i + 1];
    const cIdx = coins[i + 2];
    if (st.runCoins[cIdx]) continue;
    if (pR > cx - 18 && pL < cx + 18 && pT > cy - 18 && pB < cy + 18) {
      st.runCoins[cIdx] = true;
    }
  }

  if (st.mode === 0) {
    if (st.onGround) {
      st.rotDeg = (Math.round(st.rotDeg / 90) * 90) % 360;
    } else {
      st.rotDeg = (st.rotDeg + 420 * dt) % 360;
    }
  }

  if (st.practice && st.autoCp && st.px - st.lastAutoCpX >= AUTO_CP_DIST) {
    if (st.onGround || (st.mode === 1 && Math.abs(st.vy) < 180)) {
      addCheckpoint(st);
    }
  }

  if (st.px >= lvl.finishX) {
    st.won = true;
    st.px = lvl.finishX;
  }
}

export function stepSimulation(st, rawDt) {
  if (st.won) return;
  const dt = Math.max(0, Math.min(MAX_FRAME_DT, rawDt));

  if (st.dead) {
    st.deathTimer -= dt;
    if (st.deathTimer <= 0) {
      resetRun(st, true);
    }
    return;
  }

  st.acc += dt;
  let guard = 0;
  while (st.acc >= FIXED_DT && guard < 8) {
    stepFixed(st, FIXED_DT);
    st.acc -= FIXED_DT;
    guard++;
    if (st.dead || st.won) {
      st.acc = 0;
      break;
    }
  }
}

export function getProgressPct(st) {
  return Math.max(0, Math.min(100, Math.floor((st.px / st.level.finishX) * 100)));
}

export function getCubeFrameIndex(st) {
  return Math.floor((((st.rotDeg % 360) + 360) % 360) / 45) % 8;
}

export function getShipFrameIndex(st) {
  if (st.vy > 190) return 0;
  if (st.vy > 60) return 1;
  if (st.vy > -60) return 2;
  if (st.vy > -190) return 3;
  return 4;
}
