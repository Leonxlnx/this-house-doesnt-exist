// Eggs, fruit, bread, cake, butter for physics/damage.js. Every function gets (D, b, st): D = sys.damage, b = one hit {r, at, n (into the thing), dv, E}, st = what is known about the thing.
import * as THREE from 'three';
import { cell, look } from './damage_draw.js';
import { thermalOf } from './kitchen_util.js';
import { Shape, capDepth, capOf, divide, geometryOf, noise } from './damage_shape.js';

const clamp = (x, a, b) => (x < a ? a : x > b ? b : x);
const _v = new THREE.Vector3(), UP = new THREE.Vector3(0, 1, 0);
const axisOf = (h) => { const l = [h.x, h.y, h.z], k = l.indexOf(Math.max(...l)); return new THREE.Vector3().setComponent(k, 1); };

/**
 * Cuts a thing in two along fn (frame of the thing). -> [{list: [{geometry, material}], share}], the kept side first. face: cell of the atlas for the broken face,
 * 'own': the broken end has the colour of the thing itself (wax, chalk). n: where the end of the kept side looks, jag and dome in metres.
 */
export function halves(D, r, shape, fn, n, face, { jag = 0, dome = 0, size = 0.05 } = {}) {
  const sides = [[], []], vol = [0, 0], inv = null;
  for (const s of shape.soups()) {
    const x = divide(s, fn), mat = D.matOf(s.part.mesh); [x.keep, x.gone].forEach((h, k) => { if (h.d.length) { sides[k].push({ geometry: geometryOf(h, inv), material: mat }); vol[k] += volumeOf(h); } });
    if (x.loops.length) for (const [k, side] of [[0, 1], [1, -1]]) { const mine = face === 'own', g = capOf(x.loops, side, _v.copy(n).multiplyScalar(side).clone(), cell(mine ? 'plaster' : face), { size, jag, dome: dome * side, rand: D.rand }); if (g && mine) sameColour(g, s, x.loops[0][0]); if (g) sides[k].push({ geometry: g, material: mine ? mat : look('bits') }); }
  }
  const all = Math.abs(vol[0]) + Math.abs(vol[1]) || 1; return sides.map((list, k) => ({ list, share: clamp(Math.abs(vol[k]) / all, 0.05, 0.95) }));
}
/** Every corner of a cap gets the picture place (and the other attributes) of the corner of the thing that lies nearest to the cut. */
function sameColour(g, { keys, w, d }, p) { let best = 1e9, o = 0; for (let i = 0; i < d.length; i += w) { const q = (d[i] - p.x) ** 2 + (d[i + 1] - p.y) ** 2 + (d[i + 2] - p.z) ** 2; if (q < best) { best = q; o = i; } } const n = g.attributes.position.count; for (const [name, size, at] of keys) { if (name === 'position' || name === 'normal') continue; const a = new Float32Array(n * size); for (let i = 0; i < n; i++) for (let c = 0; c < size; c++) a[i * size + c] = d[o + at + c]; g.setAttribute(name, new THREE.BufferAttribute(a, size)); } }
/** Signed volume of a soup about its own middle (open at the cut: near enough for the share of the mass). */
function volumeOf({ d, w }) { let x = 0, y = 0, z = 0, v = 0; const n = d.length / w; for (let i = 0; i < d.length; i += w) { x += d[i]; y += d[i + 1]; z += d[i + 2]; } x /= n; y /= n; z /= n; for (let i = 0; i < d.length; i += 3 * w) { const a = [d[i] - x, d[i + 1] - y, d[i + 2] - z], b = [d[i + w] - x, d[i + w + 1] - y, d[i + w + 2] - z], c = [d[i + 2 * w] - x, d[i + 2 * w + 1] - y, d[i + 2 * w + 2] - z]; v += (a[0] * (b[1] * c[2] - b[2] * c[1]) + a[1] * (b[2] * c[0] - b[0] * c[2]) + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6; } return v; }

// ------------------------------------------------------------------------------------------------ egg
const WHITE = { sigma: [1.2, 2.4, 15], scatter: 0.03, albedo: [0.86, 0.82, 0.6], nu: 40 }, YOLK = { sigma: [2, 22, 210], scatter: 0.9, albedo: [0.93, 0.5, 0.04], nu: 90 };
export function egg(D, b, st) {
  const { r } = b; if (b.o?.kind === 'foot') { openEgg(D, r, st, b.at, 4, b); return; } if (b.dv < st.row.crack) return; if (b.dv < st.row.open && st.dose < 2) { st.dose++; D.skin(r, b.at, b.n.clone().negate(), r.radius * 0.55, 'crack'); D.sound('egg_crack', b.at, 0.3, 1.15); D.tell(r, b, 'egg crack'); return; } openEgg(D, r, st, b.at, b.dv, b);
}
/** Cracked by hand: into the pan or the bowl somebody looks at, otherwise where the hand is. */
export function eggHand(D, r, st) { const s = D.sys.grab?.surface, into = s?.rec?.kind === 'prop' && s.rec !== r && s.distance < 1.3; openEgg(D, r, st, into ? s.point.clone().setY(s.point.y + 0.05) : r.p1.clone(), 1.2, null); }
/** Two jagged half shells, the white runs, the yolk stays whole when the fall was low. 57 g: 7 g shell, 33 ml white, 17 ml yolk. */
function openEgg(D, r, st, at, dv, b) {
  const row = st.row, pose = D.pose(r), shape = st.shape ?? new Shape(D.sys, r.node), ax = axisOf(r.bh), mid = r.bc.clone(), seed = D.rand() * 50, k = r.radius, white = /white/.test(`${r.node.userData?.asset ?? ''} ${r.hs.name ?? ''}`), fn = (x, y, z) => { _v.set(x, y, z).sub(mid); const a = _v.dot(ax); return a + k * 0.32 * (noise(x * 160 + seed, y * 160, z * 160) - 0.5); }, sides = [];
  for (const s of shape.soups()) { const x = divide(s, fn), mat = D.matOf(s.part.mesh); for (const [i, h] of [x.keep, x.gone].entries()) { if (!h.d.length) continue; const uv = cell('shell_white'), w = h.w, inner = { keys: h.keys, w, d: h.d.slice() }; for (let t = 0; t < inner.d.length; t += 3 * w) { const a = inner.d.slice(t, t + w); inner.d.copyWithin(t, t + 2 * w, t + 3 * w); inner.d.set(a, t + 2 * w); } for (let q = 0; q < inner.d.length; q += w) { const e = inner.d; for (let c = 0; c < 3; c++) { e[q + c] -= e[q + 3 + c] * 0.0005; e[q + 3 + c] *= -1; } e[q + 6] = uv[0] + (uv[2] - uv[0]) * (0.5 + (e[q] - mid.x) / (k * 3)); e[q + 7] = uv[1] + (uv[3] - uv[1]) * (0.5 + (e[q + 2] - mid.z) / (k * 3)); } (sides[i] ??= []).push({ geometry: geometryOf(h), material: mat }, { geometry: geometryOf(inner), material: look('bits') }); } }
  D.consume(r); sides.forEach((list, i) => { if (list) D.part(list, pose, { mass: 0.0035, mat: 'plastic', name: 'egg shell', kick: ax.clone().applyQuaternion(pose.q).multiplyScalar(i ? -0.35 : 0.35).add(_v.set(0, 0.25, 0)), spin: 6 }); });
  D.spill(at, 0.033, WHITE); const u = D.under(at); if (u?.rec?.kind === 'prop') thermalOf(D.sys).wetted(u.rec, 8, 0.05);          // into a hot pan: it hisses, steams and takes its heat
  if (dv > row.yolk || (u && u.rec?.kind === 'prop')) D.spill(at, 0.017, YOLK); else if (u) yolk(D, u.point);               // in a pan or a bowl it is liquid: a mesh would stay in the air when the pan is lifted
  D.debris.emit({ kind: white ? 'shell_white' : 'shell', n: 8, at, speed: 0.5 + dv * 0.15, area: 0.012 }); D.sound(row.sound, at, 0.5 + dv * 0.06); D.tell(r, b, 'egg open');
}
/** A whole yolk on its white: 38 mm wide, 12 mm high. */
function yolk(D, at) { const g = new THREE.SphereGeometry(1, 22, 9, 0, Math.PI * 2, 0, Math.PI / 2); g.scale(0.019, 0.012, 0.019); const m = new THREE.Mesh(g, look('yolk')); m.name = 'damage_yolk'; m.position.copy(at); m.position.x += (D.rand() - 0.5) * 0.03; m.position.y += 0.0008; m.position.z += (D.rand() - 0.5) * 0.03; m.userData.castShadow = false; m.raycast = () => {}; D.sys.scene.add(m); D.lit(m); const y = { mesh: m, at: m.position.clone(), gone: false }; D.yolks.add(y); D.undo(() => { if (!y.gone) D.drop(m); D.yolks.delete(y); }); }
/** A finger, a foot or anything else that touches it: the yolk runs. spill false: a cloth takes it away. */
export function popYolk(D, y, spill = true) { if (y.gone) return; y.gone = true; D.yolks.delete(y); D.drop(y.mesh); if (spill) D.spill(y.at, 0.017, YOLK); }

// ------------------------------------------------------------------------------------------------ fruit
/** Bruise first (it turns brown after a while, as a real one does), then it bursts or falls apart. */
export function fruit(D, b, st) {
  const { r, E } = b, row = st.row; if (E >= row.burst) return burst(D, b, st); if (E < row.bruise) return;
  const V = E * row.soft * 1e-6, a = clamp(0.75 * Math.cbrt(V), 0.004, r.radius * 0.6), { at, dir } = D.local(r, b), shape = D.shape(r, st); shape.prepare(at, a * 1.6, Math.max(0.003, a * 0.4), 3000); shape.press(at, dir, clamp(a * 0.16, 0.0006, r.radius * 0.2), a * 1.5); shape.draw(); D.tell(r, b, 'bruise');
  if (row.liquid === 'berry' || st.skins.length > 3) return; const p = b.at.clone(), n = b.n.clone().negate(), q0 = r.q1.clone(), p0 = r.p1.clone(); D.after(12 + 20 * D.rand(), () => { if (!r.body || st.gone) return; const turn = r.q1.clone().multiply(q0.invert()); D.skin(r, p.sub(p0).applyQuaternion(turn).add(r.p1), n.applyQuaternion(turn), a * 1.15, 'bruise'); });
}
function burst(D, b, st) {
  const { r, at, E } = b, row = st.row, pose = D.pose(r), ml = row.juice * r.mass; D.sound(row.sound, at, 0.4 + 0.1 * Math.sqrt(E), 0.9 + 0.2 * D.rand()); D.tell(r, b, 'burst'); if (ml > 0.0008) { D.spill(at, ml, row.liquid); D.sys.fx?.splash?.({ at: at.clone(), normal: b.n.clone().negate(), speed: Math.min(3, b.dv * 0.35), count: 10, liquid: D.sys.fx.liquidOf?.(LIQ(row.liquid)) }); }
  if (row.squash) {                                                                                  // soft skin, mostly water: it lies there flat
    const { dir } = D.local(r, b), shape = D.shape(r, st), h = Math.abs(dir.x) * r.bh.x + Math.abs(dir.y) * r.bh.y + Math.abs(dir.z) * r.bh.z; shape.crush(dir, h * 2 * (1 - row.squash), { keep: 0.96, bulge: 0.35, wrinkle: 0.004, grain: 0.014 }); shape.draw(); st.gone = true; D.undo(() => { st.gone = false; }); D.refit(r, st); D.debris.emit({ kind: row.bits, n: Math.min(12, 3 + r.mass * 60), at, speed: 0.6 + b.dv * 0.2, area: r.radius * 0.6 }); return;
  }
  const { dir } = D.local(r, b), n = new THREE.Vector3().crossVectors(dir, Math.abs(dir.y) < 0.8 ? UP : new THREE.Vector3(1, 0, 0)).normalize(), ax = axisOf(r.bh); if (r.bh.length() > 0 && Math.max(r.bh.x, r.bh.y, r.bh.z) / Math.min(r.bh.x, r.bh.y, r.bh.z) > 1.8) n.copy(ax);
  const c = r.bc.clone(), seed = D.rand() * 40, wob = r.radius * 0.22, f = 9 / r.radius / 3, cut = (m) => (x, y, z) => (x - c.x) * m.x + (y - c.y) * m.y + (z - c.z) * m.z + wob * (noise(x * f + seed, y * f, z * f) - 0.5), shape = st.shape ?? new Shape(D.sys, r.node); shape.prepare(c, r.radius * 1.1, r.radius * 0.22, 3500);
  const two = halves(D, r, shape, cut(n), n.clone().negate(), row.cell, { jag: r.radius * 0.10, size: r.radius * 2 }), away = n.clone().applyQuaternion(pose.q); D.consume(r); two.forEach((h, i) => D.part(h.list, pose, { mass: r.mass * h.share * 0.92, mat: r.mat, name: r.hs.name ?? 'fruit', kick: away.clone().multiplyScalar((i ? -1 : 1) * (0.3 + b.dv * 0.06)).add(_v.set(0, 0.3, 0)), spin: 4 }));
  D.debris.emit({ kind: row.bits, n: Math.round(clamp(6 + E, 6, 18)), at, speed: 0.8 + b.dv * 0.18, area: r.radius * 0.5 });
}
let LIQ = (x) => x; export const setLiquids = (f) => { LIQ = f; };

// ------------------------------------------------------------------------------------------------ bread, cake, butter
/** Pressed flat where it was hit: the volume is energy divided by the stress at which the stuff gives way. Bread comes back, butter does not. */
export function dough(D, b, st) {
  const { r, E } = b, row = st.row, { dir } = D.local(r, b), h = Math.abs(dir.x) * r.bh.x + Math.abs(dir.y) * r.bh.y + Math.abs(dir.z) * r.bh.z, R = (r.bh.x + r.bh.y + r.bh.z) / 3; if (E > row.tear) return tear(D, b, st);
  const depth = Math.min(capDepth(E / row.yield, R), h * 0.8); if (depth < 0.0008) return; const shape = D.shape(r, st), at = D.local(r, b).at; shape.prepare(at, R * 0.9, Math.max(0.006, R * 0.2), 4000); const dent = shape.crush(dir, depth, { keep: 0.95, bulge: row.bulge }); shape.draw(); D.tell(r, b, 'pressed');
  if (row.back > 0) { D.recover(shape, dent, 1 - row.back, row.tau); D.after(row.tau * 3, () => { if (r.body && !st.gone && dent.depth > 0.003) D.refit(r, st); }); } else if (depth > 0.002) D.refit(r, st);
  if (row.crumbs && E > 0.12) D.debris.emit({ kind: row.crumbs, n: Math.round(clamp(2 + E * (row.crumbs === 'cake' ? 20 : 6), 2, 16)), at: b.at, speed: 0.35, area: R * 0.5 });
}
function tear(D, b, st) {
  const { r } = b, row = st.row, pose = D.pose(r), shape = st.shape ?? new Shape(D.sys, r.node), ax = axisOf(r.bh), c = r.bc.clone().addScaledVector(ax, (D.rand() - 0.5) * r.bh.dot(ax) * 0.5), seed = D.rand() * 30, wob = r.radius * 0.3, f = 3.5 / r.radius, brown = /brownie|chocolate/.test((r.hs.name ?? '').toLowerCase()); shape.prepare(c, r.radius, r.radius * 0.16, 4000);
  const two = halves(D, r, shape, (x, y, z) => (x - c.x) * ax.x + (y - c.y) * ax.y + (z - c.z) * ax.z + wob * (noise(x * f + seed, y * f, z * f) - 0.5), ax.clone().negate(), brown ? 'chocolate' : row.cell, { jag: r.radius * 0.16, size: r.radius * 2 }), away = ax.clone().applyQuaternion(pose.q); D.consume(r);
  two.forEach((h, i) => D.part(h.list, pose, { mass: r.mass * h.share * 0.95, mat: r.mat, name: r.hs.name ?? 'bread', kick: away.clone().multiplyScalar(i ? -0.25 : 0.25), spin: 2 })); D.debris.emit({ kind: brown ? 'brownie' : row.crumbs ?? 'crumb', n: 14, at: b.at, speed: 0.6, area: r.radius * 0.6 }); if (row.sound) D.sound(row.sound, b.at, 0.4); D.tell(r, b, 'torn');
}
export function doughHand(D, r, st, dir) { const b = { r, at: r.p1.clone(), n: dir, dv: 1, E: st.row.tear * 1.1 }; if (st.kind !== 'butter') tear(D, b, st); else return false; }
export function fruitHand(D, r, st, dir) { if (st.row.burst > 4) return false; burst(D, { r, at: r.p1.clone(), n: new THREE.Vector3(0, 1, 0), dv: 1.5, E: st.row.burst }, st); }
