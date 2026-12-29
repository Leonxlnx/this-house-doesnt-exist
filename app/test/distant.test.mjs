// Everything solid that rests is drawn by a few batches (world/distant.js, distant_pack.js): nothing missing, nothing twice, and what somebody touches draws itself at once.
//   node app/test/distant.test.mjs        no card, no page: the real modules with a pretended card, the lists that would go to it are taken apart triangle by triangle
import * as THREE from 'three';
import { MeshoptSimplifier as M } from 'meshoptimizer/simplifier';
import { house, ROOM } from './crowd.kit.test.mjs';
import { join, nameOf, pack } from '../src/world/distant_pack.js';
import { createDistant, Stack } from '../src/world/distant.js';
import { proxyOf, followMesh } from '../src/render/shadows.js';

let bad = 0; const ok = (x, m) => { console.log(`${x ? 'ok  ' : 'FAIL'} ${m}`); if (!x) { bad++; process.exitCode = 1; } }; await M.ready;
// ================================================================ shapes
const att = (array, size, norm = false) => ({ array, size, norm });
/** A plate of n x n squares, 2 m wide, with a bump. */
function plate(n, bump = 0, wide = 2) {
  const P = [], N = [], U = [], L = [], I = [];
  for (let y = 0; y <= n; y++) for (let x = 0; x <= n; x++) { const a = x / n, b = y / n; P.push(a * wide, bump * Math.sin(a * 9) * Math.sin(b * 7), b * wide); N.push(0, 127, 0); U.push(a * wide, b * wide); L.push(Math.round(a * 65535), Math.round(b * 65535)); }
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const i = y * (n + 1) + x; I.push(i, i + n + 1, i + 1, i + 1, i + n + 1, i + n + 2); }
  return { pos: att(new Float32Array(P), 3), nor: att(new Int8Array(N), 3, true), uv: att(new Float32Array(U), 2), uv1: att(new Uint16Array(L), 2, true), index: new Uint16Array(I), count: P.length / 3 };
}
const area = (b, from, count) => { let A = 0; for (let i = from; i < from + count; i += 3) { const [p, q, r] = [0, 1, 2].map((k) => [0, 1, 2].map((c) => b.pos[b.index[i + k] * 3 + c])), u = q.map((v, k) => v - p[k]), w = r.map((v, k) => v - p[k]); A += Math.hypot(u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]) / 2; } return A; };
const m = [1 / 0.8, 0, 0.1, 0, -1 / 0.8, 1], p = (g, more = {}) => ({ g, m, scale: 1, texels: 256, least: 0.0022, whole: false, cell: 0, ...more });
// ================================================================ what was wrong in the pictures of 26 Dec 21:06
const shape = (P, N, I, U = P.length / 3) => ({ pos: att(new Float32Array(P), 3), nor: att(new Int8Array(N.map((v) => Math.round(v * 127))), 3, true), uv: att(new Float32Array((P.length / 3) * 2).map((_, i) => P[Math.floor(i / 2) * 3 + (i % 2)] * 4), 2), uv1: null, index: new Uint32Array(I), count: P.length / 3 });
/** Wall tiles 150 x 75 mm with a rounded edge of 5 mm: corners shared between face and edge, the light turns by 40 degrees at the rim. */
function tiles(nx, ny) {
  const P = [], N = [], I = [], W = 0.15, H = 0.075, e = 0.005, s = Math.sin(0.7), c = Math.cos(0.7);
  for (let y = 0; y < ny; y++) for (let x = 0; x < nx; x++) { const X = x * (W + 0.002), Y = y * (H + 0.002), b = P.length / 3; for (const [d, z, k] of [[e, 0.003, 0], [0, 0.0005, 1]]) for (const [u, v] of [[0, 0], [1, 0], [1, 1], [0, 1]]) { P.push(X + (u ? W - d : d), Y + (v ? H - d : d), z); const q = k ? s / Math.SQRT2 : 0; N.push((u ? 1 : -1) * q, (v ? 1 : -1) * q, k ? c : 1); } I.push(b, b + 1, b + 2, b, b + 2, b + 3); for (let k = 0; k < 4; k++) { const n = (k + 1) % 4; I.push(b + 4 + k, b + 4 + n, b + n, b + 4 + k, b + n, b + k); } }
  return shape(P, N, I);
}
/** Mean turn of the light, in degrees, on the faces of the tiles (the rim left out) for one size. The true light there points along z. */
function turned(b, from, count) { let A = 0, T = 0; for (let i = from; i < from + count; i += 3) { const v = [0, 1, 2].map((k) => b.index[i + k]), p = v.map((q) => [b.pos[q * 3], b.pos[q * 3 + 1]]), a = Math.abs((p[1][0] - p[0][0]) * (p[2][1] - p[0][1]) - (p[2][0] - p[0][0]) * (p[1][1] - p[0][1])) / 2; let m = [0, 0, 0]; for (const q of v) for (let c = 0; c < 3; c++) m[c] += b.nor[q * 4 + c]; const t = Math.acos(Math.min(m[2] / Math.hypot(...m), 1)) * 57.3; A += a; T += a * t; } return T / A; }
{
  const part = (g, more) => ({ g, m: [1, 0, 0, 0, 1, 0], scale: 1, texels: 256, least: 0.0014, whole: false, cell: 0, ...more }), [b] = pack(M, { light: false, steps: [1, 4, 14], shapes: [tiles(12, 12)], parts: [part(0, { gloss: true }), part(0, { gloss: false })] }), L = b.list.map((l) => l.cells[0].count.map((n, k) => +turned(b, l.cells[0].from[k], n).toFixed(1)));
  ok(L[0].every((t) => t < 6), `glossy tiles keep their light in every size: turned by ${L[0].join(' ')} degrees, ${b.list[0].cells[0].count.map((n) => n / 3).join(' ')} triangles from ${b.list[0].errs.map((e) => (e * 1000).toFixed(1)).join(' ')} mm a pixel (matt ones ${L[1].join(' ')})`);
  // a socket: 3 dark slots with rounded ends, 2 x 8 x 1 mm
  const P = [], N = [], I = []; for (let q = 0; q < 3; q++) { const o = P.length / 3, k = 16; for (const z of [0, 0.001]) for (let i = 0; i < k; i++) { const a = (i / k) * Math.PI * 2; P.push(q * 0.012 + Math.cos(a) * 0.001, Math.sin(a) * 0.001 + (Math.sin(a) > 0 ? 0.003 : -0.003), z); N.push(Math.cos(a), Math.sin(a), 0); } for (let i = 0; i < k; i++) { const n = (i + 1) % k; I.push(o + i, o + n, o + k + n, o + i, o + k + n, o + k + i); if (i > 1) I.push(o + k, o + k + i - 1, o + k + i); } }
  const face = (b, from, count) => { let A = 0; for (let i = from; i < from + count; i += 3) { const [p, q, r] = [0, 1, 2].map((k) => { const v = b.index[i + k] * 3; return [b.pos[v], b.pos[v + 1], b.pos[v + 2]]; }); if (Math.min(p[2], q[2], r[2]) > 0.0008) A += Math.abs((q[0] - p[0]) * (r[1] - p[1]) - (r[0] - p[0]) * (q[1] - p[1])) / 2; } return A; };
  const [d] = pack(M, { light: false, steps: [1, 4, 14], shapes: [shape(P, N, I)], parts: [part(0, { texels: 0 })] }), c = d.list[0].cells[0], F = c.count.map((n, k) => face(d, c.from[k], n) / (3 * 14.9e-6)); ok(F.every((f) => f > 0.6), `the slots of a socket stay in every size: ${F.map((f) => Math.round(f * 100)).join(' ')} percent, ${c.count.map((n) => n / 3).join(' ')} triangles`);
}
{
  // a cable: 1.2 m long, 6 mm thick, hanging in an arc
  const P = [], N = [], I = [], m = 80, k = 10, r = 0.003; for (let i = 0; i <= m; i++) { const t = i / m, x = t * 1.2, y = -0.5 * Math.sin(t * Math.PI); for (let q = 0; q < k; q++) { const a = (q / k) * Math.PI * 2; P.push(x, y + Math.cos(a) * r, Math.sin(a) * r); N.push(0, Math.cos(a), Math.sin(a)); } } for (let i = 0; i < m; i++) for (let q = 0; q < k; q++) { const a = i * k + q, b = i * k + ((q + 1) % k); I.push(a, b, b + k, a, b + k, a + k); }
  const [b] = pack(M, { light: false, steps: [1, 5, 18], shapes: [shape(P, N, I)], parts: [{ g: 0, m: [1, 0, 0, 0, 1, 0], scale: 1, texels: 256, least: 0.001, whole: false, cell: 0 }] }), c = b.list[0].cells[0], A = c.count.map((n, i) => area(b, c.from[i], n)), whole = A.map((a) => Math.round((a / (Math.PI * 2 * r * 1.62)) * 100)), sizes = b.list[0].errs.map((e) => +(e * 1000).toFixed(1));
  ok(whole.every((w, i) => w > 70 || sizes[i] > 12), `a cable stays a cable: ${whole.join(' ')} percent of its skin, ${c.count.map((n) => n / 3).join(' ')} triangles, from ${sizes.join(' ')} mm a pixel`);
}
{
  // 4000 chips of 17 mm, 300 cards of 700 mm, 400 blades of 300 x 5 mm
  const make = (n, w, h) => { const P = [], N = [], I = []; for (let i = 0; i < n; i++) { const b = P.length / 3, x = (i * 0.618034) % 1 * 4, y = (i * 0.754878) % 1 * 4; for (const [u, v] of [[0, 0], [1, 0], [1, 1], [0, 1]]) { P.push(x + u * w, y + v * h, 0); N.push(0, 0, 1); } I.push(b, b + 1, b + 2, b, b + 2, b + 3); } return shape(P, N, I); };
  const part = (g) => ({ g, m: [1, 0, 0, 0, 1, 0], scale: 1, texels: 0, least: 0.0014, whole: false, leaf: true, cell: 0 }), flat = (b, from, count) => area(b, from, count);
  const [b] = pack(M, { light: false, steps: [1, 4, 14], shapes: [make(4000, 0.012, 0.012), make(300, 0.5, 0.5), make(400, 0.3, 0.005)], parts: [part(0), part(1), part(2)] }), [chips, cards, blades] = b.list.map((l) => l.cells[0]), A = chips.count.map((n, k) => flat(b, chips.from[k], n)), A0 = 4000 * 0.012 ** 2;
  ok(chips.count.length >= 3 && A.every((a, i) => a > A0 * 0.8 && a < A0 * 1.2) && chips.count.every((n, i, l) => !i || n < l[i - 1] * 0.8), `chips get fewer and cover the same: ${chips.count.map((n) => n / 3).join(' ')} triangles, ${A.map((a) => Math.round((a / A0) * 100)).join(' ')} percent, from ${b.list[0].errs.map((e) => e * 1000).join(' ')} mm a pixel`);
  const B = blades.count.map((n, k) => flat(b, blades.from[k], n)), B0 = 400 * 0.3 * 0.005; ok(cards.count.length === 1, 'large cards stay whole');
  ok(blades.count.length >= 2 && blades.count.at(-1) <= blades.count[0] * 0.3 && B.every((a) => a > B0 * 0.8 && a < B0 * 1.2), `long blades get fewer and broader: ${blades.count.map((n) => n / 3).join(' ')} triangles, ${B.map((a) => Math.round((a / B0) * 100)).join(' ')} percent`);
}
{
  const [b] = pack(M, { light: true, steps: [1, 4, 14], shapes: [plate(60), plate(60, 0.05), plate(3), plate(60, 0.05, 9)], parts: [p(0), p(1), p(2), p(1, { scale: 2 }), p(1, { whole: true }), p(2, { texels: 0 }), p(3, { cell: 3 })] }), L = b.list, c0 = (l) => l.cells[0];
  ok(L.length === 7 && c0(L[0]).count[0] / 3 < 200, 'a flat plate gets simple'); ok(c0(L[4]).count[0] === 60 * 60 * 6 && c0(L[4]).count.length === 1, 'what is to stay whole does'); ok(Math.abs(L[0].size - 0.8 / 256) < 2e-5 && Math.abs(L[0].wide - 0.8) < 1e-3, 'the size of a point of its picture is right');
  ok(L[1].errs.every((e, i) => !i || e >= L[1].errs[i - 1]) && c0(L[1]).count.every((n, i, a) => !i || n < a[i - 1] * 0.8), `every coarser size is smaller: ${c0(L[1]).count.map((n) => n / 3).join(' ')} triangles, off by ${L[1].errs.map((e) => (e / 2.5 * 1000).toFixed(1)).join(' ')} mm`);
  ok([0, 2, 6].every((i) => L[i].errs.every((_, l) => { const A = L[i].cells.reduce((s, c) => s + area(b, c.from[l], c.count[l]), 0), want = i === 6 ? 81 : 4; return Math.abs(A / want - 1) < 0.02; })), 'no size and no piece loses anything of the surface');
  ok(L[6].cells.length > 4 && L[6].cells.length <= 48 && L[6].cells.some((c) => c.box[3] - c.box[0] < 5 && c.box[5] - c.box[2] < 5), `nine metres are ${L[6].cells.length} pieces`);
  ok(L.every((l, nr) => l.cells.every((c) => c.from.every((a, k) => { for (let i = a; i < a + c.count[k]; i++) if (b.member[b.index[i]] !== nr + 2) return false; return true; }))), 'every corner carries the number of its member');
  let good = true; for (const l of L.slice(0, 3)) for (const c of l.cells) for (let i = c.from[0]; i < c.from[0] + c.count[0]; i++) { const v = b.index[i], x = b.pos[v * 3], z = b.pos[v * 3 + 2]; if (Math.abs(b.uv[v * 2] - (x * 1.25 + 0.1)) > 1e-4 || Math.abs(b.uv[v * 2 + 1] - (1 - z * 1.25)) > 1e-4 || Math.abs(b.uv1[v * 2] - x / 2) > 1e-4 || b.nor[v * 4 + 1] !== 32767) good = false; } ok(good, 'picture, light map and direction as before');
  const many = pack(M, { light: false, shapes: [plate(100, 0.05)], parts: Array.from({ length: 40 }, () => p(0, { whole: true })) }); ok(many.length > 1 && many.reduce((s, x) => s + x.list.length, 0) === 40 && many.every((x) => x.member.length <= 320000 && x.uv1 === null), `more than one buffer holds goes into ${many.length}`);
}

{
  // what was kept (build/far/, the store of the browser) gives the same buffers as making it, and only for the same shape made the same way
  const leaves = () => { const P = [], N = [], I = []; for (let i = 0; i < 900; i++) { const b = P.length / 3, x = (i * 0.618034) % 1 * 4, y = (i * 0.754878) % 1 * 4; for (let k = 0; k < 6; k++) { P.push(x + Math.cos(k) * 0.012, y + Math.sin(k) * 0.012, k * 0.0004); N.push(0, 0, 1); } for (let k = 1; k < 5; k++) I.push(b, b + k, b + k + 1); } return shape(P, N, I); };
  const job = (steps, fine) => ({ light: false, steps, fine, shapes: [plate(60, 0.05), tiles(8, 8), leaves(), plate(3)], parts: [p(0, { cell: 1.5 }), p(1, { gloss: true }), p(2, { leaf: true }), p(3), p(0, { scale: 2 }), p(0, { whole: true })] }), sum = (l) => JSON.stringify(l.map((b) => [b.list, ...['pos', 'nor', 'uv', 'member', 'index'].map((k) => Buffer.from(b[k].buffer).toString('base64'))]));
  for (const [steps, fine] of [[[1, 5, 18], false], [[1, 4, 14, 45], true]]) {
    const kept = new Map(), again = new Map(), calls = { n: 0 }, spy = { getScale: M.getScale, generatePositionRemap: M.generatePositionRemap, simplifyWithAttributes: (...a) => { calls.n++; return M.simplifyWithAttributes(...a); } }, a = sum(pack(M, job(steps, fine), new Map(), kept)), small = new Map([...kept].map(([k, x]) => [k, { offs: x.offs, lists: x.lists.map((l) => l && Uint16Array.from(l)) }])), b = sum(pack(spy, job(steps, fine), small, again)), c = sum(pack(M, job(steps, fine)));
    ok(kept.size === 4 && a === c && a === b && again.size === 0 && calls.n === 0, `shapes that were kept come out the same without being made again (${fine ? 'near' : 'far'}: ${kept.size} kept, ${calls.n} made)`);
  }
  const g = plate(60, 0.05), o = { steps: [1, 5, 18] }, n = nameOf(g, p(0), o), moved = plate(60, 0.05); moved.pos.array[301] += 0.001; const turned = plate(60, 0.05); [turned.index[0], turned.index[1]] = [turned.index[1], turned.index[0]];
  ok(n === nameOf(plate(60, 0.05), p(0), o) && new Set([n, nameOf(moved, p(0), o), nameOf(turned, p(0), o), nameOf(plate(60, 0.05), p(0, { scale: 1.1 }), o), nameOf(plate(60, 0.05), p(0, { gloss: true }), o), nameOf(plate(60, 0.05), p(0), { steps: [1, 4, 14, 45], fine: true })]).size === 6 && nameOf(plate(3), p(0), o) === null, 'another shape, another size or another rule has another name');
}

// ================================================================ a card that only takes notes
const sent = [], gl = new Proxy({}, { get: (_, k) => (k === 'compressedTexSubImage3D' ? (...a) => sent.push(a) : k === 'getExtension' ? () => null : typeof k === 'string' && /^[A-Z_0-9]+$/.test(k) ? 1 : () => ({})) }), renderer = { getContext: () => gl, state: { bindTexture() {} } };
{
  const s = new Stack(renderer, true, 4, 4, 1024), mips = (w, h) => { const out = []; for (let i = 0; Math.max(w, h) >> i; i++) { const a = Math.max(1, w >> i), b = Math.max(1, h >> i), n = Math.ceil(a / 4) * Math.ceil(b / 4), d = new Uint8Array(n * 16); for (let k = 0; k < n; k++) d[k * 16] = k % 251; out.push({ data: d, width: a, height: b }); } return out; };
  sent.length = 0; const a = s.add('a', mips(1024, 256)), full = sent[0].at(-1), l3 = sent[3].at(-1); ok(a.layer === 1 && a.x === 1 && a.y === 0.25 && sent.length === 11 && full.length === 1048576 && l3.length === 16384, 'a narrow picture fills its layer in every size');
  ok([0, 5, 255].every((x) => [0, 63, 64, 200].every((y) => full[(y * 256 + x) * 16] === ((y % 64) * 256 + x) % 251)), 'laid under itself, block by block'); ok(s.add('b', mips(1536, 1024)) === null && s.room === 2 && s.add('a') === a, 'one that does not fit stays out');
}

// ---------------------------------------------------------------- several buffers put together are the same triangles as one
{
  const at = (g) => { const a = g.attributes, t = (k) => ({ array: a[k].array, size: a[k].itemSize, norm: false }); return { pos: t('position'), nor: t('normal'), uv: t('uv'), uv1: null, index: g.index.array.slice(), count: a.position.count }; }, shapes = [new THREE.SphereGeometry(0.3, 32, 24), new THREE.PlaneGeometry(6, 5, 30, 30), new THREE.TorusGeometry(0.4, 0.05, 12, 40)].map(at), parts = Array.from({ length: 9 }, (_, i) => ({ g: i % 3, m: [1 + (i >> 2), 0, 0, 0, 1, 0], scale: 1, texels: 0, least: 0.001, whole: false, leaf: false, gloss: false, cell: 2 })), job = { shapes, parts, light: false, steps: [1, 5, 18] };
  const whole = pack(M, job), many = pack(M, { ...job, most: 2200 }), one = join(many.map((b) => [b, 100])), tri = (bs, first) => { const o = new Map(); for (const b of bs) b.list.forEach((x, nr) => x.cells.forEach((c, k) => c.from.forEach((f, l) => { const t = []; for (let i = f; i < f + c.count[l]; i++) { const v = b.index[i]; if (Math.floor(b.member[v]) !== nr + 2) t.push('member'); t.push([b.pos[v * 3], b.pos[v * 3 + 1], b.pos[v * 3 + 2], b.nor[v * 4], b.uv[v * 2]].map((q) => q.toFixed(4)).join()); } o.set(`${x.part - first}|${k}|${l}`, t.join(' ')); }))); return o; };
  const a = tri(whole, 0), b = tri([one], 100); ok(whole.length === 1 && many.length > 2 && one.list.length === 9 && a.size === b.size && a.size > 20 && [...a].every(([k, v]) => b.get(k) === v && !v.includes('member')), `${many.length} buffers put together: every piece in every size is the same`);
}

// ================================================================ the house
globalThis.location ??= { href: 'http://house/' };
globalThis.Worker = class { postMessage({ id, job }) { setTimeout(() => { let out; try { out = job.kind === 'join' ? join(job.list) : pack(M, job); } catch (e) { this.onmessage({ data: { id, error: e.message } }); return; } this.onmessage({ data: { id, out } }); }, 0); } };
/** A long floor in one piece, a wall with boards, leaves. */
const more = ({ flat }, g, i) => { const X = i * (ROOM.w + ROOM.gap), put = (name, geo, at, mat) => { const o = new THREE.Mesh(geo, flat[mat]); o.name = name; o.position.set(...at); o.userData = { fromFile: true }; g.add(o); }; put(`long${i}`, new THREE.PlaneGeometry(5.8, 4.8, 40, 40).rotateX(-Math.PI / 2), [X + 3, 0.004, 0], 'oak'); put(`ball${i}`, new THREE.SphereGeometry(0.3, 64, 48), [X + 2.2, 0.3, 1.4], 'paint_3'); for (let k = 0; k < 5; k++) put(`skirt${i}_${k}`, new THREE.BoxGeometry(1, 0.1, 0.02), [X + 0.6 + k, 0.05, -2.46], k % 2 ? 'wall' : 'paint_7'); };
async function make(params) {
  const h = await house({ rooms: 2, params, more, extra: 60 }); h.sys.renderer = renderer; h.W.work = { idle: async (g) => { let r; do r = g.next(); while (!r.done); return r.value; } }; h.load('r0'); h.load('r1'); h.late();
  const D = createDistant(h.sys, h.W, { one: async () => {} }); h.W.distant = D; h.visibility = h.W.visibility; h.W.visibility.link({ distant: D }); const late = h.late; h.late = () => { D.update(); late(); }; await D.start(); return h;
}
const EYES = [[[3, 1.6, 2], [3, 1.2, -2]], [[1, 1.6, 1], [5.5, 1, -2]], [[5.4, 1.5, 0], [0.5, 1, -2.4]], [[3, 1.6, 2], [9, 1.5, 1.05]], [[4.4, 0.9, 0.6], [3, 0.74, 0.4]], [[11, 1.6, 1.6], [2, 0.6, 1.05]]];
/** Who draws what: takes the lists of every batch apart. Returns what is wrong. */
function look(h) {
  const wrong = [], V = h.W.visibility, by = new Map(), S = { calls: 0, runs: 0, tris: 0, self: 0, n: [0, 0, 0] };
  for (const o of h.W.distant.batches) {
    if (o.culled) continue; o.onBeforeRender(); if (o._multiDrawCount) S.calls++; const ix = o.geometry.index.array, mem = o.geometry.attributes.hsMember.array, drawn = new Map();
    for (let i = 0; i < o._multiDrawCount; i++) { S.runs++; const a = o._multiDrawStarts[i] / o.bytes, n = o._multiDrawCounts[i]; S.tris += n / 3; for (let k = a; k < a + n; k += 3) { const f = mem[ix[k]] - 2; let s = drawn.get(f); if (!s) drawn.set(f, (s = new Map())); s.set(k, (s.get(k) ?? 0) + 1); } }
    for (const f of o.things) {
      const r = f.r, s = drawn.get(f.nr), mine = f.on && r.far === o.tier && !r.culled; if (!mine) { if (s && (!f.on || !r.culled)) wrong.push(`${r.mesh.name}: drawn by ${o.name} although it is ${r.far} there`); continue; } by.set(r, (by.get(r) ?? 0) + 1);
      f.cells.forEach((c, k) => { if (f.seen && !f.seen[k]) return; for (let t = c.from[f.level]; t < c.from[f.level] + c.count[f.level]; t += 3) if (s?.get(t) !== 1) { wrong.push(`${r.mesh.name}: a triangle ${s?.get(t) ?? 0} times`); return; } });
      if (s) for (const t of s.keys()) if (!f.cells.some((c) => t >= c.from[f.level] && t < c.from[f.level] + c.count[f.level])) { wrong.push(`${r.mesh.name}: another size of it too`); break; }
    }
  }
  for (const r of h.W.records.all()) { if (r.culled || !r.shown) continue; S.n[+r.far]++; if ((by.get(r) ?? 0) !== (r.far ? 1 : 0)) wrong.push(`${r.mesh.name}: far ${r.far}, drawn ${by.get(r) ?? 0} times`); }
  return { wrong, S };
}
/** Who throws the shadow of what, seen from the sun? Everything that throws one does it once; only a loose thing without a flock may do it twice. */
const SUN = new THREE.OrthographicCamera(-20, 20, 20, -20, 0, 60); SUN.position.set(6, 30, 4); SUN.lookAt(6, 0, 0); SUN.updateMatrixWorld(true); SUN.matrixWorldInverse.copy(SUN.matrixWorld).invert();
const MAP = { getRenderTarget: () => ({ width: 8192 }) };
function sun(h) {
  const by = new Map(), add = (r, who) => by.set(r, [...(by.get(r) ?? []), who]), S = { sheets: 0, batches: 0, self: 0, tris: 0 };
  const members = (o) => { const ix = o.geometry.index.array, mem = o.geometry.attributes.hsMember?.array, ids = o._indirectTexture.image.data, out = new Map(); for (let i = 0; i < o._multiDrawCount; i++) { const n = o._multiDrawCounts[i], a = o._multiDrawStarts[i] / ix.BYTES_PER_ELEMENT; S.tris += n / 3; for (let k = a; k < a + n; k += 3) { const m = mem && mem[ix[k]] > 1.5 ? mem[ix[k]] - 2 : ids[i]; out.set(m, (out.get(m) ?? 0) + 1); } } return out; };
  for (const o of h.W.distant.batches) { if (!o.castShadow) continue; o.onBeforeRender(MAP, null, SUN); if (o._multiDrawCount) S.sheets++; for (const [m, n] of members(o)) { const f = o.things[m]; if (!f.cells.some((_, k) => k >= 0) || !f.errs.some((_, l) => f.cells.reduce((q, c) => q + c.count[l] / 3, 0) === n)) add(f.r, 'a part'); add(f.r, o.name); } }
  for (const b of h.W.batches.batches) { if (!b.castShadow || b.clear) continue; b.onBeforeRender(MAP, null, SUN); if (b._multiDrawCount) S.batches++; for (const m of members(b).keys()) add(b.recs[m], b.name); }
  const wrong = []; for (const r of h.W.records.all()) { if (!r.shown || !r.mesh.visible) { if (by.has(r)) wrong.push(`${r.mesh.name}: hidden, but ${by.get(r)}`); continue; } if (r.material.transparent) continue; if (!r.batched && r.mesh.castShadow) { add(r, 'itself'); S.self++; } const n = by.get(r)?.length ?? 0, throws = r.mesh.castShadow || r.fars?.dark; if (n !== (throws ? 1 : 0) && !(n === 2 && r.kind === 'prop' && !r.batched)) wrong.push(`${r.mesh.name}: ${n} shadows (${by.get(r)})`); }
  return { wrong, S };
}
// ---- the work on the page's thread, picture by picture (own turn): the same batches as in one go
{
  const g = await house({ rooms: 2, params: '', more, extra: 60 }); g.sys.renderer = renderer; g.sys.loop = { frames: 100, ms: 20 }; let asked = 0; g.W.work = { idle: async (x) => { asked++; let r; do r = x.next(); while (!r.done); return r.value; } }; g.load('r0'); g.load('r1'); g.late();
  const E = createDistant(g.sys, g.W, { one: async () => {} }); g.W.distant = E; g.visibility = g.W.visibility; g.W.visibility.link({ distant: E }); g.look(...[[3, 1.6, 2], [3, 1.2, -2]]); const go = E.start(); let done = false, n = 0; go.then(() => { done = true; }); while (!done && n++ < 4000) { E.update(); await new Promise((f) => setTimeout(f, 2)); }
  const st = E.stats(); ok(done && st.far > 0 && asked === 0 && st.farPortions[0] > 0 && st.farMs.page > 0, `in portions of their own: ${st.far} far batches with ${st.farThings} things, ${st.farPortions[0]} portions, the longest ${st.farPortions[1]} ms`); g.late(); const w = look(g).wrong; ok(!w.length, `nothing missing, nothing twice ${w[0] ?? ''}`);
}
const h = await make(''), D = h.W.distant; ok(D.stats().far > 0, `far tier: ${D.stats().far} batches with ${D.stats().farThings} things`);
for (let i = 0; i < 40 && !(D.stats().near && [...D.around.values()].every((a) => a.done)); i++) { h.look(...EYES[0]); h.late(); await new Promise((f) => setTimeout(f, 120)); }
ok(D.stats().near > 0, `near tier: ${D.stats().near} batches with ${D.stats().nearThings} things in ${D.stats().nearRooms}`);
let wrong = [], sum = [0, 0, 0], tris = 0, calls = 0; for (const e of EYES) { h.look(...e); h.late(); const q = look(h); wrong.push(...q.wrong); q.S.n.forEach((n, i) => { sum[i] += n; }); tris += q.S.tris; calls += q.S.calls; }
ok(!wrong.length, `${EYES.length} views: nothing missing, nothing twice ${wrong.slice(0, 4).join(' | ')}`); ok(sum[2] > sum[0], `by itself ${sum[0]}, far ${sum[1]}, near ${sum[2]}; ${calls} calls, ${Math.round(tris)} triangles`);
{ h.look(...EYES[4]); h.late(); const f = ((x) => x.near ?? x.far)([...h.W.records.all()].find((r) => r.mesh.name === 'ball0').fars), a = f.level; h.look([5.8, 1.6, -2.2], [2.2, 0.3, 1.4]); h.late(); ok(f.errs.length > 1 && f.level > 0 && f.level >= a, `a ball of ${f.cells[0].count.map((n) => n / 3).join(', ')} triangles gets simpler with the distance (${a} -> ${f.level})`);
  const F = [...h.W.records.all()].find((r) => r.mesh.name === 'long0').fars.near, inView = EYES.slice(0, 5).map((e) => { h.look(...e); h.late(); return [...F.seen].filter(Boolean).length; }); ok(F.cells.length > 3 && Math.min(...inView) < F.cells.length, `the floor lies in ${F.cells.length} pieces, in view ${inView.join(' ')}`); }
// ---- shadows: from the far batches and nobody else
{
  const settle = async () => { await new Promise((f) => setTimeout(f, 800)); for (let i = 0; i < 3; i++) h.late(); }; await settle(); D.cast(false); await settle(); const a = sun(h); D.cast(true); await settle(); const b = sun(h);
  ok(!a.wrong.length, `without: every shadow once ${a.wrong.slice(0, 3).join(' | ')}`); ok(!b.wrong.length, `with them: every shadow once ${b.wrong.slice(0, 3).join(' | ')}`); ok(b.S.sheets > 0 && b.S.batches + b.S.self < (a.S.batches + a.S.self) / 2, `a map of the sun: ${a.S.batches + a.S.self} draws and ${Math.round(a.S.tris)} triangles (batches) -> ${b.S.sheets} + ${b.S.batches + b.S.self} and ${Math.round(b.S.tris)}`);
  const R = [...h.W.records.all()], p = R.find((x) => x.mesh.name === 'r0_plate5'), q = R.find((x) => x.mesh.name === 'skirt0_2'), had = [!!p.fars?.cast, !!q.fars?.cast]; p.mesh.position.y += 0.2; q.mesh.visible = false; h.late(); const c = sun(h).wrong; ok(!c.length && had[0] && had[1] && !p.fars.cast, `a plate that is lifted has its shadow at once, a hidden board none ${c.slice(0, 3).join(' | ')}`);
  p.mesh.position.y -= 0.2; q.mesh.visible = true; for (let i = 0; i < 3; i++) h.late(); await new Promise((f) => setTimeout(f, 2600)); for (let i = 0; i < 6; i++) h.late(); await settle(); const d = sun(h).wrong; ok(!d.length && p.fars.cast && q.fars.cast, `and back ${d.slice(0, 3).join(' | ')}`);
}
// ---- somebody takes a thing, hides one, breaks one
{
  h.look(...EYES[0]); h.late(); const R = [...h.W.records.all()], r = R.find((x) => x.mesh.name === 'r0_plate5'), was = r.far; r.mesh.position.y += 0.2; h.late(); ok(was > 0 && r.far === 0 && !look(h).wrong.length, 'a plate that is lifted draws itself in the same picture');
  const q = R.find((x) => x.mesh.name === 'skirt0_2'); q.mesh.visible = false; for (let i = 0; i < 5; i++) h.late(); const w = look(h).wrong; ok(!w.length && q.far === 0, `a hidden board is gone ${w[0] ?? ''}`); q.mesh.visible = true;
  const b = R.find((x) => x.mesh.name === 'ball0'); b.mesh.geometry = new THREE.SphereGeometry(0.2, 12, 8); for (let i = 0; i < 9; i++) h.late(); ok(b.far === 0 && b.fars === null, 'a thing with another shape never comes back with the old one');
  await new Promise((f) => setTimeout(f, 2600)); for (let i = 0; i < 6; i++) h.late(); ok(r.far > 0 && q.far > 0 && !look(h).wrong.length, 'they come back when they rest');
}
// ---- a thing comes into another light and back again, over and over: its old place, no new batches
{
  h.look(...EYES[0]); h.late(); const r = [...h.W.records.all()].find((x) => x.mesh.name === 'r0_plate7' && x.fars) ?? [...h.W.records.all()].find((x) => x.kind === 'prop' && x.fars?.far && x.fars.near && x.far), s = r.fars, f = [s.far, s.near], own = r.material, other = own.clone(), many = D.batches.length; other.userData = { ...own.userData, hs: { ...own.userData.hs, light: { ...(own.userData.hs.light ?? {}), key: 'somewhere else' }, mode: 'probe' } };
  let fine = true; for (let i = 0; i < 3; i++) { for (const m of [other, own]) { r.material = r.mesh.material = m; D.leave(r); if (r.far !== 0) fine = false; await new Promise((ok) => setTimeout(ok, 1600)); D.update(); if (m === other ? r.fars.far || r.fars.near : r.fars.far !== f[0] || r.fars.near !== f[1]) fine = false; } }
  for (let i = 0; i < 3; i++) h.late(); ok(fine && r.far > 0 && r.fars === s && !s.past.length && D.batches.length === many && !look(h).wrong.length, `another light and back three times: the same places, ${D.batches.length - many} new batches`);
}
// ---- a batch of stains is drawn by a stand-in that is made once and keeps the numbers of that moment: it has to draw in every later picture too
{
  const o = D.batches.find((b) => b.things.length > 3), P = proxyOf(o, o.material, true), old = { print: o.print, stamp: o.stamp, shown: o.things.map((f) => f.shown) }, n = []; o.print = P.print = true;
  for (let i = 1; i <= 3; i++) { o.stamp = 1000 + i; for (const f of o.things) f.shown = f === o.things[0] ? 0 : o.stamp; followMesh(P, o, true); P.onBeforeRender(); n.push(P._multiDrawCounts.subarray(0, P._multiDrawCount).reduce((a, x) => a + x, 0)); }
  const all = o.things.reduce((a, f, i) => a + (i && f.on ? f.cells.reduce((b, c) => b + c.count[0], 0) : 0), 0); o.print = old.print; o.stamp = old.stamp; o.things.forEach((f, i) => { f.shown = old.shown[i]; });
  ok(all > 0 && n.every((x) => x === all), `stains in every picture, not in the first alone: ${n.join(' ')} of ${all} corners`);
}
// ---- a room goes, and the other rooms with it
{ const n = D.batches.length; h.unload('r1'); h.late(); ok(D.batches.length < n && !D.batches.some((o) => o.userData.room === 'r1') && !look(h).wrong.length, 'a room takes its batches along'); const w = sun(h).wrong; ok(!w.length, `and their shadows ${w.slice(0, 3).join(' | ')}`); }
ok(!h.problems.length, `no complaints ${h.problems.slice(0, 3).join(' | ')}`);
console.log(bad ? `${bad} wrong` : 'all right', JSON.stringify(D.stats())); process.exit(process.exitCode ?? 0);
