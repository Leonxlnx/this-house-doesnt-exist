// Corrects single places in the finished light maps of the house (build/lm/*.bc6), without a new bake. Written for the film of 28 Dec: the bake (16 samples, 2 cm per texel) left black linen, steps along
// the seams of a tub, black tatters on the back of a sofa.
//
//   node cook/film/light/mend.mjs [room ...] [--dry]        writes the maps of build/lm and their gzip copies anew, always out of the untouched originals (cook/snapshots/film/lm, kept at the first run)
//   node cook/film/light/mend.mjs --back [room ...]          puts the originals back
//   node cook/film/light/mend.mjs <room> --only=<say>        only this one correction, on the maps as they are now
//
// What is mended stands in mends.mjs. After a new bake the names of the files are others: run it once more. Afterwards: node app/instant.mjs <room> (the small copy of the room for the start).
// Every texel knows its place and its direction in the room (the room file and its second set of coordinates), so light can be taken from the neighbours in SPACE, also across the seams of the atlas.
import fs from 'node:fs'; import path from 'node:path'; import { createRequire } from 'node:module'; import { pathToFileURL, fileURLToPath } from 'node:url';
export const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..', '..'); const need = createRequire(path.join(ROOT, 'app', 'package.json')), imp = (p) => import(pathToFileURL(p).href), BUILD = path.join(ROOT, 'build'), KEEP = path.join(ROOT, 'cook', 'snapshots', 'film', 'lm');
const { MeshoptDecoder } = await imp(need.resolve('meshoptimizer/decoder')), { unpackRoom } = await imp(path.join(ROOT, 'app/src/world/packed.js')), { buildRoom } = await imp(path.join(ROOT, 'app/src/world/roomfile.js')), { decodeBC6H } = await imp(path.join(ROOT, 'app/src/world/bc6h.js')), { encodeBC6H, halfToFloat, floatToHalf } = await imp(path.join(ROOT, 'tools/lightmap_pack.mjs')), { zipFile } = await imp(path.join(ROOT, 'tools/web_files.mjs'));
await MeshoptDecoder.ready;
export const manifest = JSON.parse(fs.readFileSync(path.join(BUILD, 'manifest.json'))), lum = (p, i) => p[i] * 0.2126 + p[i + 1] * 0.7152 + p[i + 2] * 0.0722;

/** Cloth whose faces look inwards in the file; app/src/world/mends.js turns it round, so here it faces outwards too. */
const INWARDS = /^bed_(turned|blanket)|^sheet_turned/;
/** All meshes of a room with a light map: {name, mat, pos, nor, uv1, idx}, Blender axes, metres. */
export function shapes(id) {
  const b = fs.readFileSync(path.join(BUILD, 'rooms', `${id}.glb`)), g = buildRoom(unpackRoom(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength), MeshoptDecoder)); let r; do r = g.next(); while (!r.done); const R = r.value, out = []; R.updateMatrixWorld(true);
  const wide = (a, n) => { const o = new Float32Array(a.count * n), c = ['getX', 'getY', 'getZ']; for (let i = 0; i < a.count; i++) for (let k = 0; k < n; k++) o[i * n + k] = a[c[k]](i); return o; };
  R.traverse((m) => {
    if (!m.isMesh || !m.geometry.attributes.uv1 || !m.geometry.attributes.normal) return; const e = m.matrixWorld.elements, P = wide(m.geometry.attributes.position, 3), N = wide(m.geometry.attributes.normal, 3);
    for (let i = 0; i < P.length; i += 3) { const [x, y, z] = [P[i], P[i + 1], P[i + 2]], [a, b, c] = [N[i], N[i + 1], N[i + 2]]; P[i] = e[0] * x + e[4] * y + e[8] * z + e[12]; P[i + 1] = -(e[2] * x + e[6] * y + e[10] * z + e[14]); P[i + 2] = e[1] * x + e[5] * y + e[9] * z + e[13]; const n = [e[0] * a + e[4] * b + e[8] * c, -(e[2] * a + e[6] * b + e[10] * c), e[1] * a + e[5] * b + e[9] * c], l = Math.hypot(...n) || 1; N[i] = n[0] / l; N[i + 1] = n[1] / l; N[i + 2] = n[2] / l; }
    if (INWARDS.test(m.userData.name ?? m.name) || INWARDS.test(m.parent?.userData.name ?? '')) { const x = m.geometry.index.array, o = x[0] * 3; let v = 0; for (let t = 0; t < x.length; t += 3) { const [a, b, c] = [0, 1, 2].map((k) => [0, 1, 2].map((q) => P[x[t + k] * 3 + q] - P[o + q])); v += a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0]) + a[2] * (b[0] * c[1] - b[1] * c[0]); } if (v < 0) for (let i = 0; i < N.length; i++) N[i] = -N[i]; }
    const l = []; for (let o = m; o; o = o.parent) l.unshift(o.userData.id ?? o.userData.name ?? o.name); out.push({ name: l.join('/'), mat: m.material.name, pos: P, nor: N, uv1: wide(m.geometry.attributes.uv1, 2), idx: m.geometry.index.array });
  }); return out;
}
/** Texel -> what it shows. in: how many texels inside its triangle (down to -0.75: the rim that is read by the filter of the card). */
export function atlas(list, W, H) {
  const own = new Int32Array(W * H).fill(-1), into = new Float32Array(W * H).fill(-9), pos = new Float32Array(W * H * 3), nor = new Float32Array(W * H * 3);
  list.forEach(({ pos: P, nor: N, uv1: U, idx }, k) => { for (let t = 0; t < idx.length; t += 3) {
    const [a, b, c] = [idx[t], idx[t + 1], idx[t + 2]], ax = U[a * 2] * W, ay = U[a * 2 + 1] * H, bx = U[b * 2] * W, by = U[b * 2 + 1] * H, cx = U[c * 2] * W, cy = U[c * 2 + 1] * H, d = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay), A = Math.abs(d); if (A < 1e-9) continue;
    const La = Math.hypot(cx - bx, cy - by), Lb = Math.hypot(ax - cx, ay - cy), Lc = Math.hypot(bx - ax, by - ay), x1 = Math.min(W - 1, Math.ceil(Math.max(ax, bx, cx))), y1 = Math.min(H - 1, Math.ceil(Math.max(ay, by, cy)));
    for (let y = Math.max(0, Math.floor(Math.min(ay, by, cy) - 1)); y <= y1; y++) for (let x = Math.max(0, Math.floor(Math.min(ax, bx, cx) - 1)); x <= x1; x++) {
      const px = x + 0.5, py = y + 0.5; let u = ((bx - px) * (cy - py) - (cx - px) * (by - py)) / d, v = ((cx - px) * (ay - py) - (ax - px) * (cy - py)) / d, w = 1 - u - v; const s = Math.min(u * A / La, v * A / Lb, w * A / Lc), o = y * W + x; if (s < -0.75 || into[o] >= s) continue;
      u = Math.max(0, u); v = Math.max(0, v); w = Math.max(0, w); const q = u + v + w; own[o] = k; into[o] = s; for (let i = 0; i < 3; i++) { pos[o * 3 + i] = (P[a * 3 + i] * u + P[b * 3 + i] * v + P[c * 3 + i] * w) / q; nor[o * 3 + i] = (N[a * 3 + i] * u + N[b * 3 + i] * v + N[c * 3 + i] * w) / q; }
    }
  } }); return { own, into, pos, nor };
}
/** Texels of the things named by re (name|material), in a box [x0, x1, y0, y1, z0, z1], facing `dir` (at least `face`). */
export function pick(R, q) {
  if (Array.isArray(q)) return [...new Set(q.flatMap((x) => pick(R, x)))]; const { re, box = null, dir = null, face = 0.5, but = null } = q;
  const ok = R.list.map((s) => re.test(`${s.name}|${s.mat}`) && !(but && but.test(`${s.name}|${s.mat}`))), out = []; const { own, pos: p, nor: n } = R.A;
  for (let i = 0; i < own.length; i++) { if (own[i] < 0 || !ok[own[i]]) continue; const k = i * 3; if (box && (p[k] < box[0] || p[k] > box[1] || p[k + 1] < box[2] || p[k + 1] > box[3] || p[k + 2] < box[4] || p[k + 2] > box[5])) continue; if (dir && n[k] * dir[0] + n[k + 1] * dir[1] + n[k + 2] * dir[2] < face) continue; out.push(i); }
  return out;
}
function grid(R, list, cell) { const g = new Map(), { pos: p } = R.A; for (const i of list) { const k = `${Math.floor(p[i * 3] / cell)},${Math.floor(p[i * 3 + 1] / cell)},${Math.floor(p[i * 3 + 2] / cell)}`, l = g.get(k); if (l) l.push(i); else g.set(k, [i]); } return g; }
/** The light at a texel out of the sources around it: soft weight by distance (sigma, metres) and by how alike they face (n . n')^power. Not enough of them near: twice as far, up to `far`. */
export function gather(R, px, targets, sources, { sigma = 0.05, power = 4, far = 1, least = 1.5, at = null }) {
  const { pos: p, nor: n } = R.A, out = new Float32Array(targets.length * 3), grids = []; let lost = 0;
  targets.forEach((t, j) => {
    const o3 = t * 3, q3 = at ? at(p[o3], p[o3 + 1], p[o3 + 2]) : [p[o3], p[o3 + 1], p[o3 + 2]];      // at: looks for the light at another place than its own
    for (let s = sigma, q = 0; ; s *= 1.6, q++) {
      const cell = 2.4 * s, G = (grids[q] ??= grid(R, sources, cell)), a = t * 3, X = Math.floor(q3[0] / cell), Y = Math.floor(q3[1] / cell), Z = Math.floor(q3[2] / cell); let w = 0, r = 0, g = 0, b = 0;
      for (let x = X - 1; x <= X + 1; x++) for (let y = Y - 1; y <= Y + 1; y++) for (let z = Z - 1; z <= Z + 1; z++) { const l = G.get(`${x},${y},${z}`); if (!l) continue; const step = Math.max(1, Math.floor(l.length / 160)); for (let i = 0; i < l.length; i += step) { const o = l[i] * 3, d = (p[o] - q3[0]) ** 2 + (p[o + 1] - q3[1]) ** 2 + (p[o + 2] - q3[2]) ** 2; if (d > 5.76 * s * s) continue; const f = n[o] * n[a] + n[o + 1] * n[a + 1] + n[o + 2] * n[a + 2]; if (f <= 0.05) continue; const k = Math.exp(-d / (2 * s * s)) * f ** power * step; w += k; r += px[o] * k; g += px[o + 1] * k; b += px[o + 2] * k; } }
      if (w >= least) { out[j * 3] = r / w; out[j * 3 + 1] = g / w; out[j * 3 + 2] = b / w; break; } if (s * 1.6 > far) { if (w > 1e-6) { out[j * 3] = r / w; out[j * 3 + 1] = g / w; out[j * 3 + 2] = b / w; } else { lost++; for (let c = 0; c < 3; c++) out[j * 3 + c] = px[a + c]; } break; }
    }
  }); if (lost) console.log(`    ${lost} texels found nothing around them`); return out;
}
/** Two rooms without a wall between them (ceiling of the foyer and of the hall above it): near the line where they meet the light of this room goes over into that of the other one. seam(x, y, z) = {q: the place on the line, d: metres to it} */
function meet(R, px, T, m) {
  const M = manifest.rooms.find((r) => r.id === m.room).lightmaps, file = R.name === 'sky' ? M.sky : M.groups[R.name]; if (!file) return []; const L = read(path.join(BUILD, file)), O = (R.other ??= new Map()); if (!O.has(m.room)) { const l = shapes(m.room); O.set(m.room, { list: l, W: L.W, H: L.H, A: atlas(l, L.W, L.H) }); }
  const B = O.get(m.room), n = R.W * R.H, both = (a, b) => { const o = new Float32Array(a.length + b.length); o.set(a); o.set(b, a.length); return o; }, C = { A: { pos: both(R.A.pos, B.A.pos), nor: both(R.A.nor, B.A.nor) } }, all = both(px, L.px), near = (S, l) => l.filter((i) => S.A.into[i] > 0 && m.seam(S.A.pos[i * 3], S.A.pos[i * 3 + 1], S.A.pos[i * 3 + 2]).d < 0.12);
  const write = T.filter((i) => m.seam(R.A.pos[i * 3], R.A.pos[i * 3 + 1], R.A.pos[i * 3 + 2]).d < m.reach), o = { sigma: 0.08, power: 8, far: 0.6, least: 1.5, at: (x, y, z) => m.seam(x, y, z).q }, here = gather(C, all, write, near(R, T), o), there = gather(C, all, write, near(B, pick(B, m.what)).map((i) => i + n), o);
  write.forEach((i, j) => { const w = 1 - Math.min(1, m.seam(R.A.pos[i * 3], R.A.pos[i * 3 + 1], R.A.pos[i * 3 + 2]).d / m.reach), k = w * w * (3 - 2 * w); for (let c = 0; c < 3; c++) px[i * 3 + c] *= 1 + (Math.min(2.2, Math.max(0.4, there[j * 3 + c] / Math.max(here[j * 3 + c], 1e-7))) - 1) * k; }); return write;
}
/** One correction of mends.mjs on one map. Returns the texels it wrote. */
function mend(R, px, m) {
  const T = pick(R, m.what); if (!T.length) { console.log(`    nothing of ${m.say}`); return []; } const { pos: p } = R.A, before = T.reduce((s, i) => s + lum(px, i * 3), 0) / T.length; let write = T;
  if (m.how === 'from') {                                        // light of the neighbours instead of its own. from: which; shade(x, y, z): what the bake would have made darker there
    let S = pick(R, m.from); if (m.above) S = S.filter((i) => lum(px, i * 3) > m.above); const v = gather(R, px, T, S, m), v2 = v; T.forEach((i, j) => { const k = m.shade ? m.shade(p[i * 3], p[i * 3 + 1], p[i * 3 + 2]) : 1, mix = m.mix ? m.mix(p[i * 3], p[i * 3 + 1], p[i * 3 + 2]) : 1; for (let c = 0; c < 3; c++) px[i * 3 + c] = px[i * 3 + c] * (1 - mix) + v2[j * 3 + c] * k * mix; });
  } else if (m.how === 'even') {                                  // the same surface, softly: seams, steps, noise go
    const v = gather(R, px, T, m.from ? pick(R, m.from) : T, m); T.forEach((i, j) => { const mix = m.mix ? m.mix(p[i * 3], p[i * 3 + 1], p[i * 3 + 2]) : 1; for (let c = 0; c < 3; c++) px[i * 3 + c] = px[i * 3 + c] * (1 - mix) + v[j * 3 + c] * mix; });
  } else if (m.how === 'spots') {                                 // dark (and pale) spots: texels far from what most around them have (its middle value) get the light of the good ones around
    const { nor: n } = R.A, cell = m.around ?? 0.15, G = grid(R, T, cell), lo = m.dark ?? 0.8, hi = m.pale ?? Infinity, bad = new Uint8Array(R.W * R.H), cut = m.level ?? 0.6;
    for (const t of T) { const a = t * 3, X = Math.floor(p[a] / cell), Y = Math.floor(p[a + 1] / cell), Z = Math.floor(p[a + 2] / cell), l = []; for (let x = X - 1; x <= X + 1; x++) for (let y = Y - 1; y <= Y + 1; y++) for (let z = Z - 1; z <= Z + 1; z++) { const q = G.get(`${x},${y},${z}`); if (!q) continue; const step = Math.max(1, Math.floor(q.length / 40)); for (let i = 0; i < q.length; i += step) { const o = q[i] * 3; if (n[o] * n[a] + n[o + 1] * n[a + 1] + n[o + 2] * n[a + 2] > 0.7 && (p[o] - p[a]) ** 2 + (p[o + 1] - p[a + 1]) ** 2 + (p[o + 2] - p[a + 2]) ** 2 < cell * cell) l.push(lum(px, o)); } } l.sort((x, y) => x - y); const mid = l[Math.floor(cut * (l.length - 1))], v = lum(px, a); if (v < mid * lo || v > mid * hi) bad[t] = 1; }
    if (m.grow) for (let r = 0; r < m.grow; r++) { const next = bad.slice(); for (const t of T) if (!bad[t] && (bad[t - 1] || bad[t + 1] || bad[t - R.W] || bad[t + R.W])) next[t] = 1; bad.set(next); }
    write = T.filter((t) => bad[t]); const good = T.filter((t) => !bad[t]), v = gather(R, px, write, good, { sigma: 0.03, far: 1, ...m }); write.forEach((i, j) => { for (let c = 0; c < 3; c++) px[i * 3 + c] = v[j * 3 + c]; });
  } else if (m.how === 'times') T.forEach((i) => { const k = m.by(p[i * 3], p[i * 3 + 1], p[i * 3 + 2], [px[i * 3], px[i * 3 + 1], px[i * 3 + 2]]); for (let c = 0; c < 3; c++) px[i * 3 + c] *= Array.isArray(k) ? k[c] : k; });
  else if (m.how === 'panes') { const { panes } = R.panes, v = panes(R, T, m, gather); for (const i of T) for (let c = 0; c < 3; c++) px[i * 3 + c] = px[i * 3 + c] * (m.gain ?? 1) + v[i * 3 + c]; }      // daylight of a window that the bake left out (panes.mjs). gain: what the app gave the dark room before by itself (LOOK.dayIn), it stops when the light in the air gets above 0.0015
  else if (m.how === 'meet') write = meet(R, px, T, m);
  else throw new Error(`how: ${m.how}`);
  console.log(`    ${m.say ?? m.how}: ${write.length} of ${T.length} texels, mean ${(before * 1000).toFixed(2)} -> ${(T.reduce((s, i) => s + lum(px, i * 3), 0) / T.length * 1000).toFixed(2)}`); return write;
}
/** The empty texels beside what was written take its light too: the card reads between texels. */
function rim(R, px, wrote) {
  const { W, H } = R, { own } = R.A, set = new Uint8Array(W * H); for (const i of wrote) set[i] = 1;
  for (let r = 0; r < 2; r++) { const next = []; for (const i of wrote.concat(r ? wrote.last : [])) { const X = i % W, Y = (i / W) | 0; for (let y = Math.max(0, Y - 1); y <= Math.min(H - 1, Y + 1); y++) for (let x = Math.max(0, X - 1); x <= Math.min(W - 1, X + 1); x++) { const o = y * W + x; if (own[o] < 0 && !set[o]) { set[o] = 2; next.push(o); } } }
    for (const o of next) { const X = o % W, Y = (o / W) | 0, s = [0, 0, 0, 0]; for (let y = Math.max(0, Y - 1); y <= Math.min(H - 1, Y + 1); y++) for (let x = Math.max(0, X - 1); x <= Math.min(W - 1, X + 1); x++) { const q = y * W + x; if (set[q] === 1) { for (let c = 0; c < 3; c++) s[c] += px[q * 3 + c]; s[3]++; } } if (s[3]) for (let c = 0; c < 3; c++) px[o * 3 + c] = s[c] / s[3]; } for (const o of next) set[o] = 1; wrote.last = next; }
}
export const read = (file) => { const b = fs.readFileSync(file), W = b.readUInt32LE(4), H = b.readUInt32LE(8), d = decodeBC6H(new Uint8Array(b.buffer, b.byteOffset + 16, b.length - 16), W, H), px = new Float32Array(W * H * 3); for (let i = 0; i < W * H; i++) for (let c = 0; c < 3; c++) px[i * 3 + c] = halfToFloat(d[i * 4 + c]); return { b, W, H, px }; };
/** Writes the blocks that hold a changed texel, all others stay bit for bit as they were. shared: another hand mends in the same file (ground floor, foyer); its blocks stay as they are now. */
function write(file, { b, W, H, px }, changed, shared) {
  const bw = Math.ceil(W / 4), out = Buffer.from(shared ? fs.readFileSync(file) : b), done = new Set(); for (const i of changed) done.add((((i / W) | 0) >> 2) * bw + ((i % W) >> 2)); const half = new Uint16Array(48);
  for (const k of done) { const X = (k % bw) * 4, Y = ((k / bw) | 0) * 4; for (let y = 0; y < 4; y++) for (let x = 0; x < 4; x++) { const i = (Math.min(Y + y, H - 1) * W + Math.min(X + x, W - 1)) * 3; for (let c = 0; c < 3; c++) half[(y * 4 + x) * 3 + c] = floatToHalf(px[i + c]); } encodeBC6H(half, 4, 4).copy(out, 16 + k * 16); }
  put(file, out); zipFile(file, true); return done.size;
}
export function put(file, data) { const t = `${file}.${process.pid}.tmp`; fs.writeFileSync(t, data); for (let i = 0; i < 40; i++) { try { fs.renameSync(t, file); return; } catch { Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 200); } } fs.copyFileSync(t, file); fs.unlinkSync(t); }

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const args = process.argv.slice(2), dry = args.includes('--dry'), back = args.includes('--back'), only = args.find((a) => a.startsWith('--only='))?.slice(7), { default: MENDS } = await import(`./mends.mjs?t=${Date.now()}`), want = args.filter((a) => !a.startsWith('--')), rooms = want.length ? want : Object.keys(MENDS); fs.mkdirSync(KEEP, { recursive: true });
  for (const id of rooms) {
    const M = manifest.rooms.find((r) => r.id === id), t0 = Date.now(), maps = { sky: M.lightmaps.sky, ...M.lightmaps.groups }; let R = null; console.log(id);
    for (const [name, file] of Object.entries(maps)) {
      const list = (MENDS[id] ?? []).filter((m) => (m.maps ?? ((n) => n === 'sky'))(name) && (!only || m.say === only)), to = path.join(BUILD, file), own = path.join(KEEP, path.basename(file)); if (!fs.existsSync(own)) { if (!list.length || back) continue; fs.copyFileSync(to, own); }
      if (back) { put(to, fs.readFileSync(own)); zipFile(to, true); console.log(`  ${file}: the original again`); continue; }
      if (only && !list.length) continue; const L = read(only ? to : own); if (!R) { const l = shapes(id); R = { list: l, W: L.W, H: L.H, A: atlas(l, L.W, L.H), panes: await import('./panes.mjs') }; } if (L.W !== R.W || L.H !== R.H) throw new Error(`${file} has another size`); console.log(`  ${file}`); R.name = name;
      const all = []; for (const m of list) { const w = mend(R, L.px, m); rim(R, L.px, w); for (const i of w) all.push(i); for (const i of w.last ?? []) all.push(i); for (const i of w) { const X = i % R.W, Y = (i / R.W) | 0; for (const [x, y] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) if (X + x >= 0 && X + x < R.W && Y + y >= 0 && Y + y < R.H) all.push((Y + y) * R.W + X + x); } }
      if (!dry && !(only && !all.length)) console.log(`  ${write(to, L, all, /^f1_/.test(id))} blocks of ${L.W * L.H / 16} written`);
    } console.log(`  ${((Date.now() - t0) / 1000).toFixed(1)} s`);
  }
}
