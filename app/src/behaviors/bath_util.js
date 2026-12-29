// Shared by the bathroom behaviours (shower, faucet with a hand shower, exhaust fan). No default export: the registry skips this file.
//   airOf(sys, room)    how damp a bathroom is: hot water adds, the exhaust fan and time take it away
//   Drips               what still falls out of a spout or a head after the water is off, or for ever when the valve leaks
//   HandShower          a head on a metal hose: taken with a click it follows the view and sprays there, pulled with the mouse it follows the hand;
//                       the hose is a rope of points that hangs, lies on the floor and stays in front of the wall
import { THREE, clamp, hsOf, play, smooth, thermalOf } from './kitchen_util.js';

const UP = new THREE.Vector3(0, 1, 0), DOWN = new THREE.Vector3(0, -1, 0), a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(), d = new THREE.Vector3(), t = new THREE.Vector3(), q = new THREE.Quaternion(), q2 = new THREE.Quaternion(), m = new THREE.Matrix4(), m2 = new THREE.Matrix4();

// ------------------------------------------------------------------ damp air

const AIR = new WeakMap(), DRY = 420, FANNED = 55;                             // seconds until a third is left, without and with a fan
/** Damp air of one room, 0 dry .. 1 fog on the mirror. Nobody has to call it every frame: it dries by the clock. */
class Air {
  constructor(sys) { this.sys = sys; this.w = 0; this.t = sys.time ?? 0; this.fan = 0; }
  dry() { const n = this.sys.time ?? 0, s = Math.max(0, n - this.t); this.t = n; if (s > 0) this.w *= Math.exp(-s * (1 / DRY + this.fan / FANNED)); return this.w; }
  get wet() { return this.dry(); }
  /** litres of water with a warmth 0..1 have run through this air. */
  add(litres, hot) { this.dry(); this.w = Math.min(1, this.w + litres * hot * 0.085 * (1 - this.w)); }
}
export function airOf(sys, room) { let l = AIR.get(sys); if (!l) AIR.set(sys, (l = new Map())); const k = room ?? 'house'; let r = l.get(k); if (!r) l.set(k, (r = new Air(sys))); return r; }

// ------------------------------------------------------------------ drips

/** What hangs in the pipe comes out in drops, faster at first. `every` [a, b]: it never stops (a worn washer). */
export class Drips {
  constructor(sys, node, { radius = 0.004, drops = 16, first = 0.12 } = {}) { this.sys = sys; this.node = node; this.radius = radius; this.n = drops; this.first = first; this.left = 0; this.wait = 0; this.every = null; this.count = 0; }
  /** The water was shut: `full` 0..1, how much is left in the head. */
  start(full = 1) { this.left = Math.round(this.n * clamp(full)); this.wait = this.first; }
  stop() { this.left = 0; }
  update(dt) {
    const l = this.every; if (this.left <= 0 && !l) return; if ((this.wait -= dt) > 0) return;
    if (this.left > 0) { this.left--; this.wait = this.first * 1.45 ** (this.n - this.left) * (0.6 + 0.8 * Math.random()); if (this.wait > 9) this.left = 0; } else this.wait = l[0] + (l[1] - l[0]) * Math.random();
    const fx = this.sys.fx; if (!this.node || !fx?.drop) return; this.node.getWorldPosition(a); const r = this.radius * Math.sqrt(Math.random()), w = Math.random() * 6.283; a.x += Math.cos(w) * r; a.z += Math.sin(w) * r; a.y -= 0.004; this.count++; fx.drop(a, 5.5e-8 * (0.8 + 0.5 * Math.random()));
  }
}

// ------------------------------------------------------------------ what stands in the spray

/** How far the line of sight through `point` passes a small button at `node` (or a world point): buttons without a collider of their own are found this way, whatever box the ray met. */
export function offSight(sys, point, node) { const e = sys.camera; if (!e || !node || !point) return Infinity; a.setFromMatrixPosition(e.matrixWorld); b.subVectors(point, a); if (b.lengthSq() < 1e-8) return Infinity; b.normalize(); (node.isVector3 ? c.copy(node) : node.getWorldPosition(c)).sub(a); return c.addScaledVector(b, -c.dot(b)).length(); }

/** What a stream or a jet meets hears about it: {node, litres, receiver}. A hot pan hisses, a dirty plate gets clean, a cup gets water of this temperature. */
export function washed(sys, e, warmth) { const r = e.node ? sys.physics?.recOf?.(e.node) : null; if (r?.kind === 'prop') thermalOf(sys).wetted(r, warmth, e.litres, !!e.receiver); const l = e.node && sys.interact?.registry?.byNode?.get?.(e.node); if (l) for (const i of l) i.rinsed?.(warmth, e.litres); }

/** Things under a head get wet, warm and clean: twice a second one look along one of its jets (once a second while only the tub or the floor is there), and the water of that time goes to what it meets. */
export class Rinse {
  /** tell({node, litres, receiver}). own: the shower itself is not in its own way. */
  constructor(sys, own, tell) { this.sys = sys; this.tell = tell; this.t = 0; this.every = 0.5; this.i = 0; this.e = { node: null, litres: 0, receiver: null }; this.opt = { filter: (r) => { let n = r.node; while (n && n !== own) n = n.parent; return !n; } }; }
  update(dt, rose, outlet, flow) {
    const l = rose?.hits; if (!(flow > 0) || !l?.length || !outlet || (this.t += dt) < this.every) return; const s = Math.min(this.t, 1.2), h = l[(this.i = (this.i + 17) % l.length)]; this.t = 0; if (!h.hit) return;
    outlet.getWorldPosition(a); b.subVectors(h.point, a); const far = b.length(); if (far < 0.04) return; const x = this.sys.physics?.raycast?.(a, b.divideScalar(far), far + 0.06, this.opt); if (!x?.node) return; const e = this.e; e.node = x.node; e.litres = flow * s; e.receiver = h.receiver; this.every = x.rec?.kind === 'prop' ? 0.5 : 1; this.tell(e);
  }
}

// ------------------------------------------------------------------ hose

const N = 22, SUB = 2, RINGS = (N - 1) * SUB + 1, ROUND = 10;
/** Tube along the points of a rope, as fine as the modelled hose. */
class Tube {
  constructor(sys, r, material, own) {
    this.sys = sys; this.r = r; this.own = own; const g = (this.geometry = new THREE.BufferGeometry()), V = RINGS * (ROUND + 1), idx = [], uv = new Float32Array(V * 2); this.pos = new Float32Array(V * 3); this.nor = new Float32Array(V * 3); this.uv = uv;
    for (let i = 0; i < RINGS - 1; i++) for (let k = 0; k < ROUND; k++) { const p = i * (ROUND + 1) + k; idx.push(p, p + 1, p + ROUND + 1, p + 1, p + ROUND + 2, p + ROUND + 1); }
    g.setIndex(idx); g.setAttribute('position', new THREE.BufferAttribute(this.pos, 3).setUsage(THREE.DynamicDrawUsage)); g.setAttribute('normal', new THREE.BufferAttribute(this.nor, 3).setUsage(THREE.DynamicDrawUsage)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); g.boundingSphere = new THREE.Sphere();
    const mesh = (this.mesh = new THREE.Mesh(g, material)); mesh.name = 'shower_hose'; mesh.castShadow = mesh.receiveShadow = true; mesh.visible = false; mesh.raycast = () => {}; sys.scene.add(mesh); if (own) { try { sys.world?.adopt?.(mesh); } catch { /* plain material */ } }
  }
  /** U round the hose, V along it, in metres, as hl.sweep writes them. */
  measure(length) { const n = 2 * Math.PI * this.r; for (let i = 0; i < RINGS; i++) for (let k = 0; k <= ROUND; k++) { const o = (i * (ROUND + 1) + k) * 2; this.uv[o] = (k / ROUND) * n; this.uv[o + 1] = (i / (RINGS - 1)) * length; } this.geometry.attributes.uv.needsUpdate = true; }
  draw(P) {
    const { pos, nor, r } = this, o0 = P[0], n = d.set(0.31, 0.2, 0.93); let far = 0;
    for (let i = 0; i < RINGS; i++) {
      const s = Math.min(N - 2, Math.floor(i / SUB)), u = i / SUB - s, p1 = P[s], p2 = P[s + 1], p0 = P[Math.max(0, s - 1)], p3 = P[Math.min(N - 1, s + 2)], u2 = u * u, u3 = u2 * u;
      for (const e of 'xyz') { a[e] = 0.5 * (2 * p1[e] + (p2[e] - p0[e]) * u + (2 * p0[e] - 5 * p1[e] + 4 * p2[e] - p3[e]) * u2 + (3 * p1[e] - p0[e] - 3 * p2[e] + p3[e]) * u3); t[e] = p2[e] - p0[e] + 2 * (2 * p0[e] - 5 * p1[e] + 4 * p2[e] - p3[e]) * u + 3 * (3 * p1[e] - p0[e] - 3 * p2[e] + p3[e]) * u2; }
      if (t.lengthSq() < 1e-12) t.copy(DOWN); t.normalize(); a.sub(o0); far = Math.max(far, a.length()); n.addScaledVector(t, -n.dot(t)); if (n.lengthSq() < 1e-8) n.set(t.y, -t.x, 0.01); n.normalize(); c.crossVectors(t, n);
      for (let k = 0; k <= ROUND; k++) { const w = (k / ROUND) * Math.PI * 2, cs = Math.cos(w), sn = Math.sin(w), o = (i * (ROUND + 1) + k) * 3, x = n.x * cs + c.x * sn, y = n.y * cs + c.y * sn, z = n.z * cs + c.z * sn; nor[o] = x; nor[o + 1] = y; nor[o + 2] = z; pos[o] = a.x + x * r; pos[o + 1] = a.y + y * r; pos[o + 2] = a.z + z * r; }
    }
    this.mesh.position.copy(o0); this.geometry.attributes.position.needsUpdate = this.geometry.attributes.normal.needsUpdate = true; this.geometry.boundingSphere.radius = far + 0.02;
  }
  dispose() { if (this.own) { try { this.sys.world?.release?.(this.mesh); } catch { /* gone */ } this.mesh.material.dispose?.(); } this.mesh.removeFromParent(); this.geometry.dispose(); }
}

/** A chain of points with fixed ends. */
class Rope {
  /** own: the shower itself, its parts are no floor for the hose. */
  constructor(length, own) { this.solid = (x) => { let n = x.node; while (n && n !== own) n = n.parent; return !n; }; this.P = Array.from({ length: N }, () => new THREE.Vector3()); this.O = this.P.map((p) => p.clone()); this.floor = new Float32Array(N).fill(-1e9); this.seg = length / (N - 1); this.next = 0; this.still = 0; }
  /** Points at equal distances on a line of points. */
  lay(path) { let L = 0; for (let i = 1; i < path.length; i++) L += path[i].distanceTo(path[i - 1]); let i = 1, s = 0; for (let k = 0; k < N; k++) { const want = (L * k) / (N - 1); while (i < path.length - 1 && s + path[i].distanceTo(path[i - 1]) < want) s += path[i].distanceTo(path[i++ - 1]); this.P[k].lerpVectors(path[i - 1], path[i], clamp((want - s) / (path[i].distanceTo(path[i - 1]) || 1))); this.O[k].copy(this.P[k]); } this.seg = L / (N - 1); this.still = 0; return L; }
  /** ends: where it leaves the wall (straight down) and where it enters the handle (along `into`). wall: {p, n} or null. */
  step(dt, from, to, into, r, wall, ph) {
    const { P, O, seg } = this, h = Math.min(dt, 1 / 30), g = 9.81 * h * h, keep = 0.965; let moved = 0;
    if (ph?.raycast) for (let i = 0; i < 2; i++) { const k = 2 + (this.next = (this.next + 1) % (N - 4)); a.copy(P[k]); a.y += 0.10; const hit = ph.raycast(a, DOWN, 2.6, { filter: this.solid }); this.floor[k] = hit && hit.normal.y > 0.4 ? hit.point.y + r : -1e9; }
    for (let i = 0; i < N; i++) { const p = P[i], o = O[i]; a.copy(p); p.x += (p.x - o.x) * keep; p.y += (p.y - o.y) * keep - g; p.z += (p.z - o.z) * keep; o.copy(a); }
    for (let it = 0; it < 14; it++) {
      P[0].copy(from); P[1].copy(from).addScaledVector(DOWN, seg); P[N - 1].copy(to); P[N - 2].copy(to).addScaledVector(into, seg);
      for (let i = 1; i < N - 2; i++) { const x = P[i], y = P[i + 1]; a.subVectors(y, x); const l = a.length() || 1e-6, e = (l - seg) / l, wx = i === 1 ? 0 : i + 1 === N - 2 ? 1 : 0.5, wy = i + 1 === N - 2 ? 0 : i === 1 ? 1 : 0.5; x.addScaledVector(a, e * wx); y.addScaledVector(a, -e * wy); }
      for (let i = 1; i < N - 1; i++) { const x = P[i - 1], y = P[i + 1]; a.subVectors(y, x); const l = a.length() || 1e-6, least = seg * 1.78; if (l < least) { const e = (0.5 * (l - least)) / l * 0.6; if (i - 1 > 1) x.addScaledVector(a, e); if (i + 1 < N - 2) y.addScaledVector(a, -e); } }                        // a wound metal hose does not fold, it makes a loop
      for (let i = 2; i < N - 2; i++) { const p = P[i]; if (wall) { const s = a.subVectors(p, wall.p).dot(wall.n) - r; if (s < 0) p.addScaledVector(wall.n, -s); } const f = this.floor[i]; if (p.y < f && p.y > f - 0.25) { p.y = f; O[i].lerp(p, 0.25); } }
    }
    for (let i = 0; i < N; i++) moved = Math.max(moved, P[i].distanceToSquared(O[i])); this.still = moved < 1e-7 ? this.still + dt : 0;
  }
}

// ------------------------------------------------------------------ hand shower

/** Where the modelled hoses run, root of the asset, three axes (x, up, out of the wall): blender/assets/bath/shower_set.py and tub_filler.py. */
export const HOSES = {
  thermostat: (rim, s) => { const xb = 0.3 * s, xe = xb - 0.105 * s, ze = rim + 0.83; return [[xe, ze - 0.053, 0.036], [xe, ze - 0.12, 0.036], [xe + 0.002 * s, ze - 0.27, 0.037], [xe + 0.016 * s, rim + 0.395, 0.041], [xe + 0.044 * s, rim + 0.342, 0.048], [xe + 0.078 * s, rim + 0.392, 0.058], [xb, rim + 0.55, 0.07], [xb + 0.012 * s, rim + 0.8, 0.084], [xb + 0.014 * s, rim + 1.05, 0.09], [xb + 0.007 * s, rim + 1.27, 0.098], [xb, rim + 1.358, 0.114], [xb, rim + 1.404, 0.104]]; },
  tub: () => [[0, 0.591, -0.06], [0.0005, 0.525, -0.0605], [0.005, 0.39, -0.061], [0.024, 0.24, -0.059], [0.058, 0.167, -0.048], [0.092, 0.215, -0.029], [0.11, 0.345, -0.008], [0.118, 0.505, 0.007], [0.1165, 0.625, 0.012], [0.116, 0.682, 0.012]],
};
const TAIL = -0.088;                                                           // lower end of the handle, along its own axis

export class HandShower {
  /** parts: head (hand_shower), outlet (hand_outlet), hose (the modelled one). path: one of HOSES. tell: hears what the spray hits. wall: has the asset a wall behind it? */
  constructor(sys, node, { head, outlet, hose, path, tell = null, wall = true, max = 0.12, jets = 56, spread = 0.13, speed = 3.7 }) {
    const h = hsOf(sys, head); Object.assign(this, { sys, node, head, outlet, still: hose, wall: wall ? { p: new THREE.Vector3(), n: new THREE.Vector3() } : null, max, jets, spread, speed }); this.reach = h.pull ?? 1; this.look = h.hose ?? { r: 0.0067 }; this.dock = head.position.clone(); this.dockQ = head.quaternion.clone(); this.path = path.map((p) => new THREE.Vector3(...p)); this.local = this.path.map((p) => p.clone());
    this.radius = (outlet && hsOf(sys, outlet).radius) ?? 0.035; this.out = null; this.at = new THREE.Vector3(); this.want = new THREE.Vector3(); this.rot = new THREE.Quaternion(); this.vel = new THREE.Vector3(); this.rope = null; this.tube = null; this.rose = null; this.level = 0; this.from = new THREE.Vector3(); this.tail = new THREE.Vector3(); this.into = new THREE.Vector3(); this.last = new THREE.Vector3(1e9, 0, 0); this.rinse = tell ? new Rinse(sys, node, tell) : null;
    const o = outlet ? outlet.quaternion : q.identity(); this.face = new THREE.Vector3(0, -1, 0).applyQuaternion(o); this.up = UP.clone().addScaledVector(this.face, -this.face.y).normalize(); this.side = new THREE.Vector3().crossVectors(this.face, this.up); this.basis = new THREE.Matrix4().makeBasis(this.face, this.up, this.side).transpose();                                          // out of the holes, along the handle
    this.mouth = outlet ? outlet.position.clone() : new THREE.Vector3(0, 0.15, 0); head.updateWorldMatrix(true, false); this.moved(true);
  }
  get free() { return this.out?.mode === 'free'; }
  dockAt(o) { return this.head.parent.localToWorld(o.copy(this.dock)); }
  /** Has the holder moved (slide bar)? Then the hose goes with it. */
  moved(first = false) { this.head.updateWorldMatrix(true, false); a.setFromMatrixPosition(this.head.matrixWorld); if (first) { this.rest = a.clone(); return false; } return a.distanceToSquared(this.rest) > 1e-7; }
  wake() {
    if (this.rope) return; const M = this.node.matrixWorld; this.node.updateWorldMatrix(true, false); for (let i = 0; i < this.path.length; i++) this.path[i].copy(this.local[i]).applyMatrix4(M); this.rope = new Rope(1, this.node); this.length = this.rope.lay(this.path); let mat = null; this.still?.traverse?.((n) => { mat ??= n.isMesh ? n.material : null; });
    this.tube = new Tube(this.sys, this.look.r ?? 0.0067, mat ?? new THREE.MeshStandardMaterial({ name: this.look.mat ?? 'bath_fixtures_hose', color: 0xb5a078, metalness: 0.9, roughness: 0.34 }), !mat); this.tube.measure(this.length); if (this.wall) { this.wall.n.set(0, 0, 1).transformDirection(M); this.wall.p.setFromMatrixPosition(M); } this.from.copy(this.path[0]);
  }
  take(mode) { if (this.out) { this.out.mode = mode; return; } this.wake(); this.dockAt(this.at); this.want.copy(this.at); this.vel.set(0, 0, 0); this.head.getWorldQuaternion(this.rot); this.out = { mode, base: this.rot.clone() }; play(this.sys, 'spray_undock', this.head, 0.45, 0.8); }
  back() { if (this.out) this.out.mode = 'back'; }

  update(dt, level, hot = 0) {
    this.level = level; const fx = this.sys.fx; if (level > 0 && this.outlet && fx) this.rose ??= fx.shower?.({ from: this.outlet, dir: '-z', radius: this.radius, jets: this.jets, spread: this.spread, speed: this.speed, max: this.max, level: 0, sound: ['faucet_spray', 'shower'] }) ?? null; if (this.rose) { this.rose.level = level; this.rose.hot = hot; this.rinse?.update(dt, this.rose, this.outlet, level * this.max); }
    if (this.out) this.carry(dt); else if (this.moved()) this.wake(); if (!this.rope || (!this.out && this.rope.still > 0.6 && !this.stirred())) return; this.hang(dt);
  }
  stirred() { a.setFromMatrixPosition(this.head.matrixWorld); if (a.distanceToSquared(this.last) < 1e-7) return false; this.last.copy(a); this.rope.still = 0; return true; }
  /** The head in the hand. */
  carry(dt) {
    const o = this.out, cam = this.sys.camera, s = this.sys.grab?.surface, L = this.length * 0.955; this.dockAt(t); this.head.parent.getWorldQuaternion(q).multiply(this.dockQ); const base = this.goal ??= new THREE.Quaternion(); base.copy(q);
    if (o.mode === 'free' && cam) {
      a.set(0, 0, -1).applyQuaternion(cam.quaternion); b.set(1, 0, 0).applyQuaternion(cam.quaternion); const far = s && s.distance < 6 ? s.distance : 3; this.want.copy(cam.position).addScaledVector(a, Math.min(0.46, far * 0.5)).addScaledVector(b, 0.16); this.want.y -= 0.29;
      d.copy(a).multiplyScalar(far).add(cam.position).sub(c.copy(this.mouth).applyQuaternion(this.rot).add(this.at)); if (d.lengthSq() < 0.02) d.copy(a); d.normalize(); c.set(0, 1, 0).addScaledVector(d, -d.y); if (c.lengthSq() < 0.09) { c.set(a.x, 0, a.z).normalize().multiplyScalar(d.y < 0 ? 1 : -1); c.addScaledVector(d, -c.dot(d)); } c.normalize(); m.makeBasis(d, c, b.crossVectors(d, c)); base.setFromRotationMatrix(m.multiply(this.basis));
      if (cam.position.distanceTo(this.from) > this.length + 1.3 || this.sys.grab?.held) this.back();
    }
    if (o.mode === 'back') this.want.copy(t);
    c.set(0, TAIL, 0).applyQuaternion(this.rot); a.copy(this.want).add(c).sub(this.from); if (a.length() > L) this.want.copy(this.from).add(a.setLength(L)).sub(c);                                                                            // no farther than the hose lets it
    const k = 1 - Math.exp(-dt / (o.mode === 'free' ? 0.07 : 0.09)); a.copy(this.at); this.at.lerp(this.want, k); if (dt > 0) this.vel.lerp(a.subVectors(this.at, a).divideScalar(dt), 0.25); const away = this.at.distanceTo(t);
    if (o.mode === 'drag') { b.set(this.vel.z, 0, -this.vel.x); const sway = clamp(b.length() * 0.16, 0, 0.3); if (sway > 0.002) base.premultiply(q2.setFromAxisAngle(b.normalize(), sway)); }
    this.rot.slerp(base, 1 - Math.exp(-dt / 0.08)); if (o.mode === 'back' && away < 0.006) { this.head.position.copy(this.dock); this.head.quaternion.copy(this.dockQ); this.out = null; this.head.updateWorldMatrix(false, true); play(this.sys, 'spray_dock', this.head, 0.55, 0.85); return; }
    const P = this.head.parent; P.updateWorldMatrix(true, false); this.head.position.copy(P.worldToLocal(a.copy(this.at))); m2.extractRotation(P.matrixWorld); this.head.quaternion.copy(q2.setFromRotationMatrix(m2).invert().multiply(this.rot)); this.head.updateWorldMatrix(false, true);
  }
  hang(dt) {
    this.tail.set(0, TAIL, 0).applyMatrix4(this.head.matrixWorld); this.head.getWorldQuaternion(q); this.into.set(0, -1, 0).applyQuaternion(q); const r = this.look.r ?? 0.0067; let left = Math.min(dt, 0.1); while (left > 1e-4) { const h = Math.min(left, 1 / 60); this.rope.step(h, this.from, this.tail, this.into, r, this.wall, this.sys.physics); left -= h; }
    if (this.still) this.still.visible = false; this.tube.mesh.visible = true; this.tube.draw(this.rope.P);
  }
  /** Is this target the hand shower? Its colliders count as those of the holder, so the point decides. In its holder or, while it is away, where it was. */
  mine(ev) {
    if (ev.part === 'hand_shower') return true; if (!ev.point || (ev.joint && ev.part !== 'slider')) return false; this.dockAt(a); this.head.parent.getWorldQuaternion(q).multiply(this.dockQ); b.copy(ev.point).sub(a).applyQuaternion(q.invert());
    return (b.y > TAIL - 0.01 && b.y < this.mouth.y && Math.hypot(b.x, b.z) < 0.026) || b.distanceTo(this.mouth) < 0.066;
  }

  // ---------------------------------------------------------------- hands: the behaviour hands these on
  interact(kind, ev) {
    if (kind === 'press') { if (ev.held || this.free || !this.mine(ev)) return false; this.take('drag'); return true; }
    if (kind === 'drag') { if (this.out?.mode !== 'drag') return false; if (ev.delta) this.want.add(ev.delta); return true; }
    if (kind === 'release') { if (this.out?.mode !== 'drag') return false; if (ev.click) this.take('free'); else this.back(); return true; }
    if (kind === 'use' && (this.mine(ev) || (this.free && ev.part === 'slider'))) { if (this.out) this.back(); else if (ev.held) return false; else this.take('free'); return true; } return false;
  }
  prompt(ev) { return this.mine(ev) || (this.free && ev.part === 'slider') ? (this.out ? 'Put back the hand shower' : 'Take the hand shower') : null; }
  dispose() { this.rose?.dispose?.(); this.tube?.dispose(); if (this.still) this.still.visible = true; }
}
export const warm = (C) => smooth(34, 46, C);
