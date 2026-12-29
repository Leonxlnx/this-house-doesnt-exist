// Makes the base materials' own pictures (wood tones, paint, stone, tiles, brushed metal, glazes) into assets-src/generated/base/.
//   node tools/textures_make.mjs all | <job> <job> ...     jobs: see the bottom. Everything is repeatable, no randomness between runs.
// Wood starts from CC0 veneer scans (Poly Haven, 1 x 1 m, see assets-src/CREDITS_A.md), everything else is computed.
// The tile sizes in metres here and "size" in materials/base.json belong together.
import { at, blur, clamp, fbm, field, grey, mix, noise, norm, random, saveColor, saveGrey, saveNormal, scan, step, toLin, toSrgb, warp, white } from './texlib.mjs';

const PH = 'assets-src/polyhaven/', ACG = 'assets-src/ambientcg/';
/** --draft: half the pixels each way into build/t/ml_draft, for looking at a change without touching the real picture. */
const DRAFT = process.argv.includes('--draft') ? 2 : 1, dn = (n) => (DRAFT > 1 ? '../../../build/t/ml_draft/' : '') + n;
const lin3 = (c) => c.map(toLin);
/** Brightness factor in linear light with a hue drift: darker = warmer. e = exponent per channel. */
const shade = (T, v, e, o) => { for (let c = 0; c < 3; c++) o[c] = toSrgb(clamp(T[c] * Math.exp(v * e[c]), 0, 0.92)); };

// ------------------------------------------------------------------ wood
/** Fine open pores: short dark lines along the grain, denser in the early wood (dark bands of v). */
function pores(w, h, v, seed, { density = 0.02, len = 5, wide = 0 } = {}) {
  const r = random(seed), p = field(w, h, (x, y, i) => (r() < density * clamp(0.55 - 0.45 * v[i], 0.08, 1.8) ? 0.5 + r() : 0)), b = blur(p, w, h, wide, len); let m = 0;
  for (let i = 0; i < b.length; i += 7) m += b[i]; m /= b.length / 7; for (let i = 0; i < b.length; i++) b[i] = clamp(b[i] / (m * 7), 0, 1); return b;
}
/** One board surface out of several veneer scans. Every scan shows the same cathedral two to five times side by side (that is how veneer is laid), so a floor made from
 *  one of them looks stamped. Here each lane of 18 to 32 cm is ONE figure of one scan, turned, mirrored or moved, and the lanes meet in the straight grain between two figures.
 *  lanes = [scan, u of the figure in the scan, share of the width, moved along v, 1 = upside down, strength]. Only the figure is taken, no tone. -> mean 0, deviation 1 */
async function quilt(w, h, lanes, seed) {
  const fx = w / 2048, all = lanes.reduce((t, l) => t + l[2], 0), out = new Float32Array(w * h), W2 = new Float32Array(w * h), cache = {}, r = random(seed + 70), soft = 14 * fx; let u0 = 0;
  const E = lanes.map((l, k) => { const n = noise(1, h, 1, 3, seed + 60 + k), j = noise(1, h, 1, 19, seed + 80 + k); return Float32Array.from(n, (v, y) => (v * 26 + j[y] * 5) * fx); });      // the joints wander a little
  for (const [k, [src, u, part, dv, turn = 0, str = 1]] of lanes.entries()) {
    if (!cache[src]) { const g = grey(await scan(PH + src + '/col.jpg', w, h, { turn: src === 'walnut_veneer_2k' ? 0 : 90 })); for (let i = 0; i < g.length; i++) g[i] = Math.log(Math.max(g[i], 0.02)); const low = blur(g, w, h, w / 24, h / 10); for (let i = 0; i < g.length; i++) g[i] -= low[i]; cache[src] = g; }
    const g = cache[src], wd = part / all * w, c = u0 + wd / 2, X = Math.ceil(wd / 2 + 60 * fx), L = E[k], R = E[(k + 1) % lanes.length], mir = r() < 0.5 ? -1 : 1, V = Math.round(dv * h); u0 += wd;
    let sd = 0, m = 0, q = 0; for (let y = 0; y < h; y += 5) for (let x = -Math.round(wd / 2); x < wd / 2; x += 3) { const v = g[y * w + ((Math.round(u * w + x) % w) + w) % w]; m += v; sd += v * v; q++; } m /= q; sd = Math.sqrt(sd / q - m * m) || 1;
    for (let y = 0; y < h; y++) for (let x = -X; x <= X; x++) {
      const wa = step(-soft, soft, x + wd / 2 - L[y]) * step(-soft, soft, wd / 2 - x + R[y]); if (wa <= 0) continue;
      const sy = (((turn ? h - 1 - y : y) + V) % h + h) % h, i = y * w + ((Math.round(c + x) % w) + w) % w; out[i] += (g[sy * w + ((Math.round(u * w + x * mir) % w) + w) % w] - m) / sd * str * wa; W2[i] += wa * wa;
    }
  }
  for (let i = 0; i < out.length; i++) out[i] /= Math.sqrt(Math.max(W2[i], 0.25)); return norm(out);      // two halves of a joint keep the full contrast
}
/** A board of solid wood with its figure from quilt(). Knots = [u, v, radius in mm, crack 0..1]: core, ring, and the grain flows round over 2 to 4 cm. m = tile in metres, tone = the average colour. */
async function board(name, o) {
  const { w = 2048 / DRAFT, h = 2048 / DRAFT, m = [1, 2], tone, e = [0.8, 1, 1.32], lanes, contrast = 0.092, micro = 0.030, band = 0.042, slowly = 0.034, hue = 0.02, streak = 0.1, knots = [], ticks = 0.14, rays = 0, grain = 'oak_veneer_02_2k', poreDark = 0.36, density = 0.02, seed = 1 } = o;
  const n = w * h, r = random(seed + 90), px = w / m[0], py = h / m[1], fx = w / 2048, TAU = 6.283185307, nz = (a, b, k) => noise(w, h, a, b, seed + k);
  // knots push the fibres aside
  const push = new Float32Array(n), kd = new Float32Array(n), kr = new Float32Array(n);
  for (const [k, [u, v, mm, crack = 0]] of knots.entries()) {
    const R = mm / 1000, cx = u * w, cy = v * h, X = Math.ceil(R * 9 * px), Y = Math.ceil(R * 22 * py), tilt = (r() - 0.5) * 0.9, el = 1.15 + r() * 0.9, bend = (r() - 0.5) * 0.35, long = 1.5 + r() * 1.6, up = 0.5 + r() * 0.5;
    const n1 = noise(256, 256, 7, 7, seed * 7 + k), n2 = noise(256, 256, 34, 34, seed * 7 + k + 50), N1 = (x, y) => at(n1, 256, 256, 128 + x * 26, 128 + y * 26), N2 = (x, y) => at(n2, 256, 256, 128 + x * 26, 128 + y * 26);
    for (let y = -Y; y <= Y; y++) for (let x = -X; x <= X; x++) {
      const mx = x / px / R, my = y / py / R, i = (((Math.round(cy) + y) % h + h) % h) * w + ((Math.round(cx) + x) % w + w) % w, lx = mx + my * tilt * 0.12, side = Math.abs(lx), along = Math.exp(-(my * my) / 38);
      push[i] += Math.sign(lx) * R * 1.35 * Math.min(1, side * 1.4) * Math.exp(-side / 2.6) * along; if (side > 5 || Math.abs(my) > 11) continue;
      // ragged outline, year rings of the branch inside it, darkest where the pith was; the grain in front of and behind it stained
      const a1 = N1(mx, my), a2 = N2(mx, my), d = Math.hypot(lx, my / el) * (1 + 0.42 * a1) + 0.20 * a2, core = 1 - step(0.55, 1.12, d), ringed = 0.5 + 0.5 * Math.sin(d * 15 + a1 * 3);
      // a drying crack: bent, thin, running out to nothing at both ends, longer on one side
      const reach = my > 0 ? long : long * up, wide = crack * 0.17 * Math.max(0, 1 - (my / reach) ** 2) * (1 + 0.8 * a2), slit = wide > 0.012 ? 1 - step(wide * 0.45, wide + 0.05, Math.abs(lx - bend * my * 0.5 - 0.16 * N1(my, 3))) : 0;
      kd[i] += core * (0.38 + 0.26 * ringed + 0.55 * Math.exp(-d * d * 5)) + slit * (1.5 - core * 0.6) + 0.34 * Math.exp(-(((d - 1.25) / 0.55) ** 2)) * (0.65 + 0.7 * a1) + 0.17 * Math.exp(-(lx * lx) / 5 - (my * my) / 50) * (1 + 0.6 * a1); kr[i] = Math.max(kr[i], core);
    }
  }
  // the figure, drifting sideways a little along the board; what is finer than a ring comes from a straight scan at its own scale (twice along the 2 m)
  const drift = nz(2, 3, 9), v0 = await quilt(w, h, lanes, seed), line = warp(v0, w, h, field(w, h, (x, y, i) => drift[i] * w * 0.010 - push[i] * px));
  const hh = h / 2, raw = grey(await scan(PH + grain + '/col.jpg', w, hh, { turn: seed % 2 ? 90 : 270 })), low = blur(raw, w, hh, 3 * fx, 24 * fx), fine = field(w, h, (x, y) => { const j = (y % hh) * w + x; return Math.log(Math.max(raw[j], 0.02) / Math.max(low[j], 0.02)); }); norm(fine);
  // vessels cut open: short where the fibres leave the surface, long where they run in it, crowded in the early wood
  const len = nz(7, 6, 11), P = [2.2, 5.5, 12].map((l, k) => pores(w, h, line, seed + 20 + k, { density: density * [1.3, 1, 0.55][k], len: l * fx })), p = field(w, h, (x, y, i) => { const q = len[i]; return clamp(P[0][i] * step(0.5, -0.4, q) + P[1][i] * (1 - 0.6 * Math.abs(q)) + P[2][i] * step(-0.3, 0.6, q)); });
  // rays: in flat cut wood short dark ticks, in rift wood pale flakes across the lines
  const tick = blur(field(w, h, () => (r() < 0.0011 ? 1 : 0)), w, h, 0.25 * fx, 3.4 * fx), tm = 1 / Math.max(1e-6, tick.reduce((a, b) => Math.max(a, b), 0)); let ray = null;
  if (rays) { const a = nz(150, 90, 21), b = nz(9, 5, 22); ray = field(w, h, (x, y, i) => step(0.42, 0.62, a[i]) * step(-0.1, 0.5, b[i]) * rays); }
  const bands = nz(11, 1, 6), slow = nz(3, 2, 7), fibre = norm(blur(white(w, h, seed + 8), w, h, 0.45 * fx, 7 * fx)), hu = norm(field(w, h, ((a, b, c) => (x, y, i) => a[i] + 0.8 * b[i] + 0.5 * c[i])(nz(4, 2, 31), nz(13, 2, 32), nz(34, 3, 33))));
  const st = ((a, b) => field(w, h, (x, y, i) => step(0.38, 0.8, a[i]) * step(0.12, 0.5, b[i]) * streak))(warp(nz(70, 2, 34), w, h, drift, null, w * 0.012), nz(5, 3, 35));
  const F = field(w, h, (x, y, i) => clamp(line[i], -2.5, 2.4) * contrast + clamp(fine[i], -2.6, 2.2) * micro + bands[i] * band + slow[i] * slowly + fibre[i] * 0.012 - p[i] * poreDark - tick[i] * tm * ticks + (ray ? ray[i] * 0.05 : 0));
  const C = lin3(tone), out3 = (i, k, o) => { const q = hu ? clamp(hu[i], -2.2, 2.2) * hue : 0, d = st[i]; for (let c = 0; c < 3; c++) o[c] = C[c] * Math.exp((F[i] + k) * e[c] - d * [1.1, 1, 0.75][c] - kd[i] * (1 + 0.16 * fibre[i]) * [0.84, 1.08, 1.34][c] + q * [0.55, 0, -1.35][c]); };
  const K = [0, 0, 0], M = [0, 0, 0], O = [0, 0, 0]; for (let pass = 0; pass < 3; pass++) { M.fill(0); let q = 0; for (let i = 0; i < n; i += 7) { out3(i, 0, O); q++; for (let c = 0; c < 3; c++) M[c] += O[c] * Math.exp(K[c]); } for (let c = 0; c < 3; c++) K[c] += Math.log(C[c] / (M[c] / q)); }     // the average is the tone, whatever the figure does
  await saveColor(name, w, h, (i, o) => { out3(i, 0, o); for (let c = 0; c < 3; c++) o[c] = toSrgb(clamp(o[c] * Math.exp(K[c]), 0, 0.92)); });
  const swell = nz(12, 5, 41), Hh = field(w, h, (x, y, i) => clamp(line[i], -3, 3) * 5e-6 - p[i] * 32e-6 + fibre[i] * 1.5e-6 + swell[i] * 45e-6 - Math.min(kd[i], 1.6) * 60e-6); await saveNormal(name, w, h, Hh, m[0], m[1]);
  const wear = fbm(w, h, 5, 6, seed + 13, 4); await saveGrey(`${name}_rough`, w, h, field(w, h, (x, y, i) => clamp(0.42 + wear[i] * 0.09 + p[i] * 0.40 + fibre[i] * 0.05 - clamp(line[i], -3, 3) * 0.03 + kr[i] * 0.15 - (ray ? ray[i] * 0.12 : 0))));
}
/** Edge-glued staves for a butcher block: tile 0.48 x 1.2 m, 12 staves of 40 mm. */
async function butcher() {
  const w = 1024, h = 2048, m = [0.48, 1.2], N = 12, g = grey(await scan(PH + 'white_maple_veneer/col.jpg', w * 2, h, { turn: 90 })), W = w * 2; for (let i = 0; i < g.length; i++) g[i] = Math.log(Math.max(g[i], 0.02));
  const low = blur(g, W, h, 60, 200); for (let i = 0; i < g.length; i++) g[i] -= low[i]; norm(g);
  const r = random(41), S = []; for (let k = 0; k < N; k++) { const row = []; let y = r() * h * 0.4; const y0 = y; while (y < y0 + h - h * 0.24) { const len = Math.min((0.26 + r() * 0.34) * h, y0 + h - y); const l = y0 + h - (y + len) < h * 0.24 ? y0 + h - y : len; row.push({ a: y, b: y + l, ou: r() * W, ov: r() * h, tone: (r() + r() - 1) * 0.16, warm: (r() - 0.5) * 0.10, f: r() < 0.5 ? -1 : 1 }); y += l; } S.push(row); }
  const V = new Float32Array(w * h), J = new Float32Array(w * h), WARM = new Float32Array(w * h);
  for (let x = 0; x < w; x++) { const k = Math.floor(x / w * N), lx = x / w * N - k; for (let y = 0; y < h; y++) { const i = y * w + x, row = S[k], s = row.find((q) => (y >= q.a && y < q.b) || (y + h >= q.a && y + h < q.b)) ?? row[0], yy = y >= s.a ? y : y + h;
    V[i] = at(g, W, h, s.ou + s.f * x * 0.96, s.ov + y * 0.8) * 0.075 + s.tone; WARM[i] = s.warm; const dx = Math.min(lx, 1 - lx) * w / N, dy = Math.min(yy - s.a, s.b - yy); J[i] = Math.max(Math.exp(-dx * dx / 0.9), Math.exp(-dy * dy / 0.9)); } }
  const T = lin3([0.800, 0.690, 0.555]), p = pores(w, h, V, 45, { density: 0.006, len: 4 }), fib = norm(blur(white(w, h, 46), w, h, 0.4, 8));
  await saveColor('butcher', w, h, (i, o) => { shade(T, V[i] + fib[i] * 0.012 - J[i] * 0.24 - p[i] * 0.18, [0.85 - WARM[i], 1, 1.35 + WARM[i] * 2], o); });
  const H = field(w, h, (x, y, i) => -J[i] * 18e-6 - p[i] * 14e-6 + fib[i] * 1.5e-6); await saveNormal('butcher', w, h, H, m[0], m[1]);
  const wear = fbm(w, h, 4, 8, 47, 4); await saveGrey('butcher_rough', w, h, field(w, h, (x, y, i) => clamp(0.45 + wear[i] * 0.2 + p[i] * 0.3 + J[i] * 0.25)));
}

// ------------------------------------------------------------------ paint and plaster
/** Wall paint put on with a roller: 1 x 1 m. Soft stipple of 2 to 5 mm, a slow unevenness of the drywall behind it. */
async function roller() {
  const w = 2048, h = 2048, a = noise(w, h, 260, 235, 61), b = noise(w, h, 520, 470, 62), c = noise(w, h, 120, 60, 63), d = noise(w, h, 7, 6, 64), f = noise(w, h, 6, 1, 65);
  await saveNormal('roller', w, h, field(w, h, (x, y, i) => { const s = Math.max(a[i] + 0.35 * b[i] + 0.25 * c[i], -0.35); return s * 62e-6 * (1 + 0.35 * f[i]) + d[i] * 160e-6; }), 1, 1);
  // where two strokes of the roller overlap the film is thicker and a touch glossier; seen only when light rakes along the wall
  const W = 512, H = 512, lap = noise(W, H, 6, 3, 66), run = noise(W, H, 13, 3, 67), blot = fbm(W, H, 3, 3, 68, 4, 0.55), fine = norm(blur(white(W, H, 69), W, H, 1.4));
  await saveGrey('roller_rough', W, H, field(W, H, (x, y, i) => clamp(0.5 - 0.08 * step(-0.1, 0.7, lap[i] + 0.4 * run[i]) + blot[i] * 0.12 + fine[i] * 0.04)));
}
/** Sprayed or brushed enamel on wood: 0.5 x 0.5 m. lacquer = orange peel only, brushpaint = faint brush lines along V. */
async function lacquer() {
  const w = 1024, h = 1024, a = noise(w, h, 105, 98, 71), b = noise(w, h, 270, 260, 72), c = noise(w, h, 9, 5, 73), l = norm(blur(white(w, h, 74), w, h, 0.7, 70)), n = noise(w, h, 40, 2, 75);
  await saveNormal('lacquer', w, h, field(w, h, (x, y, i) => a[i] * 18e-6 + b[i] * 3e-6 + c[i] * 70e-6), 0.5, 0.5);
  await saveNormal('brushpaint', w, h, field(w, h, (x, y, i) => a[i] * 10e-6 + l[i] * 4.5e-6 + n[i] * 16e-6 + c[i] * 70e-6), 0.5, 0.5);
}
/** Where hands and cloths have been: 0.6 x 0.6 m. Dark = clean and glossy, light = a dull film. Used by paint, glass-like glazes and metal. */
function smudge(w, h, seed = 81) {
  const c = fbm(w, h, 4, 4, seed, 5, 0.55), s = noise(w, h, 3, 3, seed + 1), m = noise(w, h, 5, 5, seed + 2), sw = field(w, h, (x, y, i) => 0), wx = noise(w, h, 2, 2, seed + 3);
  // wiping arcs: lines of a warped angle
  const lines = norm(blur(white(w, h, seed + 4), w, h, 0.6, 26)), arc = warp(lines, w, h, field(w, h, (x, y, i) => (wx[i] * 0.16 + Math.sin(y / h * 6.2832) * 0.05) * w), null, 1);
  for (let i = 0; i < sw.length; i++) sw[i] = clamp(0.24 + c[i] * 0.13 + step(0.15, 0.7, s[i]) * 0.26 * (0.7 + 0.3 * m[i]) + arc[i] * 0.028 * step(-0.2, 0.5, m[i]));
  const r = random(seed + 9);                                      // a few finger touches
  for (let k = 0; k < 9; k++) { const cx = r() * w, cy = r() * h, rad = w * (0.012 + r() * 0.006), an = r() * 3.14, ca = Math.cos(an), sa = Math.sin(an), R = Math.ceil(rad * 2.2);
    for (let y = -R; y <= R; y++) for (let x = -R; x <= R; x++) { const u = (x * ca + y * sa) / rad, v = (-x * sa + y * ca) / (rad * 1.5), d = Math.hypot(u, v); if (d < 1.1) { const i = (((Math.round(cy) + y) % h + h) % h) * w + (((Math.round(cx) + x) % w + w) % w); sw[i] = clamp(sw[i] + 0.075 * (1 - step(0.25, 1.1, d)) * (0.72 + 0.28 * Math.sin((Math.hypot(u * 0.8, v + 0.7) * rad) / w * 0.6 / 0.00048 * 6.2832))); } } }
  return sw;
}
async function smudges() { await saveGrey('smudge', 1024, 1024, smudge(1024, 1024)); }

/** Hand-trowelled lime plaster: 1.4 x 1.4 m. */
async function plaster() {
  const w = 2048, h = 2048, dx = fbm(w, h, 5, 5, 91, 3), dy = fbm(w, h, 5, 5, 92, 3), a = warp(noise(w, h, 9, 26, 93), w, h, dx, dy, 90), b = warp(noise(w, h, 24, 7, 94), w, h, dy, dx, 90), sel = noise(w, h, 5, 5, 95), f = norm(blur(white(w, h, 96), w, h, 1.1)), c = fbm(w, h, 3, 3, 97, 5, 0.6), pit = noise(w, h, 330, 330, 98);
  const H = field(w, h, (x, y, i) => { const t = mix(a[i], b[i], step(-0.2, 0.2, sel[i])); return Math.min(t, 0.32) * 420e-6 + f[i] * 9e-6 - step(0.72, 0.95, pit[i]) * 90e-6; });
  await saveNormal('plaster', w, h, H, 1.4, 1.4); const T = lin3([0.895, 0.882, 0.855]);
  await saveColor('plaster', w, h, (i, o) => shade(T, c[i] * 0.028 + (H[i] / 420e-6) * 0.012 + f[i] * 0.004, [0.85, 1, 1.25], o));
}

// ------------------------------------------------------------------ stone
const TAU = 6.283185307;
/** Engineered quartz: warm white, soft grey veins on a diagonal, 1.2 x 2.4 m. */
async function quartz() {
  const w = 2048, h = 4096, big = fbm(w, h, 2, 4, 101, 6, 0.55), mid = fbm(w, h, 5, 10, 102, 5, 0.55), thin = noise(w, h, 3, 6, 103), cut = noise(w, h, 2, 5, 104), cloud = fbm(w, h, 2, 3, 105, 4, 0.55), sp = norm(blur(white(w, h, 106), w, h, 0.7)), cut2 = noise(w, h, 4, 7, 107);
  const veins = new Float32Array(w * h), halo = new Float32Array(w * h), px = w / 1.2;
  /** Distance to the nearest line of a warped wave, in metres (about). */
  const wave = (x, y, i, a, b, k1, k2, ph) => { const t = a * x / w + b * y / h + ph + big[i] * k1 + mid[i] * k2, f = t - Math.floor(t + 0.5); return Math.abs(f) / Math.hypot(a / 1.2, b / 2.4); };
  for (let y = 0, i = 0; y < h; y++) for (let x = 0; x < w; x++, i++) {
    const d1 = wave(x, y, i, 1, 2, 0.30, 0.055, 0.1), w1 = 0.0012 + 0.0075 * step(-0.1, 0.75, thin[i]) ** 2, m1 = step(-0.5, 0.25, cut[i]);
    const d2 = wave(x, y, i, -1, 3, 0.26, 0.085, 0.63), m2 = step(0.05, 0.6, cut2[i]) * step(0.25, 0.02, d1), d3 = wave(x, y, i, 3, 2, 0.42, 0.12, 0.3), m3 = step(0.0, 0.55, -cut2[i]);
    veins[i] = Math.max(Math.exp(-((d1 / w1) ** 1.25)) * m1 * 0.62, Math.exp(-((d2 / 0.0011) ** 1.2)) * m2 * 0.34, Math.exp(-((d3 / 0.0009) ** 1.2)) * m3 * 0.2);
    halo[i] = Math.exp(-d1 / 0.030) * m1 * (0.5 + 0.5 * step(-0.2, 0.6, thin[i]));
  }
  const soft = blur(veins, w, h, px * 0.0007), T = lin3([0.912, 0.905, 0.888]);
  await saveColor('quartz', w, h, (i, o) => shade(T, cloud[i] * 0.014 + sp[i] * 0.006 - soft[i] * 0.78 - halo[i] * 0.13, [1.03, 1, 0.93], o));
  await saveGrey('quartz_rough', 1024, 1024, smudge(1024, 1024, 108));
}
/** Honed Carrara: cool white, cloudy grey drifts, fine veins, 1.2 x 1.2 m. */
async function marble() {
  const w = 2048, h = 2048, big = fbm(w, h, 3, 3, 111, 6, 0.6), mid = fbm(w, h, 7, 7, 112, 5, 0.6), cloud = fbm(w, h, 3, 2, 113, 6, 0.6), cut = noise(w, h, 5, 5, 114), sp = norm(blur(white(w, h, 115), w, h, 0.8)), wid = noise(w, h, 6, 6, 116), V = new Float32Array(w * h);
  const wave = (x, y, i, a, b, k1, k2, ph) => { const t = a * x / w + b * y / h + ph + big[i] * k1 + mid[i] * k2; return Math.abs(t - Math.floor(t + 0.5)) / Math.hypot(a, b) * 1.2; };
  for (let y = 0, i = 0; y < h; y++) for (let x = 0; x < w; x++, i++) {
    const d1 = wave(x, y, i, 2, 1, 0.34, 0.09, 0), d2 = wave(x, y, i, 3, 2, 0.45, 0.16, 0.4), wd = 0.0012 + 0.006 * step(0, 0.7, wid[i]);
    V[i] = Math.exp(-((d1 / wd) ** 1.1)) * step(-0.45, 0.35, cut[i]) * 0.42 + Math.exp(-d1 / 0.035) * 0.17 * step(-0.4, 0.5, cut[i]) + Math.exp(-((d2 / 0.0011) ** 1.1)) * step(-0.1, 0.5, -cut[i]) * 0.2;
  }
  const s = blur(V, w, h, 1.1), T = lin3([0.892, 0.893, 0.888]);
  await saveColor('marble', w, h, (i, o) => shade(T, -s[i] * 0.75 - step(-0.2, 1.4, cloud[i]) * 0.15 + sp[i] * 0.008, [1.04, 1, 0.94], o));
  const f = fbm(w, h, 60, 60, 117, 3); await saveNormal('stone', 1024, 1024, field(1024, 1024, (x, y) => f[(y * 2) * w + x * 2] * 5e-6), 1.2, 1.2);
}
/** Slate-look porcelain, dark warm grey, 2 x 2 m (the relief comes from the scan rock_surface). */
async function slate() {
  const w = 2048, h = 2048, g = grey(await scan(PH + 'rock_surface/col.jpg', w, h)), low = blur(g, w, h, 200), c = fbm(w, h, 5, 5, 121, 4); for (let i = 0; i < g.length; i++) g[i] = clamp((g[i] - low[i]) * 9, -2.2, 2.2);
  const T = lin3([0.455, 0.450, 0.440]); await saveColor('slate', w, h, (i, o) => shade(T, g[i] * 0.16 + c[i] * 0.09, [0.95, 1, 1.05], o));
}

// ------------------------------------------------------------------ tiles in a grout bed
/** Running bond (shift 0.5) or stacked (0). Per tile: tone, tilt, own waves in the glaze, uneven edges. Lengths in metres. */
async function tiles(name, o) {
  const { w = 2048, h = 2048, m, cols, rows, shift = 0.5, grout = 0.0025, corner = 0.0012, edge = 0.0014, wobble = 0.0004, bumps = 90e-6, tilt = 0.004, toneVar = 0.03, tone, groutTone = [0.80, 0.785, 0.755], pool = 0.05, deep = 0.0011, face = null, gloss = 0.22, seed = 1, mottle = 0.012, grain = 0, speck = 0 } = o;
  const W = m[0] / cols, HH = m[1] / rows, r = random(seed), P = Array.from({ length: cols * rows }, () => ({ t: (r() + r() + r() - 1.5) * 1.15, warm: (r() - 0.5) * 2, ax: (r() + r() - 1) * tilt, ay: (r() + r() - 1) * tilt, ou: r(), ov: r(), gl: r() - 0.5 }));
  const ew = noise(w, h, m[0] / 0.018, m[1] / 0.018, seed + 1), ew2 = noise(w, h, m[0] / 0.005, m[1] / 0.005, seed + 2), u1 = fbm(1024, 1024, 26, 26, seed + 3, 3, 0.45), mo = fbm(1024, 1024, 40, 40, seed + 4, 4, 0.6), sand = norm(blur(white(w, h, seed + 5), w, h, 0.8)), sm = smudge(512, 512, seed + 6);
  const hx = (W - grout) / 2 - corner, hy = (HH - grout) / 2 - corner, H = new Float32Array(w * h), R = new Float32Array(w * h), K = new Float32Array(w * h), S = new Float32Array(w * h), B = new Float32Array(w * h), F = face, FI = new Int32Array(w * h);
  for (let y = 0, i = 0; y < h; y++) {
    const my = (y + 0.5) / h * m[1], j = Math.floor(my / HH), ly = my - (j + 0.5) * HH;
    for (let x = 0; x < w; x++, i++) {
      const mx = (x + 0.5) / w * m[0] + (j % 2) * shift * W, k = Math.floor(mx / W), lx = mx - (k + 0.5) * W, q = P[j * cols + (k % cols)];
      const ax = Math.abs(lx) - hx, ay = Math.abs(ly) - hy, d = Math.hypot(Math.max(ax, 0), Math.max(ay, 0)) + Math.min(Math.max(ax, ay), 0) - corner + ew[i] * wobble + ew2[i] * wobble * 0.35;      // < 0 inside the tile
      const on = 1 - step(-0.00025, 0.0002, d), round = d > -edge ? (1 - Math.sqrt(Math.max(0, 1 - ((d + edge) / edge) ** 2))) : 0;
      const su = (q.ou + lx / 0.6) * 1024, sv = (q.ov + ly / 0.6) * 1024, wv = at(u1, 1024, 1024, su, sv);
      const top = wv * bumps + q.ax * lx + q.ay * ly - Math.min(round, 1) * deep * 0.72 + sand[i] * grain;
      H[i] = mix(-deep + sand[i] * 32e-6, top, on);
      K[i] = on; B[i] = q.warm; S[i] = q.t * toneVar + at(mo, 1024, 1024, su * 1.7, sv * 1.7) * mottle - Math.exp(d / 0.0035) * pool + wv * mottle * 0.6 + sand[i] * speck;
      R[i] = mix(0.93, clamp(gloss + (at(sm, 512, 512, (q.ou + lx / 0.7) * 512, (q.ov + ly / 0.7) * 512) - 0.3) * 0.5 + q.gl * 0.05), on);
      if (F) FI[i] = (Math.floor(((q.ov + ly / m[1]) % 1 + 1) % 1 * h) % h) * w + Math.floor(((q.ou + lx / m[0]) % 1 + 1) % 1 * w) % w;
    }
  }
  const T = lin3(tone), G = lin3(groutTone), o2 = [0, 0, 0];
  await saveColor(name, w, h, (i, out) => { shade(T, S[i] + (F ? F[0][FI[i]] : 0), [1 + B[i] * 0.12, 1, 1 - B[i] * 0.2], out); shade(G, sand[i] * 0.05, [1, 1, 1], o2); for (let c = 0; c < 3; c++) out[c] = mix(o2[c], out[c], K[i]); });
  await saveNormal(name, w, h, blur(H, w, h, 0.55), m[0], m[1]); await saveGrey(`${name}_rough`, w, h, R);
}
const backsplash = () => tiles('tile_backsplash', { m: [1.215, 0.81], cols: 6, rows: 12, tone: [0.892, 0.884, 0.862], bumps: 340e-6, tilt: 0.009, toneVar: 0.032, seed: 131 });
const bathwall = () => tiles('tile_bath_wall', { m: [1.212, 1.224], cols: 4, rows: 12, tone: [0.900, 0.898, 0.888], bumps: 120e-6, tilt: 0.0025, toneVar: 0.014, wobble: 0.00015, pool: 0.03, grout: 0.002, groutTone: [0.84, 0.835, 0.82], seed: 141 });
/** Smooth modular brick, 194 x 57 mm, 10 mm joints: a new, calm fireplace, 1.219 x 1.219 m. */
const brick = () => tiles('brick', { m: [1.219, 1.219], cols: 6, rows: 18, tone: [0.610, 0.470, 0.400], groutTone: [0.640, 0.620, 0.588], grout: 0.0095, corner: 0.0018, edge: 0.0022, deep: 0.0040, wobble: 0.0011, bumps: 300e-6, tilt: 0.006, toneVar: 0.135, mottle: 0.075, pool: 0.05, gloss: 0.86, grain: 60e-6, speck: 0.055, seed: 161 });
async function shower() {
  const w = 2048, h = 2048, big = fbm(w, h, 4, 4, 151, 6, 0.6), c = fbm(w, h, 3, 3, 152, 5, 0.6), f = field(w, h, (x, y, i) => { const t = x / w + 2 * y / h + big[i] * 0.4, d = Math.abs(t - Math.floor(t + 0.5)); return -Math.exp(-d / 0.010) * 0.10 - Math.exp(-d / 0.06) * 0.07 + c[i] * 0.03; });
  await tiles('tile_shower', { m: [1.2, 1.2], cols: 2, rows: 4, tone: [0.868, 0.862, 0.846], bumps: 26e-6, tilt: 0.0012, toneVar: 0.012, wobble: 0.00005, pool: 0, grout: 0.002, corner: 0.0004, edge: 0.0007, deep: 0.0008, groutTone: [0.80, 0.79, 0.77], face: [f], gloss: 0.30, seed: 153 });
}

// ------------------------------------------------------------------ metal
/** Brushed sheet, lines along V: 0.4 x 0.8 m. Every line is one long scratch (0.1 to 0.3 mm wide, 3 to 20 cm long): nothing that changes from pixel to pixel along V, that
 *  gave the sprayed, speckled look of 25 Dec. The film of hands and cloths is weaker and drawn out along the lines. */
async function brushed() {
  const w = 2048 / DRAFT, h = 1024 / DRAFT, fx = w / 2048, ln = (sx, sy, k) => norm(blur(white(w, h, k), w, h, sx * fx, sy * fx)), a = ln(0.35, 42, 161), a2 = ln(0.9, 110, 163), b = ln(5, 230, 162), z = new Float32Array(w * h), S = field(w, h, (x, y, i) => a[i] * 0.050 + a2[i] * 0.034 + b[i] * 0.006), Y = field(w, h, (x, y, i) => a2[i] * 0.002);
  await saveNormal(dn('brushed'), w, h, z, 0.4, 0.8, { x: S, y: Y });
  const s = blur(smudge(w, h, 164), w, h, 1.5 * fx, 26 * fx); await saveGrey(dn('brushed_rough'), w, h, field(w, h, (x, y, i) => clamp(0.40 + (s[i] - 0.3) * 0.30 + b[i] * 0.035 + a[i] * 0.025 + a2[i] * 0.03)));
}
/** Living finish of unlacquered brass and copper: 0.3 x 0.3 m. The colour is a neutral-warm factor for the tint. */
async function patina() {
  const w = 1024, h = 1024, a = fbm(w, h, 4, 4, 171, 6, 0.6), b = fbm(w, h, 9, 9, 172, 5, 0.6), l = norm(blur(white(w, h, 173), w, h, 0.5, 14)), sp = noise(w, h, 150, 150, 174), s = smudge(w, h, 175), T = lin3([0.93, 0.93, 0.93]);
  const D = field(w, h, (x, y, i) => step(-0.3, 1.5, a[i]) * 0.8 + step(0.1, 1.3, b[i]) * 0.35 + step(0.62, 0.85, sp[i]) * 0.25);
  await saveColor('patina', w, h, (i, o) => shade(T, -D[i] * 0.25 + l[i] * 0.012, [0.86, 1, 1.24], o));
  await saveGrey('patina_rough', w, h, field(w, h, (x, y, i) => clamp(0.22 + D[i] * 0.42 + (s[i] - 0.3) * 0.5 + l[i] * 0.03)));
  await saveNormal('patina', w, h, field(w, h, (x, y, i) => b[i] * 6e-6 - step(0.7, 0.9, sp[i]) * 5e-6), 0.3, 0.3, { x: field(w, h, (x, y, i) => l[i] * 0.018) });
}
/** Sand-cast iron 0.1 x 0.1 m, moulded plastic grain 0.04 x 0.04 m, powder coat 0.05 x 0.05 m. */
async function grains() {
  const w = 512, h = 512, a = noise(w, h, 74, 74, 181), b = noise(w, h, 150, 150, 182), c = noise(w, h, 22, 22, 183), f = fbm(w, h, 4, 4, 184, 4);
  await saveNormal('cast', w, h, field(w, h, (x, y, i) => (a[i] + 0.5 * b[i]) * 36e-6 + c[i] * 50e-6), 0.1, 0.1);
  await saveGrey('cast_rough', w, h, field(w, h, (x, y, i) => clamp(0.5 + f[i] * 0.2 + a[i] * 0.15)));
  const g = noise(w, h, 84, 84, 185), k = noise(w, h, 40, 40, 186); await saveNormal('grain', w, h, field(w, h, (x, y, i) => Math.max(g[i] + 0.5 * k[i], -0.25) * 9e-6), 0.04, 0.04);
  const p = noise(w, h, 34, 34, 187), q = noise(w, h, 90, 90, 188); await saveNormal('powder', w, h, field(w, h, (x, y, i) => p[i] * 14e-6 + q[i] * 2e-6), 0.05, 0.05);
}

// ------------------------------------------------------------------ ceramics
/** Glaze that ran a little and faint throwing rings (across V): 0.3 x 0.3 m. Speckles of iron in a cream glaze. */
async function glazes() {
  const w = 1024, h = 1024, a = fbm(w, h, 12, 12, 191, 3, 0.45), rings = blur(white(1, h, 192), 1, h, 0, 7), f = norm(rings), b = noise(w, h, 90, 90, 193), c = fbm(w, h, 4, 4, 194, 5, 0.6);
  await saveNormal('glaze', w, h, field(w, h, (x, y, i) => a[i] * 130e-6 + f[y] * 14e-6 + b[i] * 1.5e-6), 0.3, 0.3);
  const sand = norm(blur(white(w, h, 195), w, h, 0.8)); await saveNormal('raw_clay', w, h, field(w, h, (x, y, i) => a[i] * 40e-6 + f[y] * 30e-6 + sand[i] * 14e-6), 0.3, 0.3);
  const S = new Float32Array(w * h), r = random(196);
  for (let k = 0; k < 2600; k++) { const q = r(), rad = (0.00012 + 0.00062 * q ** 5) / 0.3 * w, cx = r() * w, cy = r() * h, st = 0.35 + 0.65 * r(), R = Math.ceil(rad + 2), el = 0.7 + r() * 0.6; for (let y = -R; y <= R; y++) for (let x = -R; x <= R; x++) { const i = (((Math.round(cy) + y) % h + h) % h) * w + ((Math.round(cx) + x) % w + w) % w; S[i] = Math.max(S[i], st * (1 - step(rad * 0.5, rad + 1.1, Math.hypot(x * el, y / el)))); } }
  const T = lin3([0.872, 0.845, 0.790]), I = lin3([0.36, 0.27, 0.20]); await saveColor('speckle', w, h, (i, o) => { const v = c[i] * 0.035; for (let q = 0; q < 3; q++) o[q] = toSrgb(mix(T[q] * Math.exp(v * [0.8, 1, 1.3][q]), I[q], S[i] * 0.82)); });
  await saveColor('stoneware', w, h, (i, o) => shade(lin3([0.735, 0.665, 0.580]), c[i] * 0.06 + sand[i] * 0.03 - S[i] * 0.55, [0.8, 1, 1.25], o));
}

// ------------------------------------------------------------------ cloth and paper
/** A fabric scan without its dye: average 0.93, the weave stays. */
async function neutral(name, file, { w = 2048, h = 2048, gain = 1, flat = 60, mean = 0.93, dark = 1.4, slub = 0 } = {}) {
  const g = grey(await scan(file, w, h)), low = blur(g, w, h, flat); for (let i = 0; i < g.length; i++) g[i] = Math.log(Math.max(g[i], 0.02) / Math.max(low[i], 0.02)); const T = lin3([mean, mean, mean]);
  if (slub) { // thicker threads here and there, both ways
    const a = norm(blur(white(w, h, 221), w, h, 3, 170)), b = norm(blur(white(w, h, 222), w, h, 210, 3)); for (let i = 0; i < g.length; i++) g[i] += (Math.max(a[i], -0.6) * 0.8 + Math.max(b[i], -0.6)) * slub;
  }
  await saveColor(name, w, h, (i, o) => shade(T, clamp(g[i] * gain * 1.9, -dark, 0.35), [1, 1, 1], o));
}
/** Upholstery linen, 0.40 x 0.40 m (thread to thread 0.86 mm): the scanned weave twice each way, and uneven threads of its own over it, so that nothing comes back every
 *  hand's width. What makes linen linen: no two threads have the same thickness (slubs) or the same tone. But only just: from a metre away a sofa is plain cloth, so the long
 *  threads of the scan are taken apart from the weave and turned down. They read as a hatching of scratches before (pictures of 25 Dec, 20:00). */
async function linen() {
  const w = 2048 / DRAFT, h = w, half = w / 2, n = w * h, fx = w / 2048, m = 0.40, s = await scan(PH + 'rough_linen_2k/col.jpg', half, half), g = grey(s), low = blur(g, half, half, 55 * fx); for (let i = 0; i < g.length; i++) g[i] = Math.log(Math.max(g[i], 0.02) / Math.max(low[i], 0.02));
  const N = await scan(PH + 'rough_linen_2k/nrm.jpg', half, half), th = blur(g, half, half, 16 * fx, 0), tv = blur(g, half, half, 0, 16 * fx), long = new Float32Array(g.length); for (let i = 0; i < g.length; i++) long[i] = th[i] + tv[i];
  // slubs: thin spindles along the thread. warp threads run along V, weft along U (weft is the rougher one)
  const line = (sx, sy, seed) => norm(blur(white(w, h, seed), w, h, sx * fx, sy * fx)), up = (a, t) => { const o = new Float32Array(n); for (let i = 0; i < n; i++) o[i] = Math.max(a[i] - t, 0); return o; };
  const w1 = line(1.5, 60, 221), w2 = up(line(2.1, 24, 222), 1.55), u1 = line(70, 1.5, 223), u2 = up(line(30, 2.3, 224), 1.35), tone = fbm(w, h, 4, 4, 225, 4, 0.6), fuzz = norm(blur(white(w, h, 226), w, h, 0.7));
  const at2 = (x, y) => (y % half) * half + (x % half), slub = field(w, h, (x, y, i) => w2[i] * 0.9 + u2[i]);
  const E = field(w, h, (x, y, i) => { const j = at2(x, y); return clamp((g[j] - long[j]) * 2.5 + long[j] * 0.9, -1.1, 0.4) + w1[i] * 0.017 + u1[i] * 0.021 - slub[i] * 0.034 + tone[i] * 0.020 + fuzz[i] * 0.02; });
  let k = 0; for (let j = 0; j < 4; j++) { let q = 0; for (let i = 0; i < n; i += 5) q += Math.min(toLin(0.93) * Math.exp(E[i] + k), 1); k += Math.log(toLin(0.93) / (q / Math.ceil(n / 5))); }      // the average stays 0.93, whatever the weave does
  await saveColor(dn('linen'), w, h, (i, o) => { const v = toLin(0.93) * Math.exp(E[i] + k); o[0] = toSrgb(clamp(v * (1 + slub[i] * 0.004))); o[1] = toSrgb(clamp(v)); o[2] = toSrgb(clamp(v * (1 - Math.min(slub[i], 2.5) * 0.024))); });
  const H = field(w, h, (x, y, i) => slub[i] * 40e-6 + (w1[i] + u1[i]) * 4e-6 + tone[i] * 50e-6);                          // a slub stands less than a tenth of a millimetre proud
  const X = new Float32Array(n), Y = new Float32Array(n); for (let y = 0, i = 0; y < h; y++) for (let x = 0; x < w; x++, i++) { const j = at2(x, y), z = Math.max(N.b[j] * 2 - 1, 0.3); X[i] = -(N.r[j] * 2 - 1) / z; Y[i] = -(N.g[j] * 2 - 1) / z; }
  await saveNormal(dn('linen'), w, h, H, m, m, { x: X, y: Y });
}
const fabrics = async () => { await neutral('poplin', PH + 'stretch_poplin_2k/col.jpg'); await linen(); await neutral('felt', PH + 'caban_2k/col.jpg', { gain: 0.75 }); await neutral('loop', ACG + 'Carpet016_2K/col.jpg', { gain: 1.1, flat: 120, dark: 0.45 }); };
/** Kraft board with the flutes showing faintly: 0.28 x 0.28 m, flutes along V every 7.2 mm. */
async function kraft() {
  const w = 1024, h = 1024, a = norm(blur(white(w, h, 201), w, h, 0.6, 3)), b = norm(blur(white(w, h, 202), w, h, 3, 0.6)), c = fbm(w, h, 4, 4, 203, 5, 0.55), r = random(204), S = field(w, h, () => (r() < 0.0012 ? 1 : 0)), s = blur(S, w, h, 0.6, 2.2), T = lin3([0.730, 0.625, 0.500]);
  await saveColor('kraft', w, h, (i, o) => shade(T, (a[i] + b[i]) * 0.018 + c[i] * 0.03 - clamp(s[i] * 6) * 0.22, [0.85, 1, 1.25], o));
  await saveNormal('kraft', w, h, field(w, h, (x, y, i) => Math.cos(x / w * 39 * TAU) * 11e-6 + (a[i] + b[i]) * 2.2e-6), 0.28, 0.28);
}
async function cork() {
  const w = 1024, h = 1024, g = grey(await scan(ACG + 'Cork002_2K/col.jpg', w, h)), low = blur(g, w, h, 120); for (let i = 0; i < g.length; i++) g[i] = Math.log(Math.max(g[i], 0.02) / low[i]);
  await saveColor('cork', w, h, (i, o) => shade(lin3([0.765, 0.640, 0.500]), clamp(g[i] * 1.7, -1.5, 0.5), [0.8, 1, 1.35], o));
}
async function concrete() {
  const w = 2048, h = 2048, g = grey(await scan(ACG + 'Concrete034_2K/col.jpg', w, h)), low = blur(g, w, h, 160), c = fbm(w, h, 3, 3, 211, 6, 0.6), sp = norm(blur(white(w, h, 212), w, h, 0.7)); for (let i = 0; i < g.length; i++) g[i] = g[i] - low[i];
  await saveColor('concrete', w, h, (i, o) => shade(lin3([0.690, 0.682, 0.662]), clamp(g[i] * 3.2, -0.5, 0.4) + c[i] * 0.05 + sp[i] * 0.022, [0.95, 1, 1.07], o));
}

const JOBS = {
  // white oak, 1 x 2 m, no figure twice: A calm cathedrals and straight grain, B rift with a few ray flecks, C livelier, with knots
  oak_a: () => board(dn('oak_a'), { tone: [0.818, 0.688, 0.577], lanes: [['silver_oak_veneer_02_2k', 0.115, 0.24, 0, 0], ['oak_veneer_04_2k', 0.36, 0.22, 0.3, 0, 0.8], ['oak_veneer_03_2k', 0.53, 0.26, 0.45, 1, 0.72], ['oak_veneer_02_2k', 0.4, 0.20, 0, 0, 0.7], ['oak_veneer_04_2k', 0.22, 0.20, 0.72, 1, 0.8]], knots: [[0.30, 0.36, 2.6], [0.93, 0.80, 1.7], [0.565, 0.07, 3.6, 0.7]], seed: 11 }),
  oak_b: () => board(dn('oak_b'), { tone: [0.816, 0.694, 0.586], lanes: [['oak_veneer_02_2k', 0.5, 0.40, 0, 0, 0.8], ['oak_veneer_04_2k', 0.80, 0.26, 0.15, 0, 0.9], ['oak_veneer_03_2k', 0.41, 0.18, 0.6, 0, 0.8], ['oak_veneer_04_2k', 0.55, 0.26, 0.5, 1, 0.9]], contrast: 0.080, band: 0.052, slowly: 0.032, hue: 0.018, streak: 0.08, ticks: 0.05, rays: 1, density: 0.024, knots: [[0.21, 0.55, 2.2, 0.3]], seed: 24 }),
  oak_c: () => board(dn('oak_c'), { tone: [0.810, 0.676, 0.563], lanes: [['oak_veneer_05_2k', 0.115, 0.27, 0.2, 1], ['silver_oak_veneer_02_2k', 0.635, 0.24, 0.55, 1], ['oak_veneer_04_2k', 0.05, 0.20, 0, 0, 0.8], ['silver_oak_veneer_01_2k', 0.55, 0.22, 0.4, 0, 0.8], ['oak_veneer_05_2k', 0.62, 0.17, 0, 0, 0.9]], contrast: 0.095, slowly: 0.036, hue: 0.022, streak: 0.13, knots: [[0.40, 0.64, 6.2, 1], [0.425, 0.585, 2.0], [0.83, 0.21, 3.4, 0.6], [0.60, 0.90, 1.8], [0.10, 0.93, 4.2, 0.8]], seed: 37 }),
  walnut: () => board(dn('walnut'), { h: 2048 / DRAFT, m: [1, 1.5], tone: [0.467, 0.358, 0.274], e: [0.85, 1, 1.12], grain: 'black_walnut_veneer_01', lanes: [['walnut_veneer_2k', 0.17, 0.24, 0, 0], ['black_walnut_veneer_01', 0.5, 0.18, 0, 0, 0.6], ['walnut_veneer_02_2k', 0.55, 0.22, 0.3, 0, 0.8], ['black_walnut_veneer_02_2k', 0.3, 0.14, 0.5, 1, 0.7], ['walnut_veneer_2k', 0.70, 0.22, 0.45, 1]], contrast: 0.15, micro: 0.045, band: 0.07, slowly: 0.05, hue: 0.03, streak: 0.12, ticks: 0.04, poreDark: 0.38, density: 0.012, seed: 51 }),
  butcher, roller, lacquer, smudges, plaster, quartz, marble, slate, backsplash, bathwall, shower, brick, brushed, patina, grains, glazes, fabrics, linen, kraft, cork, concrete,
};
const want = process.argv.slice(2).filter((a) => a !== '--draft'), list = want[0] === 'all' ? Object.keys(JOBS) : want;
if (!list.length) console.log('jobs:', Object.keys(JOBS).join(' '));
for (const j of list) { if (!JOBS[j]) { console.log('no such job', j); process.exitCode = 1; continue; } const t = Date.now(); console.log(j); await JOBS[j](); console.log(`  ${j} ${((Date.now() - t) / 1000).toFixed(0)} s`); }
