// Faucets: kitchen (side lever, stream or spray, spray head on a hose), bath and laundry (one lever, or a hot and a cold handle).
// Lever angle = flow, lever turn = temperature; hot water needs a moment until it arrives, then it steams.
// The spray head comes out with the mouse held down, or with a click: then it follows the view until the next click on the faucet.
// The lift rod behind a bath spout closes the pop-up drain of the basin under it: rod up = drain shut. It has no collider of its own, the point decides.
import { named } from './appliance_util.js';
import { offSight } from './bath_util.js';
import { THREE, Wires, clamp, ease, hsOf, lerp, partsOf, play, smooth, thermalOf } from './kitchen_util.js';

const FLOW = { kitchen: 0.114, bath: 0.076, bar: 0.076, laundry: 0.14, utility: 0.14, tub: 0.3 };      // litres per second, fully open
const COLD = 14, HOT = 53, PIPE = 0.55;                                                       // °C, and litres of cold water that stand in the pipe
const STOPPER = { part: 'stopper', held: null }, UP = new THREE.Vector3(0, 1, 0), DOWN = new THREE.Vector3(0, -1, 0), home = new THREE.Vector3(), end = new THREE.Vector3(), a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(), t = new THREE.Vector3(), n = new THREE.Vector3(), q = new THREE.Quaternion(), q2 = new THREE.Quaternion(), m = new THREE.Matrix4();

/** The hose between the spout and the head: a curve that leaves both ends straight. */
class Hose {
  constructor(sys, r, material) {
    const S = (this.S = 18), R = (this.R = 8); this.r = r; const g = (this.geometry = new THREE.BufferGeometry()), idx = [], uv = new Float32Array((S + 1) * (R + 1) * 2); this.pos = new Float32Array((S + 1) * (R + 1) * 3); this.nor = new Float32Array(this.pos.length);
    for (let i = 0; i < S; i++) for (let k = 0; k < R; k++) { const p = i * (R + 1) + k; idx.push(p, p + 1, p + R + 1, p + 1, p + R + 2, p + R + 1); } for (let i = 0; i <= S; i++) for (let k = 0; k <= R; k++) { uv[(i * (R + 1) + k) * 2] = k / R; uv[(i * (R + 1) + k) * 2 + 1] = i / 2; }
    g.setIndex(idx); g.setAttribute('position', new THREE.BufferAttribute(this.pos, 3)); g.setAttribute('normal', new THREE.BufferAttribute(this.nor, 3)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); g.boundingSphere = new THREE.Sphere();
    this.mesh = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ name: material, color: 0x9a9a98, metalness: 0.85, roughness: 0.42 })); this.mesh.name = 'faucet_hose'; this.mesh.castShadow = this.mesh.receiveShadow = true; this.mesh.visible = false; this.mesh.raycast = () => {}; sys.scene.add(this.mesh); try { sys.world?.adopt?.(this.mesh); } catch { /* plain material */ } this.sys = sys;
  }
  /** World points and directions of both ends. */
  bend(p0, d0, p1, d1) {
    const { S, R, r, pos, nor } = this, L = p0.distanceTo(p1), h = 0.02 + 0.55 * L; this.mesh.position.copy(p0); this.mesh.visible = L > 0.004; if (!this.mesh.visible) return; const x = this._x ??= [0, 1, 2, 3].map(() => new THREE.Vector3()); x[0].set(0, 0, 0); x[1].copy(d0).multiplyScalar(h); x[3].copy(p1).sub(p0); x[2].copy(x[3]).addScaledVector(d1, h); n.set(0.31, 0.2, 0.93);
    for (let i = 0; i <= S; i++) {
      const u = i / S, v = 1 - u; a.set(0, 0, 0).addScaledVector(x[0], v * v * v).addScaledVector(x[1], 3 * v * v * u).addScaledVector(x[2], 3 * v * u * u).addScaledVector(x[3], u * u * u); t.set(0, 0, 0).addScaledVector(b.subVectors(x[1], x[0]), 3 * v * v).addScaledVector(b.subVectors(x[2], x[1]), 6 * v * u).addScaledVector(b.subVectors(x[3], x[2]), 3 * u * u).normalize();
      n.addScaledVector(t, -n.dot(t)).normalize(); c.crossVectors(t, n); for (let k = 0; k <= R; k++) { const w = (k / R) * Math.PI * 2, cs = Math.cos(w), sn = Math.sin(w), o = (i * (R + 1) + k) * 3; for (let e = 0; e < 3; e++) { const N = n.getComponent(e) * cs + c.getComponent(e) * sn; nor[o + e] = N; pos[o + e] = a.getComponent(e) + N * r; } }
    }
    this.geometry.attributes.position.needsUpdate = this.geometry.attributes.normal.needsUpdate = true; this.geometry.boundingSphere.center.copy(x[3]).multiplyScalar(0.5); this.geometry.boundingSphere.radius = L + h;
  }
  dispose() { try { this.sys.world?.release?.(this.mesh); } catch { /* gone */ } this.mesh.removeFromParent(); this.geometry.dispose(); }
}

/** Share of the full flow for a lever position 0..1: the first few degrees do nothing. */
export const flowAt = (x) => { x = clamp((x - 0.05) / 0.9); return x <= 0 ? 0 : 0.06 + 0.94 * x ** 1.35; };

/** Between 0.6 % and 5 % of its way no stream runs but the seat is not pressed shut: it drips (life_water.js). Then a click pushes the lever home instead of opening it. */
const loose = (j) => !!j && j.turned > 0.006 && j.turned <= 0.05, HANDLE = /^(lever|handle_hot|handle_cold)$/;
/** The way of the lift rod, and how far from it the basin may be, metres. */
const LIFT = 0.012, NEAR = 0.45;
/** Pot filler over the range: two arms in a row. SWUNG: degrees of both that bring the outlet over the front right burner; FAR: beyond this the second arm could go into the wall. */
const SWUNG = [88, 142], FAR = 110;

export default {
  name: 'faucet',
  setup(node, hs, sys) {
    this.sys = sys; this.parts = partsOf(sys, node); this.wires = new Wires(sys); const g = (k) => this.parts.get(k) ?? null; this.lever = g('lever'); this.temp = g('lever_temp'); this.hot = g('handle_hot'); this.cold = g('handle_cold'); this.outlet = g('outlet'); this.spout = g('spout'); this.head = g('spray_head'); this.arm = g('arm');
    this.max = hs.flow ?? FLOW[hs.kind] ?? FLOW.bath; this.side = Math.sign(hs.hot ?? 1) || 1; this.radius = (this.outlet && hsOf(sys, this.outlet).radius) ?? 0.0075; this.flow = 0; this.C = COLD; this.warmth = COLD; this.drawn = 0; this.spray = false; this.tap = this.rose = null;
    this.out = null; if (this.head) { const h = hsOf(sys, this.head), o = this.outlet; this.reach = h.pull ?? 0.38; this.hoseLook = h.hose ?? { r: 0.0065, mat: 'surfaces_braid' }; this.dock = this.head.position.clone(); this.dockQ = this.head.quaternion.clone(); this.at = new THREE.Vector3(); this.want = new THREE.Vector3(); this.vel = new THREE.Vector3(); this.len = 0.109; if (o) { a.set(0, 0, 0); let x = o; while (x && x !== this.head) { a.add(x.position); x = x.parent; } if (x) this.len = a.length() || 0.109; } }
    this.wires.on(g('btn_spray'), 'press', () => { this.spray = !this.spray; });
    this.rod = g('lift_rod'); this.sink = null; this.seekT = 0; if (this.rod) { this.rodY = this.rod.position.y; this.rodAt = 0; this.rod.geometry?.computeBoundingBox?.(); this.rodTop = this.rod.geometry?.boundingBox?.max.y ?? 0.067; }
  },

  // ---------------------------------------------------------------- water
  /** Flow 0..1 and mixture 0 cold .. 1 hot, from whatever handles there are. */
  handles() {
    if (this.hot || this.cold) { const h = flowAt(this.wires.joint(this.hot)?.turned ?? 0), k = flowAt(this.wires.joint(this.cold)?.turned ?? 0); this.mix = h + k > 0 ? h / (h + k) : 0; return Math.min(1, (h + k) * 0.62); }
    const j = this.wires.joint(this.lever), k = this.wires.joint(this.temp); if (k) { const x = clamp((k.value - k.min) / (k.max - k.min || 1)); this.mix = smooth(0.08, 0.92, this.side > 0 ? x : 1 - x); } else this.mix = this.arm ? 0 : 0.4; return j ? flowAt(j.turned) : 0;
  },
  update(dt) {
    this.wires.link(); if (this.arm && !this.armed) this.armed = !!this.arms(); thermalOf(this.sys).update(); const f = this.handles() * this.max, fx = this.sys.fx, on = f > 0; if (!on && this.flow > 0 && !this.out) this.spray = false; this.flow = f;
    if (on) this.drawn = Math.min(this.drawn + f * this.mix * dt, PIPE * 1.4); else this.drawn = Math.max(0, this.drawn - (PIPE * dt) / 260);
    this.C = lerp(COLD, HOT, this.mix * smooth(PIPE * 0.45, PIPE, this.drawn)); this.warmth = ease(this.warmth, this.C, dt, 0.8); const steam = smooth(40, 52, this.warmth) * 0.55, spray = on && this.spray;
    if (on && this.outlet && fx) {
      if (!spray) this.tap ??= fx.water?.({ from: this.outlet, dir: '-z', radius: this.radius, flow: 0, air: 0.55, onHit: (e) => this.wash(e) }) ?? null;
      else this.rose ??= fx.shower?.({ from: this.outlet, dir: '-z', radius: 0.0145, jets: 40, spread: 0.10, speed: 3.1, max: this.max * 0.9, level: 0, sound: ['faucet_spray', 'shower'] }) ?? null;
    }
    if (this.tap) { this.tap.flow = spray ? 0 : f; this.tap.hot = steam; } if (this.rose) { this.rose.level = spray ? f / this.max : 0; this.rose.hot = steam; }
    if (this.out) this.carry(dt); if (this.rod) this.linkage(dt);
  },

  // ---------------------------------------------------------------- lift rod
  /** The basin under this faucet, looked for once when both are there. */
  basin() {
    if (this.sink?.node?.parent) return this.sink; this.sink = null; let best = NEAR; this.rod.getWorldPosition(a);
    for (const s of named(this.sys, 'sink_basin')) { if (!s.at || !s.plug) continue; s.at.getWorldPosition(b); const d = Math.hypot(a.x - b.x, a.z - b.z); if (d < best) { best = d; this.sink = s; } } return this.sink;
  },
  /** The rod stands up while the drain is shut, also when somebody pressed the stopper itself. */
  linkage(dt) { if (!this.sink?.node?.parent && (this.seekT -= dt) <= 0) { this.seekT = 2; this.basin(); } const to = this.sink && !this.sink.open ? LIFT : 0; if (this.rodAt === to) return; const s = 0.09 * dt; this.rodAt = Math.abs(to - this.rodAt) <= s ? to : this.rodAt + Math.sign(to - this.rodAt) * s; this.rod.position.y = this.rodY + this.rodAt; },
  /** The rod itself, or a look at its knob past the spout, which stands right in front of it. */
  onRod(p) { if (!this.rod || !p) return false; this.rod.worldToLocal(a.copy(p)); if (Math.hypot(a.x, a.z) < 0.011 && a.y > -0.02 && a.y < this.rodTop + 0.008) return true; return offSight(this.sys, p, this.rod.localToWorld(b.set(0, this.rodTop - 0.006, 0))) < 0.014; },
  /** What the stream hits hears about it: a dirty plate gets clean, a hot pan hisses and cools, a pot gets water of this temperature. */
  wash(e) { const r = e.node ? this.sys.physics?.recOf?.(e.node) : null; if (r?.kind === 'prop') thermalOf(this.sys).wetted(r, this.warmth, e.litres, !!e.receiver); const l = e.node && this.sys.interact?.registry?.byNode?.get?.(e.node); if (l) for (const i of l) i.rinsed?.(this.warmth, e.litres); },

  // ---------------------------------------------------------------- spray head
  /** Is the point on the head? */
  onHead(p) { if (!this.head || !p) return false; this.head.getWorldPosition(a); this.head.getWorldQuaternion(q); b.set(0, -this.len, 0).applyQuaternion(q); const s = clamp(c.subVectors(p, a).dot(b) / b.lengthSq()); return c.sub(b.multiplyScalar(s)).length() < 0.034; },
  dockAt(out) { return this.head.parent.localToWorld(out.copy(this.dock)); },
  take(mode) {
    if (this.out) { this.out.mode = mode; return; } this.dockAt(this.at); this.want.copy(this.at); this.vel.set(0, 0, 0); this.out = { mode, base: new THREE.Quaternion() }; this.head.getWorldQuaternion(this.out.base); this.hose ??= new Hose(this.sys, this.hoseLook.r ?? 0.0065, this.hoseLook.mat ?? 'surfaces_braid'); play(this.sys, 'spray_undock', this.head, 0.4);
  },
  /** Pulled out with a click it sprays, back in its dock it is a stream again. */
  back() { if (this.out) { if (this.out.mode === 'free') this.spray = false; this.out.mode = 'back'; } },
  carry(dt) {
    const o = this.out, e = this.sys.camera?.position; this.dockAt(home);
    if (o.mode === 'free') { const s = this.sys.grab?.surface; if (s && s.distance < 2.2) { this.want.copy(s.point).addScaledVector(s.normal, 0.03); this.want.y += this.len + 0.10; } if ((e && e.distanceTo(home) > 1.9) || this.sys.grab?.held) this.back(); }
    if (o.mode === 'back') this.want.copy(home); c.subVectors(this.want, home); if (c.length() > this.reach) c.setLength(this.reach); this.want.copy(home).add(c);
    const k = 1 - Math.exp(-dt / (o.mode === 'back' ? 0.09 : 0.06)); a.copy(this.at); this.at.lerp(this.want, k); if (dt > 0) this.vel.lerp(a.subVectors(this.at, a).divideScalar(dt), 0.25);
    const far = this.at.distanceTo(home); if (o.mode === 'back' && far < 0.004) { this.head.position.copy(this.dock); this.head.quaternion.copy(this.dockQ); this.hose.mesh.visible = false; this.out = null; play(this.sys, 'spray_dock', this.head, 0.5); return; }
    // it hangs in the hand, leaning away from the spout and against the movement
    c.subVectors(this.at, home).setY(0); a.set(-c.z, 0, c.x); const lean = clamp(c.length() * 1.3, 0, 0.42) * smooth(0.01, 0.08, far); if (a.lengthSq() > 1e-8) q.setFromAxisAngle(a.normalize(), lean); else q.identity(); b.set(this.vel.z, 0, -this.vel.x); const sway = clamp(b.length() * 0.18, 0, 0.3); if (sway > 0.002) q.premultiply(q2.setFromAxisAngle(b.normalize(), sway)); q.multiply(o.base);
    const P = this.head.parent; P.updateWorldMatrix(true, false); this.head.position.copy(P.worldToLocal(a.copy(this.at))); m.extractRotation(P.matrixWorld); this.head.quaternion.copy(q2.setFromRotationMatrix(m).invert().multiply(q)); this.head.updateWorldMatrix(false, true); this.hose.bend(home, DOWN, this.at, end.copy(UP).applyQuaternion(q));
  },

  // ---------------------------------------------------------------- pot filler
  /** Both arms: out over the range, or folded back against the wall. */
  arms() { const a = this.wires.joint(this.arm), s = this.wires.joint(this.spout); if (a && a.max > FAR) { a.max = FAR; const e = FAR * a.unit; if (e > 0) a.hi = e; else a.lo = e; } return a && s ? [a, s] : null; },
  get folded() { const l = this.arms(); return !l || l.every((j) => Math.abs((j.motor ? j.motor.to / j.unit : j.value)) < 6); },
  swing() { const l = this.arms(); if (!l) return false; const out = this.folded; l.forEach((j, i) => j.target(out ? SWUNG[i] : 0, { speed: out === !i ? 110 : 80 })); return true; },

  // ---------------------------------------------------------------- hands
  interact(kind, ev) {
    if (kind === 'use' && this.arm && (ev.part === 'arm' || ev.part === 'spout')) return this.swing();
    if (kind === 'press') { if (ev.held || !this.head) return false; if (this.out?.mode === 'free') return false; if (ev.part !== 'spout' || !this.onHead(ev.point)) return false; this.take('drag'); return true; }
    if (kind === 'drag') { if (this.out?.mode === 'drag') this.want.add(ev.delta); return true; }
    if (kind === 'release') { if (this.out?.mode === 'drag') { if (ev.click) { this.take('free'); this.spray = true; } else this.back(); } return true; }
    if (kind !== 'use') return false; if (!ev.part && !ev.held && this.onRod(ev.point)) return this.basin()?.interact('use', STOPPER) ?? false; if (HANDLE.test(ev.part ?? '') && loose(ev.joint)) { const j = ev.joint; j.target(j.home !== undefined ? j.home / (j.unit || 1) : j.min); return true; }
    if (this.out && ev.part === 'spout') { this.back(); return true; } if (ev.part === 'spout' && !ev.held && this.onHead(ev.point)) { this.take('free'); this.spray = true; return true; }
    if (ev.part === 'lever_temp') { const j = this.wires.joint(this.temp); if (!j) return false; const mid = (j.min + j.max) / 2, hot = this.side > 0 ? j.max : j.min; j.target(Math.abs(j.value - hot) < 6 ? (this.side > 0 ? j.min : j.max) : Math.abs(j.value - mid) < 6 ? hot : mid, { speed: 110 }); return true; }
    if (ev.part === 'spout') { const j = this.wires.joint(this.spout); if (!j) return false; j.target(Math.abs(j.value) < 8 ? 40 : 0, { speed: 90 }); return true; }
    return false;
  },
  prompt(ev) {
    const n = ev.part; if (this.arm && (n === 'arm' || n === 'spout')) return this.folded ? 'Swing out over the range' : 'Fold back'; if (n === 'spout') return this.out ? 'Put back spray head' : this.head && this.onHead(ev.point) ? 'Pull out spray head' : 'Turn spout'; if (n === 'btn_spray') return this.spray ? 'Switch to stream' : 'Switch to spray'; if (n === 'lever_temp') return 'Hotter or colder';
    if (n === 'lever' || n === 'handle_hot' || n === 'handle_cold') { if (loose(ev.joint)) return 'Close tap firmly'; const open = (ev.joint?.turned ?? 0) > 0.05, w = n === 'handle_hot' ? 'hot water' : n === 'handle_cold' ? 'cold water' : 'water'; return open ? `Turn off ${w}` : `Turn on ${w}`; } if (!n && !ev.held && this.onRod(ev.point)) return this.basin()?.prompt(STOPPER) ?? null; return null;
  },
  dispose() { this.wires.dispose(); this.tap?.dispose?.(); this.rose?.dispose?.(); this.hose?.dispose(); },
};
