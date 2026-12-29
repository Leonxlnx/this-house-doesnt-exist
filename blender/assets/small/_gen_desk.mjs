// Draws the shared picture atlas of the desk things: node blender/assets/small/_gen_desk.mjs [--show name,name]
// Output: assets-src/generated/d_small_desk/{col,nrm,rough,metal}.png + atlas.json (cell name -> x, y, w, h in 0..1, y down, and mm). Everything is drawn here; photographs are
// cut from CC0 panoramas (assets-src/polyhaven_photos), one CC0 food picture and our own render of the living room. All names, firms and addresses are invented.
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { cells, photos } from './_gen_desk_art.mjs';
const sharp = createRequire(new URL('../../../app/package.json', import.meta.url))('sharp'); sharp.concurrency(2);
const ROOT = path.resolve(import.meta.dirname, '../../..'), OUT = `${ROOT}/assets-src/generated/d_small_desk`, SIZE = 4096, PAD = 6; fs.mkdirSync(OUT, { recursive: true });
const cl = (v, a = 0, b = 1) => (v < a ? a : v > b ? b : v), mix = (a, b, t) => a + (b - a) * t;
const hash = (x, y, s) => { let h = Math.imul(x | 0, 374761393) ^ Math.imul(y | 0, 668265263) ^ Math.imul(s | 0, 1274126177); h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };
const sm = (t) => t * t * (3 - 2 * t), vn = (x, y, s) => { const i = Math.floor(x), j = Math.floor(y), a = sm(x - i), b = sm(y - j); return mix(mix(hash(i, j, s), hash(i + 1, j, s), a), mix(hash(i, j + 1, s), hash(i + 1, j + 1, s), a), b); };

// ---------------------------------------------------------------- photographs
const panos = new Map();
async function pano(id) { if (!panos.has(id)) { const { data, info } = await sharp(`${ROOT}/assets-src/polyhaven_photos/${id}/tonemapped.jpg`, { limitInputPixels: false }).resize(8192, 4096).removeAlpha().raw().toBuffer({ resolveWithObject: true }); panos.clear(); panos.set(id, { d: data, w: info.width, h: info.height }); } return panos.get(id); }
async function cut({ id, w, h, yaw, pitch, fov, sat = 1, gain = 1 }) {
  const a = await pano(id), o = Buffer.alloc(w * h * 3), f = w / 2 / Math.tan(fov * Math.PI / 360), cp = Math.cos(pitch * Math.PI / 180), sp = Math.sin(pitch * Math.PI / 180);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const X = x + 0.5 - w / 2, Y = h / 2 - y - 0.5, dy = Y * cp + f * sp, dz = f * cp - Y * sp, U = (Math.atan2(X, dz) / (2 * Math.PI) + yaw / 360 + 0.5) * a.w - 0.5, V = (0.5 - Math.atan2(dy, Math.hypot(X, dz)) / Math.PI) * a.h - 0.5, i = Math.floor(U), j = Math.floor(V), p = U - i, q = V - j, c = [0, 0, 0];
    for (let k = 0; k < 3; k++) { const g = (m, n) => a.d[(Math.min(a.h - 1, Math.max(0, j + n)) * a.w + (((i + m) % a.w) + a.w) % a.w) * 3 + k]; c[k] = mix(mix(g(0, 0), g(1, 0), p), mix(g(0, 1), g(1, 1), p), q); }
    const l = c[0] * 0.3 + c[1] * 0.59 + c[2] * 0.11; for (let k = 0; k < 3; k++) o[(y * w + x) * 3 + k] = cl((l + (c[k] - l) * sat) * gain, 0, 255);
  }
  return sharp(o, { raw: { width: w, height: h, channels: 3 } }).jpeg({ quality: 94, chromaSubsampling: '4:4:4' }).toBuffer();
}
const pic = {};
for (const [name, p] of Object.entries(photos)) {
  const cache = `${ROOT}/build/t/dsk/photo_${name}_${Buffer.from(JSON.stringify(p)).toString('base64url').slice(-40)}.jpg`; fs.mkdirSync(`${ROOT}/build/t/dsk`, { recursive: true });
  if (!fs.existsSync(cache)) {
    let b; if (p.id) b = await cut(p); else { let s = sharp(`${ROOT}/${p.file}`).removeAlpha(); if (p.crop) s = s.extract(p.crop); b = await s.resize(p.w, p.h, { fit: 'cover' }).modulate({ brightness: p.gain ?? 1, saturation: p.sat ?? 1 }).jpeg({ quality: 94 }).toBuffer(); }
    fs.writeFileSync(cache, b);
  }
  pic[name] = `data:image/jpeg;base64,${fs.readFileSync(cache).toString('base64')}`;
}

// ---------------------------------------------------------------- packing: skyline, tallest first; everything shrinks together until it fits
const list = cells(pic);
function pack(k) {
  const it = list.map((c) => ({ c, w: Math.max(8, Math.round(c.w * c.d * (c.fix ? 1 : k))), h: Math.max(8, Math.round(c.h * c.d * (c.fix ? 1 : k))) })).sort((a, b) => b.h - a.h || b.w - a.w); let sky = [[0, 0, SIZE]];
  for (const r of it) {
    const W = r.w + PAD * 2, H = r.h + PAD * 2; let best = null;
    for (let i = 0; i < sky.length; i++) {
      const x = sky[i][0]; if (x + W > SIZE) break; let y = 0, waste = 0, left = W; for (let j = i; left > 0; j++) { y = Math.max(y, sky[j][1]); left -= sky[j][2] - (j === i ? 0 : 0); }
      left = W; for (let j = i; left > 0; j++) { waste += (y - sky[j][1]) * Math.min(left, sky[j][2]); left -= sky[j][2]; }
      if (y + H > SIZE) continue; const cost = y + H + waste / W * 0.7; if (!best || cost < best.cost) best = { x, y, cost };
    }
    if (!best) return null; r.x = best.x + PAD; r.y = best.y + PAD; const n = [];
    for (const [x, y, w] of sky) { const a = Math.max(x, best.x), b = Math.min(x + w, best.x + W); if (b <= a) { n.push([x, y, w]); continue; } if (x < a) n.push([x, y, a - x]); if (x + w > b) n.push([b, y, x + w - b]); }
    n.push([best.x, best.y + H, W]); n.sort((a, b) => a[0] - b[0]); sky = []; for (const s of n) { const l = sky[sky.length - 1]; if (l && l[1] === s[1]) l[2] += s[2]; else sky.push(s); }
  }
  return it;
}
/** Cells that were drawn before stay where they are (built rooms carry their UVs), new ones fill the gaps. --repack starts over. */
function keep() {
  const f = `${OUT}/atlas.json`; if (process.argv.includes('--repack') || !fs.existsSync(f)) return null; const old = JSON.parse(fs.readFileSync(f, 'utf8')), grid = new Uint8Array(512 * 512), it = [], fresh = [];
  const mark = (r) => { for (let y = (r.y - PAD) >> 3; y <= (r.y + r.h + PAD - 1) >> 3; y++) for (let x = (r.x - PAD) >> 3; x <= (r.x + r.w + PAD - 1) >> 3; x++) if (x >= 0 && y >= 0 && x < 512 && y < 512) grid[y * 512 + x] = 1; };
  for (const c of list) { const o = old[c.name]; if (o && o.mm[0] === c.w && o.mm[1] === c.h) { const r = { c, x: Math.round(o.x * SIZE), y: Math.round(o.y * SIZE), w: Math.round(o.w * SIZE), h: Math.round(o.h * SIZE) }; it.push(r); mark(r); } else fresh.push(c); }
  for (const c of fresh) { let k = 1.03, hit = null; while (!hit && k > 0.45) { const w = Math.round(c.w * c.d * k), h = Math.round(c.h * c.d * k), W = Math.ceil((w + PAD * 2) / 8) + 1, H = Math.ceil((h + PAD * 2) / 8) + 1; for (let y = 0; y + H <= 512 && !hit; y++) for (let x = 0; x + W <= 512 && !hit; x++) { let ok = true; for (let j = 0; j < H && ok; j++) for (let i = 0; i < W && ok; i++) if (grid[(y + j) * 512 + x + i]) ok = false; if (ok) hit = { c, x: x * 8 + PAD, y: y * 8 + PAD, w, h }; } k -= 0.04; } if (!hit) { console.log('no room for', c.name); return null; } it.push(hit); mark(hit); }
  if (fresh.length) console.log('new cells:', fresh.map((c) => c.name).join(', ')); return it;
}
let k = 1.3, placed = keep(); while (!placed && k > 0.4) { placed = pack(k); if (!placed) k -= 0.01; }
if (!placed) throw new Error('atlas too full'); console.log(`scale ${k.toFixed(2)}, ${placed.length} cells, filled ${(placed.reduce((s, r) => s + r.w * r.h, 0) / SIZE / SIZE * 100).toFixed(0)} %`);

// ---------------------------------------------------------------- drawing
const col = Buffer.alloc(SIZE * SIZE * 3, 128), HS = SIZE / 2, H = new Float32Array(HS * HS), rough = Buffer.alloc(HS * HS, 128), metal = Buffer.alloc(HS * HS, 0), table = {};
const svg = (c, w, h, body) => Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="${w}" height="${h}" viewBox="0 0 ${c.w} ${c.h}" preserveAspectRatio="none">${body}</svg>`);
const draw = async (c, w, h, body, bg) => (await sharp(svg(c, w, h, body), { unlimited: true, density: 72 }).flatten({ background: bg }).resize(w, h, { fit: 'fill' }).removeAlpha().toColourspace('srgb').raw().toBuffer());
let seed = 1;
for (const r of placed) {
  const { c, x, y, w, h } = r; seed += 7; table[c.name] = { x: x / SIZE, y: y / SIZE, w: w / SIZE, h: h / SIZE, mm: [c.w, c.h] };
  const px = await draw(c, w, h, c.svg ?? `<rect width="${c.w}" height="${c.h}" fill="${c.color}"/>`, c.paper ?? c.color ?? '#ffffff');
  const hi = c.raw ? [1, 1, 1] : c.tint ?? [0.915, 0.908, 0.890], lo = c.raw ? 0 : 0.115, grain = c.grain ?? 0.012, pm = w / c.w, folds = c.folds ?? [], stain = c.wear ?? 0;
  for (let j = -PAD; j < h + PAD; j++) for (let i = -PAD; i < w + PAD; i++) {
    const X = x + i, Y = y + j; if (X < 0 || Y < 0 || X >= SIZE || Y >= SIZE) continue; const a = cl(i, 0, w - 1), b = cl(j, 0, h - 1), s = (b * w + a) * 3, t = (Y * SIZE + X) * 3, mx = a / pm, my = b / pm;
    let g = 1 + (hash(a, b, seed) - 0.5) * grain * 1.4 + (vn(mx * 1.3, my * 1.3, seed) - 0.5) * grain * 0.7 + (vn(mx * 0.03, my * 0.03, seed + 1) - 0.5) * grain * 1.4;
    for (const f of folds) { const d = f[0] === 'y' ? my - f[1] : mx - f[1]; if (Math.abs(d) < 1.6) g *= 1 - 0.045 * Math.exp(-((d / 0.28) ** 2)) + 0.02 * Math.exp(-(((d - 0.55) / 0.4) ** 2)); }
    if (stain) g *= 1 - stain * Math.max(0, vn(mx * 0.03, my * 0.03, seed + 3) - 0.55) * 0.5;
    for (let q = 0; q < 3; q++) col[t + q] = cl((lo + px[s + q] / 255 * (hi[q] - lo)) * g) * 255;
  }
  // roughness, metalness and relief at half size
  const w2 = Math.ceil(w / 2), h2 = Math.ceil(h / 2), rel = c.relief ? await draw(c, w2, h2, c.relief, c.reliefBg ?? '#808080') : null, rm = c.roughSvg ? await draw(c, w2, h2, c.roughSvg, '#808080') : null, mm = c.metalSvg ? await draw(c, w2, h2, c.metalSvg, '#000000') : null, rv = c.rough ?? 0.86;
  for (let j = -3; j < h2 + 3; j++) for (let i = -3; i < w2 + 3; i++) {
    const X = (x >> 1) + i, Y = (y >> 1) + j; if (X < 0 || Y < 0 || X >= HS || Y >= HS) continue; const a = cl(i, 0, w2 - 1), b = cl(j, 0, h2 - 1), s = b * w2 + a, t = Y * HS + X, mx = a * 2 / pm, my = b * 2 / pm;
    const smear = (vn(mx * 0.09 + my * 0.02, my * 0.06, seed + 4) - 0.5) * 0.7 + (vn(mx * 0.5, my * 0.35, seed + 5) - 0.5) * 0.35 + (hash(a, b, seed + 6) - 0.5) * 0.25, base = rm ? rm[s * 3] / 255 : rv, swing = base > 0.7 ? 0.05 : 0.13;
    let scr = 0; if (base < 0.6 && !c.clean) { const q = vn(mx * 0.35 + my * 3.1, my * 0.12 - mx * 0.05, seed + 8); if (q > 0.93) scr = 0.12; }
    rough[t] = cl(base + smear * swing + scr, 0.04, 1) * 255; metal[t] = mm ? mm[s * 3] : (c.metal ?? 0) * 255;
    let z = rel ? (rel[s * 3] / 255 - 0.5) * (c.depth ?? 1) * pm / 2 : 0;                                                       // relief in mm between black and white
    if (base > 0.7 && !c.flat) z += (hash(a, b, seed + 9) - 0.5) * 0.10 + (vn(a * 0.45, b * 0.45, seed + 10) - 0.5) * 0.22;
    for (const f of folds) { const d = f[0] === 'y' ? my - f[1] : mx - f[1]; if (Math.abs(d) < 2) z -= 0.9 * Math.exp(-((d / 0.35) ** 2)); }
    H[t] = z;
  }
}
const nrm = Buffer.alloc(HS * HS * 3); for (let y = 0; y < HS; y++) for (let x = 0; x < HS; x++) { const at = (X, Y) => H[cl(Y, 0, HS - 1) * HS + cl(X, 0, HS - 1)], dx = (at(x + 1, y) - at(x - 1, y)) * 0.5, dy = (at(x, y + 1) - at(x, y - 1)) * 0.5, l = 1 / Math.hypot(dx, dy, 1), i = (y * HS + x) * 3; nrm[i] = (0.5 - dx * l * 0.5) * 255; nrm[i + 1] = (0.5 + dy * l * 0.5) * 255; nrm[i + 2] = (0.5 + l * 0.5) * 255; }
const save = (b, s, ch, n) => sharp(b, { raw: { width: s, height: s, channels: ch } }).png({ compressionLevel: 7 }).toFile(`${OUT}/${n}.png`);
await Promise.all([save(col, SIZE, 3, 'col'), save(nrm, HS, 3, 'nrm'), save(rough, HS, 1, 'rough'), save(metal, HS, 1, 'metal')]);
fs.writeFileSync(`${OUT}/atlas.json`, JSON.stringify(table, null, 0).replace(/\},/g, '},\n')); console.log('written', OUT);
const show = process.argv.indexOf('--show'); if (show > 0) for (const n of process.argv[show + 1].split(',')) { const r = placed.find((q) => q.c.name === n); if (r) await sharp(col, { raw: { width: SIZE, height: SIZE, channels: 3 } }).extract({ left: r.x, top: r.y, width: r.w, height: r.h }).png().toFile(`${ROOT}/build/t/dsk/cell_${n}.png`); }
await sharp(col, { raw: { width: SIZE, height: SIZE, channels: 3 } }).resize(1600, 1600).jpeg({ quality: 88 }).toFile(`${ROOT}/build/t/dsk/atlas.jpg`);
