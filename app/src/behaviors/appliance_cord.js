// The cord of a kitchen machine. While the machine stands where the house was built with it, the cord is the baked one. As soon as somebody moves the
// machine, a rope takes over: it hangs, drags along the counter, and pulls the plug when it gets too short. Without its plug a machine is dead (powered() in
// appliance_util.js). A click on the plug pulls it out or puts it back. Everything rests again when nothing moves, so five cords cost nothing.
// hs on the root (origin on the cover plate, wall behind it): of (id of the machine), from (exit in its frame), path (27 points, plug first), length, r, tail, leave (direction in which the cord comes out of the plug).
import { THREE, hsOf, partsOf, play, smooth } from './kitchen_util.js';
import { GROUPS } from '../physics/groups.js';

const SIDES = 7, SUB = 2, H = 1 / 120, G = 9.81, TURNS = 14, STIFF = 0.16, REACH = 1.015, BODY = 0.0135, CALM = 6;
const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(), u = new THREE.Vector3(), w = new THREE.Vector3(), t = new THREE.Vector3(), q = new THREE.Quaternion(), q2 = new THREE.Quaternion(), m = new THREE.Matrix4(), m2 = new THREE.Matrix4(), DOWN = new THREE.Vector3(0, -1, 0);
const three = (p, out = new THREE.Vector3()) => out.set(p?.[0] ?? 0, p?.[2] ?? 0, -(p?.[1] ?? 0));

export default {
  name: 'appliance_cord',
  setup(node, hs, sys) {
    this.sys = sys; const p = partsOf(sys, node); this.cord = p.get('cord') ?? null; this.plug = p.get('plug') ?? null; this.of = hs.of ?? ''; this.plugged = hs.plugged !== false; this.from = three(hs.from); this.tail = three(hs.tail ?? [0, -0.017, -0.041]); this.leave = three(hs.leave ?? [0, 0, -1]).normalize(); this.r = hs.r ?? 0.003; this.length = hs.length ?? 0.6; this.active = false; this.machine = null; this.seek = 0; this.rest = 0; this.push = 0; this.mesh = null; this.next = 0; this.still = 0;
    const l = hs.path ?? [], n = (this.n = Math.floor(l.length / 3)); this.P = new Float32Array(n * 3); this.Q = new Float32Array(n * 3); this.floor = new Float32Array(n).fill(-100); node.updateWorldMatrix(true, false); for (let i = 0; i < n; i++) { node.localToWorld(three([l[i * 3], l[i * 3 + 1], l[i * 3 + 2]], a)); a.toArray(this.P, i * 3); a.toArray(this.Q, i * 3); }
    this.seg = this.length / Math.max(n - 1, 1); this.socket = node.localToWorld(this.tail.clone()); this.root = node.getWorldPosition(new THREE.Vector3()); this.out = new THREE.Vector3(0, 0, 1).transformDirection(node.matrixWorld); this.exit = new THREE.Vector3(); this.last = new THREE.Vector3(); this.home = new THREE.Vector3(n ? this.P[(n - 1) * 3] : 0, n ? this.P[(n - 1) * 3 + 1] : 0, n ? this.P[(n - 1) * 3 + 2] : 0);
    if (this.plug) { this.p0 = this.plug.position.clone(); this.q0 = this.plug.quaternion.clone(); }
  },
  dispose() { this.unfeel(); this.mesh?.removeFromParent(); if (this.mesh) { try { this.sys.world?.release?.(this.mesh); } catch { /* optional */ } this.mesh.geometry.dispose(); this.mesh = null; } },
  /** Where the cord leaves the machine now. */
  end(out) { this.machine.updateWorldMatrix(true, false); return this.machine.localToWorld(out.copy(this.from)); },

  update(dt) {
    if (!this.machine || !this.machine.parent) { if ((this.seek -= dt) > 0) return; this.seek = 0.7; const f = this.sys.find?.(this.of); this.machine = f?.node ?? f ?? null; if (!this.machine?.isObject3D) { this.machine = null; return; } this.end(this.last); if (this.n > 1 && this.last.distanceTo(this.home) > 0.02) this.wake(); return; }
    if (this.n < 3) return; this.end(this.exit); const moved = this.exit.distanceTo(this.last);
    if (!this.active) { if (moved < 0.003 && this.push <= 0) return; this.wake(); } this.still += dt; if (moved > 0.0008) this.rest = this.still = 0; this.last.copy(this.exit);
    if (this.plugged && this.exit.distanceTo(this.socket) > this.length * REACH) this.pull(true); if (this.push > 0) this.putIn(dt);
    let fast = 0; const steps = Math.min(4, Math.max(1, Math.round(dt / H))); this.ground(); for (let i = 0; i < steps; i++) fast = this.step(H, (i + 1) / steps); this.draw(); if (!this.plugged || this.push > 0) this.lead();
    this.rest = fast < 0.012 ? this.rest + dt : 0; if ((this.rest > 0.8 || (this.still > CALM && this.plugged)) && this.push <= 0) this.active = false;          // a cord that lies over an edge would tremble for ever
  },
  /** From the baked cord to the rope. */
  wake() { this.active = true; this.rest = this.still = 0; if (this.mesh) return; this.build(); if (this.cord) { this.cord.visible = false; this.sys.world?.touch?.(this.cord); } },

  // ---------------------------------------------------------------- the rope
  /** What is below a few of the points: three rays a picture, one after the other. */
  ground() {
    const { P, floor, n, sys } = this, all = floor[1] < -99; for (let k = 0; k < (all ? n : 3); k++) { const i = this.next; this.next = (i + 1) % n; a.fromArray(P, i * 3); a.y += 0.05; const hit = sys.physics?.raycast?.(a, DOWN, 2.2, { exclude: this.machine }); floor[i] = hit?.point ? hit.point.y : -50; }
  },
  step(h, share) {
    const { P, Q, n, seg, r, floor, out, root } = this, free = !this.plugged && this.push <= 0; let fast = 0;
    for (let i = 0; i < n * 3; i += 3) { const y = i / 3, on = P[i + 1] < floor[y] + r + 0.0012, drag = on ? 0.80 : 0.985; for (let k = 0; k < 3; k++) { const v = (P[i + k] - Q[i + k]) * drag; Q[i + k] = P[i + k]; P[i + k] += v - (k === 1 ? G * h * h : 0); } }
    this.pin(n - 1, this.exit); if (!free) this.pin(0, this.socketNow());
    for (let s = 0; s < TURNS; s++) {
      for (let j = 0; j < n - 1; j++) { const i = s % 2 ? n - 2 - j : j; this.keep(i, i + 1, seg, 0, n, free); } if (s % 4 === 0) for (let i = 0; i < n - 2; i++) this.keep(i, i + 2, seg * 1.93, STIFF, n, free);
    }
    for (let i = 0; i < n; i++) {
      const k = i * 3, body = free && i === 0 ? BODY : r; if (i !== n - 1 && (free || i > 0) && P[k + 1] < floor[i] + body) P[k + 1] = floor[i] + body; const d = (P[k] - root.x) * out.x + (P[k + 1] - root.y) * out.y + (P[k + 2] - root.z) * out.z - r; if (d < 0 && d > -0.3) for (let j = 0; j < 3; j++) P[k + j] -= d * [out.x, out.y, out.z][j];
      const v = Math.hypot(P[k] - Q[k], P[k + 1] - Q[k + 1], P[k + 2] - Q[k + 2]) / h; if (v > fast) fast = v;
    }
    return fast;
  },
  pin(i, p) { const k = i * 3; this.P[k] = p.x; this.P[k + 1] = p.y; this.P[k + 2] = p.z; },
  /** Holds two points at a distance; soft > 0: only pushes them apart, a little (a cord does not fold). */
  keep(i, j, d, soft, n, free) {
    const { P } = this, p = i * 3, k = j * 3, x = P[k] - P[p], y = P[k + 1] - P[p + 1], z = P[k + 2] - P[p + 2], l = Math.hypot(x, y, z) || 1e-6; if (soft && l >= d) return; const g = ((l - d) / l) * (soft || 1), wi = i === 0 && !free ? 0 : 0.5, wj = j === n - 1 ? 0 : 0.5, s = wi + wj; if (!s) return; const f = (g * wi) / s, e = (g * wj) / s; P[p] += x * f; P[p + 1] += y * f; P[p + 2] += z * f; P[k] -= x * e; P[k + 1] -= y * e; P[k + 2] -= z * e;
  },

  // ---------------------------------------------------------------- the picture
  build() {
    const rings = (this.rings = (this.n - 1) * 2 + 1), V = rings * SIDES, g = new THREE.BufferGeometry(), idx = []; for (const [name, k] of [['position', 3], ['normal', 3], ['uv', 2]]) { const x = new THREE.BufferAttribute(new Float32Array(V * k), k); if (k === 3) x.setUsage(THREE.DynamicDrawUsage); g.setAttribute(name, x); }
    const U = g.attributes.uv; for (let i = 0; i < rings; i++) for (let s = 0; s < SIDES; s++) { U.setXY(i * SIDES + s, s / SIDES * 0.019, (i / rings) * this.length); if (i < rings - 1) { const x = i * SIDES + s, y = i * SIDES + ((s + 1) % SIDES); idx.push(x, y, x + SIDES, y, y + SIDES, x + SIDES); } } g.setIndex(idx); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1);
    let mat = null; this.cord?.traverse?.((x) => { if (!mat && x.isMesh) mat = x.material; }); mat ??= new THREE.MeshStandardMaterial({ name: 'k_rubber_black', color: '#151515', roughness: 0.7 }); const mesh = (this.mesh = new THREE.Mesh(g, Array.isArray(mat) ? mat[0] : mat)); mesh.name = 'cord_rope'; mesh.castShadow = true; mesh.frustumCulled = false; mesh.raycast = () => {}; this.draw(); this.sys.scene.add(mesh); mesh.updateMatrixWorld(true); try { this.sys.world?.adopt?.(mesh); } catch { /* keeps its material */ }
  },
  /** A round skin over the points, with one point more between two of them. */
  draw() {
    const g = this.mesh?.geometry; if (!g) return; const { P, n, rings, r } = this, X = g.attributes.position.array, N = g.attributes.normal.array, at = (i, o) => o.fromArray(P, Math.min(Math.max(i, 0), n - 1) * 3); u.set(0, 0, 0); b.set(0, 0, 0);
    for (let i = 0; i < rings; i++) {
      const k = i >> 1; at(k, a); if (i & 1) { at(k + 1, c); a.add(c).multiplyScalar(0.5625); at(k - 1, c); a.addScaledVector(c, -0.0625); at(k + 2, c); a.addScaledVector(c, -0.0625); } b.add(a);
      at(i & 1 ? k + 1 : k + 1, t); at(i & 1 ? k : k - 1, c); t.sub(c).normalize(); if (u.lengthSq() < 0.5) { u.set(0, 1, 0); if (Math.abs(t.y) > 0.9) u.set(1, 0, 0); } u.addScaledVector(t, -u.dot(t)).normalize(); w.crossVectors(t, u);
      for (let s = 0; s < SIDES; s++) { const f = (s / SIDES) * 6.28319, x = Math.cos(f), y = Math.sin(f), o = (i * SIDES + s) * 3; N[o] = u.x * x + w.x * y; N[o + 1] = u.y * x + w.y * y; N[o + 2] = u.z * x + w.z * y; X[o] = a.x + N[o] * r; X[o + 1] = a.y + N[o + 1] * r; X[o + 2] = a.z + N[o + 2] * r; }
    }
    g.attributes.position.needsUpdate = g.attributes.normal.needsUpdate = true; g.boundingSphere.center.copy(b.multiplyScalar(1 / rings)); g.boundingSphere.radius = this.length;
  },
  /** The loose plug hangs at the end of its cord, or slides into the wall. */
  lead() {
    if (!this.plug) return; a.fromArray(this.P, 0); b.fromArray(this.P, 3).sub(a); if (b.lengthSq() < 1e-8) b.copy(DOWN); b.normalize(); q.setFromUnitVectors(this.leave, b); if (this.push > 0) { this.node.getWorldQuaternion(q2); q.slerp(q2, smooth(0.2, 0.9, 1 - this.push / 0.45)); }
    b.copy(this.tail).applyQuaternion(q); a.sub(b); m.compose(a, q, w.set(1, 1, 1)); this.place(m);
  },
  /** What the hand finds of the loose plug: a sensor that goes along with it. The collider of the asset stays at the outlet, there one puts the plug back. */
  feel() {
    const ph = this.sys.physics, R = this.sys.RAPIER; if (this.grip || !this.plug || !ph?.world?.createRigidBody || !R?.RigidBodyDesc) return; const b = ph.world.createRigidBody(R.RigidBodyDesc.kinematicPositionBased()), k = ph.world.createCollider(R.ColliderDesc.cuboid(0.018, 0.022, 0.014).setTranslation(0, -0.005, 0.012).setSensor(true).setDensity(0).setCollisionGroups(GROUPS.pick), b);
    ph.rec?.(k, { kind: 'pick', node: this.plug, mat: 'plastic', room: this.room ?? null, body: null }); this.grip = { b, k };
  },
  unfeel() { const g = this.grip, ph = this.sys.physics; if (!g) return; this.grip = null; ph?.recs?.delete(g.k.handle); if (g.b.isValid?.() ?? true) ph?.world?.removeRigidBody(g.b); },
  place(world) { const n = this.plug; n.parent.updateWorldMatrix(true, false); m2.copy(n.parent.matrixWorld).invert().multiply(world).decompose(n.position, n.quaternion, w); n.updateMatrix(); n.matrixWorldNeedsUpdate = true; this.sys.world?.touch?.(n); this.feel(); if (this.grip) { this.grip.b.setTranslation(a, false); this.grip.b.setRotation(q, false); } },

  // ---------------------------------------------------------------- in and out
  socketNow() { if (this.push <= 0) return this.socket; const k = smooth(0, 1, 1 - this.push / 0.45); return c.copy(this.start).lerp(b.copy(this.socket).addScaledVector(this.out, 0.03 * (1 - smooth(0.6, 1, k))), Math.min(1, k * 1.25)); },
  pull(torn = false) {
    if (!this.plugged) return; this.plugged = false; this.wake(); play(this.sys, 'plug_pop', this.plug ?? this.node, torn ? 0.8 : 0.5, 0.95 + 0.1 * Math.random()); const v = torn ? 0.9 : 0.5; for (let k = 0; k < 2; k++) for (let j = 0; j < 3; j++) this.Q[k * 3 + j] = this.P[k * 3 + j] - [this.out.x, this.out.y + 0.15, this.out.z][j] * v * H; this.sys.events?.emit?.('unplugged', { node: this.machine, cord: this.node, torn });
  },
  /** The plug travels from where it lies into its socket. */
  plugIn() { if (this.plugged || this.push > 0 || !this.machine || this.end(a).distanceTo(this.socket) > this.length * 0.985) return false; this.start = new THREE.Vector3().fromArray(this.P, 0); this.push = 0.45; this.wake(); return true; },
  putIn(dt) {
    this.push -= dt; if (this.push > 0) return; this.push = 0; this.plugged = true; this.unfeel(); if (this.plug) { this.plug.position.copy(this.p0); this.plug.quaternion.copy(this.q0); this.plug.updateMatrix(); this.plug.matrixWorldNeedsUpdate = true; this.sys.world?.touch?.(this.plug); } play(this.sys, 'metal_tick', this.plug ?? this.node, 0.4, 0.8); play(this.sys, 'relay', this.plug ?? this.node, 0.25, 0.8); this.sys.events?.emit?.('plugged', { node: this.machine, cord: this.node });
  },
  interact(kind, ev) { if (kind !== 'use' || ev.tool || ev.held || ev.part !== 'plug') return false; if (this.plugged) this.pull(); else this.plugIn(); return true; },
  prompt(ev) { return ev.held || ev.part !== 'plug' ? null : this.plugged ? 'Pull the plug' : this.push > 0 ? '' : this.machine && this.end(a).distanceTo(this.socket) > this.length * 0.985 ? 'The cord is too short here' : 'Plug it in'; },
};
