// Nails, screws and picture hooks in walls and wood. Helper of use_nail, use_hammer, use_screwdriver and use_picture, not a behaviour.
// A peg is a loose nail or screw whose point was set into a surface: it leaves the physics and is only a drawing with a depth, fixed to its host. In deep enough a picture hangs on it.
import * as THREE from 'three';
import { adopt, boxOf, loose, mesh, meshesOf, orient, plain, release, toNode, touch, v3 } from './use_common.js';

export const pegs = [];                                  // {sys, node, host, p, n (host frame), depth, len, kind, bent, ax, head (own frame), turn}
const HARD = /metal|steel|stone|marble|granite|quartz|tile|ceramic|porcelain|glass|concrete|brick|iron|soapstone/, WOOD = /wood|oak|walnut|maple|pine|ply|floor|door|cork/;
/** What a wall or a thing is for a nail: 'hard' | 'wood' | 'dry' (drywall and the like). The shell of the house has no material for the physics (it guesses wood): its upright faces are drywall. */
export function groundOf(rec, normal = null) { if (rec?.kind === 'static' && normal && Math.abs(normal.y) < 0.5 && !rec.node?.userData?.hs) return 'dry'; const m = `${rec?.mat ?? ''}`.toLowerCase(); return HARD.test(m) ? 'hard' : WOOD.test(m) ? 'wood' : /plastic|cardboard/.test(m) ? 'wood' : 'dry'; }
const _m = new THREE.Matrix4(), _a = v3();
/** Long axis of a nail and which end is the head: the thicker one. */
export function shaftOf(node) {
  const b = boxOf(node), s = b.getSize(v3()), k = s.x >= s.y && s.x >= s.z ? 0 : s.y >= s.z ? 1 : 2, c = b.getCenter(v3()), lo = b.min.getComponent(k), hi = b.max.getComponent(k), r = [0, 0]; for (const m of meshesOf(node)) { const M = toNode(node, m), P = m.geometry.attributes.position; for (let i = 0; i < P.count; i++) { _a.fromBufferAttribute(P, i).applyMatrix4(M); const t = (_a.getComponent(k) - lo) / (hi - lo), j = t < 0.12 ? 0 : t > 0.88 ? 1 : -1; if (j >= 0) { _a.sub(c).setComponent(k, 0); r[j] = Math.max(r[j], _a.length()); } } }
  const at = r[0] >= r[1] ? 0 : 1, ax = v3().setComponent(k, at ? -1 : 1), head = c.clone().setComponent(k, at ? hi : lo); return { ax, head, len: hi - lo };          // ax points from the head to the tip
}
export const nailMesh = () => [mesh(new THREE.CylinderGeometry(0.0012, 0.0012, 0.050, 8).rotateZ(-Math.PI / 2).translate(0.026, 0, 0), plain('steel', '#c3c6c8', 0.32, { metalness: 1 }), null, 'nail'), mesh(new THREE.CylinderGeometry(0.0029, 0.0027, 0.0012, 12).rotateZ(-Math.PI / 2).translate(0.0006, 0, 0), plain('steel', '#c3c6c8', 0.32, { metalness: 1 }), null, 'nail_head'), mesh(new THREE.ConeGeometry(0.0012, 0.004, 8).rotateZ(-Math.PI / 2).translate(0.053, 0, 0), plain('steel', '#c3c6c8', 0.32, { metalness: 1 }), null, 'nail_tip')];
/** Drywall screw, 41 mm, dark: head cone, core, thread as thin rings on a slant. */
export function screwMesh() {
  const m = plain('screw_dark', '#3a3a3c', 0.5, { metalness: 0.8 }), pts = [[0, 0], [0.0041, 0], [0.0040, 0.0008], [0.0024, 0.0030], [0.0015, 0.0052]]; for (let i = 0; i < 10; i++) { const y = 0.0075 + i * 0.0029; pts.push([0.0014, y], [0.0022, y + 0.0012]); } pts.push([0.0013, 0.0375], [0, 0.041]);
  return [mesh(new THREE.LatheGeometry(pts.map(([r, y]) => new THREE.Vector2(r, y)), 10).rotateZ(-Math.PI / 2), m, null, 'screw')];
}
export const hookMesh = () => { const b = plain('brass', '#b08a42', 0.35, { metalness: 1 }), s = plain('steel', '#c3c6c8', 0.32, { metalness: 1 }), parts = [mesh(new THREE.BoxGeometry(0.0088, 0.020, 0.0009).translate(0, -0.002, 0.0006), b, null, 'plate'), mesh(new THREE.BoxGeometry(0.0088, 0.0009, 0.010).translate(0, -0.0125, 0.0055), b, null, 'foot'), mesh(new THREE.BoxGeometry(0.0088, 0.0075, 0.0009).translate(0, -0.0092, 0.0103), b, null, 'lip'), mesh(new THREE.CylinderGeometry(0.0007, 0.0007, 0.024, 6).rotateX(Math.PI / 2 + 0.7).translate(0, 0.0085, 0.0045), s, null, 'nail'), mesh(new THREE.CylinderGeometry(0.0022, 0.0022, 0.003, 10).rotateX(Math.PI / 2 + 0.7).translate(0, 0.0160, 0.0138), b, null, 'nail_head')]; return parts; };
/** Takes one out of its box: a loose thing. */
export function spare(sys, kind, pos) {
  if (kind === 'hook') return loose(sys, { name: 'picture hook', mass: 0.0025, mat: 'metal', meshes: hookMesh(), cols: [{ size: [0.0088, 0.030, 0.014], at: [0, 0.002, 0.006] }], pos, hs: { behavior: 'use_nail', grip: { rot: [0, 0, 0], dist: 0.32 } } });
  const L = kind === 'nail' ? 0.054 : 0.041; return loose(sys, { name: kind, mass: kind === 'nail' ? 0.0026 : 0.0021, mat: 'metal', meshes: kind === 'nail' ? nailMesh() : screwMesh(), cols: [{ size: [L, 0.003, 0.003], at: [L / 2, 0, 0] }], pos, hs: { behavior: 'use_nail', rolls: true } });
}
/** The thing in the hand goes into the surface with its point. */
export function setPeg(sys, rec, point, normal, hostRec) {
  const node = rec.node, hook = /hook/.test(rec.hs.name ?? ''), s = hook ? { ax: v3(0, 0, -1), head: v3(0, 0.016, 0.014), len: 0.022 } : shaftOf(node), moves = hostRec && hostRec.kind !== 'static', host = moves ? hostRec.node : sys.scene; if (sys.grab?.held === node) sys.grab.drop(); sys.physics.remove(node); host.updateWorldMatrix(true, false); _m.copy(host.matrixWorld).invert(); host.add(node);
  const peg = { sys, node, host, hostRec: hostRec ?? null, ground: groundOf(hostRec, normal), p: point.clone().applyMatrix4(_m), n: normal.clone().transformDirection(_m), depth: hook ? 0.004 : 0.005, len: s.len, full: hook ? 0.018 : s.len, kind: hook ? 'hook' : /screw/.test(rec.hs.name ?? '') ? 'screw' : 'nail', bent: 0, bendTo: v3(), ax: s.ax, head: s.head, turn: Math.random() * 6, lean: v3((Math.random() - 0.5) * 0.10, (Math.random() - 0.5) * 0.10, 0) }; pegs.push(peg); pose(peg); adopt(sys, node); return peg;
}
/** Draws the peg at its depth. */
export function pose(peg) {
  const { node, host, n, sys } = peg; host.updateWorldMatrix(true, false); const up = v3(0, 1, 0).transformDirection(_m.copy(host.matrixWorld).invert()); if (peg.kind === 'hook') { node.quaternion.copy(orient(v3(0, 0, 1), n, v3(0, 1, 0), Math.abs(up.dot(n)) > 0.9 ? v3(1, 0, 0) : up)); node.position.copy(peg.p).addScaledVector(n, 0.0004 + 0.5 * (peg.full - peg.depth)); } else {
    const side = Math.abs(n.y) > 0.9 ? v3(1, 0, 0) : up, across = v3().crossVectors(side, n).normalize(), soft = 1 - peg.depth / peg.len, dir = n.clone().multiplyScalar(-1).addScaledVector(side, peg.lean.x * soft + peg.bent * peg.bendTo.x).addScaledVector(across, peg.lean.y * soft + peg.bent * peg.bendTo.y).normalize(), q = orient(peg.ax, dir), roll = new THREE.Quaternion().setFromAxisAngle(peg.ax, peg.turn); node.quaternion.copy(q).multiply(roll); const out = peg.len - peg.depth; node.position.copy(peg.p).addScaledVector(dir, -out).sub(_a.copy(peg.head).applyQuaternion(node.quaternion)); }
  node.updateMatrix(); node.updateMatrixWorld(true); touch(sys, node); return peg;
}
/** Head of the peg in the world. */
export const headOf = (peg, out = v3()) => { peg.node.updateWorldMatrix(true, false); return out.copy(peg.head).applyMatrix4(peg.node.matrixWorld); };
export const normalOf = (peg, out = v3()) => out.copy(peg.n).transformDirection(peg.host.matrixWorld);
export function pegNear(sys, p, r = 0.04, want = null) { let best = null, d = r; for (let i = pegs.length - 1; i >= 0; i--) { const q = pegs[i]; if (q.sys !== sys) continue; if (!q.node.parent || !q.host.parent && q.host !== sys.scene) { pegs.splice(i, 1); continue; } if (want && !want(q)) continue; const l = headOf(q, _a).distanceTo(p); if (l < d) { d = l; best = q; } } return best; }
/** Out of the surface: a loose thing again. */
export function freePeg(peg, push = null) { const { sys, node } = peg, i = pegs.indexOf(peg); if (i >= 0) pegs.splice(i, 1); release(sys, node); sys.scene.attach(node); const r = sys.physics.adopt(node); if (r?.body && push) r.body.setLinvel({ x: push.x, y: push.y, z: push.z }, true); return r; }
/** Holds a picture? */
export const carries = (peg) => !peg.bent && (peg.kind === 'hook' ? peg.depth > 0.012 : peg.depth > 0.018 && peg.len - peg.depth > 0.004);
