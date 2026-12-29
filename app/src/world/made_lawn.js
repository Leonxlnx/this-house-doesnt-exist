// The lawn in numbers: where grass grows, where it is pressed, dry or lush, how high every square metre lies, the sheet over all of it, the picture of the tips and the blades of one square metre.
// Nothing imported and nothing kept: the same layout gives the same bytes. app/made.mjs runs it once and writes the result into build/made, the page takes that (made.js); when the layout or this file has changed since,
// a worker computes it anew. What is drawn with it: behaviors/lawn.js. The fields of hs are explained there.
// The heights are the twins of ground(), uneven() and strip_top() in blender/assets/outside/site_common.py.
export const CELL = 0.06, RIM = 0.045;           // metres: a cell of the mask, bare soil along edges
export const STAND = { near: { side: 42, w: 0.0034, h: 0.058 }, far: { side: 36, w: 0.0060, h: 0.055, simple: 1 } }, MID = -19.1, SOUTH = -26.35;          // SOUTH: middle of the far sidewalk, beyond it lie the front lawns of the neighbours across the street
export const SPLIT = 3;             // Blender y between the front and the back lawn: one of the two is always out of sight
const clamp = (x, a = 0, b = 1) => (x < a ? a : x > b ? b : x), smooth = (t) => { t = clamp(t); return t * t * (3 - 2 * t); };
const random = (s) => () => { s = (s + 0x6d2b79f5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };

// ------------------------------------------------------------------ heights (Blender x, y)
const lot = (y) => (y < 0 ? -0.45 - 0.3 * clamp((-y - 3) / 8) : -0.45 + 0.15 * smooth((y - 5) / 8));
const uneven = (x, y) => 0.0045 * Math.sin(0.9 * x + 1.3) * Math.sin(0.7 * y + 0.4) + 0.003 * Math.sin(2.1 * x + 0.8 * y + 2) + 0.0015 * Math.sin(4.3 * y - 2.9 * x);
function ground(x, y) {
  let z = lot(y); if (x < -6.5 || x > 29.5 || y <= -1) return z; if (y > 8) z += (-0.3 - z) * smooth(Math.min(x, 16 - x));
  if (y > 7.4) z += (Math.min(z, -0.462) - z) * smooth((x - 16.6) / 1.4) * smooth((24.8 - x) / 1.4) * (1 - smooth((y - 8.8) / 3.2)); return z;
}
function strip(x, y, cuts) {
  const d = Math.abs(y - MID), e = (d - 5.5) / 1; let k = 0; for (const [a, b] of cuts) k = Math.max(k, smooth(Math.min(x - a + 0.9, b + 0.9 - x) / 0.9)); return -0.766 + 0.024 * clamp(1 - e * e) - 0.106 * k * clamp((6.5 - d) / 2);
}
/** Height of the lawn. onStrip: which of the two surfaces, the lot or the strip at the curb (they meet below the sidewalk). Across the street everything is mirrored at MID. */
export const heightAt = (x, y, cuts = [], onStrip = y < -12 && y > SOUTH) => (onStrip ? strip(x, y, cuts) : (y < SOUTH ? lot(2 * MID - y) : ground(x, y)) + uneven(x, y));

/** Where grass grows, 0..255 per cell, with soft edges: the share of the cell that is lawn. */
export function makeMask({ area, rects = [], polys = [], discs = [] }) {
  const [x0, x1, y0, y1] = area, w = Math.round((x1 - x0) / CELL), h = Math.round((y1 - y0) / CELL), m = new Uint8Array(w * h).fill(255), cut = (i, j, share) => { const k = j * w + i, v = 255 * (1 - share); if (v < m[k]) m[k] = v; };
  const range = (a, b, o, n) => [Math.max(0, Math.floor((a - o) / CELL)), Math.min(n - 1, Math.floor((b - o) / CELL))], over = (i, o, a, b) => clamp((Math.min(b, o + (i + 1) * CELL) - Math.max(a, o + i * CELL)) / CELL);
  for (const [a, b, c, d] of rects) { const [i0, i1] = range(a - RIM, b + RIM, x0, w), [j0, j1] = range(c - RIM, d + RIM, y0, h); for (let j = j0; j <= j1; j++) { const v = over(j, y0, c - RIM, d + RIM); for (let i = i0; i <= i1; i++) cut(i, j, v * over(i, x0, a - RIM, b + RIM)); } }
  for (const [x, y, r] of discs) { const [i0, i1] = range(x - r, x + r, x0, w), [j0, j1] = range(y - r, y + r, y0, h); for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) cut(i, j, clamp((r - Math.hypot(x0 + (i + 0.5) * CELL - x, y0 + (j + 0.5) * CELL - y)) / CELL + 0.5)); }
  for (const p of polys) {
    let a = 1e9, b = -1e9, c = 1e9, d = -1e9; for (const [x, y] of p) { a = Math.min(a, x); b = Math.max(b, x); c = Math.min(c, y); d = Math.max(d, y); } const [i0, i1] = range(a, b, x0, w), [j0, j1] = range(c, d, y0, h);
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
      const x = x0 + (i + 0.5) * CELL, y = y0 + (j + 0.5) * CELL; let in_ = false, near = 1e9;
      for (let k = 0, l = p.length - 1; k < p.length; l = k++) { const [px, py] = p[k], [qx, qy] = p[l], ex = qx - px, ey = qy - py, t = clamp(((x - px) * ex + (y - py) * ey) / (ex * ex + ey * ey || 1)); const dx = x - px - ex * t, dy = y - py - ey * t, q = dx * dx + dy * dy; if (q < near) near = q; if (py > y !== qy > y && x < ((qx - px) * (y - py)) / (qy - py) + px) in_ = !in_; }
      near = Math.sqrt(near); cut(i, j, clamp((in_ ? near : -near) / CELL + 0.5));
    }
  }
  return { data: m, w, h, x0, y0 };
}

/** Where something lies on the grass, 0..255: from the rim of the disc on it lies down within 6 cm. Nothing leaves a bald spot after an hour. */
export function makePress(pressed = [], { w, h, x0, y0 }) {
  const m = new Uint8Array(w * h); for (const [x, y, r] of pressed) for (let j = Math.max(0, Math.floor((y - r - y0) / CELL)), j1 = Math.min(h - 1, Math.floor((y + r - y0) / CELL)); j <= j1; j++) for (let i = Math.max(0, Math.floor((x - r - x0) / CELL)), i1 = Math.min(w - 1, Math.floor((x + r - x0) / CELL)); i <= i1; i++) { const v = 255 * clamp((r - Math.hypot(x0 + (i + 0.5) * CELL - x, y0 + (j + 0.5) * CELL - y)) / 0.06 + 0.5), k = j * w + i; if (v > m[k]) m[k] = v; }
  return m;
}

/** How dry (128 to 255) or lush (128 to 0) the grass is, on the cells of the mask. */
export function makeTone({ clouds = [], shapes = [] }, { w, h, x0, y0 }) {
  const m = new Uint8Array(w * h).fill(128); if (!shapes.length) return m; const S = shapes.map((s) => Uint8Array.from({ length: 256 }, (_, i) => parseInt(s.substr(i * 2, 2), 16)));
  for (const [x, y, s, deg, shape, sign] of clouds) {
    const a = (deg * Math.PI) / 180, c = Math.cos(a), q = Math.sin(a), G = S[shape % S.length], e = s * 0.71, i0 = Math.max(0, Math.floor((x - e - x0) / CELL)), i1 = Math.min(w - 1, Math.floor((x + e - x0) / CELL)), j0 = Math.max(0, Math.floor((y - e - y0) / CELL)), j1 = Math.min(h - 1, Math.floor((y + e - y0) / CELL));
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
      const dx = x0 + (i + 0.5) * CELL - x, dy = y0 + (j + 0.5) * CELL - y, u = ((dx * c + dy * q) / s + 0.5) * 16 - 0.5, v = (0.5 - (dy * c - dx * q) / s) * 16 - 0.5; if (u < -0.5 || v < -0.5 || u > 15.5 || v > 15.5) continue;
      const p = clamp(Math.floor(u), 0, 14), r = clamp(Math.floor(v), 0, 14), f = clamp(u - p), g = clamp(v - r), k = r * 16 + p, t = (G[k] * (1 - f) + G[k + 1] * f) * (1 - g) + (G[k + 16] * (1 - f) + G[k + 17] * f) * g; m[j * w + i] = clamp(m[j * w + i] + sign * t * 0.5, 0, 255);
    }
  }
  return m;
}

/** One square metre of blades: three triangles each, one if simple. The normal is made in the shader, but three switches to flat shading (and has no vNormal) when the attribute is missing. aRoot: place in the tile, aBlade: direction, height, bend, tone. position: across, along, 0. */
function stand({ side, simple }, seed) {
  const n = side * side, c = simple ? 3 : 5, r = random(seed), P = new Float32Array(n * c * 3), R = new Float32Array(n * c * 2), B = new Float32Array(n * c * 4), I = new (n * c > 65535 ? Uint32Array : Uint16Array)(n * (simple ? 3 : 9)), N = new Int8Array(n * c * 4), T = simple ? [-1, 0, 1, 0, 0, 1] : [-1, 0, 1, 0, 0.86, 0.52, -0.86, 0.52, 0, 1], F = simple ? [0, 1, 2] : [0, 1, 2, 0, 2, 3, 3, 2, 4];
  for (let k = 0; k < n; k++) {
    const x = ((k % side) + r()) / side, z = (Math.floor(k / side) + r()) / side, a = r() * 6.2832, h = 0.62 + 0.62 * r() ** 1.4, b = simple ? 0.14 + 0.86 * r() ** 1.4 : 0.08 + 0.62 * r() ** 1.7, tone = r();
    for (let v = 0; v < c; v++) { const i = k * c + v; P[i * 3] = T[v * 2]; P[i * 3 + 1] = T[v * 2 + 1]; R[i * 2] = x; R[i * 2 + 1] = z; B.set([a, h, b, tone], i * 4); N[i * 4 + 1] = 127; }
    I.set(F.map((q) => q + k * c), k * F.length);
  }
  return { P, R, B, I, N };
}
/** A picture of 256 x 256 grass tips from above, laid side by side without a seam: red how high the grass is there, green how much straw. */
export function makeTips(seed = 7) {
  const N = 256, r = random(seed), H = new Float32Array(N * N), G = new Float32Array(N * N).fill(0.4), D = new Uint8Array(N * N * 4);
  for (let k = 0; k < 26000; k++) { const x = r() * N, y = r() * N, a = r() * 6.2832, l = 1 + 3.2 * r(), top = 0.30 + 0.70 * r() ** 0.8, g = r() ** 1.6; for (let t = 0; t <= l; t += 0.6) { const i = (Math.round(y + Math.sin(a) * t) & 255) * N + (Math.round(x + Math.cos(a) * t) & 255), h = top * (0.45 + (0.55 * t) / l); if (h > H[i]) { H[i] = h; G[i] = g; } } }
  for (let i = 0; i < N * N; i++) { D[i * 4] = 255 * clamp(H[i]); D[i * 4 + 1] = 255 * clamp(G[i]); D[i * 4 + 3] = 255; } return D;
}


/** Every square metre once: height of its corners, its mowing lane, and whether anything grows on it. */
export function planLawn(hs, mask) {
  const P = {};

    const [x0, x1, y0, y1] = hs.area, nx = (P.nx = Math.ceil(x1) - Math.floor(x0)), ny = (P.ny = Math.ceil(y1) - Math.floor(y0)), m = mask, regions = hs.regions ?? []; P.ox = Math.floor(x0); P.oy = Math.floor(y0); P.tiles = new Float32Array(nx * ny * 16); P.grows = new Uint8Array(nx * ny);
    for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
      const x = P.ox + i, y = P.oy + j, k = j * nx + i, o = k * 16, s = y + 0.5 < -12 && y + 0.5 > SOUTH, low = y + 0.5 < MID ? (hs.cutsS ?? []) : (hs.cuts ?? []), a = Math.max(0, Math.floor((x - m.x0) / CELL)), b = Math.min(m.w, Math.ceil((x + 1 - m.x0) / CELL)), c = Math.max(0, Math.floor((y - m.y0) / CELL)), d = Math.min(m.h, Math.ceil((y + 1 - m.y0) / CELL)); let any = 0;
      for (let q = c; q < d && !any; q += 2) for (let p = a; p < b; p += 2) if (m.data[q * m.w + p] > 130) { any = 1; break; } P.grows[k] = any;
      const g = regions.find((r) => x + 0.5 > r[0] && x + 0.5 < r[1] && y + 0.5 > r[2] && y + 0.5 < r[3]), w = ((g?.[4] ?? 0) * Math.PI) / 180, h = (p, q) => heightAt(p, q, low, s);
      P.tiles.set([x, -(y + 1), (i * 7 + j * 13 + ((i * j) % 5)) % 4, h(x + 0.5, y + 0.5), h(x, y + 1), h(x + 1, y + 1), h(x, y), h(x + 1, y), h(x + 0.5, y + 1), h(x, y + 0.5), h(x + 1, y + 0.5), h(x + 0.5, y), Math.cos(w), Math.sin(w), g?.[5] ?? 0, g?.[6] ?? 0], o);
      if (any) { const T = P.tiles, z = (a, b) => { const c = a < 0.5 ? 0 : 1, r = b < 0.5 ? 0 : 1, u = a * 2 - c, v = b * 2 - r, G = [o + 4, o + 8, o + 5, o + 9, o + 3, o + 10, o + 6, o + 11, o + 7], q = r * 3 + c; return (T[G[q]] * (1 - u) + T[G[q + 1]] * u) * (1 - v) + (T[G[q + 3]] * (1 - u) + T[G[q + 4]] * u) * v; }; let up = 0; for (let p = 1; p < 36; p++) { const a = (p % 6) / 6 + 1 / 12, b = Math.floor(p / 6) / 6 + 1 / 12; up = Math.max(up, h(x + a, y + 1 - b) - z(a, b)); } T[o + 2] += Math.min(up, 0.036) * 10; }       // three: z = -y, so the northern edge comes first
    }
  return P;
}
/** The sheet: which tiles lie in front and which behind, the four attributes of each one after the other (tile, corners, middles, lane) and the box around them. */
function sheets({ tiles: T, grows, nx, oy }) {
  return [0, 1].map((back) => {
    const list = []; for (let k = 0; k < grows.length; k++) if (grows[k] && (oy + Math.floor(k / nx) + 0.5 > SPLIT ? 1 : 0) === back) list.push(k * 16); const n = list.length, A = new Float32Array(n * 16), box = [Infinity, Infinity, Infinity, -Infinity, -Infinity, -Infinity];
    for (let a = 0; a < 4; a++) list.forEach((o, i) => A.set(T.subarray(o + a * 4, o + a * 4 + 4), (a * n + i) * 4));
    for (const o of list) for (const [a, b] of [[0, 0], [1, 1]]) [T[o] + a, T[o + 3], T[o + 1] + b].forEach((v, i) => { box[i] = Math.min(box[i], v); box[i + 3] = Math.max(box[i + 3], v); }); return { A, box: n ? box : null };
  });
}
/** Everything at once. -> {info: numbers, lists: {name: typed array}}: all = the mask as it goes to the card (red grass, green dry or lush, blue pressed). */
export function makeLawn(hs) {
  const mask = makeMask(hs), tone = makeTone(hs, mask), press = makePress(hs.pressed, mask), all = new Uint8Array(mask.data.length * 4); for (let i = 0, j = 0; i < mask.data.length; i++, j += 4) { all[j] = mask.data[i]; all[j + 1] = tone[i]; all[j + 2] = press[i]; all[j + 3] = 255; }
  const P = planLawn(hs, mask), [front, back] = sheets(P), lists = { all, tips: makeTips(), tiles: P.tiles, grows: P.grows, front: front.A, back: back.A }, { w, h, x0, y0 } = mask;
  Object.entries(STAND).forEach(([name, s], q) => { for (const [k, a] of Object.entries(stand(s, 41 + q))) lists[`${name}${k}`] = a; });
  return { info: { w, h, x0, y0, nx: P.nx, ny: P.ny, ox: P.ox, oy: P.oy, boxes: [front.box, back.box] }, lists };
}
