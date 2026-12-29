// Pictures that are computed point by point: noise for water and flames, foam, the weave of cloth, the atlas of crumbs and marks. Only numbers in, bytes out, nothing imported:
// this file runs in a worker (world/made_worker.js, and app/made.mjs writes the finished pictures into build/made) beside the page. painted.js hands the pictures out. In the page they took 0.16 to 1.4 s, each in one piece in the middle of a picture (28 Dec).
const TAU = Math.PI * 2, clamp = (x, a = 0, b = 1) => (x < a ? a : x > b ? b : x), mix = (a, b, t) => a + (b - a) * t, step = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
/** Small seeded random generator (mulberry32), the same as in util.js. */
function rng(seed = 1) { let a = seed >>> 0; return () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const _f = new Float32Array(1), _u = new Uint32Array(_f.buffer);
/** 16 bit float, cut off like THREE.DataUtils.toHalfFloat. Only for numbers below 65504. */
export function toHalf(v) { _f[0] = v; const x = _u[0], s = (x >>> 16) & 0x8000, e = ((x >>> 23) & 0xff) - 127, m = x & 0x7fffff; return e < -27 ? s : e < -14 ? (s | (0x0400 >> (-e - 14))) + (m >> (-e - 1)) : (s | ((e + 15) << 10)) + (m >> 13); }
// smooth value noise, 0..1 (behaviors/damage_shape.js)
const hash = (x, y, z) => { let h = Math.imul(x, 374761393) ^ Math.imul(y, 668265263) ^ Math.imul(z, 2147483647 - 1274126177); h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; }, ease = (t) => t * t * (3 - 2 * t), lerp = (a, b, t) => a + (b - a) * t;
function noise(x, y, z = 0) { const i = Math.floor(x), j = Math.floor(y), k = Math.floor(z), u = ease(x - i), v = ease(y - j), w = ease(z - k); return lerp(lerp(lerp(hash(i, j, k), hash(i + 1, j, k), u), lerp(hash(i, j + 1, k), hash(i + 1, j + 1, k), u), v), lerp(lerp(hash(i, j, k + 1), hash(i + 1, j, k + 1), u), lerp(hash(i, j + 1, k + 1), hash(i + 1, j + 1, k + 1), u), v), w); }

// ------------------------------------------------------------------ noise and foam
/** Tileable 3D gradient noise, 32 x 32 x 32, four independent channels, 8 cells per tile, about -1..1, as 16 bit floats. */
function noise3() {
  const N = 32, P = 8, C = N / P, data = new Uint16Array(N * N * N * 4), r = rng(7), half = toHalf;
  const grads = [];
  for (let c = 0; c < 4; c++) {
    const g = new Float32Array(P * P * P * 3);
    for (let i = 0; i < P * P * P; i++) {
      const z = r() * 2 - 1, a = r() * TAU, s = Math.sqrt(1 - z * z);
      g[i * 3] = s * Math.cos(a); g[i * 3 + 1] = s * Math.sin(a); g[i * 3 + 2] = z;
    }
    grads.push(g);
  }
  const fade = (t) => t * t * t * (t * (t * 6 - 15) + 10);
  let o = 0;
  for (let z = 0; z < N; z++) for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    const fx = (x + 0.5) / C, fy = (y + 0.5) / C, fz = (z + 0.5) / C;
    const ix = Math.floor(fx), iy = Math.floor(fy), iz = Math.floor(fz);
    const dx = fx - ix, dy = fy - iy, dz = fz - iz, u = fade(dx), v = fade(dy), w = fade(dz);
    for (let c = 0; c < 4; c++) {
      const g = grads[c]; let sum = 0;
      for (let k = 0; k < 8; k++) {
        const a = k & 1, b = (k >> 1) & 1, d = k >> 2;
        const i = (((iz + d) % P) * P * P + ((iy + b) % P) * P + ((ix + a) % P)) * 3;
        sum += (a ? u : 1 - u) * (b ? v : 1 - v) * (d ? w : 1 - w) * (g[i] * (dx - a) + g[i + 1] * (dy - b) + g[i + 2] * (dz - d));
      }
      data[o++] = half(clamp(sum * 1.6, -1.5, 1.5));
    }
  }
  return data;
}
/** Tileable foam, 256 x 256: rg = normal, b = wall of the cell (thin bright lines), a = height. Two sizes of bubbles packed into each other. */
function bubbles() {
  const N = 256, r = rng(21), pts = [];
  // big bubbles first, small ones fill the gaps
  const add = (n, r0, r1, tries) => {
    for (let i = 0, k = 0; k < n && i < tries; i++) {
      const p = [r() * N, r() * N, r0 + (r1 - r0) * r() * r()]; let ok = true;
      for (const q of pts) {
        let dx = Math.abs(p[0] - q[0]), dy = Math.abs(p[1] - q[1]); if (dx > N / 2) dx = N - dx; if (dy > N / 2) dy = N - dy;
        if (dx * dx + dy * dy < (p[2] + q[2]) ** 2 * 0.62) { ok = false; break; }
      }
      if (ok) { pts.push(p); k++; }
    }
  };
  add(26, 11, 20, 900); add(160, 5, 10, 4000); add(700, 2.4, 4.6, 9000);
  const data = new Uint8Array(N * N * 4).fill(0), depth = new Float32Array(N * N).fill(-1e9), second = new Float32Array(N * N).fill(-1e9);
  for (const [px, py, pr] of pts) {
    const R = Math.ceil(pr * 1.7);
    for (let y = Math.floor(py) - R; y <= py + R; y++) for (let x = Math.floor(px) - R; x <= px + R; x++) {
      const dx = x + 0.5 - px, dy = y + 0.5 - py, d2 = dx * dx + dy * dy, w = pr * pr - d2;      // power diagram
      if (d2 > R * R) continue;
      const i = ((y + N) % N) * N + ((x + N) % N);
      if (w > depth[i]) {
        second[i] = depth[i]; depth[i] = w;
        const nx = dx / (pr * 1.5), ny = dy / (pr * 1.5), h = Math.sqrt(Math.max(0, 1 - nx * nx - ny * ny));
        data[i * 4] = clamp(nx * 0.5 + 0.5) * 255; data[i * 4 + 1] = clamp(ny * 0.5 + 0.5) * 255; data[i * 4 + 3] = clamp(h * (0.45 + pr / 36)) * 255;
      } else if (w > second[i]) second[i] = w;
    }
  }
  for (let i = 0; i < N * N; i++) {
    const e = depth[i] < -1e8 ? 1 : 1 - clamp((depth[i] - second[i]) / 34);
    data[i * 4 + 2] = e * e * 255;
    if (depth[i] < -1e8) { data[i * 4] = data[i * 4 + 1] = 128; data[i * 4 + 3] = 40; }
  }
  return data;
}
/** Tileable normal map of a cloth, 256 x 256. 'terry': loops of 1.6 mm on a tile of 4 cm. 'weave': threads of 0.6 mm on a tile of 2.4 cm. */
function fabric(kind) {
  const N = 256, h = new Float32Array(N * N), r = rng(kind === 'terry' ? 5 : 6), at = (x, y) => ((y + N) % N) * N + ((x + N) % N);
  if (kind === 'terry') for (let k = 0; k < 2600; k++) {                      // a loop: a short bent worm, the higher one hides the lower one
    const cx = r() * N, cy = r() * N, a = r() * TAU, len = 5 + 5 * r(), top = 0.5 + 0.5 * r();
    for (let s = -1; s <= 1; s += 0.12) { const x = cx + Math.cos(a + s * 0.9) * s * len, y = cy + Math.sin(a + s * 0.9) * s * len, z = top * (1 - 0.55 * s * s);
      for (let j = -3; j <= 3; j++) for (let i = -3; i <= 3; i++) { const d = i * i + j * j, v = z * Math.sqrt(Math.max(0, 1 - d / 11)), o = at(Math.round(x) + i, Math.round(y) + j); if (d < 11 && v > h[o]) h[o] = v; } }
  } else for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {            // plain weave of 40 x 40 threads, some a little thicker
    const T = N / 40, i = Math.floor(x / T), j = Math.floor(y / T), u = x / T - i - 0.5, v = y / T - j - 0.5, over = (i + j) & 1, warp = Math.cos(v * Math.PI) * 0.45 + 0.55, weft = Math.cos(u * Math.PI) * 0.45 + 0.55;
    const slub = 0.8 + 0.4 * Math.abs(Math.sin((over ? i : j) * 12.7 + 0.3 * Math.sin((over ? y : x) * TAU / N * 3)));
    h[y * N + x] = over ? Math.sqrt(Math.max(0, 1 - 3.4 * u * u)) * warp * slub : Math.sqrt(Math.max(0, 1 - 3.4 * v * v)) * weft * slub;
  }
  const data = new Uint8Array(N * N * 4), k = kind === 'terry' ? 3.2 : 1.6;
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const dx = (h[at(x + 1, y)] - h[at(x - 1, y)]) * k, dy = (h[at(x, y + 1)] - h[at(x, y - 1)]) * k, l = 1 / Math.hypot(dx, dy, 1), o = (y * N + x) * 4; data[o] = (0.5 - 0.5 * dx * l) * 255; data[o + 1] = (0.5 - 0.5 * dy * l) * 255; data[o + 2] = (0.5 + 0.5 * l) * 255; data[o + 3] = 255; }
  return data;
}

// ------------------------------------------------------------------ atlas of broken and spilled things (behaviors/damage_draw.js)
/** Solid surfaces, 32 px cells: [sRGB base, sRGB second tone, grain (cycles over the cell), contrast 0..1, kind]. */
const SOLID = {
  plaster: [[232, 230, 224], [206, 203, 196], 14, 0.5], gypsum_paper: [[196, 184, 164], [168, 154, 132], 20, 0.4], wood_pale: [[222, 190, 145], [186, 146, 98], 5, 0.9, 'fibre'], wood_dark: [[122, 84, 54], [92, 60, 37], 5, 0.8, 'fibre'],
  shell: [[226, 196, 164], [206, 170, 134], 18, 0.4], shell_white: [[240, 237, 230], [225, 220, 210], 18, 0.3], crisp: [[233, 190, 92], [196, 134, 52], 5, 0.8], pasta: [[230, 196, 112], [214, 176, 92], 8, 0.4],
  bean_black: [[38, 30, 30], [62, 46, 44], 6, 0.4], bean_pale: [[212, 190, 152], [192, 164, 122], 7, 0.5], lentil: [[128, 110, 66], [98, 82, 48], 8, 0.6], rice: [[236, 231, 216], [222, 214, 194], 9, 0.4],
  coffee: [[58, 36, 24], [34, 20, 13], 8, 0.7], soil: [[62, 45, 32], [34, 25, 18], 9, 0.9], terracotta: [[190, 110, 74], [166, 90, 58], 12, 0.5], clay: [[226, 214, 198], [205, 192, 174], 16, 0.4],
  filling: [[240, 239, 234], [216, 214, 208], 6, 0.5, 'fibre'], bread: [[232, 208, 160], [198, 158, 98], 9, 0.8, 'pores'], crust: [[172, 108, 52], [128, 74, 34], 7, 0.7], cake: [[226, 186, 110], [196, 146, 74], 11, 0.7, 'pores'],
  chocolate: [[74, 44, 30], [48, 28, 20], 9, 0.6, 'pores'], flesh_pale: [[240, 226, 178], [226, 204, 142], 9, 0.4], flesh_red: [[196, 54, 36], [150, 30, 24], 8, 0.7], flesh_orange: [[240, 160, 60], [224, 130, 36], 12, 0.5, 'rays'],
  flesh_green: [[204, 206, 122], [168, 184, 82], 7, 0.5], paper: [[238, 234, 222], [232, 227, 213], 4, 0.3], print: [[238, 234, 222], [96, 92, 88], 9, 0.5, 'print'], cardboard: [[186, 152, 110], [160, 126, 86], 12, 0.5, 'fibre'],
  herb: [[98, 106, 58], [66, 74, 40], 10, 0.8], spice: [[166, 84, 38], [128, 58, 26], 10, 0.6], cereal: [[214, 160, 82], [178, 118, 52], 8, 0.7], steel: [[96, 97, 98], [80, 81, 83], 10, 0.2],
  dent: [null, null, 0, 0, 'dent'],                                                           // half a moon pressed into a board: the one picture with alpha up here, 7 to 14 mm wide on the floor
};
/** Pictures with alpha, 128 px cells in the lower half. */
const MARKS = ['bruise', 'crack', 'tilecrack', 'chip', 'crease', 'wet', 'torn', 'spatter', 'foot_pale', 'foot_pale2', 'foot_dark', 'foot_dark2', 'foot_wet', 'foot_wet2', 'page', 'cavity'];
export const SIDE = 512; const C1 = 32, C2 = 128;
const cellOf = new Map(); Object.keys(SOLID).forEach((k, i) => cellOf.set(k, [(i % 16) * C1, ((i / 16) | 0) * C1, C1])); MARKS.forEach((k, i) => { cellOf.set(k, [(i % 4) * C2, i < 4 ? 64 : 64 + ((i / 4) | 0) * 112, C2]); });
/** Picture coordinates of a cell with a margin against bleeding: [u0, v0, u1, v1]. */
export function cell(name) { const c = cellOf.get(name) ?? cellOf.get('plaster'), h = c[2] === C1 ? C1 : 112, m = c[2] === C1 ? 3 : 1.5; return [(c[0] + m) / SIDE, (c[1] + m) / SIDE, (c[0] + c[2] - m) / SIDE, (c[1] + h - m) / SIDE]; }

function solidPixel([a, b, g, k, kind], x, y, s) {
  if (kind === 'dent') { const X = x * 2 - 1, Y = y * 2 - 1, r = Math.hypot(X * 0.85, Y) + 0.18 * (noise(X * 2 + 3, Y * 2 + 8) - 0.5), k = 1 - step(0.50, 0.74, r), side = clamp(0.5 - Y * 0.9, 0, 1); return [mix(250, 44, side), mix(226, 28, side), mix(190, 17, side), 255 * k * (0.16 + 0.42 * Math.abs(side - 0.5) * 2)]; }
  let t = noise(x * g + s * 13, y * g + s * 7) * 0.65 + noise(x * g * 2.7 + s, y * g * 2.7) * 0.35;
  if (kind === 'fibre') t = noise(x * g * 5 + s, y * g * 0.5) * 0.7 + noise(x * g * 11, y * g) * 0.3; if (kind === 'pores') { const p = noise(x * g * 2 + s, y * g * 2); t = p < 0.3 ? 1 : t * 0.55; } if (kind === 'rays') t = 0.5 + 0.5 * Math.sin(Math.atan2(y - 0.5, x - 0.5) * 10); if (kind === 'print') { const line = (y * 9) % 1; t = line > 0.35 && line < 0.7 && noise(x * 26, Math.floor(y * 9) * 3) > 0.38 ? 0.8 : 0; }
  t = 0.5 + (t - 0.5) * k * 1.6; return [mix(a[0], b[0], clamp(t, 0, 1)), mix(a[1], b[1], clamp(t, 0, 1)), mix(a[2], b[2], clamp(t, 0, 1)), 255];
}
/** x, y: -1..1, y down in the picture. -> [r, g, b, alpha 0..255] */
const MARK = {
  bruise(x, y) { const r = Math.hypot(x, y) + 0.22 * (noise(x * 2 + 5, y * 2) - 0.5); return [104, 66, 34, 170 * (1 - step(0.35, 0.95, r))]; },
  crack(x, y) { let a = 0; for (let i = 0; i < 6; i++) { const t = i * 1.05 + 0.4 * Math.sin(i * 7), c = Math.cos(t), s = Math.sin(t), l = x * c + y * s, d = Math.abs(-x * s + y * c + 0.10 * Math.sin(l * 6 + i * 2) + 0.05 * (noise(l * 9, i * 3) - 0.5)), len = 0.45 + 0.5 * noise(i * 3.3, 1); if (l > 0 && l < len) a = Math.max(a, (1 - step(0.008, 0.03, d)) * (1 - step(len * 0.6, len, l))); } return [54, 48, 42, 215 * a]; },
  tilecrack(x, y) { let a = 0; for (let i = 0; i < 4; i++) { const t = 0.5 + i * 1.7, c = Math.cos(t), s = Math.sin(t), l = x * c + y * s, d = Math.abs(-x * s + y * c + 0.06 * Math.sin(l * 4 + i) + 0.03 * (noise(l * 14, i * 5) - 0.5)), len = [0.98, 0.7, 0.9, 0.45][i]; if (l > 0 && l < len) a = Math.max(a, (1 - step(0.004, 0.016, d)) * (1 - step(len * 0.8, len, l))); } const p = 1 - step(0.05, 0.10, Math.hypot(x, y) + 0.05 * (noise(x * 20, y * 20) - 0.5)); return p > a ? [206, 196, 180, 245 * p] : [60, 55, 50, 225 * a]; },
  chip(x, y) { const r = Math.hypot(x * 1.15, y) + 0.34 * (noise(x * 2.6 + 3, y * 2.6) - 0.5) + 0.08 * (noise(x * 9, y * 9) - 0.5), k = 1 - step(0.62, 0.66, r), rim = step(0.48, 0.64, r), g = noise(x * 12, y * 12); return [mix(214, 118, rim * (y < 0 ? 0.9 : 0.25)) - 18 * g, mix(203, 108, rim * (y < 0 ? 0.9 : 0.25)) - 18 * g, mix(186, 96, rim * (y < 0 ? 0.9 : 0.25)) - 18 * g, 250 * k]; },
  crease(x, y) { let a = 0; for (let i = 0; i < 5; i++) { const t = 0.3 + i * 0.75, c = Math.cos(t), s = Math.sin(t), l = x * c + y * s, d = Math.abs(-x * s + y * c - 0.25 * (noise(i * 5, 2) - 0.5) + 0.05 * Math.sin(l * 5 + i)); a = Math.max(a, (1 - step(0.006, 0.03, d)) * (1 - step(0.5, 0.9, Math.abs(l))) * (0.5 + 0.5 * noise(l * 12, i))); } return [212, 200, 180, 165 * a]; },
  wet(x, y) { const r = Math.hypot(x, y) + 0.30 * (noise(x * 2.2 + 11, y * 2.2) - 0.5) + 0.05 * (noise(x * 11, y * 11) - 0.5); return [44, 34, 28, 120 * (1 - step(0.66, 0.80, r))]; },
  torn(x, y) { const w = Math.atan2(y, x), r = Math.hypot(x, y), o = 0.72 + 0.34 * (noise(w * 1.7 + 9, 4) - 0.5) + 0.10 * (noise(w * 7 + 30, 1) - 0.5), a = 1 - step(o - 0.02, o + 0.02, r), brown = step(0.55, 0.7, noise(x * 5, y * 5 + 40)), g = noise(x * 16, y * 16) * 18; return [mix(230, 188, brown) - g, mix(228, 172, brown) - g, mix(221, 146, brown) - g, 250 * a]; },
  spatter(x, y) { let a = 0; for (let i = 0; i < 26; i++) { const t = i * 2.4, d = 0.12 + 0.8 * ((i * 0.618) % 1), r = 0.10 * (1 - d) + 0.02; a = Math.max(a, 1 - step(r * 0.8, r, Math.hypot(x - Math.cos(t) * d, y - Math.sin(t) * d))); } return [58, 40, 28, 190 * a]; },
  foot(x, y, seed) { // sole of a left sock or shoe: heel below, ball above, the arch open on the inner side (x > 0)
    const Y = -y, half = Y < -0.45 ? 0.36 * Math.sqrt(clamp(1 - ((Y + 0.52) / 0.44) ** 2, 0, 1)) + 0.02 : Y < 0.1 ? mix(0.33, 0.44, (Y + 0.45) / 0.55) : 0.50 * Math.sqrt(clamp(1 - ((Y - 0.32) / 0.66) ** 2, 0, 1)), arch = 0.30 * Math.exp(-(((Y + 0.12) / 0.24) ** 2)), inside = step(-0.02, 0.05, half - Math.abs(x) - (x > 0 ? arch : 0)); return inside * (0.45 + 0.55 * noise(x * 7 + seed, y * 9)) * (0.6 + 0.4 * noise(x * 26, y * 26 + seed)); },
  foot_pale(x, y) { return [236, 232, 222, 215 * MARK.foot(x, y, 3)]; }, foot_pale2(x, y) { return [236, 232, 222, 105 * step(0.25, 0.7, MARK.foot(x, y, 21))]; },
  foot_dark(x, y) { return [58, 43, 31, 205 * MARK.foot(x, y, 5)]; }, foot_dark2(x, y) { return [58, 43, 31, 100 * step(0.25, 0.7, MARK.foot(x, y, 33))]; },
  foot_wet(x, y) { return [34, 28, 24, 92 * step(0.05, 0.45, MARK.foot(x, y, 47))]; }, foot_wet2(x, y) { return [34, 28, 24, 78 * step(0.42, 0.72, MARK.foot(x, y, 61))]; },                     // wet wood is darker, that is all; it dries from the thin places first
  page(x, y) { // a book page: 23 lines, words, a short last line, a number at the foot
    const l = (y + 0.82) / 0.068, i = Math.floor(l), t = l - i, word = noise(x * 15 + i * 7.7, i * 3.1), end = i % 7 === 6 ? 0.1 : 0.78, ink = i >= 0 && i < 23 && x > (i % 7 === 0 ? -0.66 : -0.78) && x < end && t > 0.34 && t < 0.72 && word > 0.33 ? 0.62 + 0.3 * noise(x * 60, i * 9) : y > 0.86 && y < 0.90 && Math.abs(x) < 0.03 ? 0.7 : 0, p = 238 - 7 * noise(x * 3, y * 3); return [mix(p, 74, ink), mix(p - 4, 72, ink), mix(p - 15, 70, ink), 255];
  },
  cavity(x, y) { const g = noise(x * 6, y * 6) * 10; return [70 + g, 62 + g, 54 + g, 255]; },
};
function atlas() {
  const out = new Uint8Array(SIDE * SIDE * 4), put = (X, Y, c) => { const o = (Y * SIDE + X) * 4; for (let i = 0; i < 4; i++) out[o + i] = clamp(Math.round(c[i]), 0, 255); }; let n = 0;
  for (const [k, row] of Object.entries(SOLID)) { const [X, Y] = cellOf.get(k); n++; for (let j = 0; j < C1; j++) for (let i = 0; i < C1; i++) put(X + i, Y + j, solidPixel(row, (i + 0.5) / C1, (j + 0.5) / C1, n)); }
  for (const k of MARKS) { const [X, Y] = cellOf.get(k); for (let j = 0; j < 112; j++) { const y = ((j + 0.5) / 112) * 2 - 1; for (let i = 0; i < C2; i++) { const c = MARK[k](((i + 0.5) / C2) * 2 - 1, y); if (j < 2 || j > 109 || i < 2 || i > C2 - 3) c[3] = k === 'cavity' || k === 'page' ? 255 : 0; put(X + i, Y + j, c); } } }
  return out;
}

export const PAINT = { noise3, bubbles, terry: () => fabric('terry'), weave: () => fabric('weave'), atlas };
