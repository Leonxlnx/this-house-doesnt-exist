// What the browser loads, made small. Works on the finished build, changes no room and no light map:
//  - every room, light map and probe file gets a gzip copy beside itself (f1_kitchen.glb.gz) and a line in manifest.zip {path: bytes}. The page (app/src/world/files.js)
//    asks for the copy and unpacks it itself, so that any server will do. The copy has the time of its source: when they differ it is made again.
//  - the sky comes twice: small for the start (house_sky_2k.hdr, 2048 x 1024, about 2.6 MB: manifest sky.hdr) and in full as BC6H, a format the graphics card reads
//    as it is (house_sky.bc6, 4096 x 2048: 8 MB on the card instead of 64: sky.large). sky.full is the photo itself, for stills and for cards without BC6H.
//   node tools/web_files.mjs [--force]              writes build/manifest.json again with these lines, nothing else in it changes
//   import { webFiles } from '../../tools/web_files.mjs'     webFiles(manifest, build, log)        blender/scene/pack.mjs does this before it writes a manifest
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import { fileURLToPath } from 'node:url';
import { encodeBC6H, floatToHalf } from './lightmap_pack.mjs';

const WORTH = 0.95;              // a copy that is not at least 5 % smaller is not worth unpacking
const stat = (f) => { try { return fs.statSync(f); } catch { return null; } }, mb = (n) => `${(n / 1048576).toFixed(1)} MB`;
/** Is `to` made from this very `from`? Same time to the hundredth of a second (gzip copies and skies take over the time of their source). */
const fresh = (from, to) => { const a = stat(from), b = stat(to); return !!a && !!b && Math.abs(a.mtimeMs - b.mtimeMs) < 10; };
/** Renames over an existing file, as pack.mjs does: Windows refuses that while somebody has the old one open, after three seconds it is written in place instead. */
function replace(t, to) { for (let i = 0; i < 15; i++) { try { fs.renameSync(t, to); return; } catch { Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 200); } } const s = fs.statSync(t); fs.copyFileSync(t, to); fs.utimesSync(to, s.atime, s.mtime); fs.unlinkSync(t); }
function put(to, data, from) { const t = `${to}.${process.pid}.tmp`, s = fs.statSync(from); fs.writeFileSync(t, data); fs.utimesSync(t, s.atime, s.mtime); replace(t, to); }

/** The gzip copy of a file. Bytes of the copy, or 0 when it is not worth it. */
export function zipFile(file, force = false) {
  const to = `${file}.gz`, raw = fs.statSync(file).size; let n = !force && fresh(file, to) ? fs.statSync(to).size : 0;
  if (!n) { const z = zlib.gzipSync(fs.readFileSync(file), { level: 9 }); n = z.length; put(to, z, file); } return n < raw * WORTH ? n : 0;
}

// ------------------------------------------------------------------ the sky
/** Radiance .hdr -> {w, h, rgbe: 4 numbers per pixel}, first row = top. */
export function readHdr(b) {
  let p = 0; const line = () => { const e = b.indexOf(10, p), s = b.toString('latin1', p, e); p = e + 1; return s; }; let s; while ((s = line()) !== '') if (/^FORMAT=/.test(s) && !/32-bit_rle_rgbe/.test(s)) throw new Error(`unknown format ${s}`);
  const m = /^-Y (\d+) \+X (\d+)$/.exec(line()); if (!m) throw new Error('unknown orientation'); const h = +m[1], w = +m[2], out = new Uint8Array(w * h * 4);
  for (let y = 0; y < h; y++) {
    const at = y * w * 4; if (!(b[p] === 2 && b[p + 1] === 2 && ((b[p + 2] << 8) | b[p + 3]) === w)) { for (let i = 0; i < w * 4; i++) out[at + i] = b[p++]; continue; } p += 4;
    for (let c = 0; c < 4; c++) for (let x = 0; x < w;) { let n = b[p++]; if (n > 128) { n -= 128; const v = b[p++]; while (n--) out[at + 4 * x++ + c] = v; } else while (n--) out[at + 4 * x++ + c] = b[p++]; }
  }
  return { w, h, rgbe: out };
}
// value = m * 2 ^ (e - 128) / 255: that is how HDRLoader of three.js reads it (others divide by 256). Used in both directions, so that nothing gets brighter when the skies are exchanged.
const SCALE = Float64Array.from({ length: 256 }, (_, e) => (e ? 2 ** (e - 128) / 255 : 0));
/** Radiance .hdr with run lengths from 4 numbers per pixel. */
export function writeHdr({ w, h, rgbe }) {
  const out = Buffer.alloc(w * h * 5 + h * 64 + 100); let p = out.write(`#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y ${h} +X ${w}\n`, 0, 'latin1'); const row = new Uint8Array(w);
  for (let y = 0; y < h; y++) {
    out[p++] = 2; out[p++] = 2; out[p++] = w >> 8; out[p++] = w & 255;
    for (let c = 0; c < 4; c++) {
      for (let x = 0; x < w; x++) row[x] = rgbe[(y * w + x) * 4 + c];
      for (let x = 0; x < w;) {
        let r = x, n = 0; while (r < w) { n = 1; while (n < 127 && r + n < w && row[r + n] === row[r]) n++; if (n >= 4) break; r += n; } if (r >= w) n = 0;       // r: where the next run of at least 4 begins
        while (x < r) { const k = Math.min(128, r - x); out[p++] = k; for (let i = 0; i < k; i++) out[p++] = row[x++]; } if (n >= 4) { out[p++] = 128 + n; out[p++] = row[x]; x += n; }
      }
    }
  }
  return out.subarray(0, p);
}
/** Half the size: the mean of four pixels, as light. */
export function halve({ w, h, rgbe }) {
  const W = w >> 1, H = h >> 1, out = new Uint8Array(W * H * 4);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    let r = 0, g = 0, b = 0; for (let k = 0; k < 4; k++) { const i = ((2 * y + (k >> 1)) * w + 2 * x + (k & 1)) * 4, s = SCALE[rgbe[i + 3]] / 4; r += rgbe[i] * s; g += rgbe[i + 1] * s; b += rgbe[i + 2] * s; }
    const top = Math.max(r, g, b), o = (y * W + x) * 4; if (!(top > 1e-30)) continue; let e = Math.ceil(Math.log2(top)); if (Math.round((top * 255) / 2 ** e) > 255) e++; else if (top / 2 ** (e - 1) <= 1) e--;
    const f = 255 / 2 ** e; out[o] = Math.round(r * f); out[o + 1] = Math.round(g * f); out[o + 2] = Math.round(b * f); out[o + 3] = e + 128;
  }
  return { w: W, h: H, rgbe: out };
}
/** Full size for the card, blocks in the order of WebGL: the bottom row first, because compressed pictures cannot be turned over while they are sent. */
export function skyBlocks({ w, h, rgbe }) {
  const half = new Uint16Array(w * h * 3); for (let i = 0; i < w * h; i++) { const s = SCALE[rgbe[i * 4 + 3]]; for (let c = 0; c < 3; c++) half[i * 3 + c] = floatToHalf(rgbe[i * 4 + c] * s); }
  const head = Buffer.alloc(16); head.write('HLM1', 0, 'latin1'); head.writeUInt32LE(w, 4); head.writeUInt32LE(h, 8); head.writeUInt32LE(1, 12); return Buffer.concat([head, encodeBC6H(half, w, h, { bottomUp: true })]);
}
/** {small, large} beside the photo, made when they are missing or older. Paths of files. */
export function skyFiles(photo, log = () => {}, force = false) {
  const stem = photo.replace(/\.hdr$/i, ''), small = `${stem}_2k.hdr`, large = `${stem}.bc6`; if (!force && fresh(photo, small) && fresh(photo, large)) return { small, large };
  const t = Date.now(), full = readHdr(fs.readFileSync(photo)); if (full.w % 8 || full.h % 8) throw new Error(`${path.basename(photo)}: ${full.w} x ${full.h} is not a multiple of 8`);
  const s = writeHdr(halve(full)); put(small, s, photo); const l = skyBlocks(full); put(large, l, photo); log(`sky: ${path.basename(small)} ${mb(s.length)}, ${path.basename(large)} ${mb(l.length)}, ${((Date.now() - t) / 1000).toFixed(1)} s`); return { small, large };
}

/** Everything for one manifest: writes the files and the lines sky.hdr, sky.large, sky.full and zip. A part that fails is left out: the page then takes the plain files. */
export function webFiles(m, build, log = () => {}, force = false) {
  const zip = {}, at = (p) => path.join(build, p), rel = (f) => path.relative(build, f).replace(/\\/g, '/'), add = (p) => { if (!p) return; try { const n = zipFile(at(p), force); if (n) zip[p] = n; } catch (e) { log(`no gzip copy of ${p}: ${e.message}`); } };
  if (m.sky?.hdr) try { const photo = m.sky.full ?? m.sky.hdr, f = skyFiles(at(photo), log, force); Object.assign(m.sky, { hdr: rel(f.small), large: rel(f.large), full: photo }); add(m.sky.large); } catch (e) { log(`the sky stays in one size: ${e.message}`); }
  for (const r of m.rooms ?? []) { add(r.glb); add(r.lightmaps?.sky); for (const g of Object.values(r.lightmaps?.groups ?? {})) add(g); add(r.probes); }
  m.zip = zip; return m;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const build = path.join(path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'), 'build'), f = path.join(build, 'manifest.json'), t = Date.now(), before = fs.statSync(f).mtimeMs, m = webFiles(JSON.parse(fs.readFileSync(f, 'utf8')), build, console.log, process.argv.includes('--force'));
  if (fs.statSync(f).mtimeMs !== before) { console.error('build/manifest.json was written by somebody else meanwhile: start this again'); process.exit(1); }
  const tmp = `${f}.${process.pid}.tmp`; fs.writeFileSync(tmp, JSON.stringify(m, null, 1)); replace(tmp, f); const raw = Object.keys(m.zip).reduce((s, p) => s + fs.statSync(path.join(build, p)).size, 0); console.log(`${Object.keys(m.zip).length} files, ${mb(raw)} -> ${mb(Object.values(m.zip).reduce((a, b) => a + b, 0))}, ${((Date.now() - t) / 1000).toFixed(1)} s`);
}
