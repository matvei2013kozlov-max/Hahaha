#!/usr/bin/env node
/**
 * Watch Dash — Safe Redmi Watch 5 / 6 RPK Builder
 *
 * Addresses real-device install/boot reboots on Xiaomi Vela OS watches:
 *  1. Compiles in production mode (minified JS, debug:false in manifest).
 *  2. Repacks ALL entries using ZIP_STORED (method=0) so the watch installer
 *     and runtime do not spike heap with zlib inflate allocations.
 *  3. Applies R1 tail alignment (ZIP comment padding so len(rpk) % 16 == 1)
 *     and cleanly re-signs with the toolkit's built-in RPK Sig Block 42 key.
 *  4. Re-verifies CRC-32 and SHA-256 of every entry after signing.
 */
'use strict';

const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const { createRequire } = require('module');

const ROOT = path.resolve(__dirname, '..');
const toolkit = path.join(ROOT, 'node_modules', 'aiot-toolkit');
const req = createRequire(path.join(toolkit, 'package.json'));
const JSZip = req('jszip');
const algorithmPath = req.resolve('@aiot-toolkit/packager/lib/signature/algorithm');
const { doSign } = require(algorithmPath);
const pemDir = path.join(path.dirname(algorithmPath), '../pem');
const privKey = fs.readFileSync(path.join(pemDir, 'private.pem'));
const certPem = fs.readFileSync(path.join(pemDir, 'certificate.pem'));

function footerOffset(buf) {
  for (let i = buf.length - 22; i >= 0; i--) {
    if (buf.readUInt32LE(i) === 0x06054b50) return i;
  }
  throw new Error('ZIP EOCD footer not found');
}

function stripAndPadUnsigned(signedBuf, padBytes) {
  const footer = footerOffset(signedBuf);
  const central = signedBuf.readUInt32LE(footer + 16);
  if (signedBuf.subarray(central - 16, central).toString() !== 'RPK Sig Block 42') {
    throw new Error('Expected signed RPK Sig Block 42');
  }
  const blockLen = Number(signedBuf.readBigUInt64LE(central - 24)) + 8;
  const start = central - blockLen;
  if (start < 0 || signedBuf.readBigUInt64LE(start) + 8n !== BigInt(blockLen)) {
    throw new Error('Invalid RPK signature block bounds');
  }
  const oldCommentLen = signedBuf.readUInt16LE(footer + 20);
  const unsigned = Buffer.concat([
    signedBuf.subarray(0, start),
    signedBuf.subarray(central),
    Buffer.alloc(padBytes, 0x20),
  ]);
  const unsignedFooter = footer - blockLen;
  unsigned.writeUInt32LE(start, unsignedFooter + 16);
  unsigned.writeUInt16LE(oldCommentLen + padBytes, unsignedFooter + 20);
  return unsigned;
}

async function repackStoredAndAlign(rpkPath) {
  const original = fs.readFileSync(rpkPath);
  const origZip = await JSZip.loadAsync(original, { checkCRC32: true });

  // Rebuild clean archive with 100% ZIP_STORED (zero inflate needed on watch!)
  const cleanZip = new JSZip();
  const filesMeta = [];
  const names = Object.keys(origZip.files).sort();

  for (const name of names) {
    const entry = origZip.files[name];
    if (entry.dir) continue;
    const data = await entry.async('nodebuffer');
    const hash = crypto.createHash('sha256').update(data).digest();
    filesMeta.push({ name, hash });
    cleanZip.file(name, data, { compression: 'STORE', createFolders: true });
  }

  const unsignedStored = await cleanZip.generateAsync({
    type: 'nodebuffer',
    compression: 'STORE',
  });

  // First sign to measure exact signed length
  let signed = doSign(unsignedStored, filesMeta, privKey, certPem);
  if (!Buffer.isBuffer(signed)) throw new Error('doSign failed');

  // Apply R1 tail alignment: len(rpk) % 16 === 1
  const extra = (1 - (signed.length % 16) + 16) % 16;
  if (extra > 0) {
    const paddedUnsigned = stripAndPadUnsigned(signed, extra);
    signed = doSign(paddedUnsigned, filesMeta, privKey, certPem);
    if (!Buffer.isBuffer(signed)) throw new Error('Re-sign after R1 pad failed');
  }

  if (signed.length % 16 !== 1) {
    throw new Error(`R1 alignment failed: len % 16 = ${signed.length % 16}`);
  }
  if (signed.length >= 25_000_000) {
    throw new Error(`RPK exceeds 25 MB watch limit: ${signed.length}`);
  }

  // Verify CRC-32 and SHA-256 payload integrity on final signed buffer
  const verified = await JSZip.loadAsync(signed, { checkCRC32: true });
  for (const f of filesMeta) {
    const vData = await verified.file(f.name).async('nodebuffer');
    const vHash = crypto.createHash('sha256').update(vData).digest();
    if (!vHash.equals(f.hash)) {
      throw new Error(`Payload hash mismatch after repack: ${f.name}`);
    }
  }

  fs.writeFileSync(rpkPath, signed);
  console.log(
    `[build-rpk] Safe repack OK: ${signed.length.toLocaleString()} B | len%16=${signed.length % 16} | files=${filesMeta.length} (100% ZIP_STORED) | extraPad=${extra}B`
  );
}

async function main() {
  process.chdir(ROOT);
  const { compile } = require(path.join(toolkit, 'lib/commands/compile'));
  const phase = process.argv.includes('--dev') ? 'dev' : 'prod';
  console.log(`[build-rpk] Compiling native/${phase} with aiot-toolkit...`);
  const result = await compile('native', phase, false, { signMode: 'BUILD' });
  if (result.compileError || (result.stats && result.stats.hasErrors())) {
    throw new Error('aiot-toolkit compile failed');
  }

  const manifest = JSON.parse(fs.readFileSync(path.join(ROOT, 'src', 'manifest.json'), 'utf8'));
  const distDir = path.join(ROOT, 'dist');
  const expectedName = `${manifest.package}.debug.${manifest.versionName}.rpk`;
  let rpkPath = path.join(distDir, expectedName);
  if (!fs.existsSync(rpkPath)) {
    const found = fs.readdirSync(distDir).find((f) => f.endsWith('.rpk'));
    if (!found) throw new Error('No .rpk produced in dist/');
    rpkPath = path.join(distDir, found);
  }

  await repackStoredAndAlign(rpkPath);
  console.log(`[build-rpk] Output ready: ${rpkPath}`);
}

main().catch((err) => {
  console.error('[build-rpk] ERROR:', err.message || err);
  process.exit(1);
});
