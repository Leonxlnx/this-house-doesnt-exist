// Front loading washer and dryer: programme, drum, water, spinning with the shaking that comes with it, lint, end tone. Stand-in for the behaviours
// `washer` and `dryer` (B/INTERFACE.md) until those files exist. Parts: door, drum, drawer, knob_cycle, btn_power, btn_start, display, lint.
// A programme takes three to four minutes instead of an hour. Opening a dryer stops it; a washer keeps its door locked until the water is out.
import { Beeper, Led, Wires, lockIf, mmss, partsOf } from './kitchen_util.js';
import { THREE, Voice, clamp, ease, lifeOf, say } from './life_common.js';

/** [what, seconds, turns per minute of the drum]. Tumbling is 48 rpm: at 0.25 m radius the clothes just fall from the top. */
const WASH = [['fill', 14, 0], ['wash', 62, 48], ['drain', 9, 0], ['spin', 16, 520], ['fill', 10, 0], ['rinse', 34, 48], ['drain', 9, 0], ['spin', 34, 1150], ['stop', 7, 0]];
const DRY = [['heat', 95, 46], ['cool', 24, 46], ['stop', 3, 0]];
const SAY = { idle: 'Start', running: 'Pause', paused: 'Resume' };
const _p = new THREE.Vector3(), HALF = { x: 0.33, y: 0.16, z: 0.36 }, _i = new THREE.Vector3();

export default {
  name: 'life_laundry',
  setup(node, hs, sys) {
    this.sys = sys; this.life = lifeOf(sys); this.kind = [].concat(hs.behavior ?? '').includes('dryer') || /dryer/.test(`${hs.name} ${node.userData?.id}`) ? 'dryer' : 'washer'; this.phases = this.kind === 'dryer' ? DRY : WASH; this.id = node.userData?.id ?? node.name;
    this.parts = partsOf(sys, node); this.wires = new Wires(sys); const g = (this.g = (n) => this.parts.get(n) ?? null); this.door = g('door'); this.drum = g('drum'); this.beeper = new Beeper(sys, node); this.led = g('display') ? new Led(sys, g('display'), 256, 96) : null;
    this.state = 'idle'; this.phase = 0; this.left = 0; this.w = 0; this.turn = 1; this.beat = 0; this.shake = 0; this.waiting = false; this.faceT = 0; this.power = true; this.done = 0;
    this.motor = new Voice(sys, this.kind === 'dryer' ? 'dryer' : 'washer_wash', node); this.water = new Voice(sys, 'washer_fill', node); this.pump = new Voice(sys, 'drain', node); this.spin = new Voice(sys, 'washer_spin', node); this.belt = new Voice(sys, 'hinge_creak', node);
    this.wires.on(g('btn_start'), 'press', () => this.press()); this.wires.on(g('btn_power'), 'press', () => { this.power = !this.power; say(sys, this.power ? 'beep_ok' : 'beep', node, 0.25); if (!this.power) this.cancel(); }); this.wires.on(this.door, 'open', () => { this.done = 0; if (this.kind === 'dryer' && this.state === 'running') this.state = 'paused'; });
  },
  dispose() { this.life.release(this.id); for (const v of [this.motor, this.water, this.pump, this.spin, this.belt]) v.stop(); this.led?.dispose(); this.wires.dispose(); },
  get shut() { return (this.wires.joint(this.door)?.value ?? 0) < 1.5; },
  get what() { return this.state === 'running' ? this.phases[this.phase][0] : null; },
  get remaining() { let s = this.left; for (let i = this.phase + 1; i < this.phases.length; i++) s += this.phases[i][1]; return s; },

  press() { if (this.state === 'running') { this.state = 'paused'; this.life.release(this.id); say(this.sys, 'beep', this.node, 0.25, 0.8); } else this.start(); },
  start() {
    this.power = true; this.done = 0; if (!this.shut) { this.beeper.row(3, 0.18, 0.3, 0.8); return; } say(this.sys, 'beep_ok', this.node, 0.3); if (this.state === 'paused') { this.state = 'running'; return; } if (this.state === 'running') return;
    this.state = 'running'; this.phase = 0; this.left = this.phases[0][1]; say(this.sys, 'relay', this.node, 0.35);
  },
  /** Stopped for good: a washer pumps out first. */
  cancel() { if (this.state === 'idle') return; if (this.kind === 'washer' && this.phase > 0 && this.phase < this.phases.length - 3) { this.state = 'running'; this.phase = this.phases.length - 1; this.left = 7; } else { this.state = 'idle'; this.phase = 0; } this.life.release(this.id); },

  update(dt) {
    this.wires.link(); this.beeper.update(dt); const run = this.state === 'running', what = this.what, dry = this.kind === 'dryer';
    if (run) {
      const loud = what === 'spin'; let wait = false; if (loud && this.left === this.phases[this.phase][1]) wait = !this.life.claim(this.id);           // one loud thing at a time: the drum balances the load a little longer
      this.waiting = wait; if (!wait) this.left -= dt; if (this.left <= 0) { if (loud) this.life.release(this.id); if (++this.phase >= this.phases.length) this.finish(); else this.left = this.phases[this.phase][1]; }
    }
    // the drum: seven seconds one way, a rest, seven back; spinning goes one way and takes its time to come up
    const row = this.state === 'running' ? this.phases[this.phase] : null, rpm = !row ? 0 : this.waiting ? 48 : row[2]; this.beat += dt; if (this.beat > 9) { this.beat = 0; this.turn = -this.turn; } const rest = rpm > 0 && rpm < 100 && !dry && this.beat > 7;
    const goal = rest ? 0 : (rpm > 100 ? 1 : dry ? 1 : this.turn) * rpm * (Math.PI / 30); this.w = ease(this.w, goal, dt, rpm > 100 ? 5 : Math.abs(this.w) > 12 ? 4 : 0.5); if (Math.abs(this.w) < 0.01 && goal === 0) this.w = 0;
    if (this.drum && this.w) { const j = this.wires.joint(this.drum), a = this.w * dt; if (j?.set) j.set(j.value + (a * 180) / Math.PI); else this.drum.rotation.z = (this.drum.rotation.z + a) % (Math.PI * 2); }
    const fast = clamp(Math.abs(this.w) / 120); this.motor.set(dry ? (run && rpm ? 0.5 : 0) : Math.abs(this.w) > 1 && fast < 0.2 ? 0.45 : 0, 1); this.water.set(run && what === 'fill' ? 0.4 : 0); this.pump.set(run && what === 'drain' ? 0.35 : 0, 1.1); this.spin.set(fast > 0.06 ? 0.5 * fast ** 0.6 : 0, 0.55 + 0.5 * fast);
    if (dry) { this.angle = ((this.angle ?? 0) + this.w * dt) % (Math.PI * 2); this.belt.set(this.w > 1 ? 0.10 * Math.max(0, Math.sin(this.angle)) ** 6 + 0.005 : 0, 2.1); }          // it squeaks once in every turn (cook/FAMILY.md part 4)
    if (fast > 0.25 && (this.shake -= dt) <= 0) { this.shake = 0.13; this.tremble(fast); }
    if (this.door && !dry) lockIf(this.wires.joint(this.door), this.state !== 'idle', 'The door stays locked until the water is out');
    if (this.done > 0 && (this.done -= dt) <= 0 && this.again > 0) { this.again--; this.done = 45; say(this.sys, 'washer_done', this.node, 0.4); }
    if (this.led && (this.faceT -= dt) <= 0) { this.faceT = 0.2; this.led.show(!this.power ? '' : this.state === 'idle' ? (this.done > 0 ? 'End' : '') : mmss(this.remaining)); }
  },
  finish() { this.state = 'idle'; this.phase = 0; this.left = 0; say(this.sys, 'relay', this.node, 0.35); say(this.sys, 'washer_done', this.node, 0.5); this.done = 45; this.again = 1; },
  /** What stands on the machine walks a little while it spins: small pushes, less than its own weight. */
  tremble(k) {
    const P = this.sys.physics; if (!P?.inside) return; this.node.getWorldPosition(_p); _p.y += 1.08; const r = this.life.rand;            // the tops are 0.98 to 1.0 m high
    this.force = k; this.push ??= (rec) => { if (rec.held || rec.mass > 4) return; const m = rec.mass * 0.08 * this.force; _i.set((r() - 0.5) * m, r() * m * 1.6, (r() - 0.5) * m); P.impulse(rec.node, _i); }; P.inside(_p, HALF, this.push);
  },
  interact(kind, ev) { if (kind !== 'use' || ev?.held || ['door', 'drawer', 'lint', 'knob_cycle', 'btn_start', 'btn_power'].includes(ev?.part)) return false; if (this.parts.has('btn_start')) return false; this.press(); return true; },
  prompt(ev) { if (ev?.held) return null; if (ev?.part === 'btn_start') return `${SAY[this.state]} ${this.kind}`; if (ev?.part === 'btn_power') return this.power ? 'Switch off' : 'Switch on'; return null; },
};
