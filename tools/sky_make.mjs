// Makes the afternoon sky for bake and app out of a Poly Haven "puresky" photo and writes the shared numbers.
//   node tools/sky_make.mjs [--id kloofendal_48d_partly_cloudy_puresky] [--look out.jpg] [--dry]
// Result: assets-src/hdri/house_sky/house_sky.hdr (sun disc removed, turned and bent so that the photo's sun stands at the house's sun,
// ground colour below the horizon, already in scene units) and spec/sky.json.
// Scene units = Blender units: sun strength is irradiance on a facing surface, the sky is radiance, a lightmap is irradiance / pi.
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'), PI = Math.PI, RAD = PI / 180;
const sharp = createRequire(path.join(ROOT, 'app', 'package.json'))('sharp');
const arg = (n, d) => { const i = process.argv.indexOf(`--${n}`); return i < 0 ? d : process.argv[i + 1]; };

// ------------------------------------------------ the decisions
const SUN = { azimuth: 245, altitude: 38 };          // compass degrees, spec/HOUSE.md
const SUN_COLOR = [1.0, 0.915, 0.795];               // linear, sunlight at 38 degrees against a D65 white
const SUN_E = 4.2;                                   // red channel of the sun's irradiance (luminance about 3.9)
const SKY_E = 1.45;                                  // luminance of the sky's irradiance on open ground: a bright day with some clouds, sun : sky = 2.7 : 1
const SATURATION = 0.92, GREEN = 0.12, LIFT = 0.45;   // the photo's blue is a little violet and dark; a summer sky has more haze
const GROUND = [0.20, 0.205, 0.165];                 // mean albedo of lawn, paving and trees below the horizon
const id = arg('id', 'kloofendal_48d_partly_cloudy_puresky');

const src = path.join(ROOT, 'assets-src/hdri', id, `${id}_4k.hdr`), dst = path.join(ROOT, 'assets-src/hdri/house_sky/house_sky.hdr');
const lum = (r, g, b) => 0.2126 * r + 0.7152 * g + 0.0722 * b;

function readHdr(file) {
  const b = fs.readFileSync(file); let p = 0; const line = () => { const e = b.indexOf(10, p), s = b.toString('latin1', p, e); p = e + 1; return s; };
  let s; while ((s = line()) !== '') if (/^FORMAT=/.test(s) && !/32-bit_rle_rgbe/.test(s)) throw new Error('unknown format ' + s);
  const m = /^-Y (\d+) \+X (\d+)$/.exec(line()); if (!m) throw new Error('unknown orientation');
  const h = +m[1], w = +m[2], out = new Float32Array(w * h * 3), row = new Uint8Array(w * 4);
  for (let y = 0; y < h; y++) {
    if (b[p] === 2 && b[p + 1] === 2 && ((b[p + 2] << 8) | b[p + 3]) === w) {
      p += 4;
      for (let c = 0; c < 4; c++) for (let x = 0; x < w;) { let n = b[p++]; if (n > 128) { n -= 128; const v = b[p++]; while (n--) row[c * w + x++] = v; } else while (n--) row[c * w + x++] = b[p++]; }
    } else for (let x = 0; x < w; x++) for (let c = 0; c < 4; c++) row[c * w + x] = b[p++];
    for (let x = 0; x < w; x++) { const e = row[3 * w + x], f = e ? 2 ** (e - 136) : 0, o = (y * w + x) * 3; for (let c = 0; c < 3; c++) out[o + c] = (row[c * w + x] + 0.5) * f; }
  }
  return { w, h, d: out };
}

function writeHdr(file, { w, h, d }) {
  const parts = [Buffer.from(`#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y ${h} +X ${w}\n`, 'latin1')], row = new Uint8Array(w * 4), max = Buffer.alloc(w * 8 + 64);
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const o = (y * w + x) * 3, m = Math.max(d[o], d[o + 1], d[o + 2]);
      if (m < 1e-30) { for (let c = 0; c < 4; c++) row[c * w + x] = 0; continue; }
      const e = Math.ceil(Math.log2(m) + 1e-9), f = 256 / 2 ** e;
      for (let c = 0; c < 3; c++) row[c * w + x] = Math.max(0, Math.min(255, Math.floor(d[o + c] * f))); row[3 * w + x] = e + 128;
    }
    let q = 0; max[q++] = 2; max[q++] = 2; max[q++] = w >> 8; max[q++] = w & 255;
    for (let c = 0; c < 4; c++) {
      const a = row.subarray(c * w, (c + 1) * w);
      for (let x = 0; x < w;) {
        let r = 1; while (x + r < w && r < 127 && a[x + r] === a[x]) r++;
        if (r > 2) { max[q++] = 128 + r; max[q++] = a[x]; x += r; continue; }
        let n = 1; while (x + n < w && n < 128 && !(x + n + 2 < w && a[x + n] === a[x + n + 1] && a[x + n] === a[x + n + 2])) n++;
        max[q++] = n; for (let i = 0; i < n; i++) max[q++] = a[x + i]; x += n;
      }
    }
    parts.push(Buffer.from(max.subarray(0, q)));
  }
  fs.mkdirSync(path.dirname(file), { recursive: true }); fs.writeFileSync(file + '.tmp', Buffer.concat(parts)); fs.renameSync(file + '.tmp', file);
}

/** Bilinear sample, u wraps. */
function sample({ w, h, d }, u, v, out) {
  let x = (u - Math.floor(u)) * w - 0.5, y = Math.max(0, Math.min(h - 1, v * h - 0.5)); if (x < 0) x += w;
  const x0 = Math.floor(x) % w, x1 = (x0 + 1) % w, y0 = Math.floor(y), y1 = Math.min(h - 1, y0 + 1), fx = x - Math.floor(x), fy = y - y0;
  for (let c = 0; c < 3; c++) out[c] = (d[(y0 * w + x0) * 3 + c] * (1 - fx) + d[(y0 * w + x1) * 3 + c] * fx) * (1 - fy) + (d[(y1 * w + x0) * 3 + c] * (1 - fx) + d[(y1 * w + x1) * 3 + c] * fx) * fy;
}

/** Irradiance on level ground from the upper half. */
function ground({ w, h, d }) {
  const E = [0, 0, 0];
  for (let y = 0; y < h / 2; y++) { const el = (0.5 - (y + 0.5) / h) * PI, k = Math.sin(el) * Math.cos(el) * (2 * PI / w) * (PI / h); for (let x = 0; x < w; x++) for (let c = 0; c < 3; c++) E[c] += d[(y * w + x) * 3 + c] * k; }
  return E;
}

const photo = readHdr(src), { w, h } = photo;
// where the photo's sun is: the brightest pixels
let top = 0; for (let i = 0; i < w * h / 2; i++) top = Math.max(top, lum(photo.d[i * 3], photo.d[i * 3 + 1], photo.d[i * 3 + 2]));
let sx = 0, sy = 0, sz = 0, sw = 0;
for (let y = 0; y < h / 2; y++) for (let x = 0; x < w; x++) { const o = (y * w + x) * 3, l = lum(photo.d[o], photo.d[o + 1], photo.d[o + 2]); if (l > top * 0.5) { sx += Math.cos((x + 0.5) / w * 2 * PI) * l; sz += Math.sin((x + 0.5) / w * 2 * PI) * l; sy += y * l; sw += l; } }
const sunU = (Math.atan2(sz, sx) / (2 * PI) + 1) % 1, sunEl = 90 - (sy / sw + 0.5) / h * 180, raw = ground(photo);
// Blender and app: u = 0.5 - atan2(y, x) / 2 pi  (Blender axes: x east, y north)
const az = SUN.azimuth * RAD, wantU = ((0.5 - Math.atan2(Math.cos(az), Math.sin(az)) / (2 * PI)) % 1 + 1) % 1;
const bend = (sunEl - SUN.altitude) / (SUN.altitude * (90 - SUN.altitude));    // el(photo) = el + bend * el * (90 - el): horizon and zenith stay

// the level above which light is "sun": a soft ceiling keeps the glow around the sun and removes the disc
const mean = lum(...raw) / PI, cap = mean * 6, out = { w, h, d: new Float32Array(w * h * 3) }, px = [0, 0, 0];
for (let y = 0; y < h; y++) {
  const el = 90 - (y + 0.5) / h * 180, up = Math.max(el, 0), e = up + bend * up * (90 - up);
  for (let x = 0; x < w; x++) {
    sample(photo, (x + 0.5) / w - wantU + sunU, (90 - Math.max(e, 0.15)) / 180, px);
    const l = lum(...px), soft = l > cap * 0.5 ? cap * 0.5 + (cap * 0.5) * (1 - Math.exp(-(l - cap * 0.5) / (cap * 0.5))) : l, k = l > 0 ? soft / l : 0, o = (y * w + x) * 3;
    const blue = Math.max(0, 1 - px[0] / Math.max(px[2], 1e-6)); px[1] *= 1 + GREEN * blue; for (let c = 0; c < 3; c++) px[c] = (l + (px[c] - l) * SATURATION) * (1 + LIFT * blue);
    for (let c = 0; c < 3; c++) out.d[o + c] = px[c] * k;
  }
}
const clean = ground(out), gain = SKY_E / lum(...clean);
for (let i = 0; i < out.d.length; i++) out.d[i] *= gain;
const E = clean.map((v) => v * gain), sunG = SUN_COLOR.map((c) => c * SUN_E * Math.sin(SUN.altitude * RAD)), below = GROUND.map((a, c) => a * (E[c] + sunG[c] * 0.8) / PI);
for (let y = h / 2; y < h; y++) {
  const t = Math.min(1, (y + 0.5 - h / 2) / h * 180 / 3), k = t * t * (3 - 2 * t);
  for (let x = 0; x < w; x++) for (let c = 0; c < 3; c++) { const o = (y * w + x) * 3 + c; out.d[o] += (below[c] - out.d[o]) * k; }
}

/** Radiance as 9 real spherical harmonics per colour, Blender axes (x east, y north, z up), order 1, y, z, x, xy, yz, 3zz-1, xz, xx-yy. */
function harmonics({ w, h, d }) {
  const sh = Array.from({ length: 9 }, () => [0, 0, 0]);
  for (let y = 0; y < h; y += 4) { const el = (0.5 - (y + 2) / h) * PI, ce = Math.cos(el), Z = Math.sin(el), k = (2 * PI / w * 4) * (PI / h * 4) * ce;
    for (let x = 0; x < w; x += 4) { const a = (0.5 - (x + 2) / w) * 2 * PI, X = Math.cos(a) * ce, Y = Math.sin(a) * ce, o = ((y + 2) * w + x + 2) * 3;
      const B = [0.282095, 0.488603 * Y, 0.488603 * Z, 0.488603 * X, 1.092548 * X * Y, 1.092548 * Y * Z, 0.315392 * (3 * Z * Z - 1), 1.092548 * X * Z, 0.546274 * (X * X - Y * Y)];
      for (let j = 0; j < 9; j++) for (let c = 0; c < 3; c++) sh[j][c] += d[o + c] * B[j] * k; } }
  return sh.flat().map((v) => +v.toFixed(5));
}

const r = (v, n = 3) => +v.toFixed(n), alt = SUN.altitude * RAD;
console.log({ photo: id, size: [w, h], photoSun: { u: r(sunU), altitude: r(sunEl, 1), peak: top.toExponential(2) }, wantU: r(wantU, 4), rawE: raw.map((v) => r(v)), cleanE: clean.map((v) => r(v)), gain: r(gain), skyE: E.map((v) => r(v)), sunE: SUN_COLOR.map((c) => r(c * SUN_E)) });
if (!process.argv.includes('--dry')) {
  writeHdr(dst, out);
  fs.writeFileSync(path.join(ROOT, 'spec', 'sky.json'), JSON.stringify({
    _about: 'Afternoon sky and sun, the same numbers for the Cycles bake and the app. Made by tools/sky_make.mjs, change the numbers there.',
    _units: 'sun: irradiance on a surface that faces it (= Blender sun light strength) for each colour = sunColor * sunIntensity. sky: radiance = hdr * skyIntensity (= Blender world strength). Lightmap = irradiance / pi. All colours linear Rec.709.',
    hdr: path.relative(ROOT, dst).replace(/\\/g, '/'),
    rotation: 0,
    _rotation: 'degrees about Blender Z (mapping node of the environment texture). The file is already turned: its sun side is at compass 245. u = 0.5 looks to Blender +X, u grows clockwise seen from above.',
    skyIntensity: 1,
    sunColor: SUN_COLOR, sunIntensity: SUN_E, sunAngle: 0.533, sunAzimuth: SUN.azimuth, sunAltitude: SUN.altitude,
    toSun: [r(Math.sin(az) * Math.cos(alt), 5), r(Math.cos(az) * Math.cos(alt), 5), r(Math.sin(alt), 5)],
    exposure: 1, exposureInterior: 4,
    _exposure: 'linear multiplier before the tone curve (Khronos PBR Neutral) for a fair picture: outdoors in the sun 1, a daylit room about 4. In Blender: view exposure = log2(value). The app measures its own.',
    skyIrradianceUp: E.map((v) => r(v)), _skyIrradianceUp: 'check value: light of the sky without sun on open level ground',
    groundAlbedo: GROUND,
    sh: harmonics(out), _sh: '9 x rgb, radiance of the sky without sun, Blender axes, order 1, y, z, x, xy, yz, 3zz-1, xz, xx-yy',
    source: { name: id, url: `https://polyhaven.com/a/${id}`, licence: 'CC0 1.0' },
  }, null, 2) + '\n');
}
const look = arg('look');
if (look) {
  const W = 1024, H = 512, tone = (v) => { v = Math.max(0, v); v = v < 0.6 ? v : 0.6 + 0.4 * (1 - Math.exp(-(v - 0.6) / 0.4)); return 255 * (v <= 0.0031308 ? v * 12.92 : 1.055 * v ** (1 / 2.4) - 0.055); }, buf = Buffer.alloc(W * H * 3);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { sample(out, (x + 0.5) / W, (y + 0.5) / H, px); for (let c = 0; c < 3; c++) buf[(y * W + x) * 3 + c] = tone(px[c]); }
  await sharp(buf, { raw: { width: W, height: H, channels: 3 } }).jpeg({ quality: 90 }).toFile(look);
}
