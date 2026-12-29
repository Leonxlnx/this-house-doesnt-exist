// Thin things that change their form: crumple a sheet into a ball, cut it along a path, make strips and notes. Helper of the use_* behaviours, not a behaviour.
import * as THREE from 'three';
import { Ink } from './use_ink.js';
import { adopt, alive, boxOf, clamp, loose, mesh, meshesOf, release, reshape, rng, seedOf, smooth, toNode, touch, v3 } from './use_common.js';

const _a = v3(), _b = v3(), _c = v3();

/** All triangles of the drawing in the frame of the thing: [{mat, p: [9 numbers per triangle], t: [6 per triangle]}], one entry per material. */
export function soup(node, list = meshesOf(node)) {
  const out = new Map(); for (const m of list) { const M = toNode(node, m), P = m.geometry.attributes.position, T = m.geometry.attributes.uv, ix = m.geometry.index, n = ix ? ix.count : P.count; let e = out.get(m.material); if (!e) out.set(m.material, (e = { mat: m.material, p: [], t: [] })); for (let i = 0; i < n; i++) { const k = ix ? ix.getX(i) : i; _a.fromBufferAttribute(P, k).applyMatrix4(M); e.p.push(_a.x, _a.y, _a.z); e.t.push(T ? T.getX(k) : 0, T ? T.getY(k) : 0); } }
  return [...out.values()];
}
/** Every triangle becomes four as long as its longest side is longer than `size`. */
function refine(s, size, levels = 3) {
  for (let l = 0; l < levels; l++) {
    const p = [], t = []; let split = 0; for (let i = 0; i < s.p.length; i += 9) { const q = s.p, j = (i / 9) * 6, e = (a, b) => Math.hypot(q[i + a * 3] - q[i + b * 3], q[i + a * 3 + 1] - q[i + b * 3 + 1], q[i + a * 3 + 2] - q[i + b * 3 + 2]); if (Math.max(e(0, 1), e(1, 2), e(2, 0)) <= size) { for (let k = 0; k < 9; k++) p.push(q[i + k]); for (let k = 0; k < 6; k++) t.push(s.t[j + k]); continue; } split++;
      const P = [0, 1, 2].map((k) => [q[i + k * 3], q[i + k * 3 + 1], q[i + k * 3 + 2], s.t[j + k * 2], s.t[j + k * 2 + 1]]), m = (a, b) => a.map((x, k) => (x + b[k]) / 2), [A, B, C] = P, D = m(A, B), E = m(B, C), F = m(C, A); for (const tri of [[A, D, F], [D, B, E], [F, E, C], [D, E, F]]) for (const v of tri) { p.push(v[0], v[1], v[2]); t.push(v[3], v[4]); } }
    s.p = p; s.t = t; if (!split || p.length > 60000) break;
  }
  return s;
}
function flatNormals(p, n) { for (let i = 0; i < p.length; i += 9) { _a.set(p[i + 3] - p[i], p[i + 4] - p[i + 1], p[i + 5] - p[i + 2]); _b.set(p[i + 6] - p[i], p[i + 7] - p[i + 1], p[i + 8] - p[i + 2]); _c.crossVectors(_a, _b); const l = _c.length() || 1; for (let k = 0; k < 9; k += 3) { n[i + k] = _c.x / l; n[i + k + 1] = _c.y / l; n[i + k + 2] = _c.z / l; } } }

const wave = (x) => { const q = (((x + 1) % 4) + 4) % 4; return q < 2 ? q - 1 : 3 - q; };      // -1..1..-1, straight pieces: a fold, not a curve
/** One sheet between flat (0) and a ball (1). Letter paper gives a ball of 6 cm. */
export class Crumple {
  constructor(sys, node) {
    this.sys = sys; this.node = node; this.t = 0; this.old = meshesOf(node); const r = rng(seedOf(node) + 7), b = boxOf(node, this.old), size = b.getSize(v3()), c = b.getCenter(v3()); this.R = clamp(0.031 * Math.sqrt((size.x * size.z) / 0.0603), 0.008, 0.045); this.flat = { size, c }; this.parts = [];
    const dirs = [0, 1, 2].map((i) => { const a = i * 2.094 / 2 + r() * 0.5; return [Math.cos(a) * 0.8, Math.sin(a) * 0.8, r() * 4]; }), R = this.R, S = [1.06, 0.92, 0.97];
    for (const s of soup(node, this.old)) {
      refine(s, Math.max(0.008, R * 0.42)); const n = s.p.length, A = new Float32Array(s.p), B = new Float32Array(n), W = new Float32Array(n); for (let i = 0; i < n; i += 3) {
        const x = A[i] - c.x, z = A[i + 2] - c.z, y = A[i + 1] - c.y, f = dirs.map(([p, q, o]) => wave((x * p + z * q) / (R * 0.92) + o)), m = Math.max(Math.abs(f[0]), Math.abs(f[1]), Math.abs(f[2])), l = Math.hypot(f[0], f[1], f[2]) || 1, k = (m / l) * (0.93 + 0.13 * wave(x * 61 + z * 47)); for (let j = 0; j < 3; j++) B[i + j] = c.getComponent(j) + (j === 1 ? R * 0.9 - c.y : 0) + f[j] * k * R * S[j]; W[i + 1] = 0.6 * wave(x * 38 + z * 21 + dirs[0][2]) + 0.4 * wave(z * 55 - x * 44) + y * 0; }
      const g = new THREE.BufferGeometry(), P = new THREE.BufferAttribute(new Float32Array(A), 3), N = new THREE.BufferAttribute(new Float32Array(n), 3); g.setAttribute('position', P); g.setAttribute('normal', N); g.setAttribute('uv', new THREE.Float32BufferAttribute(s.t, 2)); g.boundingSphere = new THREE.Sphere(c.clone(), Math.max(size.length() / 2, R * 2) + 0.01); const o = alive(mesh(g, s.mat, null, 'crumpled')); node.add(o); this.parts.push({ A, B, W, P, N, o }); }
    for (const m of this.old) { m.visible = false; touch(sys, m); } this.group = this.parts.map((q) => q.o); for (const o of this.group) adopt(sys, o); this.shape = 'flat'; this.ink = Ink.of(sys, node, false); this.ink?.hide();
  }
  set(t) {
    this.t = t = clamp(t); const e = smooth(clamp((t - 0.12) / 0.88)), rough = 0.0055 * smooth(t * 4) * (1 - e) * clamp(this.R / 0.031, 0.35, 1.2); for (const q of this.parts) { const p = q.P.array; for (let i = 0; i < p.length; i += 3) { p[i] = q.A[i] + (q.B[i] - q.A[i]) * e; p[i + 1] = q.A[i + 1] + (q.B[i + 1] - q.A[i + 1]) * e + Math.abs(q.W[i + 1]) * rough; p[i + 2] = q.A[i + 2] + (q.B[i + 2] - q.A[i + 2]) * e; } flatNormals(p, q.N.array); q.P.needsUpdate = q.N.needsUpdate = true; touch(this.sys, q.o); }
    const r = this.sys.physics.byNode.get(this.node), want = t > 0.55 ? 'ball' : t > 0.12 ? 'rough' : 'flat'; if (r && want !== this.shape) { this.shape = want; const { size, c } = this.flat, k = 1 - 0.5 * smooth(t); reshape(this.sys, r, want === 'ball' ? [{ ball: this.R * 0.9, at: [c.x, this.R * 0.9, c.z] }] : [{ box: [size.x * k, want === 'rough' ? 0.006 : 0.0012, size.z * k], at: [c.x, want === 'rough' ? 0.003 : 0.0008, c.z] }], { hs: { ...r.hs, restitution: want === 'ball' ? 0.25 : undefined, rolls: true } }); r.body.setAngularDamping(want === 'ball' ? 0.8 : 0.25); r.body.setLinearDamping(want === 'ball' ? 0.25 : 0.6); }
  }
  dispose() { for (const o of this.group) { release(this.sys, o); o.removeFromParent(); o.geometry.dispose(); } for (const m of this.old) { m.visible = true; touch(this.sys, m); } this.group = []; }
}

// ================================================================ cutting
const Q = 1e6, keyOf = (x, y, z) => `${Math.round(x * Q)},${Math.round(y * Q)},${Math.round(z * Q)}`;
/** Cuts a flat thing along paths ([[x, z], ...] in its own frame). Returns the pieces as triangle lists per material, or null when it still hangs together. */
export function pieces(node, paths) {
  const tris = []; soup(node).forEach((s, m) => { for (let i = 0; i < s.p.length; i += 9) { const j = (i / 9) * 6; tris.push([m, [0, 1, 2].map((k) => [s.p[i + k * 3], s.p[i + k * 3 + 1], s.p[i + k * 3 + 2], s.t[j + k * 2], s.t[j + k * 2 + 1]])]); } });
  const mats = soup(node).map((s) => s.mat), mix = (a, b, t) => a.map((x, k) => x + (b[k] - x) * t), area = ([a, b, c]) => (b[0] - a[0]) * (c[2] - a[2]) - (b[2] - a[2]) * (c[0] - a[0]);
  // no point of a path may lie exactly on an edge or a corner of the net
  const lines = paths.map((l, n) => l.map(([x, z], i) => [x + 3.1e-6 * Math.sin(i * 7.7 + n), z + 2.7e-6 * Math.cos(i * 5.3 + n)])); const EPS = 4e-6;
  for (const line of lines) for (const [x, z] of line) for (let i = 0, n = tris.length; i < n; i++) { const [m, v] = tris[i], A = area(v); if (Math.abs(A) < 1e-10) continue; const w = [area([[x, 0, z], v[1], v[2]]) / A, area([v[0], [x, 0, z], v[2]]) / A, 0]; w[2] = 1 - w[0] - w[1]; if (w[0] <= 1e-9 || w[1] <= 1e-9 || w[2] <= 1e-9) continue; const p = v[0].map((_, k) => v[0][k] * w[0] + v[1][k] * w[1] + v[2][k] * w[2]); tris[i] = [m, [v[0], v[1], p]]; tris.push([m, [v[1], v[2], p]], [m, [v[2], v[0], p]]); }
  for (const line of lines) for (let s = 0; s + 1 < line.length; s++) {
    const [ax, az] = line[s], [bx, bz] = line[s + 1], dx = bx - ax, dz = bz - az, L = Math.hypot(dx, dz); if (L < 1e-7) continue; const nx = -dz / L, nz = dx / L;
    for (let i = 0, n = tris.length; i < n; i++) {
      const [m, v] = tris[i], d = v.map((q) => { const e = (q[0] - ax) * nx + (q[2] - az) * nz; return Math.abs(e) < EPS / 4 ? 0 : e; }); if (d.every((e) => e >= 0) || d.every((e) => e <= 0)) continue; const zero = d.indexOf(0), along = (q) => ((q[0] - ax) * dx + (q[2] - az) * dz) / (L * L);
      if (zero >= 0) { const a = v[zero], b = v[(zero + 1) % 3], c = v[(zero + 2) % 3], db = d[(zero + 1) % 3], dc = d[(zero + 2) % 3], p = mix(b, c, db / (db - dc)), t = [along(a), along(p)]; if (Math.max(...t) < 1e-7 || Math.min(...t) > 1 - 1e-7) continue; tris[i] = [m, [a, b, p]]; tris.push([m, [a, p, c]]); continue; }
      const one = d.findIndex((e, k) => Math.sign(e) !== Math.sign(d[(k + 1) % 3]) && Math.sign(e) !== Math.sign(d[(k + 2) % 3])), a = v[one], b = v[(one + 1) % 3], c = v[(one + 2) % 3], p = mix(a, b, d[one] / (d[one] - d[(one + 1) % 3])), q = mix(a, c, d[one] / (d[one] - d[(one + 2) % 3])), t = [along(p), along(q)]; if (Math.max(...t) < 1e-7 || Math.min(...t) > 1 - 1e-7) continue;
      tris[i] = [m, [a, p, q]]; tris.push([m, [p, b, c]], [m, [p, c, q]]);
    }
  }
  const on = (q) => { for (const line of lines) for (let s = 0; s + 1 < line.length; s++) { const [ax, az] = line[s], [bx, bz] = line[s + 1], dx = bx - ax, dz = bz - az, l2 = dx * dx + dz * dz; if (l2 < 1e-14) continue; const t = clamp(((q[0] - ax) * dx + (q[2] - az) * dz) / l2); if (Math.hypot(q[0] - ax - dx * t, q[2] - az - dz * t) < EPS) return true; } return false; };
  // two corners on the path make a cut edge, when its middle is on the path too
  const up = tris.map((_, i) => i), find = (i) => { while (up[i] !== i) { up[i] = up[up[i]]; i = up[i]; } return i; }, edges = new Map(), flags = new Map(), onPath = (q) => { const k = keyOf(q[0], 0, q[2]); let f = flags.get(k); if (f === undefined) flags.set(k, (f = on(q))); return f; };
  tris.forEach(([, v], i) => { for (let k = 0; k < 3; k++) { const a = v[k], b = v[(k + 1) % 3]; if (onPath(a) && onPath(b) && on(mix(a, b, 0.5))) continue; const p = keyOf(a[0], a[1], a[2]), q = keyOf(b[0], b[1], b[2]), key = p < q ? p + '|' + q : q + '|' + p, o = edges.get(key); if (o === undefined) edges.set(key, i); else up[find(i)] = find(o); } });
  // front and back are two skins: they belong together when one lies over the other
  const groups = new Map(); tris.forEach((t, i) => { const r = find(i); let g = groups.get(r); if (!g) groups.set(r, (g = { tris: [], area: 0, big: null, most: 0 })); g.tris.push(t); const A = Math.abs(area(t[1])) / 2; g.area += A; if (A > g.most) { g.most = A; g.big = t[1]; } });
  let list = [...groups.values()].filter((g) => g.big).sort((a, b) => b.area - a.area); const loose0 = [...groups.values()].filter((g) => !g.big), inside = (x, z, g) => g.tris.some(([, v]) => { const A = area(v); if (Math.abs(A) < 1e-12) return false; const a = area([[x, 0, z], v[1], v[2]]) / A, b = area([v[0], [x, 0, z], v[2]]) / A; return a > 0 && b > 0 && a + b < 1; });
  const out = []; for (const g of list) { const x = (g.big[0][0] + g.big[1][0] + g.big[2][0]) / 3, z = (g.big[0][2] + g.big[1][2] + g.big[2][2]) / 3, h = out.find((o) => inside(x, z, o)); if (h) { h.tris.push(...g.tris); h.area = Math.max(h.area, g.area); } else out.push(g); } if (out.length && loose0.length) for (const g of loose0) out[0].tris.push(...g.tris);
  if (out.length < 2) return null; return out.map((g) => ({ area: g.area, sets: mats.map((mat, m) => { const p = [], t = []; for (const [k, v] of g.tris) if (k === m) for (const q of v) { p.push(q[0], q[1], q[2]); t.push(q[3], q[4]); } return { mat, p, t }; }).filter((s) => s.p.length) }));
}
export function meshOfSoup(s, name = 'sheet') { const g = new THREE.BufferGeometry(), n = new Float32Array(s.p.length); flatNormals(s.p, n); g.setAttribute('position', new THREE.Float32BufferAttribute(s.p, 3)); g.setAttribute('normal', new THREE.BufferAttribute(n, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(s.t, 2)); return mesh(g, s.mat, null, name); }

const slits = new WeakMap();
export const slitsOf = (node) => { let l = slits.get(node); if (!l) slits.set(node, (l = [])); return l; };
/** Adds a cut to a sheet. When something comes off, the sheet is replaced by its pieces (records), which keep its writing. Otherwise null and the slit stays. */
export function cutSheet(sys, rec, path) {
  const node = rec.node, all = slitsOf(node); all.push(path); const got = pieces(node, all); if (!got) return null; const total = got.reduce((s, g) => s + g.area, 0), ink = Ink.of(sys, node, false), v = rec.body.linvel(), out = [], b = boxOf(node), y0 = b.min.y, y1 = Math.max(b.max.y, y0 + 0.001), name = /piece|strip/.test(rec.hs.name ?? '') ? rec.hs.name : `piece of ${/card/.test(rec.hs.name ?? '') ? 'card' : 'paper'}`;
  const p = rec.p1.clone(), q = rec.q1.clone(), held = rec.held; for (const g of got) {
    if (g.area < 6e-6) continue; const box = new THREE.Box3(), pts = []; for (const s of g.sets) for (let i = 0; i < s.p.length; i += 3) box.expandByPoint(_a.set(s.p[i], s.p[i + 1], s.p[i + 2])); for (const s of g.sets) for (let i = 0; i < s.p.length; i += 9) for (const y of [y0, Math.min(y1, y0 + 0.002)]) pts.push(s.p[i], y, s.p[i + 2]);
    const c = box.getCenter(v3()), w = box.getSize(v3()), r = loose(sys, { name, mass: Math.max(0.0002, (rec.mass * g.area) / total), mat: rec.mat, meshes: g.sets.map((s) => meshOfSoup(s)), cols: [{ size: [Math.max(0.003, w.x - 0.002), 0.0012, Math.max(0.003, w.z - 0.002)], at: [c.x, y0 + 0.0008, c.z] }], pos: p, quat: q, hs: { behavior: ['use_target', 'use_paper'] } }); if (!r) continue; if (pts.length >= 24) try { reshape(sys, r, [{ hull: pts }]); } catch { /* the box is good enough */ }
    r.body.setLinvel(v, true); ink?.copyTo(Ink.of(sys, r.node)); slitsOf(r.node).push(...all); r.area = g.area; out.push(r);
  }
  ink?.dispose(); sys.physics.remove(node); out.sort((a, b2) => b2.area - a.area); if (held && out[0]) sys.grab.take(out[0].node); return out;
}

/** A strip or a square of paper made now: w along x, d along z, a net fine enough to bend. uv: [u, v] of a plain colour in the atlas of `mat`. curl: how far the free end stands up, metres. */
export function strip(w, d, mat, { uv = [0.5, 0.5], nx = 6, nz = 6, curl = 0, seed = 1, jag = 0 } = {}) {
  const p = [], t = [], r = rng(seed), J = Array.from({ length: (nz + 1) * 2 }, () => (r() - 0.5) * 2 * jag), at = (i, j) => { const u = i / nx, v = j / nz, x = (u - 0.5) * w + (i === 0 ? J[j] : i === nx ? J[nz + 1 + j] : 0); return [x, 0.0003 + curl * Math.max(0, v - 0.35) ** 2 / 0.4225, (v - 0.5) * d]; };
  for (let i = 0; i < nx; i++) for (let j = 0; j < nz; j++) { const a = at(i, j), b = at(i + 1, j), c = at(i + 1, j + 1), e = at(i, j + 1); for (const [o, tri] of [[0, [a, c, b]], [0, [a, e, c]], [-0.0001, [a, b, c]], [-0.0001, [a, c, e]]]) for (const v of tri) { p.push(v[0], v[1] + o, v[2]); t.push(uv[0] + (v[0] / w) * 0.012, uv[1] + (v[2] / d) * 0.012); } }
  return meshOfSoup({ p, t, mat }, 'strip');
}
/** Colour of a thing in its atlas: the mean uv of the biggest island, or of the ones `want` picks. */
export function meanUv(list, want = null) { let best = null; for (const e of list) if ((!want || want(e)) && (!best || e.tris.length > best.tris.length)) best = e; const T = best?.mesh.geometry.attributes.uv; if (!T) return { uv: [0.5, 0.5], mat: best?.mesh.material ?? null }; let u = 0, v = 0; for (const i of best.tris) { u += T.getX(i); v += T.getY(i); } const n = best.tris.length; return { uv: [u / n, v / n], mat: best.mesh.material }; }
