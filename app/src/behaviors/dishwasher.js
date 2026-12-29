// Dishwasher: racks only move while the door is down and go in before it closes, Start and the programme button, spray arms, water, drain, drying, steam.
// A programme takes about two and a half minutes instead of two hours. Opening the door stops it, closing the door goes on.
import { ApplianceLamp, Beeper, Hum, Led, THREE, Wires, doorWaits, drive, ease, hsOf, lockIf, mmss, ownBox, partsOf, play, propsIn, thermalOf, worldBox } from './kitchen_util.js';

/** Phase: [what, seconds, water temperature]. */
const PROGRAMMES = {
  normal: [['fill', 6, 40], ['wash', 55, 55], ['drain', 6, 50], ['fill', 5, 45], ['rinse', 30, 65], ['drain', 6, 60], ['dry', 32, 60]],
  heavy: [['fill', 6, 45], ['wash', 85, 70], ['drain', 6, 60], ['fill', 5, 50], ['rinse', 40, 70], ['drain', 6, 65], ['dry', 40, 65]],
  quick: [['fill', 5, 45], ['wash', 32, 55], ['drain', 5, 50], ['fill', 5, 45], ['rinse', 18, 60], ['drain', 5, 55]],
  rinse: [['fill', 5, 18], ['rinse', 22, 20], ['drain', 5, 20]],
};
const SAY = { normal: ['Start normal wash', 'Normal is set, choose another'], heavy: ['Start heavy wash', 'Heavy is set, choose another'], quick: ['Start quick wash', 'Quick is set, choose another'], rinse: ['Start rinse', 'Rinse is set, choose another'] };
const ORDER = ['normal', 'heavy', 'quick', 'rinse'], WORD = { normal: 'Normal', heavy: 'Heavy', quick: 'Quick', rinse: 'Rinse' }, SPIN = 3.4;
const box = new THREE.Box3(), at = new THREE.Vector3(), IN = { speed: 1 };

export default {
  name: 'dishwasher',
  setup(node, hs, sys) {
    this.sys = sys; this.parts = partsOf(sys, node); this.wires = new Wires(sys); this.beeper = new Beeper(sys, node); const g = (n) => this.parts.get(n) ?? null; this.g = g; this.door = g('door');
    this.racks = ['rack_low', 'rack_up', 'tray'].map((n) => g(n)).filter(Boolean).map((n) => ({ node: n, box: ownBox(n) })); this.arms = ['spray_low', 'spray_up'].map((n) => g(n)).filter(Boolean);
    const i = g('indicator'), ih = i ? hsOf(sys, i) : {}, l = g('light'); this.led = i && ih.screen ? new Led(sys, i, 256, 96) : null; this.sign = new ApplianceLamp(sys, i && !ih.screen ? ih.group ?? ih.light?.group ?? 'dishwasher_on' : null); this.lamp = new ApplianceLamp(sys, l ? hsOf(sys, l).light?.group ?? hsOf(sys, l).group ?? 'dishwasher' : null, l, 0.6);
    this.program = 'normal'; this.state = 'idle'; this.phase = 0; this.left = 0; this.total = 0; this.wait = 0; this.speed = 0; this.water = 20; this.warm = 0; this.finished = false; this.t = 0; this.said = 0; this.faceT = 0;
    this.cancelled = false; this.noise = new Hum(sys, 'dishwasher', node); this.filling = new Hum(sys, 'washer_fill', node); this.pump = new Hum(sys, 'drain', node);
    this.wires.on(g('btn_start'), 'press', () => this.start()); this.wires.on(g('btn_mode'), 'press', () => this.next()); this.wires.on(this.door, 'open', () => this.opened());
  },
  get opened01() { return this.wires.joint(this.door)?.value ?? 0; },
  get shut() { return this.opened01 < 1.5; },
  get phases() { return PROGRAMMES[this.program]; },
  get what() { return this.state === 'running' ? this.phases[this.phase][0] : null; },
  /** Seconds until it is done. */
  get remaining() { let s = this.left; if (!this.cancelled) for (let i = this.phase + 1; i < this.phases.length; i++) s += this.phases[i][1]; return s; },
  next() { this.beeper.beep(0.2, 1.1); if (this.state !== 'idle') return; this.finished = false; this.program = ORDER[(ORDER.indexOf(this.program) + 1) % ORDER.length]; this.said = 4; },
  start() {
    this.beeper.beep(0.28, 1.25); if (this.state !== 'idle') { this.stop(); return; }                    // Start again while it runs: cancel and pump out
    this.finished = this.cancelled = false; this.phase = 0; this.left = this.phases[0][1]; this.state = 'waiting'; this.wait = 0.8;
  },
  /** While there is water in it the pump runs first; with the door open it waits until that is shut. */
  stop() {
    const now = this.phases[this.phase][0]; if (this.state === 'waiting' || now === 'dry') { this.state = 'idle'; this.phase = 0; return; } if (this.cancelled) return;
    this.cancelled = true; if (now !== 'drain') { this.phase = this.phases.findLastIndex((p) => p[0] === 'drain'); this.left = this.phases[this.phase][1]; }
  },
  opened() {
    if (this.state === 'running') { this.state = 'paused'; play(this.sys, 'relay', this.node, 0.3); } this.wait = 1.4; this.finished = false; this.beeper.stop(); if (this.warm < 0.15) return;
    const d = this.door; d.getWorldPosition(at); at.y += 0.72; this.sys.fx?.puff?.({ at: [at.x, at.y, at.z], size: 0.42, density: 0.16 * this.warm, seconds: 2.6, white: 1, count: 5, rise: 0.55 });
  },

  /** Every step: the door waits for the racks. */
  fixed() { doorWaits(this.wires.joint(this.door), this.racks, (this.of ??= (n) => this.wires.joint(n)), 0.03); },
  update(dt) {
    this.wires.link(); this.beeper.update(dt); thermalOf(this.sys).update(); const door = this.wires.joint(this.door), a = this.opened01;
    if (this.state === 'waiting' || this.state === 'paused') { if (!this.shut) this.wait = 1.4; else if ((this.wait -= dt) <= 0) this.state = 'running'; }
    if (this.state === 'running' && !this.shut) { this.state = 'paused'; this.wait = 1.4; }
    const w = this.what; if (this.state === 'running') { this.water = ease(this.water, this.phases[this.phase][2], dt, 7); this.left -= dt; if (this.left <= 0) this.advance(); }
    // arms run up with the pump and coast down when it stops, as one sees when the door is opened quickly
    const spray = w === 'wash' || w === 'rinse'; this.speed = ease(this.speed, spray ? SPIN : 0, dt, spray ? 1.5 : 1.1); if (this.speed > 0.01) for (let i = 0; i < this.arms.length; i++) { const s = (i ? -1.15 : 1) * this.speed * dt, j = this.wires.joint(this.arms[i]); if (j) j.set(j.value + (s * 180) / Math.PI); else this.arms[i].rotateY(s); }
    const mute = this.shut ? 1 : 0.3, pulse = 0.85 + 0.15 * Math.sin(this.sys.time * 2.1); this.noise.set(spray ? 0.5 * pulse * mute : 0, w === 'rinse' ? 1.06 : 1); this.filling.set(w === 'fill' ? 0.14 : 0); this.pump.set(w === 'drain' ? 0.15 : 0);
    this.warm = this.state === 'running' && w !== 'fill' ? ease(this.warm, Math.max(0, (this.water - 30) / 40), dt, 6) : ease(this.warm, 0, dt, this.shut ? 120 : 4);
    this.t += dt; if (this.t > 0.5) { if (this.state === 'running' && w !== 'fill') this.bathe(this.t); this.t = 0; }
    if (door) { for (const r of this.racks) { const j = this.wires.joint(r.node); if (!j) continue; if (a < 62 && j.value > 0.005) { if (j.locked) j.unlock(); drive(j, 0, IN); } else lockIf(j, a < 70, 'Open the door first'); } }
    this.lamp.set(a > 8, 0.2); this.lamp.update(); const on = this.state === 'running' || (this.state !== 'idle' && this.sys.time % 1 < 0.5) || (this.finished && this.sys.time % 4 < 2) || (this.said > 0); this.sign.set(on, 0.1); this.sign.update(); this.said = Math.max(0, this.said - dt);
    if (this.led && (this.faceT -= dt) <= 0) { this.faceT = 0.1; if (this.state !== 'idle') this.led.show(mmss(this.remaining), '', [WORD[this.program]]); else if (this.said > 0) this.led.show(mmss(this.phases.reduce((s, p) => s + p[1], 0)), '', [WORD[this.program]]); else this.led.show(this.finished ? 'End' : ''); }
  },
  advance() {
    this.phase++; if (this.phase < this.phases.length && !this.cancelled) { this.left = this.phases[this.phase][1]; return; }
    const whole = !this.cancelled; this.cancelled = false; this.state = 'idle'; this.phase = 0; play(this.sys, 'relay', this.node, 0.3); if (!whole) return; this.finished = true; this.beeper.row(5, 0.7, 0.5); if (this.program !== 'rinse') this.clean();
  },
  inRacks(fn) { for (const r of this.racks) { worldBox(r.node, r.box, box); box.max.y += 0.1; propsIn(this.sys, box, fn); } },
  bathe(dt) { const th = thermalOf(this.sys); this.inRacks((rec) => th.soak(rec, this.water, dt, 90)); },
  /** Tells whoever keeps dirty plates that they are clean now. */
  clean() { const nodes = new Set(); this.inRacks((rec) => nodes.add(rec.node)); for (const n of nodes) for (const b of this.sys.interact?.registry?.byNode?.get?.(n) ?? []) b.washed?.(); this.sys.events?.emit?.('washed', { nodes: [...nodes], by: 'dishwasher' }); },

  interact(kind, ev) {
    if (kind !== 'use' || ev.part !== 'door') return false; const j = this.wires.joint(this.door); if (!j || j.value < 25) return false; let out = false;
    for (const r of this.racks) { const k = this.wires.joint(r.node); if (k && k.value > 0.01) { drive(k, 0, { speed: 1.1 }); out = true; } } if (!out || !this.sys.interact?.after) return false; this.sys.interact.after(0.5, () => j.target(0, { speed: 90 })); return true;
  },
  prompt(ev) {
    if (ev.part === 'btn_start') return this.cancelled ? 'Pumping out' : this.state !== 'idle' ? 'Stop dishwasher' : this.shut ? SAY[this.program][0] : 'Start when the door is closed'; if (ev.part === 'btn_mode') return this.state !== 'idle' ? null : SAY[this.program][1];
    return null;
  },
  dispose() { this.lamp?.dispose(); this.wires.dispose(); this.noise.stop(); this.filling.stop(); this.pump.stop(); this.led?.dispose(); },
};
