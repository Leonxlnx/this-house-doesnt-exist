// Lightmaps for the graphics card: half float pictures (numpy .npy) -> BC6H, 1 byte per texel, real HDR, no visible steps.
// An 8 bit map with rgb = sqrt(v / scale) has only about 30 levels for a normal wall next to a bright window: that shows as patches.
//
//   node tools/lightmap_pack.mjs in.npy out.bc6 [in2.npy out2.bc6 ...] [--check]
//   import { packLightmap } from './lightmap_pack.mjs'     packLightmap(npy, out, {bottomUp: true}) -> {width, height, bytes, ms}
//
// npy: float16 or float32, height x width x 3, linear values. bottomUp: the first row is the bottom row (Blender pictures).
// File: "HLM1", then uint32 width, height, format (1 = BC6H unsigned), then the blocks, first row = top. Reader: app/src/world/textures.js.
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const W4 = [0, 4, 9, 13, 17, 21, 26, 30, 34, 38, 43, 47, 51, 55, 60, 64];
/** One region, 4 bit indices. Both ends with 12 bits when they are close to each other (nearly always), else 11, else 10. */
const MODES = [{ id: 0x0b, bits: 12, delta: 127 }, { id: 0x07, bits: 11, delta: 255 }, { id: 0x03, bits: 10, delta: 0 }];

export function halfToFloat(h) { const e = (h >> 10) & 31, m = h & 1023; return (h & 0x8000 ? -1 : 1) * (e === 0 ? m * 2 ** -24 : e === 31 ? (m ? NaN : Infinity) : (1 + m / 1024) * 2 ** (e - 15)); }
const f32 = new Float32Array(1), u32 = new Uint32Array(f32.buffer);
export function floatToHalf(v) {
  if (!(v > 0)) return 0; if (v >= 65504) return 0x7bff; f32[0] = v; const x = u32[0], e = (x >>> 23) - 112;
  if (e <= 0) return Math.round(v * 2 ** 24); const h = (e << 10) + ((x >>> 13) & 1023) + ((x >>> 12) & 1); return Math.min(h, 0x7bff);
}

/** Height x width x 3 numbers from a .npy file, as positive half floats (bit patterns). */
export function readNpy(file) {
  const b = fs.readFileSync(file); if (b.toString('latin1', 1, 6) !== 'NUMPY') throw new Error(`${file} is not a .npy file`);
  const v = b[6], len = v === 1 ? b.readUInt16LE(8) : b.readUInt32LE(8), at = (v === 1 ? 10 : 12) + len, head = b.toString('latin1', v === 1 ? 10 : 12, at);
  const type = /'descr':\s*'([^']+)'/.exec(head)?.[1], shape = /'shape':\s*\(([^)]*)\)/.exec(head)?.[1].split(',').map((s) => s.trim()).filter(Boolean).map(Number);
  if (/'fortran_order':\s*True/.test(head) || shape?.length !== 3 || shape[2] !== 3 || !['<f2', '<f4'].includes(type)) throw new Error(`${file}: expected <f2 or <f4, height x width x 3, got ${head.trim()}`);
  const n = shape[0] * shape[1] * 3, raw = b.buffer.slice(b.byteOffset + at, b.byteOffset + at + n * (type === '<f2' ? 2 : 4)), half = new Uint16Array(n);
  if (type === '<f2') { const s = new Uint16Array(raw); for (let i = 0; i < n; i++) { const h = s[i]; half[i] = h & 0x8000 || (h & 0x7fff) > 0x7c00 ? 0 : Math.min(h, 0x7bff); } } else { const s = new Float32Array(raw); for (let i = 0; i < n; i++) half[i] = floatToHalf(s[i]); }
  return { height: shape[0], width: shape[1], half };
}

const expand = (q, bits) => (q <= 0 ? 0 : q >= (1 << bits) - 1 ? 0xffff : ((q << 16) + 0x8000) >> bits);     // endpoint code -> 16 bit value the hardware blends
const code = (v, bits) => Math.min(Math.max(Math.round((v * (1 << bits)) / 65536 - 0.5), 0), (1 << bits) - 1);

/**
 * BC6H (unsigned) of a picture given as half float bit patterns. Works on the bit patterns themselves: they are close to a logarithm
 * of the light, so the error is the same share of the value in dark and bright places.
 */
export function encodeBC6H(half, width, height, { bottomUp = false } = {}) {
  const bw = Math.ceil(width / 4), bh = Math.ceil(height / 4), out = Buffer.alloc(bw * bh * 16), p = new Float64Array(48), idx = new Uint8Array(16), best = new Uint8Array(16), lo = [0, 0, 0], hi = [0, 0, 0], qa = [0, 0, 0], qb = [0, 0, 0], ea = [0, 0, 0], eb = [0, 0, 0];
  let block = 0;
  for (let by = 0; by < bh; by++) for (let bx = 0; bx < bw; bx++, block++) {
    for (let j = 0; j < 4; j++) for (let i = 0; i < 4; i++) {
      const y = Math.min(by * 4 + j, height - 1), x = Math.min(bx * 4 + i, width - 1), s = ((bottomUp ? height - 1 - y : y) * width + x) * 3, k = (j * 4 + i) * 3;
      for (let c = 0; c < 3; c++) p[k + c] = (half[s + c] * 64 + 32) / 31;
    }
    ends(p, lo, hi);
    let done = false;
    for (const m of MODES) {
      let err = Infinity, same = true;
      for (let round = 0; round < 3; round++) {
        for (let c = 0; c < 3; c++) { qa[c] = code(lo[c], m.bits); qb[c] = code(hi[c], m.bits); }
        if (m.delta && Math.max(Math.abs(qa[0] - qb[0]), Math.abs(qa[1] - qb[1]), Math.abs(qa[2] - qb[2])) > m.delta) { same = round > 0; if (!same) break; else { err = err < Infinity ? err : Infinity; break; } }
        const e = pick(p, qa, qb, m.bits, idx, ea, eb); if (e >= err) break;
        err = e; best.set(idx); m.a = [...qa]; m.b = [...qb]; if (e < 1 || !refine(p, idx, lo, hi)) break;
      }
      if (err === Infinity) { ends(p, lo, hi); continue; }
      write(out, block * 16, m, m.a, m.b, best); done = true; break;
    }
    if (!done) throw new Error('block without a mode');
  }
  return out;
}

/** Ends of the longest axis through the 16 colours. */
function ends(p, lo, hi) {
  let mr = 0, mg = 0, mb = 0; for (let i = 0; i < 48; i += 3) { mr += p[i]; mg += p[i + 1]; mb += p[i + 2]; } mr /= 16; mg /= 16; mb /= 16;
  let xx = 0, xy = 0, xz = 0, yy = 0, yz = 0, zz = 0; for (let i = 0; i < 48; i += 3) { const r = p[i] - mr, g = p[i + 1] - mg, b = p[i + 2] - mb; xx += r * r; xy += r * g; xz += r * b; yy += g * g; yz += g * b; zz += b * b; }
  let x = 0.5, y = 0.7, z = 0.5; for (let k = 0; k < 6; k++) { const a = xx * x + xy * y + xz * z, b = xy * x + yy * y + yz * z, c = xz * x + yz * y + zz * z, l = Math.hypot(a, b, c); if (l < 1e-9) break; x = a / l; y = b / l; z = c / l; }
  const l = Math.hypot(x, y, z); x /= l; y /= l; z /= l; let t0 = Infinity, t1 = -Infinity; for (let i = 0; i < 48; i += 3) { const t = (p[i] - mr) * x + (p[i + 1] - mg) * y + (p[i + 2] - mb) * z; if (t < t0) t0 = t; if (t > t1) t1 = t; }
  lo[0] = mr + x * t0; lo[1] = mg + y * t0; lo[2] = mb + z * t0; hi[0] = mr + x * t1; hi[1] = mg + y * t1; hi[2] = mb + z * t1;
}
/** Best index per texel for two quantized ends. Returns the squared error. */
function pick(p, qa, qb, bits, idx, ea, eb) {
  let d2 = 0, sum = 0; for (let c = 0; c < 3; c++) { ea[c] = expand(qa[c], bits); eb[c] = expand(qb[c], bits); d2 += (eb[c] - ea[c]) ** 2; }
  for (let i = 0; i < 16; i++) {
    const k = i * 3, t = d2 ? ((p[k] - ea[0]) * (eb[0] - ea[0]) + (p[k + 1] - ea[1]) * (eb[1] - ea[1]) + (p[k + 2] - ea[2]) * (eb[2] - ea[2])) / d2 : 0, near = Math.min(Math.max(Math.round(t * 15), 0), 15); let e0 = Infinity;
    for (let n = Math.max(near - 1, 0); n <= Math.min(near + 1, 15); n++) { let e = 0; for (let c = 0; c < 3; c++) e += ((ea[c] * (64 - W4[n]) + eb[c] * W4[n] + 32) / 64 - p[k + c]) ** 2; if (e < e0) { e0 = e; idx[i] = n; } }
    sum += e0;
  }
  return sum;
}
/** Least squares: the two ends that fit the chosen indices best. */
function refine(p, idx, lo, hi) {
  let aa = 0, ab = 0, bb = 0; const ax = [0, 0, 0], bx = [0, 0, 0]; for (let i = 0; i < 16; i++) { const w = W4[idx[i]] / 64, v = 1 - w; aa += v * v; ab += v * w; bb += w * w; for (let c = 0; c < 3; c++) { ax[c] += v * p[i * 3 + c]; bx[c] += w * p[i * 3 + c]; } }
  const det = aa * bb - ab * ab; if (Math.abs(det) < 1e-6) return false; for (let c = 0; c < 3; c++) { lo[c] = (ax[c] * bb - bx[c] * ab) / det; hi[c] = (bx[c] * aa - ax[c] * ab) / det; } return true;
}

function write(out, at, m, a, b, idx) {
  if (idx[0] > 7) { const t = a; a = b; b = t; for (let i = 0; i < 16; i++) idx[i] = 15 - idx[i]; }       // the first index is stored with 3 bits
  let pos = 0; const put = (v, n) => { for (let i = 0; i < n; i++, pos++) if ((v >> i) & 1) out[at + (pos >> 3)] |= 1 << (pos & 7); };
  put(m.id, 5); for (let c = 0; c < 3; c++) put(a[c] & 1023, 10);
  if (!m.delta) for (let c = 0; c < 3; c++) put(b[c], 10);
  else for (let c = 0; c < 3; c++) { put((b[c] - a[c]) & (m.bits === 12 ? 255 : 511), m.bits === 12 ? 8 : 9); if (m.bits === 12) put(a[c] >> 11, 1); put((a[c] >> 10) & 1, 1); }
  for (let i = 0; i < 16; i++) put(idx[i], i ? 4 : 3);
}

export function packLightmap(npy, out, { bottomUp = true } = {}) {
  const t = Date.now(), { width, height, half } = readNpy(npy), head = Buffer.alloc(16); head.write('HLM1', 0, 'latin1'); head.writeUInt32LE(width, 4); head.writeUInt32LE(height, 8); head.writeUInt32LE(1, 12);
  const data = encodeBC6H(half, width, height, { bottomUp }), tmp = `${out}.${process.pid}.tmp`; fs.mkdirSync(path.dirname(path.resolve(out)), { recursive: true });
  fs.writeFileSync(tmp, Buffer.concat([head, data])); fs.renameSync(tmp, out); return { width, height, bytes: data.length + 16, ms: Date.now() - t };
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const files = process.argv.slice(2).filter((a) => !a.startsWith('--')); if (!files.length || files.length % 2) { console.error('usage: node tools/lightmap_pack.mjs in.npy out.bc6 [...] [--check]'); process.exit(2); }
  for (let i = 0; i < files.length; i += 2) {
    const r = packLightmap(files[i], files[i + 1]); console.log(`${files[i + 1]}: ${r.width}x${r.height}, ${(r.bytes / 1048576).toFixed(1)} MB, ${r.ms} ms`);
    if (process.argv.includes('--check')) { const { decodeBC6H } = await import(pathToFileURL(path.resolve(import.meta.dirname, '../app/src/world/bc6h.js')).href), s = readNpy(files[i]), d = decodeBC6H(new Uint8Array(fs.readFileSync(files[i + 1])).subarray(16), s.width, s.height); let worst = 0, sum = 0, n = 0; for (let y = 0; y < s.height; y++) for (let x = 0; x < s.width; x++) for (let c = 0; c < 3; c++) { const a = halfToFloat(s.half[((s.height - 1 - y) * s.width + x) * 3 + c]), b = halfToFloat(d[(y * s.width + x) * 4 + c]); if (a < 1e-3) continue; const e = Math.abs(a - b) / a; sum += e; n++; if (e > worst) worst = e; } console.log(`  error: mean ${((sum / n) * 100).toFixed(3)} %, worst ${(worst * 100).toFixed(1)} %`); }
  }
}
