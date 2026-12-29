// Small library for tiling textures made in code. Every field is a Float32Array of w * h values and wraps on both axes.
// Heights are in METRES, so normal maps have the slope a real surface has. Row 0 is the top of the picture (V = 1).
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

export const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
export const sharp = createRequire(path.join(ROOT, 'app', 'package.json'))('sharp');
sharp.concurrency(2);

export const clamp = (v, a = 0, b = 1) => (v < a ? a : v > b ? b : v);
export const step = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
export const mix = (a, b, t) => a + (b - a) * t;
export const toLin = (v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
export const toSrgb = (v) => (v <= 0.0031308 ? v * 12.92 : 1.055 * v ** (1 / 2.4) - 0.055);

/** Repeatable random numbers. */
export function random(seed) { let s = (seed * 2654435761) >>> 0 || 1; return () => { s = (s + 0x6d2b79f5) >>> 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
export const field = (w, h, fn) => { const a = new Float32Array(w * h); if (fn) for (let y = 0, i = 0; y < h; y++) for (let x = 0; x < w; x++, i++) a[i] = fn(x, y, i); return a; };

/** Tiling gradient noise with nx * ny cells over the tile, about -1..1. */
export function noise(w, h, nx, ny, seed = 1) {
  nx = Math.max(1, Math.round(nx)); ny = Math.max(1, Math.round(ny));
  const r = random(seed), gx = new Float32Array(nx * ny), gy = new Float32Array(nx * ny); for (let i = 0; i < nx * ny; i++) { const a = r() * 6.2831853; gx[i] = Math.cos(a); gy[i] = Math.sin(a); }
  const X = new Int32Array(w), X1 = new Int32Array(w), F = new Float32Array(w), S = new Float32Array(w), out = new Float32Array(w * h), q = (t) => t * t * t * (t * (t * 6 - 15) + 10);
  for (let x = 0; x < w; x++) { const f = (x + 0.5) / w * nx, i = Math.floor(f); X[x] = i % nx; X1[x] = (i + 1) % nx; F[x] = f - i; S[x] = q(f - i); }
  for (let y = 0, o = 0; y < h; y++) {
    const f = (y + 0.5) / h * ny, i = Math.floor(f), fy = f - i, sy = q(fy), a = (i % ny) * nx, b = ((i + 1) % ny) * nx;
    for (let x = 0; x < w; x++, o++) {
      const x0 = X[x], x1 = X1[x], fx = F[x], s = S[x];
      const p = gx[a + x0] * fx + gy[a + x0] * fy, q0 = gx[a + x1] * (fx - 1) + gy[a + x1] * fy, r0 = gx[b + x0] * fx + gy[b + x0] * (fy - 1), t0 = gx[b + x1] * (fx - 1) + gy[b + x1] * (fy - 1);
      const u = p + (q0 - p) * s; out[o] = (u + (r0 + (t0 - r0) * s - u) * sy) * 1.5;
    }
  }
  return out;
}
/** Sum of octaves. */
export function fbm(w, h, nx, ny, seed = 1, oct = 4, gain = 0.5) {
  const out = new Float32Array(w * h); let a = 1, sum = 0;
  for (let k = 0; k < oct; k++) { const n = noise(w, h, nx * 2 ** k, ny * 2 ** k, seed + k * 101); for (let i = 0; i < out.length; i++) out[i] += n[i] * a; sum += a * a; a *= gain; }
  const s = 1 / Math.sqrt(sum); for (let i = 0; i < out.length; i++) out[i] *= s; return out;
}
/** White noise, -1..1. */
export function white(w, h, seed = 1) { const r = random(seed), a = new Float32Array(w * h); for (let i = 0; i < a.length; i++) a[i] = r() * 2 - 1; return a; }

/** Wrapping blur, about gaussian with sigma sx, sy in pixels (three box passes). */
export function blur(src, w, h, sx, sy = sx) {
  let a = Float32Array.from(src), b = new Float32Array(src.length);
  const pass = (n, m, sigma, at) => {                                  // n lines of m values
    const r = Math.min((m - 1) >> 1, Math.max(0, Math.round((Math.sqrt(4 * sigma * sigma + 1) - 1) / 2))); if (!r) return;
    const k = 1 / (2 * r + 1);
    for (let l = 0; l < n; l++) {
      let s = 0; for (let i = -r; i <= r; i++) s += a[at(l, (i + m) % m)];
      for (let i = 0; i < m; i++) { b[at(l, i)] = s * k; s += a[at(l, (i + r + 1) % m)] - a[at(l, (i - r + m) % m)]; }
    }
    [a, b] = [b, a];
  };
  for (let i = 0; i < 3; i++) { if (sx > 0) pass(h, w, sx, (l, x) => l * w + x); if (sy > 0) pass(w, h, sy, (l, y) => y * w + l); }
  return a;
}
/** Rescales to mean 0 and standard deviation 1. */
export function norm(a) { let m = 0, s = 0; for (const v of a) m += v; m /= a.length; for (const v of a) s += (v - m) ** 2; s = Math.sqrt(s / a.length) || 1; for (let i = 0; i < a.length; i++) a[i] = (a[i] - m) / s; return a; }

/** Moves a field by dx, dy (pixels per value of 1), wrapping, bilinear. */
export function warp(src, w, h, dx, dy, k = 1) {
  const out = new Float32Array(w * h);
  for (let y = 0, i = 0; y < h; y++) for (let x = 0; x < w; x++, i++) out[i] = at(src, w, h, x + dx[i] * k, y + (dy ? dy[i] * k : 0));
  return out;
}
export function at(src, w, h, x, y) {
  const fx = Math.floor(x), fy = Math.floor(y), tx = x - fx, ty = y - fy, x0 = ((fx % w) + w) % w, y0 = ((fy % h) + h) % h, x1 = (x0 + 1) % w, y1 = (y0 + 1) % h;
  const a = src[y0 * w + x0], b = src[y0 * w + x1], c = src[y1 * w + x0], d = src[y1 * w + x1]; return (a + (b - a) * tx) + ((c + (d - c) * tx) - (a + (b - a) * tx)) * ty;
}

/** Picture -> {r, g, b} sRGB values 0..1. turn: 90 puts what ran along U (across) along V (up). */
export async function scan(file, w, h, { turn = 0, crop = null } = {}) {
  let s = sharp(path.isAbsolute(file) ? file : path.join(ROOT, file)).toColourspace('srgb').removeAlpha(); if (crop) s = s.extract(crop);
  if (turn) s = sharp(await s.rotate(turn).png({ compressionLevel: 1 }).toBuffer());
  const d = await s.resize(w, h, { fit: 'fill', kernel: 'lanczos3' }).raw().toBuffer(), n = w * h, o = { r: new Float32Array(n), g: new Float32Array(n), b: new Float32Array(n) };
  for (let i = 0; i < n; i++) { o.r[i] = d[i * 3] / 255; o.g[i] = d[i * 3 + 1] / 255; o.b[i] = d[i * 3 + 2] / 255; }
  return o;
}
export const grey = (s) => { const a = new Float32Array(s.r.length); for (let i = 0; i < a.length; i++) a[i] = 0.2126 * s.r[i] + 0.7152 * s.g[i] + 0.0722 * s.b[i]; return a; };

// ------------------------------------------------------------------ writing
const OUT = path.join(ROOT, 'assets-src', 'generated', 'base');
/** Renames over a file that another program (Blender) may still have open: waits up to a minute for it. */
async function replace(from, to) { for (let i = 0; ; i++) { try { return fs.renameSync(from, to); } catch (e) { if (i > 60 || !['EPERM', 'EBUSY', 'EACCES'].includes(e.code)) throw e; await new Promise((r) => setTimeout(r, 1000)); } } }
async function write(name, px, w, h) {
  fs.mkdirSync(OUT, { recursive: true }); const f = path.join(OUT, name);
  await sharp(px, { raw: { width: w, height: h, channels: 3 } }).png({ compressionLevel: 4, adaptiveFiltering: true }).toFile(f + '.tmp'); await replace(f + '.tmp', f); console.log('  wrote', name, `${w}x${h}`);
}
const dither = (v, r) => clamp(Math.floor(v * 255 + r()), 0, 255);        // rounds up or down by chance: no steps in soft gradients
/** Colour picture. fn(i, out) writes sRGB 0..1 into out. */
export async function saveColor(name, w, h, fn) { const px = Buffer.alloc(w * h * 3), o = [0, 0, 0], r = random(5); for (let i = 0; i < w * h; i++) { fn(i, o); const d = r(); for (let c = 0; c < 3; c++) px[i * 3 + c] = clamp(Math.floor(o[c] * 255 + d), 0, 255); } await write(`${name}_col.png`, px, w, h); }
/** Grey picture (roughness 0..1 or occlusion). */
export async function saveGrey(name, w, h, a) { const px = Buffer.alloc(w * h * 3), r = random(6); for (let i = 0; i < w * h; i++) px[i * 3] = px[i * 3 + 1] = px[i * 3 + 2] = dither(a[i], r); await write(`${name}.png`, px, w, h); }
/** Normal map (OpenGL, Y up) from heights in metres on a tile of mw x mh metres. extra: slopes added on top ({x, y} fields). */
export async function saveNormal(name, w, h, H, mw, mh, extra = null) {
  const px = Buffer.alloc(w * h * 3), kx = w / mw / 2, ky = h / mh / 2, r = random(7); let s2 = 0;
  for (let y = 0, i = 0; y < h; y++) {
    const u = ((y - 1 + h) % h) * w, d = ((y + 1) % h) * w;
    for (let x = 0; x < w; x++, i++) {
      let nx = -(H[y * w + (x + 1) % w] - H[y * w + (x - 1 + w) % w]) * kx, ny = (H[d + x] - H[u + x]) * ky;
      if (extra) { nx -= extra.x[i]; if (extra.y) ny -= extra.y[i]; }
      s2 += nx * nx + ny * ny; const l = 1 / Math.sqrt(nx * nx + ny * ny + 1);
      px[i * 3] = dither(nx * l * 0.5 + 0.5, r); px[i * 3 + 1] = dither(ny * l * 0.5 + 0.5, r); px[i * 3 + 2] = dither(l * 0.5 + 0.5, r);
    }
  }
  console.log(`  ${name}: mean slope ${Math.sqrt(s2 / (w * h)).toFixed(3)}`);
  await write(`${name}_nrm.png`, px, w, h);
}
