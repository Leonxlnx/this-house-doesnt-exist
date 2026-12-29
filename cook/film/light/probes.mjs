// The same corrections as mends.mjs for the light in the air of a room (build/probes/<room>.json), which lights the loose things: colour of the sky light nearer to white, daylight of a window the bake left out.
//   node cook/film/light/probes.mjs [room ...] | --back [room ...]        works on the originals of cook/snapshots/film/probes (kept at the first run)
import fs from 'node:fs'; import path from 'node:path'; import { ROOT, shapes, put } from './mend.mjs'; import { tree, albedo } from './panes.mjs'; import MENDS from './mends.mjs'; import { pathToFileURL } from 'node:url';
const { zipFile } = await import(pathToFileURL(path.join(ROOT, 'tools/web_files.mjs')).href), KEEP = path.join(ROOT, 'cook/snapshots/film/probes'), args = process.argv.slice(2), back = args.includes('--back'), want = args.filter((a) => !a.startsWith('--')); fs.mkdirSync(KEEP, { recursive: true });
const PALE = { f2_primary: 0.5 }, K = [0.282095, 0.488603, 0.488603, 0.488603, 1.092548, 1.092548, 0.315392, 1.092548, 0.546274], A = [1, 2 / 3, 2 / 3, 2 / 3, 0.25, 0.25, 0.25, 0.25, 0.25], Y = (d) => [1, d[1], d[2], d[0], d[0] * d[1], d[1] * d[2], 3 * d[2] * d[2] - 1, d[0] * d[2], d[0] * d[0] - d[1] * d[1]].map((v, q) => v * K[q]);
for (const id of want.length ? want : ['f2_primary', 'f2_hall']) {
  const to = path.join(ROOT, 'build/probes', `${id}.json`), own = path.join(KEEP, `${id}.json`); if (!fs.existsSync(own)) fs.copyFileSync(to, own); if (back) { put(to, fs.readFileSync(own)); zipFile(to, true); console.log(id, 'the original again'); continue; }
  const P = JSON.parse(fs.readFileSync(own)), sh = P.sh, W = (MENDS[id] ?? []).find((m) => m.how === 'panes'); if (P.kind !== 'irradiance' || P.axes !== 'blender') throw new Error('another kind of file');
  if (PALE[id]) { const k = PALE[id]; for (let i = 0; i < sh.length; i += 3) { const l = sh[i] * 0.2126 + sh[i + 1] * 0.7152 + sh[i + 2] * 0.0722; for (let c = 0; c < 3; c++) sh[i + c] = l * (1 - k) + sh[i + c] * k; } }
  if (W) {
    if (W.gain) for (let i = 0; i < sh.length; i++) sh[i] *= W.gain;      // see mends.mjs
    const T = tree(shapes(id), W.box), [nx, ny, nz] = P.count, st = P.step, S = shapes(id); let sum = 0;
    // light of the panes at a point for a normal (n) or as a ray list (null)
    const from = (p, each, many) => { for (const w of W.panes) { const dA = (w.b1 - w.b0) * (w.z1 - w.z0) / (many * many); for (let i = 0; i < many; i++) for (let j = 0; j < many; j++) { const d = [w.at - p[0], w.b0 + (w.b1 - w.b0) * (i + 0.5) / many - p[1], w.z0 + (w.z1 - w.z0) * (j + 0.5) / many - p[2]], r = Math.hypot(...d); for (let c = 0; c < 3; c++) d[c] /= r; const a = -d[0] * w.side; if (a <= 0 || T.cast(...p, ...d, r - 0.02, true)) continue; each(d, a * dA / (r * r)); } } };
    for (let z = 0; z < nz; z++) for (let y = 0; y < ny; y++) for (let x = 0; x < nx; x++) {
      const at = (x + nx * (y + ny * z)) * 27, p = [P.origin[0] + x * st[0], P.origin[1] + y * st[1], P.origin[2] + z * st[2]], add = (d, rgb) => { const b = Y(d); for (let q = 0; q < 9; q++) for (let c = 0; c < 3; c++) sh[at + q * 3 + c] += rgb[c] * A[q] * b[q]; }; from(p, (d, o) => add(d, W.light.map((l) => l * o)), 5);
      const n = 160; for (let k = 0; k < n; k++) { const c = 1 - 2 * (k + 0.5) / n, s = Math.sqrt(1 - c * c), f = k * 2.399963, d = [s * Math.cos(f), s * Math.sin(f), c], h = T.cast(...p, ...d, 30, false); if (!h) continue; const m = S[T.T[h.i * 2]], t = T.T[h.i * 2 + 1], N = [0, 1, 2].map((c2) => m.nor[m.idx[t] * 3 + c2]), dn = N[0] * d[0] + N[1] * d[1] + N[2] * d[2]; if (dn > 0) continue; const al = albedo(m.mat), q = [0, 1, 2].map((i) => p[i] + d[i] * h.t + N[i] * 0.006); let e = 0; from(q, (g, o) => { const v = g[0] * N[0] + g[1] * N[1] + g[2] * N[2]; if (v > 0) e += v * o / Math.PI; }, 2); if (e) add(d, al.map((a, i) => a * e * W.light[i] * 1.35 * 4 * Math.PI / n)); }
      sum += sh[at] * K[0];
    } console.log(id, 'mean light in the air x 1000', (sum / (nx * ny * nz) * 1000).toFixed(2));
  }
  put(to, Buffer.from(JSON.stringify({ ...P, sh: sh.map((v) => +v.toPrecision(4)) }))); zipFile(to, true); console.log(id, 'written');
}
