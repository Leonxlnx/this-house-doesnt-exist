// Smart doorbell at the front door.
//   body    {"behavior":"doorbell","role":"body","chime":[x, y, z]}   chime: where the bell rings inside the house (Blender axes)
//   button  press joint {"behavior":"doorbell","role":"button"}. Its light ring belongs to the light group "doorbell"
// Sounds: doorbell_press (at the button), doorbell_chime (inside, long).
import * as THREE from 'three';

const IDLE = 0.35, RING = 2.6;             // brightness of the ring at rest, seconds it plays after a press
const AGAIN = 0.7;                         // seconds before the next press rings again

export default {
  name: 'doorbell',
  setup(node, hs, sys) {
    this.node = node; this.hs = hs; this.sys = sys; this.role = hs.role; this.joint = null; this.since = 99; this.push = 0; this.shown = -1;
    this.body = this.role === 'button' ? node.parent : node; this.light = this.role === 'button' ? sys.lights.group('doorbell') : null;
    const c = this.body ? sys.hs(this.body).chime : null; this.chime = c ? sys.axes.toThree(c, new THREE.Vector3()) : null;
  },
  ring() {
    if (this.since < AGAIN) return; this.since = 0; const { audio, events } = this.sys;
    audio.play('doorbell_press', { at: this.node, gain: 0.5 }); audio.play('doorbell_chime', { at: this.chime ?? this.node, gain: 0.9 });
    events.emit('doorbell', { node: this.node });
  },
  update(dt) {
    if (this.role !== 'button') return;
    if (!this.joint) { this.joint = this.sys.joints.of(this.node); if (this.joint) this.joint.on('press', () => this.ring()); }
    this.since += dt;
    if (this.push > 0 && (this.push -= dt) <= 0) this.joint?.target(0);
    // the ring breathes a few times after a press, then goes back to its low glow
    const level = this.since < RING ? IDLE + (1 - IDLE) * (0.5 - 0.5 * Math.cos((this.since / RING) * Math.PI * 8)) : IDLE;
    if (level !== this.shown) { this.shown = level; this.light?.set(level, 0); }
  },
  press() { if (this.joint && this.push <= 0) { this.joint.target(this.joint.max); this.push = 0.16; } },
  /** On the button itself the finger does it. Anywhere else on the unit: press the button. */
  interact(kind) {
    if (kind !== 'use' || this.role === 'button') return false;
    const b = [...this.sys.byBehavior('doorbell')].find((x) => x.role === 'button' && x.body === this.node); b?.press(); return !!b;
  },
  prompt() { return 'Ring the bell'; },
};
