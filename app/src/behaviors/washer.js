// Front loading washer: ten programmes on the ring, door locked while there is water in the drum, water behind the glass, clothes that tumble, spinning
// with its howl and shaking, the knock of the valve in the wall, end melody. A programme takes two to four minutes. Things in the drum get
// `washed()` and the house hears `washed {nodes, by: 'washer'}`. With the power off or the programme cancelled it pumps out first, then opens.
import { THREE, lockIf } from './kitchen_util.js';
import { Voice, ZC, clamp, machine, say } from './laundry_util.js';

/** One wash: [what, seconds, turns per minute]. wash s, rinses, slow and last spin, drum speed. */
const wash = (name, t, rinses, slow, last, rpm = 48, warm = 40) => ({ name, warm, plan: [...(t ? [['sense', 6, 40], ['fill', 13, 0], ['wash', t, rpm], ['drain', 8, 0], ['spin', 12, slow]] : []), ...Array.from({ length: rinses }, (_, i) => [['fill', 10, 0], ['rinse', 24, rpm], ['drain', 8, 0], ...(i < rinses - 1 ? [['spin', 9, slow]] : [])]).flat(), ['spin', Math.round(14 + last / 60), last], ['fluff', 6, 44], ['stop', 4, 0]] });
const LOCKED = 'The door stays locked until the water is out', TURNS = 'The door stays locked until the drum stands still', DEEP = 0.115, FULL = 15;

export default machine({
  name: 'washer', tone: 'washer_done', reverses: true,
  PROGRAMS: { 324: wash('Normal', 58, 1, 560, 1150), 297: wash('Heavy Duty', 92, 2, 620, 1200, 50, 50), 270: wash('Bulky', 70, 1, 420, 800, 44), 243: wash('Whites', 78, 2, 600, 1150, 48, 60), 216: wash('Sanitize', 104, 2, 600, 1150, 48, 70), 36: wash('Delicates', 38, 1, 300, 500, 32, 30), 63: wash('Quick Wash', 24, 1, 500, 1000, 48, 30), 90: wash('Towels', 66, 1, 620, 1200, 48, 60), 117: wash('Rinse + Spin', 0, 1, 500, 1150, 44, 20), 144: wash('Clean Washer', 60, 1, 400, 700, 60, 70) },
  SAY: { sense: 'Sensing', fill: 'Wash', wash: 'Wash', rinse: 'Rinse', drain: 'Drain', spin: 'Spin', fluff: 'Spin', stop: 'Done' },
  plan(p) { return p.plan; },
  ready() { const { sys, node } = this; this.water = 0; this.suds = 0; this.pool = null; this.dirty = false; this.motor = new Voice(sys, 'washer_wash', node); this.fill = new Voice(sys, 'washer_fill', node); this.pump = new Voice(sys, 'drain', node); this.howl = new Voice(sys, 'washer_spin', node); this.knocks = 0; this.wall = new THREE.Vector3(0, 0.95, -0.42).applyMatrix4(this.M); },
  begin() { this.rinsed = 0; },
  get wet() { return this.water > 0.4; },
  /** Stopped for good: pump out first. */
  halt() { if (!this.wet) return false; this.program ??= this.chosen; this.phases = [['drain', 8, 0], ['stop', 3, 0]]; this.state = 'running'; this.phase = 0; this.left = 8; return true; },
  passed(was, now) {
    if (was === 'fill') { this.knocks = this.life.rand() < 0.6 ? 2 : 1; this.knockT = 0.04; } if (was === 'wash') this.suds *= 0.6; if (was === 'rinse') this.suds *= 0.12; if (now === 'wash') this.suds = 0.85; if (was === 'spin' && now === 'fluff') this.tell('washed'); if (was === 'stop') say(this.sys, 'relay', this.door ?? this.node, 0.4, 1.2);
  },
  ended() { this.turned = Math.min(this.turned, 3); },
  work(dt, what) {
    const p = this.program, run = this.state === 'running'; if (run && what === 'fill') this.water = Math.min(FULL, this.water + (FULL / 9) * dt); else if (run && (what === 'drain' || what === 'spin' || what === 'stop')) this.water = Math.max(0, this.water - (FULL / 6) * dt); if (!run && this.state === 'idle' && this.water > 0) this.water = Math.max(0, this.water - (FULL / 6) * dt);
    const slow = Math.abs(this.w) > 0.6 && this.fast < 0.12; this.motor.set(slow ? 0.26 + 0.24 * clamp(this.water / FULL) : 0, 0.92 + 0.02 * Math.min(4, Math.abs(this.w))); this.fill.set(run && what === 'fill' && this.water < FULL ? 0.42 : 0); this.pump.set(run && (what === 'drain' || (what === 'spin' && this.water > 0)) ? 0.38 : 0, 1.05 + 0.2 * (1 - this.water / FULL)); this.howl.set(this.fast > 0.05 ? 0.5 * this.fast ** 0.6 : 0, 0.52 + 0.52 * this.fast);
    if (this.knocks > 0 && (this.knockT -= dt) <= 0) { this.knocks--; this.knockT = 0.09; say(this.sys, 'drawer_knock', this.wall, 0.24 * (this.knocks ? 1 : 0.5), 0.64); }                                // the valve is a magnet, it shuts with a jerk: the pipe hits its clamp
    lockIf(this.wires.joint(this.door), this.state === 'running' || this.wet || Math.abs(this.w) > 1, LOCKED); this.behindGlass(dt); if (run && this.water > 4) this.soak(what === 'wash' ? p.warm : 16, dt, 0.4);
  },
  /** The water one sees through the door: low, foaming, thrown about by the paddles. */
  behindGlass() {
    const fx = this.sys.fx; if (!this.pool) { if (this.water < 0.2 || !fx?.basin || this.hs.water === false || !(this.sys.camera?.position.distanceToSquared(this.mid) < 25)) return; const at = (this.mark = new THREE.Object3D()); at.position.set(0, ZC - 0.255, -0.01); this.node.add(at); this.pool = fx.basin(at, { shape: { type: 'rect', size: [0.44, 0.40], depth: 0.13, corner: 0.03, taper: 0.45 }, max: FULL, drain: { rate: 0 }, level: 0, sound: false }); }
    const b = this.pool; if (!b) return; if (this.water <= 0.02) { b.dispose?.(); this.mark.removeFromParent(); this.pool = null; return; } b.litres = this.water * DEEP / 0.13; b.dirty = true; b.soap = this.suds; b.swirl = clamp(Math.abs(this.w) / 5) * 0.7;
  },
  ask(ev) { if (ev.part === 'drawer') return null; if (ev.part === 'door' && this.wires.joint(this.door)?.locked) return this.wet || this.state === 'running' ? LOCKED : TURNS; return null; },
  gone() { for (const v of [this.motor, this.fill, this.pump, this.howl]) v.stop(); this.pool?.dispose?.(); this.mark?.removeFromParent(); },
});
