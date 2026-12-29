// Cushions, books, paper and lamp shades for physics/damage.js. (D, b, st) as in damage_food.js.
import * as THREE from 'three';
import { halves } from './damage_food.js';
import { Shape, flatGeometry, noise } from './damage_shape.js';
import { cell, look } from './damage_draw.js';

const clamp = (x, a, b) => (x < a ? a : x > b ? b : x);
const _v = new THREE.Vector3(), UP = new THREE.Vector3(0, 1, 0);

// ------------------------------------------------------------------------------------------------ cushions
/** A seam holds a good pillow fight: a dozen hits of 12 J (every one above 10 J counts, 140 J together), or one of 60 J. Each good hit beats a little dust out. Then 12 cm of it are open and every further hit costs filling. */
export function cushion(D, b, st) {
  const { r, E } = b, row = st.row; if (E > row.count) { st.dose += E; if (D.steps - (st.dust ?? -999) > 40) { st.dust = D.steps; D.puff({ at: b.at.clone(), size: 0.13, density: clamp(0.03 + E * 0.0015, 0.03, 0.12), seconds: 4, white: 0.8, count: 4, speed: 0.35, rise: 0.02 }); } } if (st.open) { if (E > 6 && st.lost < 90) { st.lost += 7; fluff(D, r, st, 7, 0.6 + b.dv * 0.12); thinner(D, r, st); } return; } if (st.dose < row.dose && E < row.burst) return;
  const { at } = D.local(r, b), h = r.bh, t = h.x < h.y && h.x < h.z ? 0 : h.y < h.z ? 1 : 2, u = (t + 1) % 3, v = (t + 2) % 3, a = at.clone().sub(r.bc), side = Math.abs(a.getComponent(u)) / h.getComponent(u) > Math.abs(a.getComponent(v)) / h.getComponent(v) ? u : v, along = side === u ? v : u, s = Math.sign(a.getComponent(side)) || 1;
  // the seam lies where the two halves of the cover meet: middle of the thickness, at the edge. The outline of a cushion is drawn in between its corners, so the real edge is asked for
  const x = clamp(a.getComponent(along), -0.45 * h.getComponent(along), 0.45 * h.getComponent(along)), edge = edgeAt(D, r, st, t, side, s, along, x), out = new THREE.Vector3().setComponent(side, s), run = new THREE.Vector3().setComponent(along, 1), p = r.bc.clone().addScaledVector(run, x).setComponent(side, edge); st.open = true; st.lost = 0; st.seam = { p, out };
  const m = new THREE.Mesh(bulge(p, out, run, new THREE.Vector3().setComponent(t, 1), 0.062, 0.014, 0.020, D.rand() * 40), look('bits')); m.name = 'damage_skin'; m.userData.dmgSkin = true; m.userData.castShadow = false; m.raycast = () => {}; D.hang(r, m); D.undo(() => { D.drop(m); st.open = false; st.seam = null; st.dose = 0; }); fluff(D, r, st, 22, 1 + b.dv * 0.12); D.sound('cloth_rip', b.at, 0.9); D.tell(r, b, 'seam open');
}
function edgeAt(D, r, st, t, side, s, along, x) { const q = (st.shape ?? new Shape(D.sys, r.node)).points(5000), want = r.bc.getComponent(along) + x, mid = r.bc.getComponent(t); let best = r.bc.getComponent(side); for (let i = 0; i < q.length; i += 3) if (Math.abs(q[i + along] - want) < 0.03 && Math.abs(q[i + t] - mid) < r.bh.getComponent(t) * 0.5 && q[i + side] * s > best * s) best = q[i + side]; return best; }
/** Filling that pushes out of an opening: a long soft roll, half of it inside. */
function bulge(p, out, run, thick, L, W, T, seed) {
  const P = [], N = [], U = [], I = [], nu = 18, nv = 10, uv = cell('filling'), c = new THREE.Vector3(), n = new THREE.Vector3(); for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) {
    const a = (i / nu) * 2 - 1, w = (j / nv) * Math.PI * 2, k = Math.sqrt(Math.max(0, 1 - a * a)) * (0.75 + 0.6 * noise(i * 0.8 + seed, Math.cos(w) * 1.5 + 4, Math.sin(w) * 1.5)); c.copy(p).addScaledVector(run, a * L).addScaledVector(out, Math.cos(w) * W * k * 1.3).addScaledVector(thick, Math.sin(w) * T * 0.6 * k); n.set(0, 0, 0).addScaledVector(run, a * 0.4).addScaledVector(out, Math.cos(w)).addScaledVector(thick, Math.sin(w)).normalize(); P.push(c.x, c.y, c.z); N.push(n.x, n.y, n.z); U.push(uv[0] + (uv[2] - uv[0]) * (i / nu), uv[1] + (uv[3] - uv[1]) * (j / nv));
  }
  const flip = _v.crossVectors(run, out).dot(thick) > 0; for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) { const a = j * (nu + 1) + i, b = a + 1, d = a + nu + 1, e = d + 1; if (flip) I.push(a, d, b, b, d, e); else I.push(a, b, d, b, e, d); } return flatGeometry(P, N, U, I);
}
function fluff(D, r, st, n, speed) { const p = st.seam.p.clone().applyQuaternion(r.q1).add(r.p1), dir = st.seam.out.clone().applyQuaternion(r.q1); D.debris.emit({ kind: 'tuft', n, at: p, dir: dir.addScaledVector(UP, 0.5).normalize(), speed, area: 0.03, spread: 0.6 }); }
/** What is lost is missing: 90 tufts are a quarter of the thickness. */
function thinner(D, r, st) { const h = [r.bh.x, r.bh.y, r.bh.z], ax = h.indexOf(Math.min(...h)), s = D.shape(r, st), k = 1 - 0.28 * (st.lost / 90); let f = s.dents.find((x) => x.type === 'flat'); if (!f) { f = { type: 'flat', axis: ax, k, at: r.bc.clone() }; s.add(f); } f.k = k; s.draw(); }

// ------------------------------------------------------------------------------------------------ books
/** Corners of the boards bump at 1.2 J. From 10 J on, or bent open by hand, the spine cracks: from then on it loses pages. */
export function book(D, b, st) {
  const { r, E } = b, row = st.row, { at, dir } = D.local(r, b), flat = Math.max(Math.abs(dir.x), Math.abs(dir.y), Math.abs(dir.z)) > 0.97, depth = clamp(E / row.force, 0, 0.012); if (depth > 0.0009 && !flat) { const s = D.shape(r, st); if (s.dents.length < 6) { s.prepare(at, 0.025, 0.007, 6000); s.crush(dir, depth, { keep: 0.92, bulge: 0.02 }); s.draw(); D.tell(r, b, 'corner'); } }
  if (st.open) { if (E > 3) pages(D, r, st, 1 + Math.floor(D.rand() * 2), b.at, b.dv); } else if (E > row.spine) spine(D, r, st, b);
}
export function bookHand(D, r, st, dir) { if (st.open) { pages(D, r, st, 1, r.p1, 0.5); return; } spine(D, r, st, { r, at: r.p1.clone(), n: dir.clone(), dv: 1, E: 10 }); }
function spine(D, r, st, b) {
  st.open = true; st.out = 0; D.undo(() => { st.open = false; st.out = 0; }); const h = r.bh, t = h.x < h.y && h.x < h.z ? 0 : h.y < h.z ? 1 : 2, u = (t + 1) % 3, v = (t + 2) % 3, w = h.getComponent(u) < h.getComponent(v) ? u : v;                                                             // the spine is one of the two long narrow sides
  // which of the two: the boards stand over the pages on the other three sides, so the spine side has the fewest edges far inside; made simple: asset books keep it towards +z (standing) or -x (lying)
  const s = w === 2 ? 1 : -1, n = new THREE.Vector3().setComponent(w, s).applyQuaternion(r.q1), p = r.bc.clone().setComponent(w, r.bc.getComponent(w) + s * h.getComponent(w)).applyQuaternion(r.q1).add(r.p1); D.skin(r, p, n, Math.min(0.05, h.getComponent(w === u ? v : u) * 0.6), 'crease', { turn: 0 }); D.sound('spine_crack', p, 0.7); D.sound('wood_creak', p, 0.25, 1.9); D.tell(r, b, 'spine'); pages(D, r, st, 3 + Math.floor(D.rand() * 3), p, b.dv);
}
function pages(D, r, st, n, at, dv) {
  n = Math.min(n, 14 - st.out); if (n <= 0) return; st.out += n; const h = [r.bh.x, r.bh.y, r.bh.z].sort((a, b) => a - b), size = [h[1] * 2 * 0.94, h[2] * 2 * 0.96]; for (let i = 0; i < n; i++) D.after(i * 0.07 + D.rand() * 0.05, () => { if (r.body) _v.copy(r.p1); else _v.copy(at); D.sheets.emit({ at: _v.clone().add(new THREE.Vector3(0, h[0] + 0.01, 0)), size, v: new THREE.Vector3((D.rand() - 0.5) * (0.8 + dv * 0.3), 0.5 + dv * 0.15 * D.rand(), (D.rand() - 0.5) * (0.8 + dv * 0.3)) }); }); D.sound('page_turn', at, 0.6, 1.1);
}

// ------------------------------------------------------------------------------------------------ paper
/** A sheet torn in two by hand, across its longer side, along a line that wanders. */
export function paper() { /* a sheet of paper does not break when it falls */ }
export function paperHand(D, r, st, dir) {
  const h = r.bh, L = h.x >= h.y && h.x >= h.z ? 0 : h.y >= h.z ? 1 : 2, ax = new THREE.Vector3().setComponent(L, 1), len = h.getComponent(L), x0 = r.bc.getComponent(L) + (D.rand() - 0.5) * len * 0.35, seed = D.rand() * 80, shape = st.shape ?? new Shape(D.sys, r.node), pose = D.pose(r), c = r.bc.clone().setComponent(L, x0), wide = Math.max(...[0, 1, 2].filter((i) => i !== L).map((i) => h.getComponent(i))); shape.prepare(c, wide * 0.4 + 0.01, clamp(wide * 0.12, 0.003, 0.012), 3500);
  const two = halves(D, r, shape, (x, y, z) => { const p = L === 0 ? x : L === 1 ? y : z, q = L === 0 ? y + z : L === 1 ? x + z : x + y; return p - x0 + len * 0.16 * (noise(q * 28 + seed, 3) - 0.5) + 0.004 * (noise(q * 190 + seed, 8) - 0.5); }, ax.clone().negate(), 'paper', { size: 0.05 }), away = ax.clone().applyQuaternion(pose.q); D.consume(r);
  two.forEach((x, i) => { if (x.list.length) D.part(x.list, pose, { mass: Math.max(0.0015, r.mass * x.share), mat: 'paper', name: 'torn paper', collider: 'box', kick: away.clone().multiplyScalar(i ? -0.35 : 0.35).addScaledVector(dir, 0.15), spin: 2 }); }); D.debris.emit({ kind: 'paperbit', n: 2, at: pose.p, speed: 0.3, scale: 0.35 }); D.sound('paper_tear', pose.p, 0.3); D.tell(r, null, 'torn');
}

// ------------------------------------------------------------------------------------------------ lamp shades
/** Linen on card folds in at about 25 N and keeps the dent. Bulb and cord belong to tumble.js. */
export function lamp(D, b, st) {
  const { r, E } = b, isShade = (m) => /shade|linen_lamp|lampshade|diffuser/.test(`${m.name} ${(Array.isArray(m.material) ? m.material[0] : m.material)?.name ?? ''} ${m.parent?.name ?? ''} ${m.hsRec?.name ?? ''}`.toLowerCase()); if (st.none) return; const shape = D.shape(r, st, isShade); if (!shape.parts.length) { st.none = true; return; }
  const { at, dir } = D.local(r, b), box = shape.size, inside = [0, 1, 2].every((i) => Math.abs(at.getComponent(i) - box.c[i]) < box.h[i] + 0.035); if (!inside) return; const R = Math.min(box.h[0], box.h[2]), depth = Math.min(E / st.row.force, R * 0.45); if (depth < 0.0015) return; const flat = dir.clone().setY(dir.y * 0.4).normalize(), wide = clamp(0.035 + depth * 1.6, 0.04, R * 0.9);
  // the contact lies on the box round the shade, the skin of the shade is a little farther in
  const skin = at.clone(); const axis = Math.hypot(at.x - box.c[0], at.z - box.c[2]); if (axis > R) { skin.x = box.c[0] + ((at.x - box.c[0]) / axis) * R * 0.95; skin.z = box.c[2] + ((at.z - box.c[2]) / axis) * R * 0.95; } shape.prepare(skin, wide, wide * 0.2, 9000); shape.press(skin, flat, depth, wide, { reach: R * 0.8 }); shape.draw(); D.sound('box_dent', b.at, clamp(0.15 + E * 0.15, 0.15, 0.5)); D.tell(r, b, 'shade dented');
}
