// Stand mixer: the head goes up and down, the bowl stands on the pad, the lever sets the speed. The beater turns round its own axis while that goes round the bowl.
// It only runs with the head down and the plug in. What is in the bowl is stirred; too full and too fast, it splashes.
// Parts: head (hinge), knob_speed (slide), hook_mount and beater (driven). The bowl is a thing of its own with "mixer_bowl": true.
import { Hum, THREE, Wires, clamp, ease, hsOf, liquidIn, partsOf, play, propsIn } from './kitchen_util.js';
import { Berth, powered, standing, turnBy } from './appliance_util.js';

/** Turns per second of the planet at the highest speed; the beater turns the other way, 2.3 times as fast. Middle of the pad in the frame of the mixer (three axes). */
const FAST = 3.6, OWN = 2.3, SEAT = [0, 0.0285, 0.07], NOD = 3;
const at = new THREE.Vector3(), way = new THREE.Vector3(), box = new THREE.Box3(), isBowl = (h) => !!h.mixer_bowl;

export default {
  name: 'stand_mixer',
  setup(node, hs, sys) {
    this.sys = sys; const p = (this.parts = partsOf(sys, node)); this.g = (n) => p.get(n) ?? null; this.wires = new Wires(sys); this.rate = 0; this.look = 0; this.bowl = null; this.liquid = null; this.noise = new Hum(sys, 'mixer', node); this.splash = 0; this.knock = 0; this.berth = new Berth(sys); this.seat = Array.isArray(hs.seat_at) ? [hs.seat_at[0], hs.seat_at[2], -hs.seat_at[1]] : SEAT; this.wires.on(this.g('knob_speed'), 'detent', () => { this.said = 2; });
  },
  dispose() { this.berth.stop(); this.wires.dispose(); this.noise.stop(); },
  /** 0..1 */
  get speed() { const j = this.wires.joint(this.g('knob_speed')); return j ? clamp(j.value / (j.max || 1)) : 0; },
  get up() { return (this.wires.joint(this.g('head'))?.value ?? 0) > NOD; },
  get live() { return powered(this.sys, this.node); },
  spot(out) { this.node.updateWorldMatrix(true, false); return this.node.localToWorld(out.fromArray(this.seat)); },

  fixed(h) { this.berth.fixed(h); },
  update(dt) {
    this.berth.update(dt); this.wires.link(); const { sys } = this, set = this.speed, on = set > 0.08 && !this.up && this.live; if ((this.look -= dt) <= 0) { this.look = 0.3; const r = standing(sys, this.spot(at), 0.05, isBowl, this.node); if (r !== this.bowl) { this.bowl = r; this.liquid = null; } if (r) this.liquid = liquidIn(sys, r.node); }
    const w = on ? 0.18 + 0.82 * set : 0; this.rate = ease(this.rate, w, dt, on ? 0.35 : 0.22); const r = this.rate; if (r > 0.01) { turnBy(this.wires.joint(this.g('hook_mount')), -360 * FAST * r * dt); turnBy(this.wires.joint(this.g('beater')), 360 * FAST * OWN * r * dt); }
    this.noise.set(r > 0.03 ? 0.18 + 0.42 * r : 0, 0.55 + 0.75 * r); if (r < 0.05) return; const l = this.liquid; if (l) l.stir = Math.max(l.stir ?? 0, 0.3 + 0.9 * r);
    if (l && r > 0.62 && l.level > 0.45 && (this.splash -= dt) <= 0) { this.splash = 0.12 + 0.35 * Math.random() * (1.6 - r); const a = Math.random() * 6.283; this.bowl.node.getWorldPosition(at); at.x += Math.cos(a) * 0.10; at.z += Math.sin(a) * 0.10; at.y += 0.155; sys.fx?.splash?.({ at, normal: { x: Math.cos(a) * 0.7, y: 0.7, z: Math.sin(a) * 0.7 }, speed: 0.9 * r, strength: 0.35, count: 3, liquid: l.liquid }); l.add(-0.0006); }
    if (this.bowl && (this.knock -= dt) <= 0) { this.knock = 0.16 + 0.2 * Math.random(); this.bowl.node.getWorldPosition(at); this.toss(r); }
  },
  /** Loose things in the bowl are thrown about by the beater. */
  toss(r) {
    box.min.set(at.x - 0.09, at.y, at.z - 0.09); box.max.set(at.x + 0.09, at.y + 0.13, at.z + 0.09); let n = 0; propsIn(this.sys, box, (rec) => { if (rec === this.bowl || rec.node === this.node || rec.held || !rec.body || rec.mass > 1) return; n++; const a = Math.random() * 6.283, k = rec.mass * 0.7 * r; this.sys.physics.impulse(rec.node, { x: Math.cos(a) * k, y: 0.45 * k, z: Math.sin(a) * k }); }); if (n) play(this.sys, 'metal_tick', this.bowl.node, 0.25 + 0.3 * r, 0.8 + 0.4 * Math.random());
  },

  interact(kind, ev) {
    if (kind !== 'use' || ev.tool || !ev.held || !isBowl(hsOf(this.sys, ev.held)) || this.bowl) return false; if (!this.up) { const j = this.wires.joint(this.g('head')); if (j) j.target(j.farValue); return true; }
    this.spot(at); return this.berth.go(at, { from: this.node.localToWorld(way.set(this.seat[0], this.seat[1] + 0.03, this.seat[2] + 0.25)) });          // from the front, under the beater
  },
  prompt(ev) {
    if (ev.held && ev.held !== this.node) return isBowl(hsOf(this.sys, ev.held)) && !this.bowl ? (this.up ? 'Put the bowl on the mixer' : 'Lift the head first') : null; if (ev.part !== 'knob_speed') return null;
    return !this.live ? 'The mixer is not plugged in' : this.up ? 'Lower the head first' : null;
  },
};
