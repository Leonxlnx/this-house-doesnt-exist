// A room file of build/instant -> whole numbers for src/mesh.js
import fs from 'node:fs'; import zlib from 'node:zlib'; import { createRequire } from 'node:module'; import { fileURLToPath, pathToFileURL } from 'node:url';
import { octa } from './src/mesh.js';
const { MeshoptEncoder } = await import(new URL('../app/node_modules/meshoptimizer/index.js', import.meta.url).href).catch(() => import(pathToFileURL(createRequire(new URL('../app/package.json', import.meta.url)).resolve('meshoptimizer')).href)); await MeshoptEncoder.ready;
const { room } = await import(new URL('../app/src/world/instant_worker.js', import.meta.url).href);
export const IN = fileURLToPath(new URL('../build/instant/', import.meta.url)); export const index = JSON.parse(fs.readFileSync(IN + 'index.json'));
export const load = (id) => { const g = zlib.gunzipSync(fs.readFileSync(IN + id + '.bin')); const r = room(g.buffer.slice(g.byteOffset, g.byteOffset + g.length)); if (r.wide) r.index = new Uint32Array(r.index.buffer, r.index.byteOffset, r.index.byteLength / 4); return r; };
export const LY = 16, LC = 10;
const light = (q) => { const s = 2 ** ((q >>> 27) - 24), r = Math.max((q & 511) * s, 1e-6), g = Math.max(((q >>> 9) & 511) * s, 1e-6), b = Math.max(((q >>> 18) & 511) * s, 1e-6); return [r, g, b]; };
/** o: {place: metres a step may be, leaf: shift of leaves, nq, nqLeaf, ...} */
export function prepare(id, r, o = {}) {
  const out = !!index.rooms[id].out, W = r.vertices, S = new Int16Array(W.buffer, W.byteOffset, W.length), n = r.corners, want = o.place ?? (id === 'ext_street' ? 0.0147 : out ? 0.0022 : 0.00045), fine = r.span.map((s) => Math.max(1, 2 ** Math.round(Math.log2(want / (s / 65535))))), step = r.span.map((s, q) => (s / 65535) * fine[q]);
  // how fine a picture is placed: a quarter of its point
  const uvs = [], mats = []; for (let m = 0; m < r.materials; m++) { const t = r.table.subarray(m * 12, m * 12 + 12), tier = t[7] < 0 ? -1 : Math.floor(t[7] / 256), size = [512, 256, 128][tier] ?? 0; let k = 1; if (tier >= 0) { const s = t[8] / 32767; k = Math.max(1, Math.round((t[11] ? 1 / (size * 2) : 1 / (size * 4)) / s)); } uvs.push(k); mats.push({ tex: tier >= 0 }); }
  const lw = r.light?.w ?? 1, lh = r.light?.h ?? 1, LM = o.lm ?? 8, P = [], V = [], pm = new Map(), vm = new Map(), g = [0, 0], pieces = [], tr = { bad: 0, gone: 0, mixed: 0 };
  for (const pc of r.pieces) {
    const from = pc[0], cnt = pc[1], cut = from >= r.solid, shift = cut ? (o.leaf ?? (id === 'ext_street' ? 0 : out ? 2 : 1)) : 0, Q = cut ? 31 : 127, ids = [], m = 1 << shift; const seen = new Set();
    for (let i = from; i < from + cnt; i += 3) {
      const tri = [], lit = [0, 1, 2].find((k) => W[r.index[i + k] * 10 + 3] & 32768), some = [0, 1, 2].some((k) => !(W[r.index[i + k] * 10 + 3] & 32768)), lend = lit !== undefined && some ? r.index[i + lit] * 10 : -1, w0 = W[r.index[i] * 10 + 3]; for (let k = 0; k < 3; k++) {
        const x = r.index[i + k], a = x * 10; let w = W[a + 3]; if (w !== w0) { tr.mixed++; } const mat = w0 & 16383, map = !(w & 32768) && lend < 0, la = lend >= 0 && !(w & 32768) ? lend : a;
        const pl = [0, 1, 2].map((q) => Math.round(W[a + q] / fine[q] / m) * m), pk = pl.join(); let pn = pm.get(pk); if (pn === undefined) { pm.set(pk, (pn = P.length / 3)); P.push(...pl); }
        // normal: exact numbers of the axes stay exact
        let nx = Math.round((S[a + 4] / 32704) * Q), ny = Math.round((S[a + 5] / 32704) * Q);
        const uvk = uvs[mat], u = mats[mat].tex ? Math.round(S[a + 6] / uvk) : 0, v = mats[mat].tex ? Math.round(S[a + 7] / uvk) : 0; let l;
        if (map) l = [Math.round((W[a + 8] / 65535) * lw * LM), Math.round((W[a + 9] / 65535) * lh * LM), 0]; else { const [R, G, B] = light((W[la + 8] | (W[la + 9] << 16)) >>> 0); l = [Math.round(LY / (cut ? 2 : 1) * Math.log2(G)) * (cut ? 2 : 1), Math.round(LC * Math.log2(R / G)), Math.round(LC * Math.log2(B / G))]; }
        // bit 14 (its light comes from the map all the same) only matters to the engine
        const row = [pn, mat * 2 + (map ? 1 : 0), nx, ny, u, v, ...l], key = row.join(); let y = vm.get(key); if (y === undefined) { vm.set(key, (y = V.length / 9)); V.push(...row); } tri.push(y);
      }
      const pa = tri.map((x) => V[x * 9]); if (pa[0] === pa[1] || pa[1] === pa[2] || pa[0] === pa[2]) { tr.gone++; continue; } if (V[tri[0] * 9 + 1] !== V[tri[1] * 9 + 1] || V[tri[0] * 9 + 1] !== V[tri[2] * 9 + 1]) { tr.bad++; }
      const key = [...tri].sort((a, b) => a - b).join(); if (seen.has(key)) { tr.gone++; continue; } seen.add(key); ids.push(...tri);
    }
    if (!ids.length) continue; pieces.push({ T: ids, n: ids.length / 3, shift, q: Q, cut });
  }
  // order: triangles that touch come one after the other
  for (const pc of pieces) {
    const T = pc.T, loc = new Map(), back = [], r2 = new Uint32Array(T.length); for (let i = 0; i < T.length; i++) { const p = V[T[i] * 9]; let k = loc.get(p); if (k === undefined) { loc.set(p, (k = back.length)); back.push(p); } r2[i] = k; }
    const [remap] = MeshoptEncoder.reorderMesh(r2, true, true), inv = []; for (let i = 0; i < remap.length; i++) if (remap[i] !== 0xffffffff) inv[remap[i]] = back[i];
    const where = new Map(); for (let i = 0; i < T.length; i += 3) { const p = [V[T[i] * 9], V[T[i + 1] * 9], V[T[i + 2] * 9]], s = p.indexOf(Math.min(...p)), k = `${p[s]},${p[(s + 1) % 3]},${p[(s + 2) % 3]}`; (where.get(k) ?? where.set(k, []).get(k)).push([T[i + s], T[i + (s + 1) % 3], T[i + (s + 2) % 3]]); }
    const out_ = []; for (let i = 0; i < r2.length; i += 3) { const p = [inv[r2[i]], inv[r2[i + 1]], inv[r2[i + 2]]], s = p.indexOf(Math.min(...p)), k = `${p[s]},${p[(s + 1) % 3]},${p[(s + 2) % 3]}`, l = where.get(k); if (!l?.length) throw new Error('lost a triangle'); out_.push(...l.shift()); }
    // two triangles on the very same three places (the front and the back of a shade): the later one is what one sees, so they keep their turn
    const pair = (l, i) => [V[l[i] * 9], V[l[i + 1] * 9], V[l[i + 2] * 9]].sort((x, y) => x - y).join(), was = new Map(); for (let i = 0; i < T.length; i += 3) { const k = pair(T, i); (was.get(k) ?? was.set(k, []).get(k)).push(T[i], T[i + 1], T[i + 2]); } for (let i = 0; i < out_.length; i += 3) { const l = was.get(pair(out_, i)); if (l.length > 3 || l.on) { l.on = true; out_[i] = l.shift(); out_[i + 1] = l.shift(); out_[i + 2] = l.shift(); } }
    pc.T = Int32Array.from(out_);
  }
  const Pa = Int32Array.from(P), Va = Int32Array.from(V); return { H: { step, min: r.min, lm: [lw, lh, LM], np: Pa.length / 3, nv: Va.length / 9, mats, uvk: uvs, pieces: pieces.map(({ n, shift, q, cut }) => ({ n, shift, q, cut })) }, D: { P: Pa, V: Va, pieces: pieces.map((p) => p.T) }, tr };
}
