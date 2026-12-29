// Dryer: ten programmes, warm air, clothes that ride up in the drum and fall, a belt that squeaks once in every turn (cook/FAMILY.md). Opening the
// door stops it. The lint screen fills up and makes it slow: pull it out of the door frame, take the felt off with a click, push it back.
import { smooth } from './kitchen_util.js';
import { Voice, clamp, machine, say } from './laundry_util.js';
import { give, loose } from './use_common.js';
import { THREE } from './life_common.js';

const dry = (name, heat, cool, warm = 62, rpm = 46) => ({ name, warm, plan: [...(heat ? [['heat', heat, rpm]] : []), ['cool', cool, rpm], ['stop', 3, 0]] });
const FELT = /felt|lint/i, CARRY = 0.8;                                     // name of the material of the fluff; from this lint on the display asks for the screen

export default machine({
  name: 'dryer', tone: 'beep_done',
  PROGRAMS: { 324: dry('Normal', 92, 22), 297: dry('Heavy Duty', 128, 26, 70), 270: dry('Bulky', 118, 30, 58, 42), 243: dry('Towels', 122, 24, 70), 216: dry('Timed Dry', 100, 20), 36: dry('Delicates', 66, 26, 44, 40), 63: dry('Quick Dry', 44, 12, 68), 90: dry('Steam Refresh', 34, 16, 60), 117: dry('Air Only', 0, 60, 22), 144: dry('Sanitize', 140, 28, 78) },
  SAY: { heat: 'Drying', cool: 'Cool Down', stop: 'Done' },
  plan(p) { return p.plan; },
  ready() {
    const { sys, node } = this; this.motor = new Voice(sys, 'dryer', node); this.belt = new Voice(sys, 'hinge_creak', node); this.warm = 22; this.lint = this.hs.lint ?? 0.9; this.lintAt = this.g('lint'); this.felt = null; this.shown = -1;
    this.lintAt?.traverse((n) => { if (n.isMesh && [].concat(n.material).some((m) => FELT.test(m?.name ?? ''))) this.felt ??= n; }); if (this.felt) { this.rest = this.felt.scale.clone(); this.felt.geometry.computeBoundingBox(); }
  },
  opened() { if (this.state === 'running') { this.state = 'paused'; this.life.release(this.id); this.noteT = 4; this.note = 'Close door'; } },
  /** A full screen makes it slow. */
  pace() { return this.what === 'heat' ? 1 - 0.45 * smooth(0.5, 1, this.lint) * (this.out > 0.03 ? 0 : 1) : 1; },
  passed(was) { if (was === 'cool') this.tell('dried'); },
  ended() { this.lint = Math.min(1, this.lint + 0.25 + 0.05 * Math.min(6, this.load.length)); },
  lines() { return this.lint > CARRY ? FULL : NOTHING; },
  work(dt, what) {
    const run = this.state === 'running', w = Math.abs(this.w); this.motor.set(run && w > 0.5 ? 0.5 * clamp(w / 4) : w > 0.5 ? 0.2 * clamp(w / 4) : 0, 0.86 + 0.14 * clamp(w / 4.6)); this.belt.set(w > 1 ? 0.10 * Math.max(0, Math.sin(this.angle)) ** 6 + 0.005 : 0, 2.1);
    const T = run && what === 'heat' ? this.program.warm : 22; this.warm += (T - this.warm) * (1 - Math.exp(-dt / (T > this.warm ? 14 : 22))); if (run && this.warm > 26) this.soak(this.warm, dt);
    const j = this.lintAt && this.wires.joint(this.lintAt); this.out = j ? j.value : 0; if (this.felt && this.shown !== this.lint) { this.shown = this.lint; const b = this.felt.geometry.boundingBox, k = this.lint < 0.04 ? 0 : 0.25 + 0.75 * this.lint, s = b.max.clone().sub(b.min), thin = s.x < s.y && s.x < s.z ? 'x' : s.y < s.z ? 'y' : 'z'; this.felt.visible = k > 0; this.felt.scale.copy(this.rest); this.felt.scale[thin] *= Math.max(k, 0.05); }
  },
  /** The felt comes off in one piece, rolled up between the fingers. */
  peel() {
    const at = (this.lintAt ?? this.node).getWorldPosition(new THREE.Vector3()), k = Math.cbrt(this.lint); at.y += 0.06; at.addScaledVector(this.axis, -0.10); this.lint = 0; say(this.sys, 'cloth', this.lintAt, 0.35, 1.2); if (!this.sys.physics?.adopt) return null;
    const g = new THREE.IcosahedronGeometry(0.026 * k, 3), p = g.attributes.position, v = new THREE.Vector3(); for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i); const n = 1 + 0.22 * Math.sin(v.x * 190 + 1) * Math.sin(v.y * 230 + 2) + 0.12 * Math.sin(v.z * 410) * Math.sin(v.x * 370); p.setXYZ(i, v.x * n * 1.5, v.y * n * 0.62, v.z * n); } g.computeVertexNormals();
    const m = new THREE.Mesh(g, [].concat(this.felt?.material ?? new THREE.MeshStandardMaterial({ name: 'laundry_mud_felt', color: 0x8d8f98, roughness: 1 }))[0]); m.castShadow = m.receiveShadow = true; const rec = loose(this.sys, { name: 'lint', mass: 0.004, mat: 'fabric', meshes: [m], cols: [{ size: [0.07 * k, 0.028 * k, 0.046 * k] }], pos: at, hs: { trash: 'trash' } }); if (rec) give(this.sys, rec); return rec;
  },
  hand(ev) { if (ev.part !== 'lint' || !(this.out > 0.06) || this.lint < 0.08) return false; this.peel(); return true; },
  ask(ev) { if (ev.part === 'lint') return this.out > 0.06 && this.lint >= 0.08 ? 'Take off the lint' : this.out > 0.06 ? 'Push the lint screen in' : 'Pull out the lint screen'; if (ev.part === 'door' && this.state === 'running') return 'Open the door, the dryer stops'; return null; },
  gone() { this.motor.stop(); this.belt.stop(); },
});
const FULL = ['Clean lint'], NOTHING = [];
