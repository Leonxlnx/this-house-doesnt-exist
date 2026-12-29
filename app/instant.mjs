// The whole house in one small file per room: everything one sees from a normal place, in few corners, with its baked light, ready to be copied to the card (src/world/instant.js draws it before
// anything else is there, and wherever a real room has not come yet).
//   node app/instant.mjs [room ...] [--force] [--sun]      writes build/instant/<room>.bin, sun.bin and index.json out of build/rooms, build/lm, build/probes, build/tex. Only rooms whose files changed.
// How a room gets small: (1) the room as the app shows it (tidy.js, moves.js), shut doors; (2) every shape as coarse as its distance allows; (3) what no eye reaches from the places where one stands
// (inside of cabinets, undersides, backs) is found with a small picture in all directions from each of them, and left out; (4) pictures of materials at the size they are seen at, plain ones as a colour;
// (5) light map at half size, light of loose things in their corners, the soft shadow under and between them in both (instant_shade.mjs); (6) differences instead of numbers, low and high bytes apart, gzip.
// File: "HIN1", uint32 length of the JSON, JSON {parts: {name: [from, bytes, ...]}, ...}, the parts. Reader: src/world/instant_worker.js.
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import crypto from 'node:crypto';
import { spawn } from 'node:child_process';
import { fileURLToPath, pathToFileURL } from 'node:url';
import * as THREE from 'three';
import { MeshoptDecoder, MeshoptSimplifier, MeshoptEncoder } from 'meshoptimizer';
import { unpackRoom } from './src/world/packed.js';
import { buildRoom } from './src/world/roomfile.js';
import { createTidy } from './src/world/tidy.js';
import { createMoves } from './src/world/moves.js';
import { ProbeVolume } from './src/world/light.js';
import { housePlan } from './src/world/plan.js';
import { decodeBC6H } from './src/world/bc6h.js';
import { encodeBC6H, halfToFloat, floatToHalf } from '../tools/lightmap_pack.mjs';
import { photos, placesOf, nearOf, skyOf, SKY, SIZE as PHOTO, LEVELS, SHOT } from './instant_photos.mjs';
import { sun as sunOf } from './src/world/instant_worker.js';
import { caster, REACH } from './instant_shade.mjs';

const APP = path.dirname(fileURLToPath(import.meta.url)), BUILD = path.resolve(APP, '../build'), OUT = path.resolve(process.env.INSTANT_OUT ?? path.join(BUILD, 'instant'));      // INSTANT_OUT: another folder, to try something without anybody seeing it
export const VERSION = 9;                      // one more whenever the files are made in another way
const SHARP = 0.002, SHARP_OUT = 0.006, NEAR_OUT = 2.5;       // metres a shape may be off per metre of distance: 0.0008 is one pixel of 1920. Outdoors it is seen later than the rooms and never for long
const LEAVES = 230e3;                          // triangles of leaves a room outdoors may have before it is known which are seen
const CARD = 0.011;                           // leaves smaller than this (radius by distance) become fewer and larger
const LEAST = 0.0016, MOST = 0.35;             // metres, near and far
const TINY = 0.0022;                           // radius by distance below which a thing is left out
const RES = 352, NEAR = 0.03;                  // the small pictures that find out what is seen
const TIERS = [512, 256, 128];                 // sizes of the pictures of materials
const PICTURES = { in: 1100e3, out: 1500e3 };   // bytes of them per room, without gzip
const PIECE = 5000;                            // triangles that are drawn or left out together
const PLAIN = 5.5;                             // of 255: a picture whose colours differ less is one colour
const OUTER = new Set(['op_clad_black', 'op_garage_paint']);      // records.js
const SKIP = new Set(['glass', 'water']);
const WOODY = /_core$|bark|twig|stem|_wood$|sheath|_far(_[a-z])?$|_clip$|_net$|_skin$/;      // of type 'foliage' but no leaves: the dark inside of a hedge was thinned out like them and what was left became twice as large, a green board before the kitchen window
/** What stands in the picture at the start position and one step beyond it. */
export const START = ['f1_foyer', 'f1_dining', 'f1_kitchen', 'f1_living', 'f1_study', 'f2_hall'];
export const FIRST = ['f1_foyer', 'f1_dining', 'f1_kitchen', 'f1_living', 'f1_study', 'f2_hall', 'ext_yard', 'ext_house', 'ext_street'];

const read = (p) => fs.readFileSync(path.join(BUILD, p)), json = (p, def = null) => { try { return JSON.parse(read(p)); } catch { return def; } }, mine = (p, def = null) => { try { return JSON.parse(fs.readFileSync(path.join(OUT, p))); } catch { return def; } };
const lin = (c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4), LIN = Float32Array.from({ length: 256 }, (_, i) => lin(i / 255));
const gam = (v) => (v <= 0.0031308 ? v * 12.92 : 1.055 * v ** (1 / 2.4) - 0.055);
const list3 = (c, def) => (Array.isArray(c) ? c : typeof c === 'number' ? [c, c, c] : def);

// ------------------------------------------------------------------ pictures: BC7 of the build -> numbers -> BC1
const P2 = [0xcccc, 0x8888, 0xeeee, 0xecc8, 0xc880, 0xfeec, 0xfec8, 0xec80, 0xc800, 0xffec, 0xfe80, 0xe800, 0xffe8, 0xff00, 0xfff0, 0xf000, 0xf710, 0x008e, 0x7100, 0x08ce, 0x008c, 0x7310, 0x3100, 0x8cce, 0x088c, 0x3110, 0x6666, 0x366c, 0x17e8, 0x0ff0, 0x718e, 0x399c, 0xaaaa, 0xf0f0, 0x5a5a, 0x33cc, 0x3c3c, 0x55aa, 0x9696, 0xa55a, 0x73ce, 0x13c8, 0x324c, 0x3bdc, 0x6996, 0xc33c, 0x9966, 0x0660, 0x0272, 0x04e4, 0x4e40, 0x2720, 0xc936, 0x936c, 0x39c6, 0x639c, 0x9336, 0x9cc6, 0x817e, 0xe718, 0xccf0, 0x0fcc, 0x7744, 0xee22];
const A2 = [15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 2, 8, 2, 2, 8, 8, 15, 2, 8, 2, 2, 8, 8, 2, 2, 15, 15, 6, 8, 2, 8, 15, 15, 2, 8, 2, 2, 2, 15, 15, 6, 6, 2, 6, 8, 15, 15, 2, 2, 15, 15, 15, 15, 15, 2, 2, 15];
const WT = { 2: [0, 21, 43, 64], 3: [0, 9, 18, 27, 37, 46, 55, 64], 4: [0, 4, 9, 13, 17, 21, 26, 30, 34, 38, 43, 47, 51, 55, 60, 64] };
/** RGBA of a BC7 picture. The build uses the modes 1, 3, 5, 6 and 7 only; another one becomes grey and is counted. */
export function decodeBC7(b, w, h, odd = null) {
  const out = new Uint8Array(w * h * 4), bw = Math.max(1, Math.ceil(w / 4)), bh = Math.max(1, Math.ceil(h / 4)), e = new Int32Array(16), px = new Uint8Array(64); let at = 0, bit = 0;
  const W4 = new Uint32Array(5), get = (n) => { const i = bit >> 5, q = bit & 31; bit += n; return (q + n > 32 ? (W4[i] >>> q) | (W4[i + 1] << (32 - q)) : W4[i] >>> q) & ((1 << n) - 1); }, wide = (v, n) => (v << (8 - n)) | (v >> (2 * n - 8));
  for (let by = 0; by < bh; by++) for (let bx = 0; bx < bw; bx++, at += 16) {
    bit = 0; for (let i = 0; i < 4; i++) W4[i] = b[at + i * 4] | (b[at + i * 4 + 1] << 8) | (b[at + i * 4 + 2] << 16) | (b[at + i * 4 + 3] << 24); let mode = 0; while (mode < 8 && !get(1)) mode++;
    if (mode === 6 || mode === 5) {
      const rot = mode === 5 ? get(2) : 0; for (let c = 0; c < 3; c++) { e[c] = get(7); e[4 + c] = get(7); } const an = mode === 6 ? 7 : 8; e[3] = get(an); e[7] = get(an);
      if (mode === 6) { const p0 = get(1), p1 = get(1); for (let c = 0; c < 4; c++) { e[c] = (e[c] << 1) | p0; e[4 + c] = (e[4 + c] << 1) | p1; } } else for (let c = 0; c < 3; c++) { e[c] = wide(e[c], 7); e[4 + c] = wide(e[4 + c], 7); }
      const n = mode === 6 ? 4 : 2, W = WT[n]; for (let i = 0; i < 16; i++) { const k = W[get(i ? n : n - 1)]; for (let c = 0; c < (mode === 6 ? 4 : 3); c++) px[i * 4 + c] = ((64 - k) * e[c] + k * e[4 + c] + 32) >> 6; }
      if (mode === 5) for (let i = 0; i < 16; i++) { const k = W[get(i ? 2 : 1)]; px[i * 4 + 3] = ((64 - k) * e[3] + k * e[7] + 32) >> 6; if (rot) { const t = px[i * 4 + 3]; px[i * 4 + 3] = px[i * 4 + rot - 1]; px[i * 4 + rot - 1] = t; } }
    } else if (mode === 1 || mode === 3 || mode === 7) {
      const part = get(6), nb = mode === 1 ? 6 : mode === 3 ? 7 : 5, n = mode === 1 ? 3 : 2, W = WT[n], ends = [[], [], [], []]; for (let c = 0; c < (mode === 7 ? 4 : 3); c++) for (let q = 0; q < 4; q++) ends[q][c] = get(nb);
      const p = []; if (mode === 1) { const a = get(1), z = get(1); p.push(a, a, z, z); } else for (let q = 0; q < 4; q++) p.push(get(1));
      for (let q = 0; q < 4; q++) for (let c = 0; c < 4; c++) ends[q][c] = c === 3 && mode !== 7 ? 255 : wide((ends[q][c] << 1) | p[q], nb + 1);
      for (let i = 0; i < 16; i++) { const s = (P2[part] >> i) & 1, k = W[get(i === 0 || (s && i === A2[part]) ? n - 1 : n)], a = ends[s * 2], z = ends[s * 2 + 1]; for (let c = 0; c < 4; c++) px[i * 4 + c] = ((64 - k) * a[c] + k * z[c] + 32) >> 6; }
    } else { px.fill(128); if (odd) odd.n = (odd.n ?? 0) + 1; }
    for (let y = 0; y < 4; y++) for (let x = 0; x < 4; x++) { const X = bx * 4 + x, Y = by * 4 + y; if (X < w && Y < h) { const o = (Y * w + X) * 4, i = (y * 4 + x) * 4; out[o] = px[i]; out[o + 1] = px[i + 1]; out[o + 2] = px[i + 2]; out[o + 3] = px[i + 3]; } }
  }
  return out;
}
const big = (b, o) => Number(b.readBigUInt64LE(o)), pictures = new Map(), odd = {}; let missed = 0;
/** One size of a picture of the build, the smallest that is at least `size` along its longer side: {w, h, px, W, H}. */
function picture(p, size) {
  const key = `${p}|${size}`; let r = pictures.get(key); if (r !== undefined) return r;
  try {
    const b = read(p), W = b.readUInt32LE(20), H = b.readUInt32LE(24), n = Math.max(1, b.readUInt32LE(40)); let k = 0; while (k < n - 1 && Math.max(W >> (k + 1), H >> (k + 1)) >= size) k++; const w = Math.max(1, W >> k), h = Math.max(1, H >> k), o = big(b, 80 + 24 * k), s = big(b, 88 + 24 * k), d = b.subarray(o, o + s);
    r = { w, h, W, H, px: decodeBC7(b.readUInt32LE(44) === 2 ? zlib.zstdDecompressSync(d) : d, w, h, odd) };
  } catch (e) { console.log(`  picture ${p}: ${e.message}`); missed++; r = null; }
  pictures.set(key, r); return r;
}
/** Mean (linear when srgb) and spread (0..255) of a picture. */
function meanOf(p, srgb) {
  const t = p && picture(p, 64); if (!t) return null; const m = [0, 0, 0, 0], q = [0, 0, 0], n = t.w * t.h; let wsum = 0; for (let i = 0; i < n; i++) { const a = srgb ? t.px[i * 4 + 3] / 255 : 1; wsum += a; for (let c = 0; c < 3; c++) { const v = t.px[i * 4 + c]; m[c] += (srgb ? LIN[v] : v / 255) * a; q[c] += v; } m[3] += t.px[i * 4 + 3] / 255; }
  let dev = 0; for (let i = 0; i < n; i++) for (let c = 0; c < 3; c++) dev += (t.px[i * 4 + c] - q[c] / n) ** 2; wsum = Math.max(wsum, 1e-3); return { rgb: [m[0] / wsum, m[1] / wsum, m[2] / wsum], a: m[3] / n, dev: Math.sqrt(dev / n / 3) };
}
/** Any size to S x S, areas averaged. */
function squared(t, S) {
  const out = new Float32Array(S * S * 4); for (let y = 0; y < S; y++) { const y0 = (y * t.h) / S, y1 = ((y + 1) * t.h) / S; for (let x = 0; x < S; x++) {
    const x0 = (x * t.w) / S, x1 = ((x + 1) * t.w) / S, o = (y * S + x) * 4; let sum = 0, al = 0;
    for (let j = Math.floor(y0); j < Math.max(y1, Math.floor(y0) + 1) - 1e-6; j++) for (let i = Math.floor(x0); i < Math.max(x1, Math.floor(x0) + 1) - 1e-6; i++) { const q = (Math.min(j, t.h - 1) * t.w + Math.min(i, t.w - 1)) * 4, w = 0.02 + t.px[q + 3]; for (let c = 0; c < 3; c++) out[o + c] += LIN[t.px[q + c]] * w; al += t.px[q + 3]; sum += w; out[o + 3]++; }
    for (let c = 0; c < 3; c++) out[o + c] /= sum; out[o + 3] = al / out[o + 3];
  } } return out;
}
/** Linear floats S x S -> BC1 blocks (1 bit of alpha when cut). */
export function encodeBC1(f, S, cut = false) {
  const n = Math.max(1, S >> 2), out = Buffer.alloc(n * n * 8), p = new Float64Array(48), al = new Uint8Array(16); let at = 0; const g = new Float32Array(S * S * 3); for (let i = 0; i < S * S; i++) for (let c = 0; c < 3; c++) g[i * 3 + c] = 255 * gam(f[i * 4 + c]);
  const q565 = (r, G, b) => (Math.min(31, Math.max(0, Math.round((r * 31) / 255))) << 11) | (Math.min(63, Math.max(0, Math.round((G * 63) / 255))) << 5) | Math.min(31, Math.max(0, Math.round((b * 31) / 255))), un = (v) => [((v >> 11) * 255) / 31, (((v >> 5) & 63) * 255) / 63, ((v & 31) * 255) / 31];
  for (let by = 0; by < n; by++) for (let bx = 0; bx < n; bx++, at += 8) {
    let mr = 0, mg = 0, mb = 0, k = 0, holes = 0; for (let y = 0; y < 4; y++) for (let x = 0; x < 4; x++) { const i = Math.min(by * 4 + y, S - 1) * S + Math.min(bx * 4 + x, S - 1), o = (y * 4 + x) * 3; p[o] = g[i * 3]; p[o + 1] = g[i * 3 + 1]; p[o + 2] = g[i * 3 + 2]; const a = cut && f[i * 4 + 3] < 115 ? 0 : 1; al[y * 4 + x] = a; if (a) { mr += p[o]; mg += p[o + 1]; mb += p[o + 2]; k++; } else holes++; }
    if (!k) { out.writeUInt16LE(0, at); out.writeUInt16LE(0xffff, at + 2); out.writeUInt32LE(0xffffffff, at + 4); continue; } mr /= k; mg /= k; mb /= k;
    let xx = 0, xy = 0, xz = 0, yy = 0, yz = 0, zz = 0; for (let i = 0; i < 16; i++) if (al[i]) { const r = p[i * 3] - mr, G = p[i * 3 + 1] - mg, b = p[i * 3 + 2] - mb; xx += r * r; xy += r * G; xz += r * b; yy += G * G; yz += G * b; zz += b * b; }
    let x = 0.6, y = 0.6, z = 0.5; for (let r = 0; r < 5; r++) { const a = xx * x + xy * y + xz * z, b = xy * x + yy * y + yz * z, c = xz * x + yz * y + zz * z, l = Math.hypot(a, b, c); if (l < 1e-6) break; x = a / l; y = b / l; z = c / l; }
    let t0 = 1e9, t1 = -1e9; for (let i = 0; i < 16; i++) if (al[i]) { const t = (p[i * 3] - mr) * x + (p[i * 3 + 1] - mg) * y + (p[i * 3 + 2] - mb) * z; if (t < t0) t0 = t; if (t > t1) t1 = t; } const in_ = (t1 - t0) / 32; t0 += in_; t1 -= in_;
    let a = q565(mr + x * t1, mg + y * t1, mb + z * t1), b = q565(mr + x * t0, mg + y * t0, mb + z * t0); if (holes ? a > b : a < b) { const t = a; a = b; b = t; } const A = un(a), B = un(b), pal = holes ? [A, B, A.map((v, c) => (v + B[c]) / 2)] : a === b ? [A] : [A, B, A.map((v, c) => (2 * v + B[c]) / 3), A.map((v, c) => (v + 2 * B[c]) / 3)];
    let bits = 0; for (let i = 0; i < 16; i++) { let best = 3; if (al[i]) { let e0 = 1e9; for (let c = 0; c < pal.length; c++) { const e = (p[i * 3] - pal[c][0]) ** 2 + (p[i * 3 + 1] - pal[c][1]) ** 2 + (p[i * 3 + 2] - pal[c][2]) ** 2; if (e < e0) { e0 = e; best = c; } } } bits = (bits | (best << (i * 2))) >>> 0; if (i === 15) bits >>>= 0; }
    out.writeUInt16LE(a, at); out.writeUInt16LE(b, at + 2); out.writeUInt32LE(bits >>> 0, at + 4);
  }
  return out;
}
const half2 = (f, S) => { const s = S >> 1, o = new Float32Array(s * s * 4); for (let y = 0; y < s; y++) for (let x = 0; x < s; x++) for (let c = 0; c < 4; c++) { const i = (y * 2 * S + x * 2) * 4 + c; o[(y * s + x) * 4 + c] = (f[i] + f[i + 4] + f[i + S * 4] + f[i + S * 4 + 4]) / 4; } return o; };
/** All sizes of a layer, largest first, down to 4 x 4. */
function layer(p, S, cut) {      // made once for all rooms: build/instant/keep/pics
  const at = path.join(OUT, 'keep', 'pics', `${sha([p, stat(p), S, cut].join('|'))}.bin`); try { const b = fs.readFileSync(at), out = []; let o = 0; for (let s = S; s >= 4; s >>= 1) { out.push(b.subarray(o, o + (s * s) / 2)); o += (s * s) / 2; } if (o === b.length) return out; } catch { /* not there yet */ }
  const l = layer_(p, S, cut); if (l) { fs.mkdirSync(path.dirname(at), { recursive: true }); put(at, Buffer.concat(l)); } return l;
}
function layer_(p, S, cut) { const t = picture(p, S); if (!t) return null; let f = squared(t, S), s = S; const out = []; for (;;) { out.push(encodeBC1(f, s, cut)); if (s === 4) break; f = half2(f, s); s >>= 1; } return out; }
const bytesOf = (S) => { let n = 0; for (let s = S; s >= 4; s >>= 1) n += (s * s) / 2; return n; };

// ------------------------------------------------------------------ the house and its rooms
const sys = { params: new URLSearchParams(''), state: { get: () => undefined }, report: (w, e) => console.log(`  ${w}: ${e?.message ?? e}`) };
let M = null, defs = null, house = null, plan = null, tidyFile = null, movesFile = null; const probes = new Map();
export async function open() {
  if (M) return; M = json('manifest.json'); const d = json(M.materials ?? 'materials.json'); defs = d.materials ?? d; house = JSON.parse(fs.readFileSync(path.resolve(APP, '../spec/house.json'))); plan = housePlan(house); tidyFile = json('tidy.json'); movesFile = json('moves.json', { rooms: {}, older: {} });
  await Promise.all([MeshoptDecoder.ready, MeshoptSimplifier.ready, MeshoptEncoder.ready]); MeshoptSimplifier.useExperimentalFeatures = true;
}
const infoOf = (id) => M.rooms.find((r) => r.id === id), outdoors = (id) => id.startsWith('ext_');
function volume(id) { let v = probes.get(id); if (v === undefined) { const p = infoOf(id)?.probes; try { v = p ? new ProbeVolume(json(p)) : null; } catch (e) { console.log(`  probes ${id}: ${e.message}`); v = null; } probes.set(id, v); } return v; }
const hsOf = (n) => { const h = n.userData.hs; if (!h) return {}; if (typeof h !== 'string') return h; try { return JSON.parse(h); } catch { return {}; } };

/** The room as the app shows it at level 2: [{g, name, m, prop, thing}]. */
export function furnished(id) {
  const info = infoOf(id), b = read(info.glb), T = createTidy(sys), V = createMoves(sys, movesFile), done = (g) => { for (;;) { const r = g.next(); if (r.done) return r.value; } }; T.use(tidyFile);
  let p = unpackRoom(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength), MeshoptDecoder); if (!p) throw new Error(`${id}: not a file of the pack step`); p = done(T.thin(id, p, info.v)) ?? p; const group = done(buildRoom(p)); group.updateMatrixWorld(true); done(T.clear(id, group, info.v)); done(V.lay(group, { id, info })); group.updateMatrixWorld(true);
  const list = [], walk = (n, prop, part) => {
    const u = n.userData, name = u.name ?? n.name; if (/^(col|tuck)_/.test(name) || !n.visible) return; const hs = hsOf(n); if (hs.prop) prop = true; if (hs.joint) part = true;
    if (n.isMesh && n.geometry.index && n.geometry.index.count) list.push({ g: n.geometry, name: (n.material?.name ?? '').replace(/\.\d{3}$/, ''), m: n.matrixWorld, prop, part }); for (const c of n.children) walk(c, prop, part);
  };
  for (const c of group.children) walk(c, false, false); return list;
}

/** Places from which this room is looked at: eyes on a grid inside, a step beyond its doorways and windows. For the open air: round the house, garden, street. [x, y, z] in three axes. */
export function eyesOf(id) {
  const out = [], add = (x, y, z) => out.push([x, y, z]);
  if (outdoors(id)) {
    const near = id === 'ext_house' ? [[-2, -4], [2, -3.5], [6.3, -2.2], [10, -3.5], [14, -4], [19.5, -4], [25, -2], [25.5, 6], [22, 12], [17, 14], [12, 14.5], [8, 13], [4, 13], [0, 14], [-2.5, 9], [-2.5, 3], [6, -9], [18, -9], [10, 20], [5, -20]] : id === 'ext_yard' ? [[-3, 14], [3, 13], [8, 13], [14, 14], [20, 14], [3, 19], [10, 20], [18, 20], [6, 27], [16, 28], [27, 12], [27, 0], [-4, 4], [-4, -4], [6, -4], [14, -5], [22, -5], [-10, -9], [6, -10], [20, -10], [34, -8]] : [[-14, -11.5], [-4, -11], [6, -10], [16, -11], [28, -11.5], [6, -20], [-10, -20], [22, -20], [0, 5], [12, 14], [42, -14], [-30, -14]];
    for (const [x, y] of near) add(x, 1.5 - 0.5, -y); if (id !== 'ext_street') for (const [x, y, z] of [[8, 11.2, 1.6], [13, 11.2, 1.6], [2.5, 11.2, 1.6], [3, 6.4, 5], [12, 11.2, 5], [6, 0.6, 5], [2, 0.6, 1.6], [15.4, 8, 1.6]]) add(x, z, -y); else for (const [x, y, z] of [[6, 0.6, 5], [2, 0.6, 1.6], [12, 11, 5]]) add(x, z, -y);
    // and half a step behind every window and glass door of the house: a hedge at the kitchen window was seen from nowhere and lost its leaves
    if (id !== 'ext_street') for (const l of plan.links.values()) for (const p of l) if (p.b === 'outside' && !p.solid) { const x = p.center.x - p.normal.x * 0.5, z = p.center.z - p.normal.z * 0.5, y = Math.min(p.box.min.y + 1.5, p.box.max.y - 0.2), k = [x, Math.max(y, p.center.y - 0.4), z]; if (!out.some((e) => Math.hypot(e[0] - k[0], e[1] - k[1], e[2] - k[2]) < 1.8)) out.push(k); }
    return out;
  }
  const r = plan.rooms.get(id), floor = r.level === 'garage' ? -0.4 : { f1: 0, f2: 3.4, f3: 6.49 }[r.level] ?? 0; let k = 0;
  for (const b of r.boxes) { const f = Math.max(b.min.y + 0.3, floor), nx = Math.max(1, Math.round((b.max.x - b.min.x - 0.6) / 1.5)), nz = Math.max(1, Math.round((b.max.z - b.min.z - 0.6) / 1.5)); for (let i = 0; i < nx; i++) for (let j = 0; j < nz; j++) add(b.min.x + 0.3 + ((i + 0.5) / nx) * (b.max.x - b.min.x - 0.6), f + (k++ % 3 === 2 ? 1.15 : 1.62), b.min.z + 0.3 + ((j + 0.5) / nz) * (b.max.z - b.min.z - 0.6)); }
  for (const p of plan.links.get(id) ?? []) { const n = p.normal.clone().multiplyScalar(p.a === id ? 1 : -1), y = Math.min(p.box.min.y + 1.6, p.box.max.y - 0.15); for (const d of p.b === 'outside' ? [0.8] : [0.5, 2.5]) add(p.center.x + n.x * d, y, p.center.z + n.z * d); }
  return out;
}

// ------------------------------------------------------------------ what is seen
/** pos: corners of the room, idx: triangles, eyes. hits: pixels per triangle, the most any single eye sees... summed over all of them. */
export function look(pos, idx, eyes, res = RES) {
  const nt = idx.length / 3, hits = new Uint32Array(nt), zb = new Float32Array(res * res), ib = new Int32Array(res * res), nv = pos.length / 3, X = new Float32Array(nv), Y = new Float32Array(nv), Z = new Float32Array(nv), R = res / 2, sx = new Float64Array(4), sy = new Float64Array(4), sz = new Float64Array(4), q = new Float64Array(12);
  for (const e of eyes) {
    for (let i = 0; i < nv; i++) { X[i] = pos[i * 3] - e[0]; Y[i] = pos[i * 3 + 1] - e[1]; Z[i] = pos[i * 3 + 2] - e[2]; }
    for (let face = 0; face < 6; face++) {
      const D = face < 2 ? X : face < 4 ? Y : Z, U = face < 2 ? Y : face < 4 ? Z : X, V = face < 2 ? Z : face < 4 ? X : Y, s = face & 1 ? -1 : 1; zb.fill(0); ib.fill(-1);
      for (let t = 0, i = 0; t < nt; t++, i += 3) {
        const a = idx[i], b = idx[i + 1], c = idx[i + 2], da = D[a] * s, db = D[b] * s, dc = D[c] * s; if (da < NEAR && db < NEAR && dc < NEAR) continue;
        const ua = U[a], ub = U[b], uc = U[c], va = V[a], vb = V[b], vc = V[c]; if ((ua > da && ub > db && uc > dc) || (-ua > da && -ub > db && -uc > dc) || (va > da && vb > db && vc > dc) || (-va > da && -vb > db && -vc > dc)) continue;
        let n = 0; const put = (u, v, d) => { sx[n] = (u / d + 1) * R; sy[n] = (v / d + 1) * R; sz[n] = 1 / d; n++; };
        if (da >= NEAR && db >= NEAR && dc >= NEAR) { put(ua, va, da); put(ub, vb, db); put(uc, vc, dc); }
        else { q[0] = ua; q[1] = va; q[2] = da; q[3] = ub; q[4] = vb; q[5] = db; q[6] = uc; q[7] = vc; q[8] = dc; for (let k = 0; k < 3; k++) { const g = k * 3, h = ((k + 1) % 3) * 3, d0 = q[g + 2], d1 = q[h + 2]; if (d0 >= NEAR) put(q[g], q[g + 1], d0); if ((d0 >= NEAR) !== (d1 >= NEAR)) { const f = (NEAR - d0) / (d1 - d0); put(q[g] + (q[h] - q[g]) * f, q[g + 1] + (q[h + 1] - q[g + 1]) * f, NEAR); } } }
        for (let f = 2; f < n; f++) {
          const x0 = sx[0], y0 = sy[0], x1 = sx[f - 1], y1 = sy[f - 1], x2 = sx[f], y2 = sy[f]; let area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0); if (area === 0) continue; const inv = 1 / area;
          const lx = Math.max(0, Math.ceil(Math.min(x0, x1, x2) - 0.5)), hx = Math.min(res - 1, Math.floor(Math.max(x0, x1, x2) - 0.5)), ly = Math.max(0, Math.ceil(Math.min(y0, y1, y2) - 0.5)), hy = Math.min(res - 1, Math.floor(Math.max(y0, y1, y2) - 0.5)); if (lx > hx || ly > hy) continue;
          const ax = (y1 - y2) * inv, bx = (y2 - y0) * inv, cx = (y0 - y1) * inv, ay = (x2 - x1) * inv, by = (x0 - x2) * inv, cy = (x1 - x0) * inv, z0 = sz[0], z1 = sz[f - 1], z2 = sz[f];
          for (let y = ly; y <= hy; y++) {
            let w0 = ((x1 - lx - 0.5) * (y2 - y - 0.5) - (x2 - lx - 0.5) * (y1 - y - 0.5)) * inv, w1 = ((x2 - lx - 0.5) * (y0 - y - 0.5) - (x0 - lx - 0.5) * (y2 - y - 0.5)) * inv, w2 = 1 - w0 - w1;
            for (let x = lx, o = y * res + lx; x <= hx; x++, o++) { if (w0 >= -1e-9 && w1 >= -1e-9 && w2 >= -1e-9) { const z = w0 * z0 + w1 * z1 + w2 * z2; if (z > zb[o]) { zb[o] = z; ib[o] = t; } } w0 += ax; w1 += bx; w2 += cx; }
          }
          void ay; void by; void cy;
        }
      }
      for (let o = 0; o < ib.length; o++) if (ib[o] >= 0) hits[ib[o]]++;
    }
  }
  return hits;
}

// ------------------------------------------------------------------ shapes
const uvMatrix = (d) => { const s = Array.isArray(d.size) ? d.size : [d.size ?? 1, d.size ?? 1], a = ((d.rotate ?? 0) * Math.PI) / 180, c = Math.cos(a), n = Math.sin(a), x = s[0] || 1, y = s[1] || 1; return [c / x, n / x, -n / x, -n / y, c / y, 1 - c / y]; };
const floats = (a, w) => { const n = a.count, out = new Float32Array(n * w); for (let i = 0; i < n; i++) { out[i * w] = a.getX(i); if (w > 1) out[i * w + 1] = a.getY(i); if (w > 2) out[i * w + 2] = a.getZ(i); } return out; };
/** The numbers of a geometry, once. */
function plainOf(g) { return (g.hin ??= { pos: floats(g.attributes.position, 3), nor: g.attributes.normal ? floats(g.attributes.normal, 3) : null, uv: g.attributes.uv ? floats(g.attributes.uv, 2) : null, uv1: g.attributes.uv1 ? floats(g.attributes.uv1, 2) : null, idx: new Uint32Array(g.index.array), made: new Map() }); }
/** Metres per picture. */
function spread(idx, pos, uv, m) { let A = 0, B = 0; for (let i = 0; i < idx.length; i += 3) { const a = idx[i], b = idx[i + 1], c = idx[i + 2], x1 = pos[b * 3] - pos[a * 3], y1 = pos[b * 3 + 1] - pos[a * 3 + 1], z1 = pos[b * 3 + 2] - pos[a * 3 + 2], x2 = pos[c * 3] - pos[a * 3], y2 = pos[c * 3 + 1] - pos[a * 3 + 1], z2 = pos[c * 3 + 2] - pos[a * 3 + 2]; A += Math.hypot(y1 * z2 - z1 * y2, z1 * x2 - x1 * z2, x1 * y2 - y1 * x2); B += Math.abs((uv[b * 2] - uv[a * 2]) * (uv[c * 2 + 1] - uv[a * 2 + 1]) - (uv[c * 2] - uv[a * 2]) * (uv[b * 2 + 1] - uv[a * 2 + 1])); } const k = m ? Math.abs(m[0] * m[4] - m[1] * m[3]) : 1; return B * k > 1e-12 ? Math.sqrt(A / (B * k)) : 0; }
function coarser(P, scale, err, flat, light) {
  if (P.idx.length < 60) return P.idx; const step = 2 ** (Math.round(Math.log2(err / scale) * 2) / 2), key = `${step}|${flat}|${light}`; let r = P.made.get(key); if (r) return r;
  const n = P.pos.length / 3, size = MeshoptSimplifier.getScale(P.pos, 3); if (!(size > 0)) return P.idx; const att = new Float32Array(n * 7), wide = flat || !P.uv ? 0 : (P.wide ??= spread(P.idx, P.pos, P.uv, null)), wl = light && P.uv1 ? (P.wl ??= spread(P.idx, P.pos, P.uv1, null)) : 0;
  for (let i = 0; i < n; i++) { if (P.nor) { att[i * 7] = P.nor[i * 3]; att[i * 7 + 1] = P.nor[i * 3 + 1]; att[i * 7 + 2] = P.nor[i * 3 + 2]; } if (wide) { att[i * 7 + 3] = P.uv[i * 2]; att[i * 7 + 4] = P.uv[i * 2 + 1]; } if (wl) { att[i * 7 + 5] = P.uv1[i * 2]; att[i * 7 + 6] = P.uv1[i * 2 + 1]; } }
  const bend = ((light ? 14 : 6) * step) / size, su = Math.min((0.4 * wide) / size, 50), sl = Math.min((0.25 * wl) / size, 50); const [o] = MeshoptSimplifier.simplifyWithAttributes(P.idx, P.pos, 3, att, 7, [bend, bend, bend, su, su, sl, sl], null, 0, step, ['ErrorAbsolute', 'Prune']);
  r = o.length >= P.idx.length ? P.idx : o; P.made.set(key, r); return r;
}

/** Leaves far away: fewer cards, each as much larger as others are missing. The same ones every time. */
function cards(P) {
  const n = P.pos.length / 3; if (!P.cards) {
    const up = new Int32Array(n).map((_, i) => i), top = (i) => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; }; for (let i = 0; i < P.idx.length; i += 3) { const a = top(P.idx[i]), b = top(P.idx[i + 1]), c = top(P.idx[i + 2]); up[b] = a; up[c] = a; }
    const nr = new Map(), of = new Int32Array(n), box = []; for (let i = 0; i < n; i++) { const t = top(i); let k = nr.get(t); if (k === undefined) { nr.set(t, (k = box.length)); box.push([1e9, 1e9, 1e9, -1e9, -1e9, -1e9]); } of[i] = k; const b = box[k]; for (let q = 0; q < 3; q++) { const x = P.pos[i * 3 + q]; if (x < b[q]) b[q] = x; if (x > b[q + 3]) b[q + 3] = x; } }
    const size = box.map((b) => Math.hypot(b[3] - b[0], b[4] - b[1], b[5] - b[2]) / 2).sort((a, b) => a - b); P.cards = { of, box, size: size[size.length >> 1] ?? 0 };
  }
  return P.cards;
}
/** Share of the leaves that stays at this distance. */
const share = (P, scale, d) => { const C = cards(P); return C.box.length < 24 ? 1 : Math.min(Math.max(((C.size * scale) / d / CARD) ** 2, 0.12), 1); };
function thinned(P, scale, d, less = 1) {
  const C = cards(P), n = P.pos.length / 3; if (C.box.length < 24) return P; const keep = 2 ** (Math.round(Math.log2(Math.max(share(P, scale, d) * less, 0.04)) * 2) / 2); if (keep > 0.8) return P; const key = `thin${keep}`; let r = P.made.get(key); if (r) return r;
  const grow = Math.min(1 / Math.sqrt(keep), 2.1), stay = C.box.map((_, k) => (k * 0.6180339887) % 1 < keep), pos = P.pos.slice(); for (let i = 0; i < n; i++) if (stay[C.of[i]]) { const b = C.box[C.of[i]]; for (let q = 0; q < 3; q++) { const m = (b[q] + b[q + 3]) / 2; pos[i * 3 + q] = m + (pos[i * 3 + q] - m) * grow; } }
  const idx = []; for (let i = 0; i < P.idx.length; i += 3) if (stay[C.of[P.idx[i]]]) idx.push(P.idx[i], P.idx[i + 1], P.idx[i + 2]); P.made.set(key, (r = { ...P, pos, idx: Uint32Array.from(idx), made: new Map(), cards: { of: C.of, box: C.box, size: C.size * grow }, wide: undefined })); return r;
}

/** What the shader has to know of a material. */
function lookOf(name) {
  const d = defs[name] ?? { color: [0.75, 0.75, 0.74], rough: 0.6 }, type = d.type ?? 'standard'; let rgb = list3(d.col ? d.tint : d.color ?? d.tint, [1, 1, 1]).map(lin); const orm = meanOf(d.orm, false), col = meanOf(d.col, true), r = d.rough ?? 0.5, pair = Array.isArray(r);
  const lo = orm ? (pair ? r[0] : d.roughMap === false ? r : 0) : pair ? (r[0] + r[1]) / 2 : r, hi = orm ? (pair ? r[1] : d.roughMap === false ? r : 1) : lo; let rough = Math.max(0.02, orm ? lo + (hi - lo) * orm.rgb[1] : lo), metal = (d.metalMap ? (orm ? orm.rgb[2] : 1) : d.metal ?? 0), ao = orm ? 1 + (orm.rgb[0] - 1) * (d.aoStrength ?? 1) : 1, f0 = d.ior ? ((d.ior - 1) / (d.ior + 1)) ** 2 : 0.04;
  if (type === 'mirror') { rgb = [0.9, 0.92, 0.91]; metal = 1; rough = 0.05; } if (type === 'screen' && !d.col) { rgb = [0.012, 0.012, 0.013]; rough = Math.min(rough, 0.1); }
  const cut = type === 'foliage' || type === 'decal' || !!d.alpha, through = type === 'foliage' ? Math.min(d.translucency ?? 0.3, 0.5) : type === 'fabric' ? (typeof d.translucency === 'number' ? d.translucency : /curtain|drape|sheer|voile/i.test(name) ? 0.3 : /shade/i.test(name) ? 0.35 : 0) : 0;
  const flat = !d.col || !col || (col.dev < (/^floor_/.test(name) ? 0 : PLAIN) && !(cut && col.a < 0.97)); const even = flat && col && !cut ? rgb : null; if (flat && col) rgb = rgb.map((v, c) => v * col.rgb[c]); if (/_core$/.test(name) && type === 'foliage') rgb = rgb.map((v) => Math.min(v * 2.5, 0.5));      // the dark inside of a hedge, of which one sees more than there: fewer leaves
  if (d.clearcoat > 0.3) { rough = Math.min(rough, 0.3); }
  return { name, type, leaf: type === 'foliage' && !WOODY.test(name), rgb, rough, metal, ao, f0, cut: cut && !flat, through, flat, even, col: d.col, uv: uvMatrix(d), alpha: col?.a ?? 1, dev: col?.dev ?? 0 };
}

const enc7 = (r, g, b) => { const x = enc9e5(r, g, b), f = (v) => Math.min((v + 2) & ~3, 508); return (f(x & 511) | (f((x >>> 9) & 511) << 9) | (f((x >>> 18) & 511) << 18) | (x & 0xf8000000)) >>> 0; };      // light in a corner, to 0.8 %
const enc9e5 = (r, g, b) => { const M9 = 511, m = Math.max(r, g, b, 0); if (!(m > 1e-9)) return 0; let e = Math.max(-16, Math.floor(Math.log2(Math.min(m, 65000)))) + 1; let d = 2 ** (e - 9); if (Math.round(m / d) > M9) { d *= 2; e++; } const q = (v) => Math.min(M9, Math.max(0, Math.round(v / d))); return (q(r) | (q(g) << 9) | (q(b) << 18) | ((e + 15) << 27)) >>> 0; };

/** One room: {file: Buffer, facts, soup: {pos, idx, cut}: what takes the sun away}. */
export function make(id, { log = () => {} } = {}) {
  const info = infoOf(id), out = outdoors(id), t0 = Date.now(), eyes = eyesOf(id), list = furnished(id), looks = new Map(), T = {}, tick = (k) => { T[k] = ((Date.now() - t0) / 1000).toFixed(1); }, own = volume(id), sky = volume('ext_yard') ?? volume('ext_house'); tick('open');
  const look1 = (n) => { let l = looks.get(n); if (!l) looks.set(n, (l = { ...lookOf(n), nr: looks.size, px: 0, near: 1e9, wide: 0 })); return l; }, c = new THREE.Vector3(), near = (p) => { let d = 1e9; for (const e of eyes) { const x = Math.hypot(p.x - e[0], p.y - e[1], p.z - e[2]); if (x < d) d = x; } return d; };
  // ---- every shape as coarse as one can get away with
  const parts = [], soup = []; let before = 0, corners = 0, count = 0;
  const far = (o) => { if (!o.g.boundingSphere) o.g.computeBoundingSphere(); const s = o.g.boundingSphere, scale = o.m.getMaxScaleOnAxis(), r = s.radius * scale; return { scale, r, d: Math.max(near(c.copy(s.center).applyMatrix4(o.m)) - r, out ? NEAR_OUT : 0.35) }; };
  let less = 1; if (out) { let n = 0; for (const o of list) if (look1(o.name).leaf) { const { scale, r, d } = far(o); if (r / d >= TINY) n += (o.g.index.count / 3) * share(plainOf(o.g), scale, d); } less = Math.min(1, LEAVES / Math.max(n, 1)); }
  for (const o of list) {
    const L = look1(o.name); if (SKIP.has(L.type)) continue; const { scale, r, d } = far(o); before += o.g.index.count / 3;
    const casts = !(L.type === 'decal' || L.type === 'mirror' || defs[o.name]?.castShadow === false); if (r / d < TINY && !(casts && r > 0.05)) continue; const { leaf } = L, P = leaf ? thinned(plainOf(o.g), scale, d, less) : plainOf(o.g), err = Math.min(Math.max(LEAST, (out ? SHARP_OUT : SHARP) * Math.min(d, 60)), MOST);
    const idx = leaf && !(L.cut) ? coarser(P, scale, Math.min(err, 0.012), true, false) : coarser(P, scale, err, L.flat, !o.prop && !!P.uv1); if (!idx.length) continue; parts.push({ o, L, P, idx, d, r, scale, casts, from: corners, first: count }); corners += P.pos.length / 3; count += idx.length;
  }
  tick('coarse');
  const pos = new Float32Array(corners * 3), idx = new Uint32Array(count), v = new THREE.Vector3(); for (const p of parts) { const e = p.o.m.elements, a = p.P.pos; for (let i = 0, k = p.from * 3; i < a.length; i += 3, k += 3) { const x = a[i], y = a[i + 1], z = a[i + 2]; pos[k] = e[0] * x + e[4] * y + e[8] * z + e[12]; pos[k + 1] = e[1] * x + e[5] * y + e[9] * z + e[13]; pos[k + 2] = e[2] * x + e[6] * y + e[10] * z + e[14]; } for (let i = 0; i < p.idx.length; i++) idx[p.first + i] = p.idx[i] + p.from; }
  // ---- what one sees of it
  const hits = look(pos, idx, eyes), live = new Uint8Array(corners); for (let t = 0; t < hits.length; t++) if (hits[t]) for (let q = 0; q < 3; q++) live[idx[t * 3 + q]] = 1; tick('seen');
  let min = [1e9, 1e9, 1e9], max = [-1e9, -1e9, -1e9]; const keep = [];
  for (const p of parts) {
    let px = 0; const l = [], eyed = [], n = p.idx.length / 3; p.eyed = eyed; for (let t = 0; t < n; t++) px += hits[p.first / 3 + t]; if (!px) { p.gone = true; continue; } p.L.px += px;
    for (let t = 0; t < n; t++) { const i = p.first + t * 3; if (hits[i / 3] || live[idx[i]] || live[idx[i + 1]] || live[idx[i + 2]]) { l.push(p.idx[t * 3], p.idx[t * 3 + 1], p.idx[t * 3 + 2]); eyed.push(hits[i / 3]); } }
    p.kept = Uint32Array.from(l); keep.push(p); if (p.d < p.L.near) p.L.near = p.d; if ((!p.L.flat || p.L.even) && p.P.uv) p.L.wide = Math.max(p.L.wide, spread(p.idx, p.P.pos, p.P.uv, p.L.uv) * p.scale); for (const i of l) for (let q = 0; q < 3; q++) { const x = pos[(p.from + i) * 3 + q]; if (x < min[q]) min[q] = x; if (x > max[q]) max[q] = x; }
  }
  // ---- pictures of the materials: how large, and which of them at all
  const used = [...looks.values()].filter((L) => L.px > 0); { const there = new Set(used.filter((L) => !L.flat).map((L) => L.col)); for (const L of used) if (L.flat && L.even && there.has(L.col)) { L.flat = false; L.rgb = L.even; } }      // an even picture that is on the card anyway costs nothing
  const pics = used.filter((L) => !L.flat).map((L) => { const need = L.wide / (Math.max(L.near, 1) * 0.0016); return { L, S: (/^floor_/.test(L.name) && START.includes(id)) || (need > 700 && L.px > 3000 * eyes.length) ? 512 : need > 170 && L.px > 150 * eyes.length ? 256 : 128 }; }); { const most = new Map(); for (const p of pics) { const k = `${p.L.col}|${p.L.cut}`; most.set(k, Math.max(most.get(k) ?? 0, p.S)); } for (const p of pics) p.S = most.get(`${p.L.col}|${p.L.cut}`); } const sum = () => { const seen = new Set(); let n = 0; for (const p of pics) { const k = `${p.L.col}|${p.S}|${p.L.cut}`; if (!p.drop && !seen.has(k)) { seen.add(k); n += bytesOf(p.S); } } return n; }, room = out ? PICTURES.out : PICTURES.in;
  pics.sort((a, b) => a.L.px * a.L.dev - b.L.px * b.L.dev); for (let round = 0; round < 2 && sum() > room; round++) for (const p of pics) { if (sum() <= room) break; if (p.S > 128) { const s = p.S >> 1; for (const q of pics) if (q.L.col === p.L.col && q.L.cut === p.L.cut && q.S > s) q.S = s; } } for (const p of pics) { if (sum() <= room) break; if (!p.L.cut) p.drop = true; }
  const tiers = TIERS.map(() => []), known = new Map(); for (const p of pics.reverse()) { const L = p.L; if (p.drop) { const m = meanOf(L.col, true); L.rgb = L.rgb.map((x, k) => x * m.rgb[k]); L.flat = true; continue; } const q = TIERS.indexOf(p.S), key = `${L.col}|${p.S}|${L.cut}`; let n = known.get(key); if (n === undefined) { const d = layer(L.col, p.S, L.cut); if (!d) { L.flat = true; continue; } n = tiers[q].length; tiers[q].push(d); known.set(key, n); } L.tier = q; L.layer = n; } tick('pictures');
  // ---- light of walls, floors, furniture
  const lm = !!info.lightmaps?.sky, outer = (n) => OUTER.has(n) || defs[n]?.outside === true, still = (p) => lm && !!p.P.uv1 && !p.o.prop && !outer(p.L.name); let every = null, loose = null;
  if (!out) { const how = new Float32Array(count / 3), few = new Float32Array(count / 3), ix = idx.slice(); for (const p of parts) { const w = p.L.type === 'decal' ? 0 : p.L.cut ? p.L.alpha : 1, b = p.o.prop, turned = p.o.m.determinant() < 0; for (let t = p.first / 3, e = t + p.idx.length / 3; t < e; t++) { how[t] = w; if (b) few[t] = w; if (turned) { const s = ix[t * 3 + 1]; ix[t * 3 + 1] = ix[t * 3 + 2]; ix[t * 3 + 2] = s; } } } every = caster(pos, ix, how); loose = caster(pos, ix, few); } tick('shadow');
  const light = lm ? relit(info.lightmaps.sky, keep.filter((p) => (p.baked = still(p))), pos, loose) : null; tick('light');
  // ---- corners as the card wants them: 20 bytes. Place 3 x u16, material u16 (bit 15: its light is in the corner, bit 14: and it comes from the light map) | normal, octahedral 2 x i16 | place in the picture 2 x i16 | light map 2 x u16, or light as 9995 in 32 bits
  const span = [0, 1, 2].map((q) => Math.max(max[q] - min[q], 1e-3)), n0 = keep.reduce((n, p) => n + p.kept.length, 0); let cap = 1 << 16; const row = new Uint16Array(10), i16 = new Int16Array(row.buffer), table = new Map(), groups = [[], [], []]; let data = new Uint16Array(cap * 10), nv = 0; void n0; const fine = span.map((s) => Math.max(1, 2 ** Math.floor(Math.log2((out ? 0.0008 : 0.0004) / (s / 65535)))));      // steps of a place: 0.4 mm
  for (const p of keep) if (!p.L.flat) { let m = 0; const uv = p.P.uv, k = p.L.uv, wrap = (p.shift = new Map()); void wrap; if (!uv) continue; let u0 = 1e9, v0 = 1e9; for (const i of p.kept) { const a = k[0] * uv[i * 2] + k[1] * uv[i * 2 + 1] + k[2], b = k[3] * uv[i * 2] + k[4] * uv[i * 2 + 1] + k[5]; if (a < u0) u0 = a; if (b < v0) v0 = b; } p.u0 = Math.floor(u0); p.v0 = Math.floor(v0); for (const i of p.kept) m = Math.max(m, Math.abs(k[0] * uv[i * 2] + k[1] * uv[i * 2 + 1] + k[2] - p.u0), Math.abs(k[3] * uv[i * 2] + k[4] * uv[i * 2 + 1] + k[5] - p.v0)); p.L.range = Math.max(p.L.range ?? 0.01, m); }
  const col = new THREE.Color(), nm = new THREE.Matrix3(), nn = new THREE.Vector3();
  for (const p of keep) {
    const { L, P, o } = p, e = o.m.elements, map = new Map(), shell = !o.prop && !o.part && p.r > 1.2, into = groups[L.cut ? 2 : shell ? 1 : 0], { baked } = p, vol = !out && outer(L.name) ? sky : own; nm.getNormalMatrix(o.m); const turned = o.m.determinant() < 0, leafy = L.leaf && P.cards?.box.length >= 24 ? new Map() : null;      // one light for a whole leaf

    const face = new THREE.Vector3(), e1 = new THREE.Vector3(), e2 = new THREE.Vector3(); let big = false, fkey = '', thin = false; const m3 = p.mean, lm3 = m3 ? m3[0] * 0.2126 + m3[1] * 0.7152 + m3[2] * 0.0722 : 0, even = m3 ? enc7(...m3) : 0;
    for (let q = 0; q < p.kept.length; q++) {
      if (q % 3 === 0) { const [a, b, d] = [p.kept[q], p.kept[q + 1], p.kept[q + 2]].map((j) => (p.from + j) * 3); e1.set(pos[b] - pos[a], pos[b + 1] - pos[a + 1], pos[b + 2] - pos[a + 2]); e2.set(pos[d] - pos[a], pos[d + 1] - pos[a + 1], pos[d + 2] - pos[a + 2]); big = L.type !== 'foliage' && Math.max(e1.lengthSq(), e2.lengthSq()) > 0.015; if (big) { face.crossVectors(e1, e2).normalize(); if (turned) face.negate(); fkey = `|${Math.round(face.x * 40)},${Math.round(face.y * 40)},${Math.round(face.z * 40)}`; }
        thin = false; if (m3) { const long = Math.sqrt(Math.max(e1.lengthSq(), e2.lengthSq(), v.copy(e1).sub(e2).lengthSq())), high = long > 0.12 ? v.crossVectors(e1, e2).length() / long : 1; if (high < 0.03) thin = high < 0.0016 * near(v.set((pos[a] + pos[b] + pos[d]) / 3, (pos[a + 1] + pos[b + 1] + pos[d + 1]) / 3, (pos[a + 2] + pos[b + 2] + pos[d + 2]) / 3)); } }
      const i = p.kept[turned ? (q % 3 === 1 ? q + 1 : q % 3 === 2 ? q - 1 : q) : q]; let bent = false; if (big && P.nor) { nn.set(P.nor[i * 3], P.nor[i * 3 + 1], P.nor[i * 3 + 2]).applyMatrix3(nm).normalize(); bent = Math.abs(nn.dot(face)) < 0.92; if (bent && nn.dot(face) < 0) nn.copy(face).negate(); else if (bent) nn.copy(face); } let plain = false; if (thin) { const g = i * 3, l = p.rgb[g] * 0.2126 + p.rgb[g + 1] * 0.7152 + p.rgb[g + 2] * 0.0722; plain = l < 0.75 * lm3 || l > 1.35 * lm3; } const id = bent || plain ? `${i}${bent ? fkey : ''}${plain ? '=' : ''}` : i; let k = map.get(id);
      if (k === undefined) {
        const w = (p.from + i) * 3; for (let a = 0; a < 3; a++) row[a] = Math.min(65535, Math.round((((pos[w + a] - min[a]) / span[a]) * 65535) / fine[a]) * fine[a]); if (!P.nor) nn.set(0, 1, 0); else if (!bent) nn.set(P.nor[i * 3], P.nor[i * 3 + 1], P.nor[i * 3 + 2]).applyMatrix3(nm).normalize();
        const s = Math.abs(nn.x) + Math.abs(nn.y) + Math.abs(nn.z) || 1; let ox = nn.x / s, oz = nn.z / s; if (nn.y < 0) { const a = (1 - Math.abs(oz)) * (ox >= 0 ? 1 : -1); oz = (1 - Math.abs(ox)) * (oz >= 0 ? 1 : -1); ox = a; } i16[4] = Math.round(ox * 511) * 64; i16[5] = Math.round(oz * 511) * 64;
        if (!L.flat && P.uv) { const m = L.uv, u = P.uv[i * 2], t = P.uv[i * 2 + 1]; i16[6] = Math.round(((m[0] * u + m[1] * t + m[2] - p.u0) / L.range) * 32767); i16[7] = Math.round(((m[3] * u + m[4] * t + m[5] - p.v0) / L.range) * 32767); } else row[6] = row[7] = 0;
        if (plain) { row[8] = even & 65535; row[9] = even >>> 16; row[3] = L.nr | 49152; } else if (baked) { const x = p.lit[i]; row[8] = x & 65535; row[9] = x >>> 16; row[3] = L.nr | (p.map[i] ? 0 : 49152); }
        else if (leafy && leafy.has(P.cards.of[i])) { const x = leafy.get(P.cards.of[i]); row[8] = x & 65535; row[9] = x >>> 16; row[3] = L.nr | 32768; }
        else { v.set(pos[w] + nn.x * 0.06, pos[w + 1] + nn.y * 0.06, pos[w + 2] + nn.z * 0.06); if (vol) { vol.sample(v, nn, col); if (L.through) { const back = vol.sample(v, nn.clone().negate()); col.lerp(back, L.through); } } else col.setRGB(0.3, 0.3, 0.3); if (every) col.multiplyScalar(every.open(pos[w], pos[w + 1], pos[w + 2], nn.x, nn.y, nn.z)); const x = enc7(col.r, col.g, col.b); row[8] = x & 65535; row[9] = x >>> 16; row[3] = L.nr | 32768; if (leafy) leafy.set(P.cards.of[i], x); }
        const key = row.join(); k = table.get(key); if (k === undefined) { k = nv++; table.set(key, k); if (nv > cap) { cap *= 2; const d = new Uint16Array(cap * 10); d.set(data); data = d; } data.set(row, k * 10); } map.set(id, k);
      }
      into.push(k);
    }
  }
  // materials that nobody sees leave the table
  const rows = new Float32Array(used.length * 12), at = new Map(); used.forEach((L, k) => { at.set(L.nr, k); rows.set([...L.rgb, L.metal, L.rough, L.ao, L.f0, L.flat ? -1 : L.tier * 256 + L.layer, L.range ?? 0, L.through, 0, L.cut ? 1 : 0], k * 12); }); for (let i = 0; i < nv; i++) { const m = data[i * 10 + 3]; data[i * 10 + 3] = at.get(m & 16383) | (m & 49152); }
  // ---- order of the triangles and corners: for the card and for gzip
  const lumps = (l) => { const out = [], n = l.length / 3, mid = new Float32Array(n * 3); for (let t = 0; t < n; t++) for (let q = 0; q < 3; q++) mid[t * 3 + q] = (data[l[t * 3] * 10 + q] * span[q] + data[l[t * 3 + 1] * 10 + q] * span[q] + data[l[t * 3 + 2] * 10 + q] * span[q]) / 3 / 65535; const split = (ts) => { if (ts.length <= PIECE) { out.push(ts.flatMap((t) => [l[t * 3], l[t * 3 + 1], l[t * 3 + 2]])); return; } const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (const t of ts) for (let q = 0; q < 3; q++) { const x = mid[t * 3 + q]; if (x < lo[q]) lo[q] = x; if (x > hi[q]) hi[q] = x; } const w = hi.map((x, q) => (x - lo[q]) * (q === 1 ? 0.5 : 1)), a = w.indexOf(Math.max(...w)); ts.sort((x, y) => mid[x * 3 + a] - mid[y * 3 + a]); const h = ts.length >> 1; split(ts.slice(0, h)); split(ts.slice(h)); }; if (n) split(Array.from({ length: n }, (_, t) => t)); return out; }, pieces = [];
  const clean = (l) => { const o = []; for (let i = 0; i < l.length; i += 3) if (l[i] !== l[i + 1] && l[i + 1] !== l[i + 2] && l[i] !== l[i + 2]) o.push(l[i], l[i + 1], l[i + 2]); return o; }, all = [], ranges = []; for (const g of groups) { const from = all.length; for (const l of lumps(clean(g))) { let r = new Uint32Array(0); r = Uint32Array.from(l); const back = [], to = new Map(); for (let i = 0; i < r.length; i++) { let k = to.get(r[i]); if (k === undefined) { to.set(r[i], (k = back.length)); back.push(r[i]); } r[i] = k; } const [remap, n] = MeshoptEncoder.reorderMesh(r, true, true); void n; const inv = []; for (let i = 0; i < remap.length; i++) if (remap[i] !== 0xffffffff) inv[remap[i]] = back[i]; for (let i = 0; i < r.length; i++) r[i] = inv[r[i]]; const lo = [65535, 65535, 65535], hi = [0, 0, 0]; for (const x of r) for (let q = 0; q < 3; q++) { const y = data[x * 10 + q]; if (y < lo[q]) lo[q] = y; if (y > hi[q]) hi[q] = y; } pieces.push([all.length, r.length, ...lo.map((y, q) => +(min[q] + (y / 65535) * span[q]).toFixed(2)), ...hi.map((y, q) => +(min[q] + (y / 65535) * span[q]).toFixed(2))]); for (const x of r) all.push(x); } ranges.push([from, all.length - from]); }
  const order = new Int32Array(nv).fill(-1), ix = new Uint32Array(all.length); let nk = 0; for (let i = 0; i < all.length; i++) { let k = order[all[i]]; if (k < 0) k = order[all[i]] = nk++; ix[i] = k; } const verts = new Uint16Array(nk * 10); for (let i = 0; i < nv; i++) if (order[i] >= 0) verts.set(data.subarray(i * 10, i * 10 + 10), order[i] * 10); tick('corners');
  const body = [], places = {}, put = (name, b, ...more) => { places[name] = [body.reduce((n, x) => n + x.length, 0), b.length, ...more]; body.push(b); };
  put('vertices', planes(verts, 10), nk); put('index', planes(nk > 65535 ? new Uint16Array(ix.buffer) : Uint16Array.from(ix), nk > 65535 ? 2 : 1), ix.length, nk > 65535 ? 4 : 2); put('table', Buffer.from(rows.buffer), used.length); TIERS.forEach((S, q) => { if (tiers[q].length) { const bl = [], deep = tiers[q][0].length; for (let k = 0; k < deep; k++) for (const l of tiers[q]) bl.push(l[k]); put(`t${S}`, split8(Buffer.concat(bl)), S, tiers[q].length, deep); } }); if (light) put('light', split16(light.data), light.w, light.h);
  const facts = { min, span, solid: ranges[0][1] + ranges[1][1], things: ranges[0][1], cut: ranges[2][1], pieces, corners: nk, parts: places }, head = Buffer.from(JSON.stringify(facts)), pre = Buffer.alloc(8); pre.write('HIN1', 0, 'latin1'); pre.writeUInt32LE(head.length, 4); const raw = Buffer.concat([pre, head, ...body]), file = zlib.gzipSync(raw, { level: 9 }); tick('file');
  // what takes the sun away: before anything was left out, because a roof nobody looks at from inside gives shade too
  for (const p of parts) if (p.casts) soup.push({ from: p.first, n: p.idx.length, L: p.L, p }); const S = { pos, idx, list: soup };
  if (process.env.SHOW) { const m = new Map(); for (const p of keep) { const x = m.get(p.L.name) ?? [0, 0, 0, 1e9, p.L.type]; x[0] += p.kept.length / 3; x[1] += p.o.g.index.count / 3; x[2]++; x[3] = Math.min(x[3], p.d); m.set(p.L.name, x); } log([...m].sort((a, b) => b[1][0] - a[1][0]).slice(0, 25).map(([n, x]) => `  ${n} ${x[4]} ${x[0]} of ${x[1]}, ${x[2]} meshes, nearest ${x[3].toFixed(1)}`).join('\n')); }
  const kb = (n) => Math.round(n / 1024); log(`${id}: ${list.length} meshes, ${Math.round(before)} triangles -> ${Math.round(count / 3)} -> ${ix.length / 3} seen (${facts.cut / 3} cut out), ${nk} corners, ${used.length} materials, pictures ${tiers.map((t, q) => `${t.length} x ${TIERS[q]}`).join(', ')}; file ${kb(file.length)} KB of ${kb(raw.length)} (corners ${kb(places.vertices[1])}, index ${kb(places.index[1])}, light ${kb(places.light?.[1] ?? 0)}), ${JSON.stringify(T)} s`);
  // colour of the light in the room, for its white
  const lit = new THREE.Color(0, 0, 0), side = new THREE.Color(); let many = 0; if (own && !out) for (const e of eyes.slice(0, 40)) for (const n of [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]]) { own.sample(v.set(...e), nn.set(...n), side); if (side.g > 1e-6) { lit.add(side); many++; } }
  return { file, facts: { ...(many ? { light: lit.toArray().map((x) => +(x / many).toFixed(6)) } : null), bytes: file.length, raw: raw.length, corners: nk, triangles: ix.length / 3, min, max }, soup: S };
}

// ---- numbers that pack well
const zig = (d) => { d = (d << 16) >> 16; return ((d << 1) ^ (d >> 15)) & 65535; };
/** u16 columns: difference to the row before, low bytes of a column together, then its high bytes. */
export function planes(a, w) { const n = a.length / w, out = Buffer.alloc(a.length * 2); let o = 0; for (let c = 0; c < w; c++) { let last = 0; for (let i = 0; i < n; i++) { const v = a[i * w + c], z = zig(v - last); last = v; out[o + i] = z & 255; out[o + n + i] = z >> 8; } o += n * 2; } return out; }
/** Blocks of 8 or 16 bytes: byte 0 of all of them, byte 1 ... */
function columns(b, w) { const n = b.length / w, out = Buffer.alloc(b.length); for (let c = 0; c < w; c++) for (let i = 0; i < n; i++) out[c * n + i] = b[i * w + c]; return out; }
const split8 = (b) => columns(b, 8), split16 = (b) => b;
/** The soft shadow of loose things on one piece of a light map, a value for every second point of it: (x, y) -> share of the light, or null when nothing stands near. */
function shadowOn(p, l, v, pos, loose, x0, y0, w, h) {
  const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (const i of v.keys()) for (let q = 0; q < 3; q++) { const x = pos[(p.from + i) * 3 + q]; if (x < lo[q]) lo[q] = x; if (x > hi[q]) hi[q] = x; } if (!loose.near(lo.map((x) => x - REACH), hi.map((x) => x + REACH))) return null;
  const nw = Math.max(1, Math.round(w / 2)), nh = Math.max(1, Math.round(h / 2)); let g = new Float32Array(nw * nh).fill(-1), least = 1, set = 0; const { nor } = p.P, e = p.o.m.elements;
  for (let i = 0; i < l.length; i += 3) {
    const c = [l[i], l[i + 1], l[i + 2]], [A, B, C] = c.map((j) => (p.from + j) * 3), X = c.map((j) => ((v.get(j)[3] - x0) / w) * nw - 0.5), Y = c.map((j) => ((v.get(j)[4] - y0) / h) * nh - 0.5), ux = pos[B] - pos[A], uy = pos[B + 1] - pos[A + 1], uz = pos[B + 2] - pos[A + 2], vx = pos[C] - pos[A], vy = pos[C + 1] - pos[A + 1], vz = pos[C + 2] - pos[A + 2]; let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx; const s = Math.hypot(nx, ny, nz); if (s < 1e-12) continue; nx /= s; ny /= s; nz /= s;
    if (nor) { let a = 0, b = 0, d = 0; for (const j of c) { a += nor[j * 3]; b += nor[j * 3 + 1]; d += nor[j * 3 + 2]; } if ((e[0] * a + e[4] * b + e[8] * d) * nx + (e[1] * a + e[5] * b + e[9] * d) * ny + (e[2] * a + e[6] * b + e[10] * d) * nz < 0) { nx = -nx; ny = -ny; nz = -nz; } }
    const one = (gx, gy, wa, wb, wc) => { const k = gy * nw + gx; if (g[k] >= 0) return; const x = pos[A] * wa + pos[B] * wb + pos[C] * wc, y = pos[A + 1] * wa + pos[B + 1] * wb + pos[C + 1] * wc, z = pos[A + 2] * wa + pos[B + 2] * wb + pos[C + 2] * wc, a = loose.near([x - REACH, y - REACH, z - REACH], [x + REACH, y + REACH, z + REACH]) ? 1 - 0.7 * (1 - loose.open(x, y, z, nx, ny, nz)) : 1; g[k] = a; set++; if (a < least) least = a; };
    const D = (X[1] - X[0]) * (Y[2] - Y[0]) - (X[2] - X[0]) * (Y[1] - Y[0]), xa = Math.max(0, Math.ceil(Math.min(...X))), xb = Math.min(nw - 1, Math.floor(Math.max(...X))), ya = Math.max(0, Math.ceil(Math.min(...Y))), yb = Math.min(nh - 1, Math.floor(Math.max(...Y))); let some = false;
    if (Math.abs(D) > 1e-9) for (let y = ya; y <= yb; y++) for (let x = xa; x <= xb; x++) { const wa = ((X[1] - x) * (Y[2] - y) - (X[2] - x) * (Y[1] - y)) / D, wb = ((X[2] - x) * (Y[0] - y) - (X[0] - x) * (Y[2] - y)) / D, wc = 1 - wa - wb; if (wa < -1e-6 || wb < -1e-6 || wc < -1e-6) continue; one(x, y, wa, wb, wc); some = true; }
    if (!some) one(Math.min(nw - 1, Math.max(0, Math.round((X[0] + X[1] + X[2]) / 3))), Math.min(nh - 1, Math.max(0, Math.round((Y[0] + Y[1] + Y[2]) / 3))), 1 / 3, 1 / 3, 1 / 3);
  }
  if (!set || least > 0.97) return null;
  for (let r = 0; r < 2; r++) { const o = g.slice(); for (let y = 0; y < nh; y++) for (let x = 0; x < nw; x++) { const k = y * nw + x; if (r === 0 && g[k] >= 0) continue; let s = 0, m = 0; for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) { const X = x + i, Y = y + j; if (X < 0 || Y < 0 || X >= nw || Y >= nh || g[Y * nw + X] < 0) continue; const q = i || j ? 1 : 2; s += g[Y * nw + X] * q; m += q; } if (m) o[k] = s / m; } g = o; }      // holes first, then a little softer
  return (x, y) => { const u = Math.min(Math.max(((x - x0) / w) * nw - 0.5, 0), nw - 1), t = Math.min(Math.max(((y - y0) / h) * nh - 0.5, 0), nh - 1), i = Math.min(Math.floor(u), nw - 1), j = Math.min(Math.floor(t), nh - 1), i1 = Math.min(i + 1, nw - 1), j1 = Math.min(j + 1, nh - 1), fx = u - i, fy = t - j, z = (k) => (g[k] < 0 ? 1 : g[k]); return (z(j * nw + i) * (1 - fx) + z(j * nw + i1) * fx) * (1 - fy) + (z(j1 * nw + i) * (1 - fx) + z(j1 * nw + i1) * fx) * fy; };
}
/** Gives every corner i of the kept triangles of these parts its light: p.lit[i] with p.map[i] = 1: place in the map (2 x u16), 0: the light itself (9995). Returns the map {w, h, data} or null.
 *  The light maps of the bake have hundreds of small pieces per room, most of them hidden: those that are even enough lie in their corners, the others at half size in a new map with a border of their own. */
function relit(file, parts, pos, loose) {
  const b = read(file), W = b.readUInt32LE(4), H = b.readUInt32LE(8), px = decodeBC6H(new Uint8Array(b.buffer, b.byteOffset + 16, b.length - 16), W, H), H2F = new Float32Array(65536), c = [0, 0, 0], q = [0, 0, 0]; for (let i = 0; i < 0x7c00; i++) H2F[i] = halfToFloat(i);
  const at = (x, y, o) => { x -= 0.5; y -= 0.5; const x0 = Math.floor(x), y0 = Math.floor(y), fx = x - x0, fy = y - y0; let s = 0; o[0] = o[1] = o[2] = 0; for (let k = 0; k < 4; k++) { const X = Math.min(Math.max(x0 + (k & 1), 0), W - 1), Y = Math.min(Math.max(y0 + (k >> 1), 0), H - 1), w = (k & 1 ? fx : 1 - fx) * (k >> 1 ? fy : 1 - fy) + 1e-4, i = (Y * W + X) * 4, r = H2F[px[i]], g = H2F[px[i + 1]], u = H2F[px[i + 2]]; if (r + g + u < 1e-6) continue; o[0] += r * w; o[1] += g * w; o[2] += u * w; s += w; } if (s > 0) { o[0] /= s; o[1] /= s; o[2] /= s; } return s > 0; }, lum = (o) => o[0] * 0.2126 + o[1] * 0.7152 + o[2] * 0.0722;
  const rects = []; let all = 0, n0 = 0; for (const p of parts) for (const i of p.kept) if (n0++ % 7 === 0) { at(p.P.uv1[i * 2] * W, p.P.uv1[i * 2 + 1] * H, c); all += lum(c); } const level = all / Math.max(1, Math.ceil(n0 / 7));
  for (const p of parts) {
    const uv = p.P.uv1, n = uv.length / 2, up = Int32Array.from({ length: n }, (_, i) => i), top = (i) => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; }, k = p.kept; p.lit = new Uint32Array(n); p.map = new Uint8Array(n); p.rgb = new Float32Array(n * 3);
    for (let i = 0; i < k.length; i += 3) { const a = top(k[i]); up[top(k[i + 1])] = a; up[top(k[i + 2])] = a; } const of = new Map(); for (let i = 0; i < k.length; i += 3) { const t = top(k[i]); (of.get(t) ?? of.set(t, []).get(t)).push(k[i], k[i + 1], k[i + 2]); }
    for (const l of of.values()) {
      let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9; const v = new Map(); for (const i of l) if (!v.has(i)) { const x = uv[i * 2] * W, y = uv[i * 2 + 1] * H; if (x < x0) x0 = x; if (y < y0) y0 = y; if (x > x1) x1 = x; if (y > y1) y1 = y; at(x, y, c); v.set(i, [c[0], c[1], c[2], x, y]); }
      const dark = loose?.count ? shadowOn(p, l, v, pos, loose, x0, y0, Math.max(x1 - x0, 0.01), Math.max(y1 - y0, 0.01)) : null, dim = (x, y, o) => { if (dark) { const a = dark(x, y); o[0] *= a; o[1] *= a; o[2] *= a; } return o; }; for (const [i, o] of v) { dim(o[3], o[4], o); p.rgb[i * 3] = o[0]; p.rgb[i * 3 + 1] = o[1]; p.rgb[i * 3 + 2] = o[2]; }
      let bad = 0, worst = 0, m = 0; for (let i = 0; i < l.length && m < 1500; i += 3) { const A = v.get(l[i]), B = v.get(l[i + 1]), C = v.get(l[i + 2]), size = Math.max(Math.hypot(A[3] - B[3], A[4] - B[4]), Math.hypot(A[3] - C[3], A[4] - C[4]), Math.hypot(B[3] - C[3], B[4] - C[4])), N = Math.min(12, Math.ceil(size / 2)); if (N < 2) continue; for (let e = 0; e < N; e++) for (let f = 0; f < N - e; f++) { const s = (e + 1 / 3) / N, t = (f + 1 / 3) / N, w = 1 - s - t; if (!at(A[3] * w + B[3] * s + C[3] * t, A[4] * w + B[4] * s + C[4] * t, c)) continue; dim(A[3] * w + B[3] * s + C[3] * t, A[4] * w + B[4] * s + C[4] * t, c); for (let z = 0; z < 3; z++) q[z] = A[z] * w + B[z] * s + C[z] * t; const real = lum(c), d = Math.abs(lum(q) - real) / (real + 0.12 * level); bad += d * d; if (d > worst) worst = d; m++; } }
      if (!m || (bad / m < 0.045 ** 2 && worst < 0.2)) { for (const [i, o] of v) p.lit[i] = enc7(o[0], o[1], o[2]); continue; } for (const i of v.keys()) p.map[i] = 1; rects.push({ p, v, dim, x0, y0, w: Math.max(x1 - x0, 0.01), h: Math.max(y1 - y0, 0.01) });
    }
  }
  for (const p of parts) { const s = [0, 0, 0], k = p.kept; let w = 0; for (let i = 0; i < k.length; i += 3) { const m = p.eyed[i / 3]; if (!m) continue; for (let q = 0; q < 3; q++) s[q] += (p.rgb[k[i] * 3 + q] + p.rgb[k[i + 1] * 3 + q] + p.rgb[k[i + 2] * 3 + q]) * m; w += 3 * m; } p.mean = w > 0 ? s.map((x) => x / w) : null; }
  if (!rects.length) return null; let area = 0; for (const r of rects) { r.nw = Math.max(1, Math.round(r.w / 2)); r.nh = Math.max(1, Math.round(r.h / 2)); area += (r.nw + 2) * (r.nh + 2); } const S = area > 420000 ? 1024 : area > 90000 ? 512 : 256; for (const r of rects) if (r.nw + 2 > S) r.nw = S - 2;
  rects.sort((a, b) => b.nh - a.nh || b.nw - a.nw); let x = 0, y = 0, line = 0; for (const r of rects) { if (x + r.nw + 2 > S) { x = 0; y += line; line = 0; } r.x = x; r.y = y; x += r.nw + 2; line = Math.max(line, r.nh + 2); } const T = (y + line + 3) & ~3, out = new Uint16Array(S * T * 3);
  for (const r of rects) {
    const nx = r.nw + 2, ny = r.nh + 2, F = new Float32Array(nx * ny * 3), ok = new Uint8Array(nx * ny); for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const X = Math.min(Math.max(i, 1), r.nw) - 0.5, Y = Math.min(Math.max(j, 1), r.nh) - 0.5, o = (j * nx + i) * 3; let m = 0; for (const [dx, dy] of [[-0.25, -0.25], [0.25, -0.25], [-0.25, 0.25], [0.25, 0.25]]) if (at(r.x0 + ((X + dx) / r.nw) * r.w, r.y0 + ((Y + dy) / r.nh) * r.h, c)) { r.dim(r.x0 + ((X + dx) / r.nw) * r.w, r.y0 + ((Y + dy) / r.nh) * r.h, c); F[o] += c[0]; F[o + 1] += c[1]; F[o + 2] += c[2]; m++; } if (m) { F[o] /= m; F[o + 1] /= m; F[o + 2] /= m; ok[j * nx + i] = 1; } }
    for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const o = (j * nx + i) * 3, t = ((r.y + j) * S + r.x + i) * 3; for (let z = 0; z < 3; z++) out[t + z] = floatToHalf(ok[j * nx + i] ? F[o + z] : level * 0.5); }
    for (const [i, o] of r.v) r.p.lit[i] = (Math.round(((r.x + 1 + ((o[3] - r.x0) / r.w) * r.nw) / S) * 65535) | (Math.round(((r.y + 1 + ((o[4] - r.y0) / r.h) * r.nh) / T) * 65535) << 16)) >>> 0;
  }
  return { w: S, h: T, data: encodeBC6H(out, S, T), pieces: rects.length };
}

// ------------------------------------------------------------------ the sun of the afternoon: how deep it gets, seen from it, for the house (2 cm) and for the site (12 cm)
const SUN = [{ size: 2048, box: [[-3.5, -4.5, -0.9], [24.5, 14, 11.2]] }, { size: 1024, box: [[-30, -34, -1], [46, 40, 9]] }], DEEP = [-70, 70];
function sunFrame() { const t = M.sky.toSun, d = new THREE.Vector3(t[0], t[2], -t[1]).normalize(), x = new THREE.Vector3(0, 1, 0).cross(d).normalize(), y = d.clone().cross(x); return SUN.map(({ size, box }) => { const lo = [1e9, 1e9], hi = [-1e9, -1e9]; for (let i = 0; i < 8; i++) { const p = new THREE.Vector3(box[i & 1][0], box[(i >> 1) & 1][2], -box[(i >> 2) & 1][1]); lo[0] = Math.min(lo[0], p.dot(x)); hi[0] = Math.max(hi[0], p.dot(x)); lo[1] = Math.min(lo[1], p.dot(y)); hi[1] = Math.max(hi[1], p.dot(y)); } return { size, x: x.toArray(), y: y.toArray(), d: d.toArray(), lo, hi }; }); }
/** Depths of one room for both pictures: 0 = nothing, larger = nearer to the sun. */
function shade({ pos, idx, list }, frames) {
  return frames.map((F) => {
    const N = F.size, out = new Uint16Array(N * N), kx = N / (F.hi[0] - F.lo[0]), ky = N / (F.hi[1] - F.lo[1]), n = pos.length / 3, sx = new Float32Array(n), sy = new Float32Array(n), sz = new Float32Array(n); for (let i = 0; i < n; i++) { const a = pos[i * 3], b = pos[i * 3 + 1], c = pos[i * 3 + 2]; sx[i] = (a * F.x[0] + b * F.x[1] + c * F.x[2] - F.lo[0]) * kx; sy[i] = (a * F.y[0] + b * F.y[1] + c * F.y[2] - F.lo[1]) * ky; sz[i] = ((a * F.d[0] + b * F.d[1] + c * F.d[2] - DEEP[0]) / (DEEP[1] - DEEP[0])) * 65535; }
    for (const s of list) {
      const cut = s.L.cut && s.p.P.uv ? picture(s.L.col, 128) : null, { uv } = s.p.P, m = s.L.uv, off = s.p.from;
      for (let i = s.from; i < s.from + s.n; i += 3) {
        const a = idx[i], b = idx[i + 1], c = idx[i + 2], x0 = sx[a], y0 = sy[a], x1 = sx[b], y1 = sy[b], x2 = sx[c], y2 = sy[c], lx = Math.max(0, Math.ceil(Math.min(x0, x1, x2) - 0.5)), hx = Math.min(N - 1, Math.floor(Math.max(x0, x1, x2) - 0.5)), ly = Math.max(0, Math.ceil(Math.min(y0, y1, y2) - 0.5)), hy = Math.min(N - 1, Math.floor(Math.max(y0, y1, y2) - 0.5)); if (lx > hx || ly > hy) continue; const area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0); if (Math.abs(area) < 1e-9) continue; const inv = 1 / area;
        for (let y = ly; y <= hy; y++) for (let x = lx; x <= hx; x++) { const px = x + 0.5, py = y + 0.5, w0 = ((x1 - px) * (y2 - py) - (x2 - px) * (y1 - py)) * inv, w1 = ((x2 - px) * (y0 - py) - (x0 - px) * (y2 - py)) * inv, w2 = 1 - w0 - w1; if (w0 < 0 || w1 < 0 || w2 < 0) continue; if (cut) { const A = a - off, B = b - off, C = c - off, u = w0 * uv[A * 2] + w1 * uv[B * 2] + w2 * uv[C * 2], t = w0 * uv[A * 2 + 1] + w1 * uv[B * 2 + 1] + w2 * uv[C * 2 + 1], U = m[0] * u + m[1] * t + m[2], V = m[3] * u + m[4] * t + m[5]; if (cut.px[(Math.min(cut.h - 1, Math.floor((V - Math.floor(V)) * cut.h)) * cut.w + Math.min(cut.w - 1, Math.floor((U - Math.floor(U)) * cut.w))) * 4 + 3] < 115) continue; } const z = Math.max(1, Math.min(65535, w0 * sz[a] + w1 * sz[b] + w2 * sz[c])), o = y * N + x; if (z > out[o]) out[o] = z; }
      }
    }
    return out;
  });
}
const rowsApart = (a, N) => { const d = new Uint16Array(a.length); for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const i = y * N + x, l = x ? a[i - 1] : 0, u = y ? a[i - N] : 0, c = x && y ? a[i - N - 1] : 0; d[i] = zig(a[i] - (l + u - c)); } const out = Buffer.alloc(a.length * 2); for (let i = 0; i < a.length; i++) { out[i] = d[i] & 255; out[a.length + i] = d[i] >> 8; } return out; };

// ------------------------------------------------------------------ all of it
const sha = (s) => crypto.createHash('sha1').update(s).digest('hex').slice(0, 12), stat = (p) => { try { const s = fs.statSync(path.join(BUILD, p)); return `${s.size}-${Math.floor(s.mtimeMs)}`; } catch { return ''; } };
/** Everything a room depends on. */
function markOf(id) { const i = infoOf(id); return sha([VERSION, ...(outdoors(id) ? ['windows', 'woody'] : []), i.v, stat(i.glb), i.lightmaps?.sky, stat(i.lightmaps?.sky ?? ''), stat(i.probes ?? ''), stat('materials.json'), JSON.stringify(movesFile?.rooms?.[id] ?? null), JSON.stringify(tidyFile?.rooms?.[id] ?? null)].join('|')); }
const put = (f, b) => { const t = `${f}.${process.pid}.tmp`; fs.writeFileSync(t, b); fs.renameSync(t, f); };
/** Address tag as the server gives it (start.mjs): the file may then stay in the browser for good. */
const tagOf = (p) => { const st = fs.statSync(p); return `${st.size.toString(36)}-${Math.floor(st.mtimeMs).toString(36)}`; };
/** One room, its files and what the list says about it. */
export async function one(id, log = console.log) {
  await open(); fs.mkdirSync(path.join(OUT, 'keep'), { recursive: true }); const of = markOf(id), r = make(id, { log }), sh = shade(r.soup, sunFrame()); put(path.join(OUT, `${id}.bin`), r.file); put(path.join(OUT, 'keep', `${id}.sun`), zlib.gzipSync(Buffer.concat(sh.map((a) => Buffer.from(a.buffer))), { level: 1 }));
  put(path.join(OUT, 'keep', `${id}.json`), JSON.stringify({ file: `${id}.bin`, tag: tagOf(path.join(OUT, `${id}.bin`)), of: missed ? '' : of, ...r.facts, ...(outdoors(id) ? { out: true } : null) })); if (missed) log(`${id}: ${missed} pictures could not be read, the next run makes the room again`); if (odd.n) log(`${id}: ${odd.n} blocks of an unknown kind`);
}
const child = (args, log) => new Promise((ok) => { const p = spawn(process.execPath, ['--max-old-space-size=3000', fileURLToPath(import.meta.url), ...args], { windowsHide: true, stdio: ['ignore', 'pipe', 'pipe'] }); let t = ''; p.stdout.on('data', (d) => { t += d; }); p.stderr.on('data', (d) => { t += d; }); p.on('exit', (c) => { log(t.trim()); ok(c); }); });
const linksOf = (id) => (plan.links.get(id) ?? []).map((p) => (p.a === id ? p.b : p.a)).filter((x) => x !== 'outside');
const words = (f) => { try { const b = fs.readFileSync(f); return new Uint32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)); } catch { return null; } };
/** The photograph of one place, out of the finished files. */
async function photo(id, of) {
  await open(); const index = mine('keep/photos_index.json'), S = index.sun, g = zlib.gunzipSync(fs.readFileSync(path.join(OUT, S.file))), suns = sunOf(g.buffer.slice(g.byteOffset, g.byteOffset + g.length), S.frames.map((f) => f.size)), r = await photos(index, suns, OUT, { boxes: index.boxes, links: linksOf, only: [id], sky: words(path.join(OUT, 'keep', 'sky.bin')), log: console.log });
  put(path.join(OUT, 'keep', `${id}.photo`), Buffer.from(r.data.buffer)); put(path.join(OUT, 'keep', `${id}.photo.json`), JSON.stringify({ of, ...r.list[0] }));
}
/** jobs: rooms that are made at the same time, each in a process of its own. */
export async function run(ids, { force = false, log = console.log, jobs = 3 } = {}) {
  await open(); fs.mkdirSync(path.join(OUT, 'keep'), { recursive: true }); const list = (ids?.length ? ids : M.rooms.map((r) => r.id)).sort((a, b) => (FIRST.indexOf(a) + 1 || 99) - (FIRST.indexOf(b) + 1 || 99)), frames = sunFrame(), fkey = sha(JSON.stringify(frames)), was = mine('index.json', {}), kept = (id) => mine(`keep/${id}.json`);
  const todo = list.filter((id) => force || was.sunkey !== fkey || kept(id)?.of !== markOf(id) || !fs.existsSync(path.join(OUT, `${id}.bin`))), fresh = todo.length > 0; let bad = 0;
  await Promise.all(Array.from({ length: jobs }, async () => { while (todo.length) { const id = todo.shift(); const c = await child(['--one', id], log); if (c) { bad++; log(`${id}: ended with ${c}`); } } }));
  const index = { v: VERSION, rooms: {}, sunkey: fkey, sun: was.sun, first: was.first }; for (const r of M.rooms) { const e = kept(r.id); if (e && fs.existsSync(path.join(OUT, e.file))) index.rooms[r.id] = e; }
  if (fresh || !index.sun) {
    const all = frames.map((F) => new Uint16Array(F.size * F.size)); for (const r of M.rooms) { let b; try { b = zlib.gunzipSync(fs.readFileSync(path.join(OUT, 'keep', `${r.id}.sun`))); } catch { continue; } const w = new Uint16Array(b.buffer, b.byteOffset, b.length / 2); let o = 0; for (const a of all) { for (let i = 0; i < a.length; i++) if (w[o + i] > a[i]) a[i] = w[o + i]; o += a.length; } }
    const file = zlib.gzipSync(Buffer.concat(all.map((a, i) => rowsApart(a, frames[i].size))), { level: 9 }); put(path.join(OUT, 'sun.bin'), file); index.sun = { file: 'sun.bin', tag: tagOf(path.join(OUT, 'sun.bin')), bytes: file.length, deep: DEEP, frames };
  }
  index.sky = { sh: M.sky.sh, toSun: M.sky.toSun, sun: M.sky.sunColor.map((c) => c * M.sky.sunIntensity) }; index.spawn = M.spawn; index.start = START.filter((id) => index.rooms[id]); index.next = [...new Set([...FIRST, ...M.rooms.map((r) => r.id)])].filter((id) => index.rooms[id] && !index.start.includes(id)); index.boxes = [...plan.rooms.entries()].flatMap(([id, r]) => r.boxes.map((b) => [...[...b.min.toArray(), ...b.max.toArray()].map((v) => +v.toFixed(3)), id]));
  // what every room mirrors: one photograph for each, only those with a changed room in them
  const skyAt = path.join(OUT, 'keep', 'sky.bin'), skyOfWhat = sha([SHOT, M.sky.hdr, stat(M.sky.hdr ?? ''), M.sky.gain, M.sky.turn].join('|')); if (M.sky.hdr && (mine('keep/sky.json')?.of !== skyOfWhat || !fs.existsSync(skyAt))) { try { put(skyAt, Buffer.from(skyOf(read(M.sky.hdr), M.sky.gain ?? 1, M.sky.turn ?? 0).buffer)); put(path.join(OUT, 'keep', 'sky.json'), JSON.stringify({ of: skyOfWhat })); } catch (e) { log(`photo of the sky: ${e.message}`); } }
  { const places = placesOf(index, index.boxes), sunny = sha(index.sun.tag), want = (p) => { const own = p.rooms.filter((id) => index.rooms[id]); const room = p.space ? places.filter((x) => x.space === p.space).flatMap((x) => x.rooms) : own; return sha([SHOT, PHOTO, LEVELS, skyOfWhat, own.map((id) => index.rooms[id].tag), [...nearOf(room, linksOf)].map((id) => index.rooms[id]?.tag), index.sun.tag].join('|')); }, have = (p) => { const j = mine(`keep/${p.id}.photo.json`); return j && fs.existsSync(path.join(OUT, 'keep', `${p.id}.photo`)) ? j : null; }; void sunny;
    put(path.join(OUT, 'keep', 'photos_index.json'), JSON.stringify(index)); const left = places.filter((p) => force || have(p)?.of !== want(p)); await Promise.all(Array.from({ length: jobs }, async () => { while (left.length) { const p = left.shift(); if (await child(['--photo', p.id, want(p)], log)) { bad++; log(`photograph ${p.id}: failed`); } } }));
    const list = [], bodies = []; for (const p of places) { const j = have(p); if (!j) continue; list.push({ rooms: j.rooms, place: j.place, box: j.box, ...(j.beside ? { beside: j.beside } : null) }); bodies.push(fs.readFileSync(path.join(OUT, 'keep', `${p.id}.photo`))); } const dome = words(skyAt); if (dome) bodies.push(Buffer.from(dome.buffer)); if (list.length) { const file = zlib.gzipSync(columns(Buffer.concat(bodies), 4), { level: 9 }), was_ = was.photos; if (!was_ || left.length || !fs.existsSync(path.join(OUT, 'photos.bin')) || !fs.readFileSync(path.join(OUT, 'photos.bin')).equals(file)) put(path.join(OUT, 'photos.bin'), file); index.photos = { file: 'photos.bin', tag: tagOf(path.join(OUT, 'photos.bin')), bytes: file.length, size: PHOTO, levels: LEVELS, ...(dome ? { sky: SKY } : null), list }; }
  }
  put(path.join(OUT, 'index.json'), JSON.stringify(index)); try { (await import('./first.mjs')).make({ dir: OUT, log }); } catch (e) { log(`one file for the first picture: ${e.message}`); }      // of fast_start: all files of the start in one, as the card wants them
  const sum = (l) => (l.reduce((n, id) => n + (index.rooms[id]?.bytes ?? 0), 0) / 1048576).toFixed(1); log(`start ${sum(index.start)} MB, first rooms ${sum(FIRST)} MB, all ${Object.keys(index.rooms).length} rooms ${sum(Object.keys(index.rooms))} MB, sun ${(index.sun.bytes / 1048576).toFixed(1)} MB`); return { index, bad };
}
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const a = process.argv.slice(2), t = Date.now(); if (a[0] === '--one') await one(a[1]); else if (a[0] === '--photo') await photo(a[1], a[2]);
  else { const r = await run(a.filter((x) => !x.startsWith('--')), { force: a.includes('--force'), jobs: +(a.find((x) => x.startsWith('--jobs='))?.slice(7) ?? 3) }); console.log(`[instant] ${((Date.now() - t) / 1000).toFixed(1)} s`); if (r.bad) process.exitCode = 1; }
}
