// Wood that splinters, for physics/damage.js: sticks and thin boards snap, a chair loses a leg, a picture frame opens at its mitres. (D, b, st) as in damage_food.js.
import * as THREE from 'three';
import { halves } from './damage_food.js';
import { Shape, capOf, divide, geometryOf, noise } from './damage_shape.js';
import { cell, look } from './damage_draw.js';
import { hullPart, ownCols, poseOf } from '../physics/shapes.js';
import { GROUPS } from '../physics/groups.js';

const clamp = (x, a, b) => (x < a ? a : x > b ? b : x);
const _v = new THREE.Vector3(), UP = new THREE.Vector3(0, 1, 0);
const longest = (h) => (h.x > h.y && h.x > h.z ? 0 : h.y > h.z ? 1 : 2);
const DARK = /walnut|dark|espresso|mahogany|black|teak/;
const cellFor = (r) => (DARK.test(`${r.hs.name ?? ''} ${r.node.userData?.asset ?? ''}`.toLowerCase()) ? 'wood_dark' : 'wood_pale');

/** Joules that break a bar of wood across its length: strength^2 / (18 stiffness) = 32 kJ per m3 (pine and oak, 80 MPa, 11 GPa), volume from its mass. */
export const barEnergy = (mass, density = 32000) => (density * mass) / 620;
/** A broom stick (0.45 kg) needs 23 J, a wooden spoon 2 J, a pencil 0.3 J. Hits are rarely in the middle: twice as much is needed. */
export function stick(D, b, st) { const { r, E } = b, need = barEnergy(r.mass, st.row.density) * 2; if (E < need) return; const { at } = D.local(r, b); snap(D, r, st, at, b, E / need); }
/** Over the knee: 370 N of both arms at 0.5 m bend a stick of 25 mm to the point; a thick board does not care. */
export function stickHand(D, r, st, dir) { const k = longest(r.bh), h = section(st.shape ?? new Shape(D.sys, r.node), k, r.bc.getComponent(k)).h, moment = (80e6 * Math.PI * h[0] ** 3) / 4 * (h[1] / h[0]), arms = 370 * Math.min(0.55, r.bh.getComponent(k)) * 0.5 + 12; if (moment > arms * 1.15) { D.sys.ui?.note?.('Too strong to break by hand', 2); D.sound('wood_creak', r.p1, 0.4, 0.8); return false; } snap(D, r, st, r.bc.clone(), { r, at: r.p1.clone(), n: dir.clone(), dv: 1.5, E: barEnergy(r.mass) }, 1); }

/** Half thickness and half width of a thing where it is cut across: a broom is as thin as its stick there, not as its head. */
function section(shape, k, x0) {
  const box = new THREE.Box3(); for (const s of shape.soups()) for (const l of divide(s, (x, y, z) => (k === 0 ? x : k === 1 ? y : z) - x0).loops) for (const p of l) box.expandByPoint(p); if (box.isEmpty()) return { h: [0.01, 0.01], c: null };
  const d = box.getSize(new THREE.Vector3()).multiplyScalar(0.5), h = [0, 1, 2].filter((i) => i !== k).map((i) => Math.max(d.getComponent(i), 0.001)).sort((a, b) => a - b); return { h, c: box.getCenter(new THREE.Vector3()) };
}
function snap(D, r, st, at, b, over) {
  const k = longest(r.bh), ax = new THREE.Vector3().setComponent(k, 1), L = r.bh.getComponent(k), x0 = clamp(at.getComponent(k), r.bc.getComponent(k) - L * 0.5, r.bc.getComponent(k) + L * 0.5), shape = st.shape ?? new Shape(D.sys, r.node), S = section(shape, k, x0), h = S.h, jag = clamp(h[0] * 3.2, 0.004, 0.07), f = 1.4 / h[0], seed = D.rand() * 60, wax = !!st.row.own, face = wax ? 'own' : cellFor(r), pose = D.pose(r), c = (S.c ?? r.bc.clone()).setComponent(k, x0);
  shape.prepare(c, jag * 1.4, clamp(h[0] * 0.35, 0.0015, 0.02), 7000); const p = new THREE.Vector3(), fn = (x, y, z) => { p.set(x, y, z); const along = p.getComponent(k) - x0; p.setComponent(k, 0); return along + jag * ((noise(p.x * f + seed, p.y * f, p.z * f) - 0.5) + 0.7 * (noise(p.x * f * 2.6, p.y * f * 2.6 + seed, p.z * f * 2.6) - 0.5)); };
  const two = halves(D, r, shape, fn, ax.clone().negate(), face, { jag: jag * 0.8, size: Math.max(0.03, h[1] * 2) }), away = ax.clone().applyQuaternion(pose.q), at_ = c.clone().applyQuaternion(pose.q).add(pose.p); D.consume(r);
  two.forEach((x, i) => { const s = i ? -1 : 1, n = x.list.length ? D.part(x.list, pose, { mass: r.mass * x.share, mat: wax ? r.mat : 'wood', name: wax ? `broken ${/chalk/.test((r.hs.name ?? '').toLowerCase()) ? 'chalk' : 'crayon'}` : 'broken wood', kick: away.clone().multiplyScalar(s * 0.25).addScaledVector(b.n, 0.4), spin: 1.5 }) : null; if (n) { _v.crossVectors(away, b.n).multiplyScalar(s * 2.5); const w = n.body.angvel(); n.body.setAngvel({ x: w.x + _v.x, y: w.y + _v.y, z: w.z + _v.z }, true); } });
  if (!wax) D.debris.emit({ kind: face === 'wood_dark' ? 'splinter_dark' : 'splinter', n: Math.round(clamp((r.mass < 0.02 ? 2 : 6) + 5 * Math.min(over, 2.4) + L * 4, 3, 18)), at: at_, speed: 1.1 + 0.4 * Math.min(over, 3), area: h[0], scale: clamp(h[0] / 0.012, 0.3, 1.2) }); D.sound('wood_snap', at_, clamp(0.28 + L * 0.4, 0.28, 0.8), clamp(1.3 - L * 0.5, 0.8, 1.3)); if (!wax && r.mass > 0.05) D.sound('wood_creak', at_, clamp(L, 0.15, 0.7), 1.3); D.tell(r, b, 'snapped');
}

// ------------------------------------------------------------------------------------------------ chair
/** The leg nearest to the hit breaks where the stretcher sits in it (24 cm): 50 J, a chair that falls over gives 8. */
export function chair(D, b, st) {
  const { r, E } = b; if ((st.dose += Math.max(0, E - 20) * 0.35) + E < st.row.burst || (st.legs ?? 0) >= 2) return; const node = r.node, { at } = D.local(r, b), pose = D.pose(r), face = cellFor(r), y0 = r.bc.y - r.bh.y; let sx = Math.sign(at.x - r.bc.x) || 1, sz = Math.sign(at.z - r.bc.z) || 1; if ((st.lost ??= []).includes(`${sx}${sz}`)) sx = -sx; if (st.lost.includes(`${sx}${sz}`)) return;
  const yc = y0 + 0.24, mx = r.bh.x * 0.28, mz = r.bh.z * 0.28, seed = D.rand() * 50, leg = (x, y, z) => Math.max(y - yc - 0.05 * (noise(x * 90 + seed, z * 90) - 0.5), mx - (x - r.bc.x) * sx, mz - (z - r.bc.z) * sz), shape = D.shape(r, st), near = new THREE.Vector3(r.bc.x + sx * r.bh.x * 0.8, yc, r.bc.z + sz * r.bh.z * 0.8); shape.prepare(near, 0.07, 0.007, 14000);
  const list = [], n = new THREE.Vector3(0, -1, 0); for (const s of shape.soups()) { const x = divide(s, leg); if (!x.gone.d.length) continue; list.push({ geometry: geometryOf(x.gone), material: D.matOf(s.part.mesh) }); const g = capOf(x.loops, -1, UP.clone(), cell(face), { size: 0.04, jag: 0.03, rand: D.rand }); if (g) list.push({ geometry: g, material: look('bits') }); } if (!list.length) return;
  const loops = shape.cut(leg); shape.draw(); const g = loops && capOf(loops, 1, n, cell(face), { size: 0.04, jag: 0.03, rand: D.rand }); if (g) { const m = new THREE.Mesh(g, look('bits')); m.name = 'damage_skin'; m.userData.dmgSkin = true; m.raycast = () => {}; D.hang(r, m); D.undo(() => D.drop(m)); }
  st.lost.push(`${sx}${sz}`); st.legs = (st.legs ?? 0) + 1; st.dose = 0; const mass = 0.32; fewer(D, r, node, (c, half) => (c.x - r.bc.x) * sx > mx * 0.6 && (c.z - r.bc.z) * sz > mz * 0.6 && c.y - half.y < yc, yc); D.undo(() => { st.legs = 0; st.lost.length = 0; D.renew(node); });
  D.part(list, pose, { mass, mat: 'wood', name: 'chair leg', kick: _v.set(sx, 0, sz).applyQuaternion(pose.q).multiplyScalar(1.8), spin: 9 }); const w = near.applyQuaternion(pose.q).add(pose.p); D.debris.emit({ kind: face === 'wood_dark' ? 'splinter_dark' : 'splinter', n: 12, at: w, speed: 1.4, area: 0.02 }); D.sound('wood_snap', w, 0.68, 0.8); D.sound('wood_creak', w, 0.6); D.tell(r, b, 'leg broken'); r.body?.wakeUp();
}
/** Colliders of a modelled compound that reach below `y` and are in the way go; what is above stays as a shorter box, 25 mm short of the break so that it never stands on the piece that came off. */
function fewer(D, r, node, gone, y) {
  const cols = ownCols(node); if (cols.length !== r.colliders?.length || cols.length < 2) return; node.updateWorldMatrix(true, true); const inv = poseOf(node).invert(), w = D.phys.world, box = new THREE.Box3(), M = new THREE.Matrix4(), keep = [];
  cols.forEach((n, i) => {
    const old = r.colliders[i], mesh = n.isMesh ? n : n.children.find((c) => c.isMesh); if (!mesh) { keep.push(old); return; } if (!mesh.geometry.boundingBox) mesh.geometry.computeBoundingBox(); box.copy(mesh.geometry.boundingBox).applyMatrix4(M.multiplyMatrices(inv, mesh.matrixWorld)); const c = box.getCenter(new THREE.Vector3()), h = box.getSize(new THREE.Vector3()).multiplyScalar(0.5); if (!gone(c, h)) { keep.push(old); return; }
    D.phys.recs.delete(old.handle); w.removeCollider(old, true); if (box.max.y - y < 0.045) return; box.min.y = y + 0.025; const P = []; for (const x of [box.min.x, box.max.x]) for (const yy of [box.min.y, box.max.y]) for (const z of [box.min.z, box.max.z]) P.push(x, yy, z); const col = w.createCollider(D.phys.desc([hullPart(D.phys.R, Float32Array.from(P))], r.mat, r.hs, GROUPS.prop, Math.max(0.25, 2.2 * r.mass * 9.81)).setMass(r.mass * 0.03), r.body); D.phys.recs.set(col.handle, r); keep.push(col);
  }); r.colliders = keep; r.body.recomputeMassPropertiesFromColliders?.();
}

// ------------------------------------------------------------------------------------------------ picture frame
/** Glued mitres: at 4 J one opens by 3 mm, at 16 J (or 10 J on an open one) the four bars fall apart. Glass is the business of panes.js. */
export function frame(D, b, st) {
  const { r, E } = b, row = st.row; if (E < row.open && !st.open) return; if (st.open && E < row.burst * 0.6) return; const all = E >= row.burst || st.open, h = r.bh, t = h.x < h.y && h.x < h.z ? 0 : h.y < h.z ? 1 : 2, u = (t + 1) % 3, v = (t + 2) % 3, U = h.getComponent(u), V = h.getComponent(v), c = r.bc, wide = Math.min(U, V) * 0.30, pose = D.pose(r), face = cellFor(r), p = new THREE.Vector3();
  const dist = (k) => (k === 0 ? U - (p.getComponent(u) - c.getComponent(u)) : k === 1 ? U + (p.getComponent(u) - c.getComponent(u)) : k === 2 ? V - (p.getComponent(v) - c.getComponent(v)) : V + (p.getComponent(v) - c.getComponent(v))), bar = (k) => (x, y, z) => { p.set(x, y, z); const d = dist(k); let o = Infinity; for (let i = 0; i < 4; i++) if (i !== k) o = Math.min(o, dist(i)); return Math.max(d - o, d - wide); };
  const shape = D.shape(r, st); shape.prepare(r.bc.clone(), Math.hypot(U, V), wide / 2.5, 6000); const wood = (part) => { const m = D.matOf(part.mesh), n = `${m?.name ?? ''} ${m?.userData?.hs?.name ?? ''} ${part.mesh.name}`.toLowerCase(); return !/glass|photo|picture|print|canvas|paper|mat(te)?board|backing/.test(n) || /frame|oak|walnut|wood/.test(n); }, soups = shape.soups(), many = soups.length > 1, used = soups.filter((s) => !many || wood(s.part)); if (!used.length) return;
  if (!all) {                                                                                       // one bar stands off a little
    st.open = true; const { at } = D.local(r, b); let k = 0, best = Infinity; p.copy(at); for (let i = 0; i < 4; i++) { const d = dist(i); if (d < best) { best = d; k = i; } } const s = shape, out = new THREE.Vector3().setComponent(k < 2 ? u : v, k % 2 ? -1 : 1), g = new THREE.Group(), fn = bar(k); g.name = 'dmg_bar';
    for (const q of used) { const x = divide(q, fn); if (x.gone.d.length) { const m = new THREE.Mesh(geometryOf(x.gone), D.matOf(q.part.mesh)); m.userData.dmgSkin = true; m.castShadow = true; g.add(m); } } if (!g.children.length) return; s.cut((x, y, z) => fn(x, y, z)); s.draw(); g.position.copy(out).multiplyScalar(0.003); D.hang(r, g); D.undo(() => { st.open = false; g.traverse((m) => m.geometry?.dispose?.()); D.unlit(g); g.removeFromParent(); }); D.sound('wood_creak', b.at, 0.5, 1.4); D.sound('wood_snap', b.at, 0.2, 1.25); D.debris.emit({ kind: 'splinter', n: 3, at: b.at, speed: 0.5, scale: 0.4 }); D.tell(r, b, 'mitre open'); return;
  }
  const bars = [[], [], [], []], middle = []; for (const q of soups) { const mat = D.matOf(q.part.mesh); if (!used.includes(q)) { middle.push({ geometry: geometryOf(q), material: mat }); continue; } let left = q; for (let k = 0; k < 4; k++) { const x = divide(left, bar(k)); if (x.gone.d.length) bars[k].push({ geometry: geometryOf(x.gone), material: mat }); if (x.loops.length) for (const side of [-1]) { const g = capOf(x.loops, side, _v.set(0, 0, 0).setComponent(k < 2 ? v : u, 1).clone(), cell(face), { size: 0.02, jag: 0.003, rand: D.rand }); if (g) bars[k].push({ geometry: g, material: look('bits') }); } left = x.keep; } if (left.d.length) middle.push({ geometry: geometryOf(left), material: mat }); }
  D.safe('pane', () => { for (const x of D.sys.panes?.of?.(r.node) ?? []) D.sys.panes.strike(x, { at: b.at, dir: b.n, severity: 1.8 }); }); D.consume(r); bars.forEach((list, k) => { if (list.length) D.part(list, pose, { mass: r.mass * 0.11, mat: 'wood', name: 'frame bar', kick: _v.set(0, 0, 0).setComponent(k < 2 ? u : v, k % 2 ? -0.5 : 0.5).applyQuaternion(pose.q), spin: 3 }); }); if (middle.length) D.part(middle, pose, { mass: r.mass * 0.5, mat: 'cardboard', name: 'picture', collider: 'box', spin: 1, big: true });
  D.debris.emit({ kind: face === 'wood_dark' ? 'splinter_dark' : 'splinter', n: 9, at: b.at, speed: 0.9, scale: 0.5 }); D.sound('wood_snap', b.at, 0.5, 1.05); D.sound('pocket_drop', b.at, 0.5); D.tell(r, b, 'frame broken');
}
