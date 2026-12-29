// The look of the film as a table for ffmpeg (lut3d). node cook/film/grade/make_lut.mjs [name]      writes cook/film/grade/<name>.cube
// Film print: soft toe and shoulder, warm light parts, a little cool in the shadows, colours that get denser and not brighter, whites that stay creamy.
import fs from 'node:fs';
const LOOKS = {
  // strength of the curve, warm in the lights, cool in the shadows, saturation, density (darker where colourful), lift of black, top white, greens towards olive
  film: { s: 0.34, warm: 0.030, cool: 0.022, sat: 1.10, dense: 0.16, black: 0.014, white: 0.965, olive: 0.10, mid: -0.02 },
  golden: { s: 0.40, warm: 0.050, cool: 0.034, sat: 1.14, dense: 0.18, black: 0.014, white: 0.965, olive: 0.16, mid: -0.005 },
  strong: { s: 0.52, warm: 0.060, cool: 0.050, sat: 1.14, dense: 0.24, black: 0.018, white: 0.95, olive: 0.18, mid: -0.06 },
};
const N = 49, cl = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), mix = (a, b, t) => a + (b - a) * t, ss = (a, b, x) => { const t = cl((x - a) / (b - a)); return t * t * (3 - 2 * t); };
const toHsl = (r, g, b) => { const M = Math.max(r, g, b), m = Math.min(r, g, b), d = M - m; let h = 0; if (d > 1e-6) h = M === r ? ((g - b) / d + 6) % 6 : M === g ? (b - r) / d + 2 : (r - g) / d + 4; return [h * 60, d, (M + m) / 2]; };
for (const [name, L] of Object.entries(LOOKS)) {
  if (process.argv[2] && process.argv[2] !== name) continue;
  const curve = (x) => { x = cl(x + L.mid * Math.sin(Math.PI * x) ); const k = 0.5 + (Math.tanh((x - 0.46) * 2.9) / Math.tanh(0.54 * 2.9)) * 0.5, y = mix(x, cl(k), L.s); return L.black + (L.white - L.black) * y; };
  const out = [`TITLE "${name}"`, `LUT_3D_SIZE ${N}`];
  for (let b = 0; b < N; b++) for (let g = 0; g < N; g++) for (let r = 0; r < N; r++) {
    let c = [r, g, b].map((x) => x / (N - 1)); const Y = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
    let [h, chroma] = toHsl(...c);
    // greens of the garden towards olive, a little darker
    const leaf = ss(70, 100, h) * (1 - ss(150, 185, h)) * ss(0.06, 0.25, chroma); if (leaf > 0) { c = [c[0] + leaf * L.olive * 0.45 * chroma, c[1] - leaf * L.olive * 0.35 * chroma, c[2] - leaf * L.olive * 0.25 * chroma]; }
    // density
    const d = 1 - L.dense * ss(0.12, 0.75, chroma) * 0.6; c = c.map((x) => x * d);
    c = c.map(curve); const y = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
    // split tone by brightness, nothing at the two ends
    const hi = ss(0.38, 0.80, y) * (1 - 0.72 * ss(0.86, 1.0, y)), lo = (1 - ss(0.10, 0.46, y)) * ss(0.0, 0.06, y);
    c = [c[0] + hi * L.warm * 0.74 - lo * L.cool * 0.70, c[1] - hi * L.warm * 0.02 + lo * L.cool * 0.06, c[2] - hi * L.warm * 0.70 + lo * L.cool * 0.95];
    // saturation: more for what is quiet, less for what is loud already; skin and wood keep theirs
    const y2 = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2], q = mix(L.sat, 1 + (L.sat - 1) * 0.25, ss(0.25, 0.7, chroma)); c = c.map((x) => cl(y2 + (x - y2) * q));
    out.push(c.map((x) => x.toFixed(6)).join(' '));
  }
  fs.writeFileSync(new URL(`./${name}.cube`, import.meta.url), out.join('\n') + '\n'); console.log(name);
}
