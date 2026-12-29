// A bunch of keys at a lock (door_lock.js): the one key that fits goes into the keyway, the ring hangs from its bow and the other keys hang from the ring.
// Read from the shape, whatever asset it is: small/key_ring (flat, spread), mud/keys (hanging), the bunch in the foyer dish. No default export: the registry skips this file.
import * as THREE from 'three';
import { islands, matName, meshFrom } from './use_common.js';

const SOFT = /leather|fabric|web|ticking|paper|card|rubber|soft|plastic|print/i, SPREAD = 0.15, GAP = 0.0026;                  // no key is made of these; radians and metres between keys that hang beside each other
const _a = new THREE.Vector3(), _b = new THREE.Vector3(), _q = new THREE.Quaternion(), Z = new THREE.Vector3(0, 0, 1), made = new WeakMap();

/** Every corner of an island, in the frame of the thing. */
const corners = (e, fn) => { for (const i of e.tris) fn(_b.set(e.xyz[i * 3], e.xyz[i * 3 + 1], e.xyz[i * 3 + 2])); };
/** The ring: round, flat, and nothing in the middle (a round tag is full). */
function isRing(e) {
  const q = e.box.getSize(_a).toArray().sort((x, y) => y - x); if (!(q[0] > 0.024 && q[0] < 0.045 && q[1] / q[0] > 0.86 && q[2] < 0.35 * q[0])) return false;
  const c = e.box.getCenter(new THREE.Vector3()); let near = 1; corners(e, (p) => { near = Math.min(near, p.distanceTo(c)); }); return near > 0.36 * q[0];
}

/** Turns a key upright into its own axes: flat side to X, blade along Y. Its normal is that of its largest flat side, its length the main axis of its area (keys lie on a ring at any angle). */
function straight(l) {
  const A = new THREE.Vector3(), C = new THREE.Vector3(), D = new THREE.Vector3(), N = new THREE.Vector3(), m = new THREE.Vector3(), each = (fn) => { for (const e of l) for (let t = 0; t + 2 < e.tris.length; t += 3) { const [i, j, k] = [e.tris[t] * 3, e.tris[t + 1] * 3, e.tris[t + 2] * 3], P = e.xyz; A.set(P[i], P[i + 1], P[i + 2]); C.set(P[j] - A.x, P[j + 1] - A.y, P[j + 2] - A.z); D.set(P[k] - A.x, P[k + 1] - A.y, P[k + 2] - A.z); m.copy(A).multiplyScalar(3).add(C).add(D).divideScalar(3); C.cross(D); fn(C, m); } };
  let big = 0; each((c) => { const s = c.length(); if (s > big) { big = s; N.copy(c); } }); N.normalize(); const sum = new THREE.Vector3(); each((c) => { const d = c.dot(N), s = c.length(); if (Math.abs(d) > 0.985 * s) sum.addScaledVector(c, Math.sign(d)); }); N.copy(sum).normalize();
  const p = new THREE.Vector3(Math.abs(N.x) < 0.8 ? 1 : 0, Math.abs(N.x) < 0.8 ? 0 : 1, 0).cross(N).normalize(), q = new THREE.Vector3().crossVectors(N, p); let W = 0, x = 0, y = 0, xx = 0, yy = 0, xy = 0;
  each((c, o) => { const a = Math.abs(c.dot(N)), X = o.dot(p), Y = o.dot(q); W += a; x += a * X; y += a * Y; xx += a * X * X; yy += a * Y * Y; xy += a * X * Y; }); x /= W; y /= W; const th = 0.5 * Math.atan2(2 * (xy / W - x * y), xx / W - x * x - (yy / W - y * y)), d = p.multiplyScalar(Math.cos(th)).addScaledVector(q, Math.sin(th));
  return new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(N, d, new THREE.Vector3().crossVectors(N, d))).invert();
}

/**
 * {show, key, hang}: show = everything, key = the key alone (door_lock turns it into the lock), hang = what follows the bow, its origin is the hole of the bow.
 * Null when the thing is no bunch: a single key, a card. `want` = "front_door": a mesh of that name wins, else the brass one of the usual size.
 */
export function bunchOf(real, want = '') {
  if (made.has(real)) return made.get(real); let out = null; const src = real.clone(true); src.visible = true; src.traverse((n) => { if (/^key_\d+$/.test(n.name)) n.quaternion.identity(); });          // use_keys.js lets them swing: back to how they were modelled
  const list = islands(src), ring = list.filter(isRing).sort((x, y) => y.tris.length - x.tris.length)[0];
  if (ring && list.length > 1) {
    const s = ring.box.getSize(new THREE.Vector3()), k = [0, 1, 2].sort((x, y) => s.getComponent(x) - s.getComponent(y))[0], n = new THREE.Vector3().setComponent(k, 1), u = new THREE.Vector3().setComponent((k + 1) % 3, 1), w = new THREE.Vector3().crossVectors(n, u), c = ring.box.getCenter(new THREE.Vector3()), R = Math.max(s.x, s.y, s.z) / 2;
    const groups = [], body = [ring], turn = (x) => Math.atan2(Math.sin(x), Math.cos(x)), far = (e) => e.box.getCenter(_a).distanceTo(c);
    for (const e of list.filter((x) => x !== ring).sort((x, y) => far(y) - far(x))) { if (far(e) < 0.004) { body.push(e); continue; } e.box.getCenter(_a).sub(c); const a = Math.atan2(_a.dot(w), _a.dot(u)), g = groups.find((x) => Math.abs(turn(x.a - a)) < 0.24); if (g) g.l.push(e); else groups.push({ a, l: [e] }); }
    let best = null, least = 1; const word = want.split('_')[0];
    for (const g of groups) {
      const r = [Infinity, -Infinity, Infinity, -Infinity, Infinity, -Infinity], co = Math.cos(g.a), si = Math.sin(g.a); for (const e of g.l) corners(e, (p) => { p.sub(c); const x = p.dot(u), y = p.dot(w), z = p.dot(n), l = x * co + y * si, t = y * co - x * si; r[0] = Math.min(r[0], l); r[1] = Math.max(r[1], l); r[2] = Math.min(r[2], t); r[3] = Math.max(r[3], t); r[4] = Math.min(r[4], z); r[5] = Math.max(r[5], z); });
      g.z = (r[4] + r[5]) / 2; g.thick = r[5] - r[4]; const long = r[1] - r[0], wide = Math.hypot(r[3] - r[2], r[5] - r[4]), names = g.l.map((e) => `${e.mesh.name} ${matName(e.mesh)}`).join(' '); if (long < 0.030 || long > 0.068 || wide < 0.008 || wide > 0.034 || SOFT.test(names)) continue;
      const score = Math.abs(wide - 0.022) + (/brass/i.test(names) ? 0 : 0.004) - (word && names.includes(`key_${word}`) ? 1 : 0); if (score < least) { least = score; best = g; }
    }
    if (best) {
      const group = (l, name) => { const g = new THREE.Group(), by = new Map(); g.name = name; for (const e of l) { const m = by.get(e.mesh); if (m) m.push(e); else by.set(e.mesh, [e]); } for (const [m, x] of by) { const o = meshFrom(src, m, x); o.layers.set(0); g.add(o); } return g; };
      const show = new THREE.Group(), hang = new THREE.Group(), rest = new THREE.Group(), others = groups.filter((g) => g !== best).sort((x, y) => turn(x.a - best.a) - turn(y.a - best.a)); show.name = 'key_in_lock';
      // the ring hangs parallel to the door: its plane (u, w) becomes (X, Y), the place where the key was becomes its top
      rest.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(u, w, n)).invert(); rest.add(group(body, 'ring')); const flat = others.every((g) => g.thick < 0.008);          // a bunch that lies spread out is hung up, one behind the other; one that was modelled hanging stays as it is
      others.forEach((g, i) => { const o = group(g.l, 'other'), j = i - (others.length - 1) / 2; if (flat) { o.quaternion.setFromAxisAngle(n, turn(-Math.PI / 2 + j * SPREAD - g.a)); o.position.copy(c).sub(_a.copy(c).applyQuaternion(o.quaternion)).addScaledVector(n, j * GAP - g.z); } rest.add(o); });
      rest.position.copy(c).applyQuaternion(rest.quaternion).negate(); rest.position.y -= R; hang.add(rest); const key = new THREE.Group(), own = group(best.l, 'blade'); own.quaternion.copy(straight(best.l)); key.add(own); show.add(key, hang); out = { show, key, hang, t: 0 };
    }
  }
  made.set(real, out); return out;
}
/** The key turns, the bunch stays below it and sways a little. angle = the turn of the lock. */
export function sway(b, dt, angle) { b.t += dt; b.hang.quaternion.copy(_q.setFromAxisAngle(Z, -0.8 * angle + 0.22 * Math.exp(-2.6 * b.t) * Math.sin(13 * b.t))); }
