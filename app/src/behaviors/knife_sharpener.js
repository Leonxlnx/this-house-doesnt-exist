// Pull-through sharpener: a knife in the hand and a click (or the right button held) on it. The knife goes heel first into the slot one looks at and is drawn
// towards the person, down, back, again as long as the button is held. Parts: slot_1 (coarse, a few sparks), slot_2 (fine). Knives are things with "cutter".
import { THREE, clamp, partsOf, play, smooth } from './kitchen_util.js';
import { Steer, having, orient } from './use_common.js';

/** Seconds of a stroke, metres it is lifted between two strokes, strokes after a click. */
const STROKE = 0.62, LIFT = 0.055, TIMES = 3;
const UP = new THREE.Vector3(0, 1, 0), at = new THREE.Vector3(), d = new THREE.Vector3(), w = new THREE.Vector3(), q = new THREE.Quaternion();

export default {
  name: 'knife_sharpener',
  setup(node, hs, sys) { this.sys = sys; const p = partsOf(sys, node); this.slots = [p.get('slot_1'), p.get('slot_2')].filter(Boolean); this.steer = new Steer(sys); this.phase = ''; this.t = 0; this.left = 0; this.down = false; this.quat = new THREE.Quaternion(); this.dir = new THREE.Vector3(); this.strokes = 0; },
  dispose() { this.stop(); },
  blade(node) { const k = having(this.sys, node, 'measure'); return k ? k.measure() : null; },
  start(knife, point, times) {
    const { sys } = this, b = this.blade(knife); if (!b || !this.slots.length || sys.grab?.held !== knife) return false; if (this.phase) { this.left = Math.max(this.left, 1); return true; }
    let best = null, far = 1; for (const s of this.slots) { s.getWorldPosition(at); const x = at.distanceTo(point); if (x < far) { far = x; best = s; } } if (!best) return false; this.slot = best; this.knife = knife; this.b = b; this.coarse = best === this.slots[0];
    // across the sharpener, towards the person, so it works from both sides
    this.node.getWorldQuaternion(q); d.set(0, 0, 1).applyQuaternion(q); d.y = 0; d.normalize(); w.copy(sys.camera.position).sub(best.getWorldPosition(at)); if (d.dot(w) < 0) d.negate(); this.dir.copy(d); orient(b.along, w.copy(d).negate(), b.back, UP, this.quat); if (!this.steer.start(knife, b.heel, { speed: 1.5 })) return false; this.left = times; this.phase = 'come'; this.t = 0; return true;
  },
  stop() { if (this.steer?.on) this.steer.stop(true); this.phase = ''; this.left = 0; this.down = false; },
  /** Where the heel of the edge is when it was drawn s metres, h above the bottom of the V. */
  heel(s, h) { this.slot.getWorldPosition(at); return at.addScaledVector(this.dir, s).addScaledVector(UP, h); },

  update(dt) {
    if (!this.phase) return; const { sys } = this; if (sys.grab?.held !== this.knife || !this.steer.on) { this.stop(); return; } this.t += dt; const L = this.b.length * 0.93;
    if (this.phase === 'come') { this.steer.aim(this.heel(0.012, LIFT), this.quat); if ((this.steer.err < 0.012 && this.t > 0.12) || this.t > 1.4) { this.phase = 'dip'; this.t = 0; } }
    else if (this.phase === 'dip') { this.steer.aim(this.heel(0.012, LIFT * (1 - smooth(0, 0.16, this.t)) + 0.001), this.quat); if (this.t > 0.2) { this.phase = 'draw'; this.t = 0; play(sys, 'slice', this.node, 0.75, this.coarse ? 1.35 : 1.8); this.tick = 0; } }
    else if (this.phase === 'draw') {
      const u = clamp(this.t / STROKE); this.steer.aim(this.heel(0.012 + (L - 0.012) * smooth(0, 1, u), 0.001 + 0.010 * smooth(0.75, 1, u)), this.quat); if ((this.tick -= dt) <= 0) { this.tick = 0.09; play(sys, 'metal_tick', this.node, this.coarse ? 0.3 : 0.18, 1.5 + 0.3 * Math.random()); if (this.coarse && u < 0.9) { this.slot.getWorldPosition(at); sys.fx?.sparks?.({ at: at.clone(), count: 2, speed: 0.5, life: 0.18, heat: 1500, dir: this.dir.clone().addScaledVector(UP, 0.4) }); } }
      if (u >= 1) { this.strokes++; this.left--; this.phase = 'lift'; this.t = 0; }
    } else if (this.phase === 'lift') { this.steer.aim(this.heel(L, 0.011 + (LIFT - 0.011) * smooth(0, 0.14, this.t)), this.quat); if (this.t > 0.16) { if (this.left > 0 || this.down) { this.phase = 'come'; this.t = 0; } else this.done(); } }
  },
  fixed(h) { if (this.steer.on) this.steer.fixed(h); },
  done() { const k = having(this.sys, this.knife, 'measure'); if (k) k.keen = (k.keen ?? 0) + this.strokes; this.sys.events?.emit?.('sharpened', { node: this.knife, by: this.node, strokes: this.strokes }); this.strokes = 0; this.stop(); },

  interact(kind, ev) {
    if (ev.tool || !ev.held || ev.held === this.node || !this.blade(ev.held)) return false; if (kind === 'use') return this.start(ev.held, ev.point, TIMES); if (kind === 'press') { this.down = this.start(ev.held, ev.point, 1); return this.down; } if (kind === 'release') { const was = this.down; this.down = false; if (was && ev.click && this.phase) this.left = Math.max(this.left, TIMES); return was; } return kind === 'drag' && this.down;
  },
  prompt(ev) { return ev.held && ev.held !== this.node && this.blade(ev.held) ? 'Sharpen the knife' : null; },
};
