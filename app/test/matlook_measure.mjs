// Colour and structure of a patch, for comparing our pictures with photos.   node app/test/matlook_measure.mjs a.jpg@x,y,w,h b.jpg@...
// L C hue = Lab of the mean. s1 s2 s3 = spread of lightness at three scales (share of the patch width: finer than 1/100, 1/100 to 1/12, coarser), sC = spread of
// chroma, sh = spread of hue in degrees, slope = lightness difference across the patch, hi = share of pixels 12 L* above the mean.
import path from 'node:path'; import { createRequire } from 'node:module'; import { fileURLToPath } from 'node:url';
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..'), sharp = createRequire(path.join(ROOT, 'app/package.json'))('sharp');
const lin = (v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4), f = (t) => (t > 0.008856 ? Math.cbrt(t) : 7.787 * t + 16 / 116);
export async function measure(spec) {
  const [file, c] = spec.split('@'); let p = sharp(path.resolve(ROOT, file)).rotate().removeAlpha().toColourspace('srgb'); const m = await p.metadata(), [x, y, w, h] = (c ?? '0,0,1,1').split(',').map(Number);
  p = p.extract({ left: Math.round(x * m.width), top: Math.round(y * m.height), width: Math.max(8, Math.round(w * m.width)), height: Math.max(8, Math.round(h * m.height)) }); if (w * m.width > 700) p = p.resize({ width: 700 });
  const { data, info } = await p.raw().toBuffer({ resolveWithObject: true }), W = info.width, H = info.height, n = W * H, L = new Float32Array(n), A = new Float32Array(n), B = new Float32Array(n);
  for (let i = 0; i < n; i++) { const [r, g, b] = [lin(data[i * 3] / 255), lin(data[i * 3 + 1] / 255), lin(data[i * 3 + 2] / 255)], fx = f((0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.9505), fy = f(0.2126 * r + 0.7152 * g + 0.0722 * b), fz = f((0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.089); L[i] = 116 * fy - 16; A[i] = 500 * (fx - fy); B[i] = 200 * (fy - fz); }
  const box = (s, r) => { let a = s; for (const [cnt, len, st, sl] of [[H, W, 1, W], [W, H, W, 1]]) { const o = new Float32Array(n); for (let l = 0; l < cnt; l++) { let sum = 0, k = 0; const at = (i) => l * sl + i * st; for (let i = 0; i < Math.min(r, len); i++) { sum += a[at(i)]; k++; } for (let i = 0; i < len; i++) { if (i + r < len) { sum += a[at(i + r)]; k++; } if (i - r - 1 >= 0) { sum -= a[at(i - r - 1)]; k--; } o[at(i)] = sum / k; } } a = o; } return a; };
  const sd = (s, t) => { let u = 0, v = 0; for (let i = 0; i < n; i++) { const d = s[i] - (t ? t[i] : 0); u += d; v += d * d; } u /= n; return Math.sqrt(Math.max(0, v / n - u * u)); }, mean = (s) => s.reduce((a, b) => a + b, 0) / n;
  const l1 = box(L, Math.max(1, Math.round(W / 200))), l2 = box(L, Math.round(W / 24)), a = mean(A), b = mean(B), l = mean(L), C = A.map((v, i) => Math.hypot(v, B[i])); let hi = 0; for (const v of L) if (v > l + 12) hi++;
  const hs = A.map((v, i) => { let d = Math.atan2(B[i], v) - Math.atan2(b, a); d = Math.atan2(Math.sin(d), Math.cos(d)); return (d * 180) / Math.PI; });
  return { L: l, C: Math.hypot(a, b), hue: ((Math.atan2(b, a) * 180) / Math.PI + 360) % 360, s1: sd(L, l1), s2: sd(l1, l2), s3: sd(l2), sC: sd(C), sh: sd(hs), hi: (hi / n) * 100 };
}
if (process.argv[1]?.endsWith('matlook_measure.mjs')) for (const s of process.argv.slice(2)) { const m = await measure(s); console.log(`${path.basename(s).padEnd(44)} ${Object.entries(m).map(([k, v]) => `${k} ${v.toFixed(k[0] === 's' ? 2 : 1).padStart(5)}`).join('  ')}`); }
