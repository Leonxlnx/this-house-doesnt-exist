// A match. {"behavior": "use_match"}; "burnt": true for one that is used up. Struck on the side of a matchbox (use_matchbox), it burns for about twenty seconds from the head
// towards the fingers, the wood behind the flame is black and bent. Right button on a candle lights it, so does the flame when it comes near a wick. E, shaking it or
// water put it out; when the flame reaches the fingers the person shakes it out.
import * as THREE from 'three';
import { Steer, adopt, alive, boxOf, burst, clamp, isHeld, islands, mesh, orient, plain, sound, v3, wickOf, wicksNear } from './use_common.js';

const BURN = 21, FINGERS = 0.30;            // seconds for the whole stick; the last part of it is held
const HEIGHT = 0.026, WATTS = 0.16, WAVE = 3.0;
const _p = v3(), _q = new THREE.Quaternion(), _d = v3(), _at = v3();
export default {
  name: 'use_match',
  setup(node, hs, sys) { this.sys = sys; this.lit = false; this.flame = null; this.burnt = hs.burnt ? 1 : 0; this.tip = null; this.steer = new Steer(sys); this.job = null; this.was = v3(); this.know = false; this.near = 0; this.age = 0; },
  dispose() { this.flame?.dispose?.(); this.flame = null; this.job = null; this.steer.stop(); this.char?.geometry.dispose(); this.char?.removeFromParent(); },
  /** The head is the thicker end. */
  learn() {
    if (this.tip) return; const b = boxOf(this.node), s = b.getSize(v3()), a = s.x > s.y && s.x > s.z ? 0 : s.y > s.z ? 1 : 2, c = b.getCenter(v3()), wide = [0, 0], list = islands(this.node); for (const e of list) for (let i = 0; i < e.xyz.length; i += 3) { const x = e.xyz[i + a], k = x > b.max.getComponent(a) - 0.005 ? 1 : x < b.min.getComponent(a) + 0.005 ? 0 : -1; if (k >= 0) { const d = Math.hypot(e.xyz[i + (a + 1) % 3] - c.getComponent((a + 1) % 3), e.xyz[i + (a + 2) % 3] - c.getComponent((a + 2) % 3)); wide[k] = Math.max(wide[k], d); } }
    // Blender's +Y is three's -Z: when both ends are the same, the head is there
    this.end = Math.abs(wide[1] - wide[0]) < 1e-5 ? -1 : wide[1] > wide[0] ? 1 : -1; this.a = a; this.L = s.getComponent(a); this.r = Math.min(s.getComponent((a + 1) % 3), s.getComponent((a + 2) % 3)) / 2; this.head = c.clone().setComponent(a, this.end > 0 ? b.max.getComponent(a) : b.min.getComponent(a)); this.along = v3().setComponent(a, -this.end);
    this.tip = new THREE.Object3D(); this.tip.name = 'flame'; this.tip.position.copy(this.head); this.node.add(this.tip);
  },
  /** Black wood from the head to where the flame is. */
  coal(k) { if (!this.char) { this.char = alive(mesh(new THREE.CylinderGeometry(1, 1, 1, 6).rotateX(Math.PI / 2), plain('char', '#191614', 0.95), null, 'char')); this.char.userData.overlay = true; this.node.add(this.char); adopt(this.sys, this.char); } const l = Math.max(0.002, this.L * k); this.char.scale.set(this.r * 1.12, this.r * 1.12, l); this.char.quaternion.setFromUnitVectors(v3(0, 0, 1), this.along); this.char.position.copy(this.head).addScaledVector(this.along, l / 2 - 0.0005); this.tip.position.copy(this.head).addScaledVector(this.along, l - 0.0015); },
  light(on) {
    this.learn(); if (on === this.lit || (on && this.burnt >= 0.98)) return false; this.lit = on; this.know = false; if (on) { if (!this.flame) this.flame = this.sys.fx?.flame?.({ at: this.tip, height: HEIGHT, watts: WATTS, level: 0 }) ?? null; if (this.flame) this.flame.level = 1; sound(this.sys, 'match', this.node); this.coal(Math.max(this.burnt, 0.04)); this.age = 0; } else { if (this.flame) this.flame.level = 0; sound(this.sys, 'blow', this.node); } return true;
  },
  can(ev) { const w = this.lit ? wickOf(this.sys, ev) : null; if (w && !w.b.lit) return `Light ${/fire/.test(w.b.name) ? 'the fire' : 'candle'}`; const box = !this.lit && this.burnt < 0.02 && ev?.node ? this.box(ev) : null; return box ? 'Strike match' : null; },
  box(ev) { for (const b of this.sys.interact?.registry?.chain?.(ev.node) ?? []) if (b.behavior === 'use_matchbox' || b.name === 'use_matchbox') return b; return null; },
  interact(kind, ev) {
    if (kind === 'drag' || kind === 'release') return true; if (!ev.tool || !isHeld(this.sys, this.node)) return false; this.learn(); if (kind === 'use') { if (this.lit && !this.sys.input?.down?.('Mouse2')) return this.light(false); return false; } if (kind !== 'press' || this.job) return false;
    const w = this.lit ? wickOf(this.sys, ev) : null, side = !w && this.burnt < 0.02 ? this.box(ev) : null; if (!w && !side) return false; if (w?.b.lit) return false; if (!this.steer.start(this.node, this.lit ? this.tip.position : this.head, { speed: 1.5 })) return false; this.job = { w, side, t: 0, tries: 0 }; return true;
  },
  fixed(h) {
    const j = this.job; if (!j) return; j.t += h; const { sys } = this; if (!this.steer.on || (j.w && !j.w.node.parent)) { this.job = null; this.steer.stop(); return; }
    if (j.w) { const e = j.w.wick.matrixWorld.elements; _p.set(e[12], e[13] + 0.004, e[14]); _d.set(0.62, 0.55, 0).applyQuaternion(sys.camera.quaternion); _d.y = 0.5; this.steer.local.copy(this.tip.position); orient(this.along, _d.normalize(), null, null, _q); this.steer.aim(_p, _q); this.steer.fixed(h); if (this.steer.err < 0.012 && !j.w.b.lit && (j.near = (j.near ?? 0) + h) > 0.35) j.w.b.light(true); if (j.w.b.lit && (j.after = (j.after ?? 0) + h) > 0.25 || j.t > 3) { this.job = null; this.steer.stop(); } return; }
    // along the striking surface, five centimetres in a tenth of a second; now and then it takes a second try
    const s = j.side.strip(); _d.copy(s.dir); const u = clamp((j.t - 0.28) / 0.13), go = clamp(j.t / 0.28); _p.copy(s.from).addScaledVector(s.dir, s.length * u).addScaledVector(s.normal, 0.03 * (1 - go) + 0.0012 + (u >= 1 ? 0.03 * clamp((j.t - 0.41) / 0.2) : 0)); orient(this.along, _at.copy(s.normal).multiplyScalar(0.75).addScaledVector(s.dir, 0.66).normalize(), null, null, _q); this.steer.aim(_p, _q); this.steer.fixed(h);
    if (u > 0.5 && !j.hit) { j.hit = true; burst(sys, 'tear', s.from, 0.06, 0.5); if (Math.random() < 0.86 || j.tries) { sys.fx?.sparks?.({ at: _p.clone(), count: 4, speed: 0.5 }); this.light(true); } } if (j.t > 0.62) { if (!this.lit && !j.tries) { j.tries = 1; j.t = 0.1; j.hit = false; } else { this.job = null; this.steer.stop(); } }
  },
  /** Shaken out: fast to and fro, twice. Turning round to the candle behind one goes one way: that puts it out only when it is done with a jerk (7 m/s). In the air (thrown) speed is enough. */
  shaken(dt, speed, held) {
    if (!(speed > WAVE && speed < 40) || this.calm) { if ((this.still = (this.still ?? 0) + dt) > 0.45) { this.turns = 0; this.way = null; } return false; } if (!held || speed > WAVE * 2.3) return true;
    _d.copy(_at).sub(this.was).normalize(); this.still = 0; if (this.way && _d.dot(this.way) < -0.3) this.turns = (this.turns ?? 0) + 1; (this.way ??= v3()).copy(_d); return this.turns >= 2;
  },
  update(dt) {
    if (!this.lit || !(dt > 0)) return; this.calm = this.job ? 0.9 : Math.max(0, (this.calm ?? 0) - dt);          // the hand comes back from the box or the wick quickly: that is not a wave
    const { sys } = this, r = sys.physics.recOf(this.node); this.age += dt; this.burnt = clamp(this.burnt + dt / BURN); this.coal(clamp(this.burnt, 0.04)); this.tip.updateWorldMatrix(true, false); _at.setFromMatrixPosition(this.tip.matrixWorld); const speed = this.know ? _at.distanceTo(this.was) / dt : 0, out = this.shaken(dt, speed, isHeld(sys, this.node)); this.was.copy(_at); this.know = true; if (this.flame && this.age < 0.5) this.flame.height = HEIGHT * (1.7 - 1.4 * this.age);      // the head flares up
    if (this.burnt > 1 - FINGERS && isHeld(sys, this.node)) { this.shake = true; sys.ui?.note?.('Too hot to hold', 2); this.light(false); return; } if (this.burnt >= 0.98 || out || r?.wet > 0.2) { this.light(false); return; } if (!isHeld(sys, this.node) && this.age > 1.2) { this.loose = (this.loose ?? 0) + dt; if (this.loose > 2.5) { this.loose = 0; this.light(false); return; } } else this.loose = 0;
    const w = wicksNear(sys, _at, 0.02); this.near = w ? this.near + dt : 0; if (w && this.near > 0.45) { this.near = 0; w.light(true); }
  },
};
