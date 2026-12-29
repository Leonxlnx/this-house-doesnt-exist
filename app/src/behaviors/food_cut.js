// Cuts a loose thing in two with a plane: bread, apples, cheese, carrots. The mesh is really divided at the place of the knife, both halves are
// closed with the inside of the food, get their share of the mass and fall as they stand. No default export: the registry skips this file.
//
// "cut" in the hs of the prop (all optional, "cut": {} is enough):
//   axis     "x" | "y" | "z" (Blender axis of a loaf, a carrot): slices are cut across it. Without it the longest side counts, round things are cut where one stands
//   inside   material name of the cut face, or a table {"<material of the skin>": "<material of the inside>"} when the thing has several closed meshes (flesh and stone)
//   section  "unit": the picture of the inside covers the cut face once, its top edge up, so a slice from the end of a lemon has its rind, too (default). A face that was cut
//            before in another direction shows its part of the picture. "metres": UV in metres
//   how      "bread" | "crisp" | "firm" | "juicy" | "soft" (how the knife goes through, see cutter.js), otherwise by the name of the thing
//   slice    hs that thin pieces get in addition, e.g. {"name": "slice of bread", "behavior": ["cuttable", "toastable"], "states": [...]}
//   min      thinnest slice in metres (0.003)
import * as THREE from 'three';

const S = 8, EPS = 1e-9;                                      // numbers per corner: position 3, normal 3, uv 2
/** Thinner than this (metres) and it is a slice, not a piece. */
const THIN = 0.03;
/** So many pieces may lie around in the house. */
const MOST = 90;
/** Inside of a food whose asset names no material, by its name: sRGB colour, roughness. */
const FLESH = [
  [/bread|loaf|baguette|bun|roll|toast|sourdough/, '#e3cda4', 0.9], [/apple|pear/, '#eee3bd', 0.42], [/banana/, '#efe2b4', 0.5], [/lemon|lime/, '#e6d983', 0.3], [/orange|clementine|mandarin/, '#e79a3c', 0.3], [/avocado/, '#cfd287', 0.45], [/tomato/, '#cf5a41', 0.28],
  [/onion|garlic/, '#ece6da', 0.35], [/potato/, '#ead9a4', 0.45], [/carrot/, '#e08a3a', 0.4], [/pepper/, '#d9c48f', 0.4], [/cucumber|zucchini/, '#d5dfae', 0.35], [/broccoli/, '#a9bd7c', 0.6], [/lettuce|cabbage/, '#dfe6b8', 0.5], [/cheddar|cheese/, '#e8b45a', 0.45], [/butter/, '#f0dc94', 0.4],
  [/cake|muffin/, '#d9b77e', 0.9], [/ham|meat|sausage|salami/, '#c9857a', 0.4], [/melon/, '#dd6a58', 0.35],
];
const flesh = new Map(), counts = new WeakMap();
/** A plain material with the right name: the world takes its own one when it knows that name, otherwise this colour. */
export function fleshOf(name, label = '') {
  const row = FLESH.find(([re]) => re.test(`${label} ${name ?? ''}`.toLowerCase())) ?? [null, '#e6d3a8', 0.5], key = name ?? row[1]; let m = flesh.get(key);
  if (!m) { m = new THREE.MeshStandardMaterial({ color: row[1], roughness: row[2] }); m.name = name ?? `cut_${row[1].slice(1)}`; flesh.set(key, m); } return m;
}
const nameOf = (mesh) => { const m = Array.isArray(mesh.material) ? mesh.material[0] : mesh.material; return m?.userData?.hs?.name ?? m?.name ?? ''; };

// ------------------------------------------------------------------ the knife through the triangles

/** Triangles of a mesh in the frame `inv`: 8 numbers per corner. */
function gather(mesh, inv) {
  const g = mesh.geometry, P = g.attributes.position, N = g.attributes.normal, U = g.attributes.uv, ix = g.index, n = (ix ? ix.count : P.count) - ((ix ? ix.count : P.count) % 3), m = new THREE.Matrix4().multiplyMatrices(inv, mesh.matrixWorld), nm = new THREE.Matrix3().getNormalMatrix(m), v = new THREE.Vector3(), t = new Float64Array(n * S), flip = m.determinant() < 0;
  for (let i = 0, k = 0; i < n; i++) {
    const j = flip ? i - (i % 3) + (2 - (i % 3)) : i, a = ix ? ix.getX(j) : j; v.fromBufferAttribute(P, a).applyMatrix4(m); t[k++] = v.x; t[k++] = v.y; t[k++] = v.z;
    if (N) v.fromBufferAttribute(N, a).applyMatrix3(nm).normalize(); else v.set(0, 1, 0); t[k++] = v.x; t[k++] = v.y; t[k++] = v.z; t[k++] = U ? U.getX(a) : 0; t[k++] = U ? U.getY(a) : 0;
  }
  return t;
}
const volume = (t) => { let s = 0; for (let i = 0; i < t.length; i += 24) s += (t[i] * (t[i + 9] * t[i + 18] - t[i + 10] * t[i + 17]) - t[i + 1] * (t[i + 8] * t[i + 18] - t[i + 10] * t[i + 16]) + t[i + 2] * (t[i + 8] * t[i + 17] - t[i + 9] * t[i + 16])) / 6; return s; };
const before = (t, a, b) => (t[a] !== t[b] ? t[a] < t[b] : t[a + 1] !== t[b + 1] ? t[a + 1] < t[b + 1] : t[a + 2] < t[b + 2]);

/** Divides triangles at n.p = d. low: n.p < d. The cut points of two neighbours are computed in the same order, so they are equal to the last bit. */
function* divide(t, n, d) {
  const low = [], high = [], seg = [], D = [0, 0, 0];
  for (let i = 0, c = 0; i < t.length; i += 24) {
    if (++c > 1500) { c = 0; yield; } let under = 0; for (let k = 0; k < 3; k++) { const a = i + k * S; D[k] = t[a] * n.x + t[a + 1] * n.y + t[a + 2] * n.z - d; if (D[k] < 0) under++; }
    if (under === 3 || under === 0) { const o = under ? low : high; for (let k = 0; k < 24; k++) o.push(t[i + k]); continue; }
    const A = [], B = []; let enter = null, exit = null;
    for (let k = 0; k < 3; k++) {
      const l = (k + 1) % 3, a = i + k * S, b = i + l * S; (D[k] < 0 ? A : B).push(Array.from(t.subarray(a, a + S))); if (D[k] < 0 === D[l] < 0) continue;
      const s = before(t, b, a), p = s ? b : a, q = s ? a : b, dp = s ? D[l] : D[k], dq = s ? D[k] : D[l], f = dp / (dp - dq), v = new Array(S); for (let j = 0; j < S; j++) v[j] = t[p + j] + (t[q + j] - t[p + j]) * f;
      A.push(v); B.push(v); if (D[k] < 0) exit = v; else enter = v;
    }
    for (const [poly, o] of [[A, low], [B, high]]) for (let k = 1; k + 1 < poly.length; k++) o.push(...poly[0], ...poly[k], ...poly[k + 1]);
    if (enter && exit) seg.push([enter, exit]);
  }
  return { low, high, seg };
}

const far = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
/** Joins the pieces of the cut line, end to end: closed rings, and what stays open. */
function chains(seg) {
  const key = (v) => `${v[0]},${v[1]},${v[2]}`, from = new Map(), into = new Set(), done = [], open = []; for (const s of seg) { const k = key(s[0]), e = key(s[1]); if (k === e) continue; into.add(e); const l = from.get(k); if (l) l.push(s); else from.set(k, [s]); }
  const walk = (k0, list) => { while (list.length) { const ring = []; let s = list.pop(); for (;;) { ring.push(s[0]); const k = key(s[1]); if (k === k0) { done.push(ring); break; } const next = from.get(k); if (!next?.length) { ring.push(s[1]); open.push(ring); break; } s = next.pop(); } } };
  for (const [k, l] of from) if (!into.has(k)) walk(k, l); for (const [k, l] of from) walk(k, l); return { done, open };                                    // loose ends first, or a line would be torn in its middle
}
/** Closes open lines: at the next one that touches, along a neighbour that touches (lend: the skin of the stone), then over small holes in the skin (tol). */
function close(open, tol, lend = []) {
  const done = []; while (open.length) {
    let c = open.pop(); for (let turn = 0; turn < 400; turn++) {
      const e = c[c.length - 1], end = far(e, c[0]); let best = -1, gap = tol; for (let i = 0; i < open.length; i++) { const g = far(e, open[i][0]); if (g < gap) { gap = g; best = i; } } if (c.length > 2 && end < 1e-6) { done.push(c); break; }
      if (gap > 1e-6) { const l = lend.findIndex((x) => far(e, x[0]) < 1e-6); if (l >= 0) { c = c.concat(lend.splice(l, 1)[0].slice(1)); continue; } } if (c.length > 2 && end <= gap) { done.push(c); break; } if (best < 0) break; const o = open.splice(best, 1)[0]; c = c.concat(gap < EPS ? o.slice(1) : o);
    }
  } return done;
}
const tidy = (rings) => { for (const r of rings) while (r.length > 2 && far(r[0], r[r.length - 1]) < EPS) r.pop(); return rings.filter((r) => r.length > 2); };
/** Centre of area of a ring. */
const heart = (p) => { let x = 0, y = 0, A = 0; for (let i = 0, j = p.length - 1; i < p.length; j = i++) { const w = p[j].x * p[i].y - p[i].x * p[j].y; A += w; x += (p[j].x + p[i].x) * w; y += (p[j].y + p[i].y) * w; } return Math.abs(A) < 1e-14 ? p[0] : new THREE.Vector2(x / (3 * A), y / (3 * A)); };
const isIn = (p, poly) => { let c = false; for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) { const a = poly[i], b = poly[j]; if (a.y > p.y !== b.y > p.y && p.x < ((b.x - a.x) * (p.y - a.y)) / (b.y - a.y) + a.x) c = !c; } return c; };
/** Outline around points (Vector2 with .v = corner): for skins that are not closed. */
function outline(pts) {
  const p = [...pts].sort((a, b) => a.x - b.x || a.y - b.y), side = (l) => { const h = []; for (const q of l) { while (h.length > 1 && (h[h.length - 1].x - h[h.length - 2].x) * (q.y - h[h.length - 2].y) - (h[h.length - 1].y - h[h.length - 2].y) * (q.x - h[h.length - 2].x) <= 0) h.pop(); h.push(q); } h.pop(); return h; };
  return p.length < 3 ? [] : [...side(p), ...side(p.reverse())];
}

/**
 * Divides meshes at the plane n.p = d (frame `inv`). A generator, it may be run in slices. Returns null when the plane misses, else
 * {low, high}: {parts: [{geometry, material, inside, body}], center, volume, min, max}; the geometries are relative to `center`, low is where n.p < d.
 * frame {c, h}: middle and half size of the uncut thing, for the picture of the inside. material(mesh, main): what closes the cut of a mesh.
 */
export function* cutSteps(meshes, inv, n, d, { frame = null, section = 'unit', material = null } = {}) {
  const list = []; for (const mesh of meshes) { const t = gather(mesh, inv); if (t.length) list.push({ mesh, t }); yield; } if (!list.length) return null;
  // a body: one closed skin. A piece knows which of its meshes are skin and cut face of the same body, a whole thing has one body per mesh
  const by = new Map(); list.forEach((m, i) => { const id = m.mesh.userData.body ?? `m${i}`; let b = by.get(id); if (!b) by.set(id, (b = { id, list: [], vol: 0, alone: m.mesh.userData.body === undefined })); b.list.push(m); b.vol += volume(m.t); });
  const bodies = [...by.values()], main = bodies.reduce((a, b) => (Math.abs(b.vol) > Math.abs(a.vol) ? b : a)), box = new THREE.Box3(), v = new THREE.Vector3(); for (const { t } of list) for (let i = 0; i < t.length; i += S) box.expandByPoint(v.set(t[i], t[i + 1], t[i + 2]));
  // a corner exactly on the plane would belong to both halves: the knife gives way by a thousandth of a millimetre
  for (let k = 0; k < 6; k++) { let on = false; for (const { t } of list) for (let i = 0; i < t.length && !on; i += S) on = Math.abs(t[i] * n.x + t[i + 1] * n.y + t[i + 2] * n.z - d) < 1e-8; if (!on) break; d += 1.3e-6 * (k + 1); } yield;
  const low = [], high = [], size = box.getSize(new THREE.Vector3()).length(); for (const m of list) { Object.assign(m, yield* divide(m.t, n, d)); yield; }
  if (!main.list.some((m) => m.low.length) || !main.list.some((m) => m.high.length)) return null; for (const b of bodies) b.seg = b.list.flatMap((m) => m.seg);

  // the plane of the cut: up is as the thing stood when it was modelled, so the crust of a loaf is on top of its picture
  const up = new THREE.Vector3(0, 1, 0); if (Math.abs(n.y) > 0.8) up.set(0, 0, -1); up.addScaledVector(n, -up.dot(n)).normalize(); const right = new THREE.Vector3().crossVectors(up, n).normalize(), flat = (a) => { const p = new THREE.Vector2(a[0] * right.x + a[1] * right.y + a[2] * right.z, a[0] * up.x + a[1] * up.y + a[2] * up.z); p.v = a; return p; };
  const c = frame?.c ?? box.getCenter(new THREE.Vector3()), h = frame?.h ?? box.getSize(new THREE.Vector3()).multiplyScalar(0.5), reach = (a) => Math.max(Math.abs(a.x) * h.x + Math.abs(a.y) * h.y + Math.abs(a.z) * h.z, 1e-4), off = (d - c.dot(n)) / reach(n), egg = Math.sqrt(Math.max(1 - off * off, 0.12));
  const tol = Math.min(0.004, size * 0.05); for (const b of bodies) Object.assign(b, chains(b.seg)); if (main.open.length) for (const b of bodies) if (b !== main && b.alone && main.alone && b.open.length) main.open.push(...b.open.splice(0));        // one skin in two colours
  for (const m of bodies) {
    m.outer = []; if (!m.seg.length) continue; const lend = m.open.length ? bodies.filter((b) => b !== m && b.seg.length).flatMap((b) => chains(b.list.filter((x) => !x.mesh.userData.inside).flatMap((x) => x.seg)).open.map((c) => c.reverse())) : [], closed = tidy([...m.done, ...close(m.open, tol, lend)]);
    const all = closed.map((r) => { const pts = r.map(flat); return { pts, area: THREE.ShapeUtils.area(pts), holes: [] }; }).filter((r) => Math.abs(r.area) > 1e-9);
    if (m === main && closed.reduce((c, r) => c + r.length, 0) < m.seg.length * 0.6) { const o = outline(m.seg.map((s) => flat(s[0]))), a = o.length > 2 ? Math.abs(THREE.ShapeUtils.area(o)) : 0; if (a > 1e-9) { all.length = 0; all.push({ pts: o, area: a, holes: [] }); } }        // most of the line is open: the skin has big holes
    if (!all.length) continue; const sign = Math.sign(all.reduce((a, b) => (Math.abs(b.area) > Math.abs(a.area) ? b : a)).area); m.outer = all.filter((r) => r.area * sign > 0);
    for (const x of all) if (x.area * sign < 0) { let best = null; for (const o of m.outer) if (Math.abs(o.area) > Math.abs(x.area) && isIn(x.pts[0], o.pts) && (!best || Math.abs(o.area) < Math.abs(best.area))) best = o; best?.holes.push(x.pts); }
  }
  // the stone of an avocado: the flesh leaves it out, otherwise two faces lie in one plane
  for (const m of bodies) if (m !== main) for (const r of m.outer) { const h = heart(r.pts), o = main.outer.find((x) => isIn(h, x.pts) && !x.holes.some((q) => isIn(h, q))); o?.holes.push(r.pts); }
  yield;
  for (const m of bodies) {
    // the place of the picture: around the whole outline, or, when an older cut takes a part of it away, around the outline an egg of this size has here
    let cu = c.dot(right), cw = c.dot(up), hu = reach(right) * egg, hw = reach(up) * egg; if (m.outer.length && !m.list.some((x) => x.mesh.userData.inside && x.seg.length)) { let a = Infinity, b = -Infinity, e = Infinity, g = -Infinity; for (const r of m.outer) for (const p of r.pts) { a = Math.min(a, p.x); b = Math.max(b, p.x); e = Math.min(e, p.y); g = Math.max(g, p.y); } cu = (a + b) / 2; cw = (e + g) / 2; hu = Math.max((b - a) / 2, 1e-4); hw = Math.max((g - e) / 2, 1e-4); }
    if (section === 'metres') { cu = c.dot(right); cw = c.dot(up); } const ku = section === 'metres' ? 1 : 1 / (2 * hu), kw = section === 'metres' ? 1 : 1 / (2 * hw), caps = [[], []];
    for (const r of m.outer) {
      const p = [r.pts, ...r.holes].flat(); let faces = []; try { faces = THREE.ShapeUtils.triangulateShape(r.pts.slice(), r.holes.map((x) => x.slice())); } catch { continue; }
      for (const f of faces) {
        const a = p[f[0]], b = p[f[1]], e = p[f[2]]; if (!a || !b || !e) continue; const ccw = (b.x - a.x) * (e.y - a.y) - (b.y - a.y) * (e.x - a.x) >= 0;            // right x up = n
        for (const side of [0, 1]) { const s = side ? -1 : 1, order = ccw === (side === 0) ? [a, b, e] : [a, e, b]; for (const q of order) caps[side].push(q.v[0], q.v[1], q.v[2], n.x * s, n.y * s, n.z * s, (q.x - cu) * ku + (section === 'metres' ? 0 : 0.5), (section === 'metres' ? 0 : 0.5) - (q.y - cw) * kw); }
      }
    }
    const face = m.list.find((x) => x.mesh.userData.inside), first = m.list[0], fill = face ? face.mesh.material : caps[0].length ? material?.(first.mesh, m === main) ?? first.mesh.material : null;
    for (const [side, key, cap] of [[low, 'low', caps[0]], [high, 'high', caps[1]]]) {
      let inner = cap; for (const x of m.list) { const t = x[key]; if (x.mesh.userData.inside) inner = inner.concat(t); else if (t.length) side.push({ t, material: x.mesh.material, inside: false, body: m.id }); } if (inner.length) side.push({ t: inner, material: fill, inside: true, body: m.id });
    } yield;
  }
  return { low: finish(low), high: finish(high) };
}

/** Volume and middle of one half; its geometries around that middle. */
function finish(list) {
  let vol = 0, cx = 0, cy = 0, cz = 0; const box = new THREE.Box3(), v = new THREE.Vector3();
  for (const { t } of list) for (let i = 0; i < t.length; i += 24) {
    const x = (t[i] * (t[i + 9] * t[i + 18] - t[i + 10] * t[i + 17]) - t[i + 1] * (t[i + 8] * t[i + 18] - t[i + 10] * t[i + 16]) + t[i + 2] * (t[i + 8] * t[i + 17] - t[i + 9] * t[i + 16])) / 6;
    vol += x; cx += (x * (t[i] + t[i + 8] + t[i + 16])) / 4; cy += (x * (t[i + 1] + t[i + 9] + t[i + 17])) / 4; cz += (x * (t[i + 2] + t[i + 10] + t[i + 18])) / 4; for (let k = 0; k < 24; k += S) box.expandByPoint(v.set(t[i + k], t[i + k + 1], t[i + k + 2]));
  }
  const s = box.getSize(new THREE.Vector3()), full = s.x * s.y * s.z, ok = vol > full * 0.005 && vol <= full * 1.001, center = ok ? new THREE.Vector3(cx / vol, cy / vol, cz / vol).clamp(box.min, box.max) : box.getCenter(new THREE.Vector3());
  const parts = list.map(({ t, material, inside, body }) => {
    const n = t.length / S, P = new Float32Array(n * 3), N = new Float32Array(n * 3), U = new Float32Array(n * 2);
    for (let i = 0; i < n; i++) { const o = i * S; P[i * 3] = t[o] - center.x; P[i * 3 + 1] = t[o + 1] - center.y; P[i * 3 + 2] = t[o + 2] - center.z; N[i * 3] = t[o + 3]; N[i * 3 + 1] = t[o + 4]; N[i * 3 + 2] = t[o + 5]; U[i * 2] = t[o + 6]; U[i * 2 + 1] = t[o + 7]; }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(N, 3)); g.setAttribute('uv', new THREE.BufferAttribute(U, 2)); g.computeBoundingSphere(); return { geometry: g, material, inside, body };
  });
  return { parts, center, volume: ok ? vol : full * 0.5, closed: ok, min: box.min.sub(center), max: box.max.sub(center) };
}

// ------------------------------------------------------------------ a loose thing in two

/** Drawn meshes of a thing itself, without colliders and without the parts of others. */
export function skinOf(sys, node) { const l = []; const visit = (o) => { if (/^col_/.test(o.userData?.name ?? o.name) || o.userData?.fx || !o.visible) return; if (o !== node && sys.physics?.byNode?.has(o)) return; if (o.isMesh && o.geometry?.attributes?.position) l.push(o); for (const c of o.children) visit(c); }; visit(node); return l; }
const parse = (sys, node) => { const h = sys.hs?.(node); if (h) return h; const x = node.userData?.hs; try { return typeof x === 'string' ? JSON.parse(x) : x ?? {}; } catch { return {}; } };
export const piecesOf = (sys) => { let s = counts.get(sys); if (!s) counts.set(sys, (s = new Set())); for (const n of s) if (!n.parent) s.delete(n); return s; };

/** One cut through one loose thing. Work it off with step(ms) while the knife is on its way, then finish(). */
export class FoodCut {
  /** rec: record of the prop. point, normal: the plane in the world. */
  constructor(sys, rec, point, normal) {
    this.sys = sys; this.rec = rec; this.node = rec.node; this.done = false; this.halves = null; this.hs = parse(sys, rec.node); const c = (this.cut = typeof this.hs.cut === 'object' && this.hs.cut ? this.hs.cut : {}), node = rec.node; node.updateWorldMatrix(true, true);
    const at = new THREE.Vector3(), q = new THREE.Quaternion(), s = new THREE.Vector3(); node.matrixWorld.decompose(at, q, s); const inv = new THREE.Matrix4().compose(at, q, new THREE.Vector3(1, 1, 1)).invert(), n = normal.clone().applyQuaternion(q.clone().invert()).normalize(), p = point.clone().applyMatrix4(inv);
    this.normal = n; this.label = c.of ?? this.hs.name ?? node.name; const f = c.frame, b = rec.bc && rec.bh ? { c: rec.bc.clone(), h: rec.bh.clone() } : null; this.frame = f ? { c: new THREE.Vector3(...f.c), h: new THREE.Vector3(...f.h) } : b;
    this.work = cutSteps(skinOf(sys, node), inv, n, n.dot(p), { frame: this.frame, section: c.section ?? 'unit', material: (mesh, main) => this.inside(mesh, main) });
  }
  inside(mesh, main) { const i = this.cut.inside, own = nameOf(mesh); if (i && typeof i === 'object') { const x = i[own] ?? i['*']; return x ? fleshOf(x, this.label) : mesh.material; } return main ? fleshOf(typeof i === 'string' ? i : null, this.label) : mesh.material; }
  /** Works for about `ms`. True when the halves are ready. */
  step(ms = 2) { if (this.done) return true; const end = performance.now() + ms; do { const r = this.work.next(); if (r.done) { this.done = true; this.halves = r.value ?? null; } } while (!this.done && performance.now() < end); return this.done; }
  /** The thing goes, two pieces come. gap: metres between them. Returns [low, high] nodes, or null when nothing was cut. */
  finish(gap = 0.0005) {
    this.step(1e9); const { sys, rec, node, halves: H, hs } = this, phys = sys.physics; if (!H || !rec.body || !node.parent) return null; const total = H.low.volume + H.high.volume, pile = piecesOf(sys); if (Math.min(H.low.volume, H.high.volume) < 2e-7 || pile.size >= MOST) { this.drop(); return null; }
    const pos = new THREE.Vector3(), q = new THREE.Quaternion(), t = rec.body.translation(), r = rec.body.rotation(), v = rec.body.linvel(); pos.set(t.x, t.y, t.z); q.set(r.x, r.y, r.z, r.w); const mass = rec.mass, id = node.userData?.id ?? node.name ?? 'food', room = rec.room, made = []; const old = node.userData?.cutPiece ? skinOf(sys, node) : [];
    phys.wakeAround?.(rec.body, 0.03); phys.remove(node); for (const m of old) m.geometry.dispose();
    for (const [side, k] of [[H.low, -1], [H.high, 1]]) {
      const g = new THREE.Group(), thick = Math.abs(this.normal.x) * (side.max.x - side.min.x) + Math.abs(this.normal.y) * (side.max.y - side.min.y) + Math.abs(this.normal.z) * (side.max.z - side.min.z), thin = thick < (this.cut.thin ?? THIN) && thick < 0.6 * Math.max(...this.frame.h.toArray()) * 2, share = Math.max(mass * side.volume / total, 0.0008);
      const next = this.pieceHs(side, thin, share); g.name = `${id}_piece`; g.userData = { id: `${id}~${pile.size + made.length + 1}`, cutPiece: true, hs: JSON.stringify(next) };
      for (const p of side.parts) { const m = new THREE.Mesh(p.geometry, p.material); m.name = p.inside ? 'inside' : 'skin'; m.userData = { inside: p.inside, body: p.body }; m.castShadow = m.receiveShadow = true; g.add(m); }
      g.position.copy(side.center).addScaledVector(this.normal, (k * gap) / 2).applyQuaternion(q).add(pos); g.quaternion.copy(q); sys.scene.add(g); const x = phys.adopt(g); if (x) { x.room = room ?? null; x.moved = true; x.thin = thin; x.body?.setLinvel?.(v, true); } made.push(g); pile.add(g);
    }
    return made;
  }
  /** What a piece knows about itself: its share of the mass, where it sat in the whole thing, and that it can be cut again. */
  pieceHs(side, thin, mass) {
    const { hs, cut, frame } = this, of = this.label, round = (v) => v.toArray().map((x) => +x.toFixed(6)), next = { ...hs, mass: +mass.toFixed(5), collider: 'hull', name: `${thin ? 'slice' : 'piece'} of ${of}`, cut: { ...cut, of, frame: { c: round(frame.c.clone().sub(side.center)), h: round(frame.h) } }, ...(thin && typeof cut.slice === 'object' ? cut.slice : null) };
    for (const k of ['breakable', 'com', 'rolls', 'id', 'part', 'strength']) delete next[k]; return next;
  }
  /** Nobody wants the halves: the drawings are given back. */
  drop() { for (const h of [this.halves?.low, this.halves?.high]) for (const p of h?.parts ?? []) p.geometry.dispose(); this.halves = null; this.done = true; }
}

/** Corners of a thing in its own frame (three axes), at most about 4000: how far it reaches in any direction. */
export function cornersOf(sys, node) {
  node.updateWorldMatrix(true, true); const inv = node.matrixWorld.clone().invert(), m = new THREE.Matrix4(), v = new THREE.Vector3(), meshes = skinOf(sys, node), all = meshes.reduce((n, o) => n + o.geometry.attributes.position.count, 0), step = Math.max(1, Math.ceil(all / 4000)), out = [];
  for (const o of meshes) { const P = o.geometry.attributes.position; m.multiplyMatrices(inv, o.matrixWorld); for (let i = 0; i < P.count; i += step) { v.fromBufferAttribute(P, i).applyMatrix4(m); out.push(v.x, v.y, v.z); } } return new Float32Array(out);
}
/** Lowest and highest value of corner . dir over all corners; matrix: node to world. */
export function extentOf(points, matrix, dir, out = [0, 0]) {
  const e = matrix.elements, x = e[0] * dir.x + e[1] * dir.y + e[2] * dir.z, y = e[4] * dir.x + e[5] * dir.y + e[6] * dir.z, z = e[8] * dir.x + e[9] * dir.y + e[10] * dir.z, w = e[12] * dir.x + e[13] * dir.y + e[14] * dir.z; let lo = Infinity, hi = -Infinity;
  for (let i = 0; i < points.length; i += 3) { const s = points[i] * x + points[i + 1] * y + points[i + 2] * z; if (s < lo) lo = s; if (s > hi) hi = s; } out[0] = lo + w; out[1] = hi + w; return out;
}
