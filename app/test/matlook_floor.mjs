// A floor laid from the oak pictures, seen from above, without Blender or a browser (plain pixels, one core, a few seconds). No light in it: colour and figure only.
//   node app/test/matlook_floor.mjs out.jpg [--dir assets-src/generated/base] [--prefix ""] [--w 4] [--h 2.6] [--ppm 380] [--seed 1] [--repeat]
// Boards as in blender/shell/common_shell.py: 0.19 m wide, 0.75 to 2.45 m long, one of floor_oak, _b .. _e each, with a random window of its picture.
// --repeat: how alike two places of the same picture are (correlation of the figure, 0.19 x 0.5 m windows, best match further than 0.12 m away). A stamp shows as > 0.5.
import fs from 'node:fs'; import path from 'node:path'; import { createRequire } from 'node:module'; import { fileURLToPath } from 'node:url';
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..'), sharp = createRequire(path.join(ROOT, 'app/package.json'))('sharp'); sharp.concurrency(1);
const a = process.argv.slice(2), opt = (k, d) => { const i = a.indexOf(`--${k}`); return i < 0 ? d : a.splice(i, 2)[1]; }, rep = a.includes('--repeat'), dir = opt('dir', 'assets-src/generated/base'), pre = opt('prefix', ''), Wm = +opt('w', 4), Hm = +opt('h', 2.6), ppm = +opt('ppm', 380), seed = +opt('seed', 1), out = a.find((x) => !x.startsWith('--'));
const lin = (v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4), srgb = (v) => (v <= 0.0031308 ? v * 12.92 : 1.055 * v ** (1 / 2.4) - 0.055);
const B = JSON.parse(fs.readFileSync(path.join(ROOT, 'materials/base.json'), 'utf8')), get = (n) => { const { extends: e, ...d } = B[n]; return e ? { ...get(e), ...d } : d; }, names = ['floor_oak', 'floor_oak_b', 'floor_oak_c', 'floor_oak_d', 'floor_oak_e'], pics = {};
for (const n of names) { const d = get(n), f = path.basename(d.maps.col); if (!pics[f]) { const w = Math.round(d.size[0] * ppm), h = Math.round(d.size[1] * ppm); pics[f] = { w, h, px: await sharp(path.join(ROOT, dir, pre + f)).removeAlpha().resize(w, h, { fit: 'fill' }).raw().toBuffer() }; } }
if (rep) for (const f of Object.keys(pics)) {
  const s = 128, h = 256, d = await sharp(path.join(ROOT, dir, pre + f)).removeAlpha().greyscale().resize(s, h, { fit: 'fill' }).raw().toBuffer(), v = Float32Array.from(d), bl = await sharp(Buffer.from(d), { raw: { width: s, height: h, channels: 1 } }).blur(9).raw().toBuffer(); for (let i = 0; i < v.length; i++) v[i] -= bl[i * (bl.length / v.length)];
  let top = [0]; const bw = 24, bh = 64; for (let y0 = 0; y0 < h; y0 += 32) for (let x0 = 0; x0 < s; x0 += 12) for (let dy = -40; dy <= 40; dy += 2) for (let dx = 15; dx <= s / 2; dx++) { let ab = 0, aa = 0, bb = 0, ma = 0, mb = 0; const n = bw * bh / 4; for (let y = 0; y < bh; y += 2) for (let x = 0; x < bw; x += 2) { const p = v[((y0 + y) % h) * s + (x0 + x) % s], q = v[((y0 + y + dy + h) % h) * s + (x0 + x + dx) % s]; ab += p * q; aa += p * p; bb += q * q; ma += p; mb += q; } const c = (ab - ma * mb / n) / Math.sqrt((aa - ma * ma / n) * (bb - mb * mb / n)); if (c > top[0]) top = [c, x0 / s, y0 / h * 2, dx / s, dy / h * 2]; }
  console.log(`${pre + f}: strongest repeat ${top[0].toFixed(2)} at u ${top[1]?.toFixed(2)} v ${top[2]?.toFixed(2)} m, moved by ${top[3]?.toFixed(2)} / ${top[4]?.toFixed(2)} m`);
}
if (out) {
  let s = seed * 2654435761 >>> 0; const r = () => { s = (s + 0x6d2b79f5) >>> 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  const W = Math.round(Wm * ppm), H = Math.round(Hm * ppm), px = Buffer.alloc(W * H * 3), bw = Math.round(0.19 * ppm);
  for (let y0 = 0; y0 < H; y0 += bw) for (let x0 = -Math.round(r() * 1.6 * ppm); x0 < W;) {
    const x1 = x0 + Math.round((0.75 + r() * 1.7) * ppm), d = get(names[Math.floor(r() * 5)]), p = pics[path.basename(d.maps.col)], ou = Math.floor(r() * p.w), ov = Math.floor(r() * p.h), t = (d.tint ?? [1, 1, 1]).map(lin), turn = d.rotate === 180;
    const lut = t.map((k) => Array.from({ length: 256 }, (_, i) => Math.min(255, Math.round(srgb(Math.min(1, lin(i / 255) * k)) * 255))));
    for (let y = y0; y < Math.min(H, y0 + bw); y++) for (let x = Math.max(0, x0); x < Math.min(W, x1); x++) { let u = (y - y0 + ou) % p.w, v = (x - x0 + ov) % p.h; if (turn) { u = p.w - 1 - u; v = p.h - 1 - v; } const i = (y * W + x) * 3, j = ((p.h - 1 - v) * p.w + u) * 3, dark = y === y0 || x === x0 ? 0.62 : 1; for (let c = 0; c < 3; c++) px[i + c] = lut[c][p.px[j + c]] * dark; }
    x0 = x1;
  }
  await sharp(px, { raw: { width: W, height: H, channels: 3 } }).jpeg({ quality: 90 }).toFile(path.resolve(ROOT, out)); console.log(out, `${W}x${H}`);
}
