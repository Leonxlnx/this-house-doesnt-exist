// Floor fan, {"behavior":"floor_fan"}: knob at the back with 0, 1, 2, 3. The blades come up in two seconds and run down in eight, the air goes where the head looks and moves light things a little.
import { Voice } from './life_common.js';
const RPM = [0, 640, 860, 1080], TAU = Math.PI * 2, UP = 0.9, DOWN = 3.4;

export default {
  name: 'floor_fan',
  setup(node, hs, sys) { this.sys = sys; this.node = node; this.w = 0; this.off = []; this.knob = null; this.air = null; this.dir = new sys.THREE.Vector3(0, 0, 1); this.at = new sys.THREE.Vector3(); this.p = {}; node.traverse((n) => { const q = sys.hs(n)?.part; if (q) this.p[q] ??= n; }); this.voice = new Voice(sys, 'ceiling_fan', this.p.head ?? node); },
  dispose() { this.voice.stop(); this.air?.dispose?.(); this.air = null; for (const f of this.off) f(); this.off.length = 0; },
  get step() { return this.knob ? Math.round(this.knob.value / 40) : 0; },
  fixed(h) {                                                    // half a newton on a sheet of paper is a storm: only what is light and loose
    if (this.k < 0.3 || ++this.tick % 6 || !this.sys.physics?.near) return; const { sys, at, dir } = this; this.half ??= { x: 0.55, y: 0.45, z: 0.55 }; this.mid ??= at.clone(); this.mid.copy(at).addScaledVector(dir, 0.75);
    for (const r of sys.physics.near(this.mid, this.half)) { if (r.kind !== 'prop' || r.held || !(r.mass < 0.06) || r.node === this.node || !r.body) continue; const t = r.body.translation(), d = Math.max(0.3, Math.hypot(t.x - at.x, t.y - at.y, t.z - at.z)), J = (Math.min(0.05, r.mass * 4) * this.k * h * 6) / (1 + d * d * 2); r.body.applyImpulse({ x: dir.x * J, y: Math.max(0, dir.y) * J, z: dir.z * J }, true); }
  },
  k: 0, tick: 0,
  update(dt) {
    if (!this.knob && this.p.knob) this.knob = this.sys.joints?.of?.(this.p.knob) ?? null; const want = (RPM[this.step] / 60) * TAU; if (!want && !this.w) return;
    this.w += (want - this.w) * (1 - Math.exp(-dt / (want > this.w ? UP : DOWN))); if (!want && this.w < 0.4) this.w = 0; if (this.p.rotor) this.p.rotor.rotation.z = (this.p.rotor.rotation.z + this.w * dt) % TAU; const k = (this.k = this.w / ((RPM[3] / 60) * TAU)); this.voice.set(k * 0.62, 1.15 + 0.9 * k);
    const h = this.p.head ?? this.node; h.updateWorldMatrix(true, false); this.dir.set(0, 0, 1).transformDirection(h.matrixWorld); this.at.setFromMatrixPosition(h.matrixWorld); if (this.w) this.air ??= this.sys.fx?.draft?.({ at: h, dir: this.dir, speed: 2.6, radius: 1.2, level: 0 }) ?? null; if (this.air) { this.air.level = k; this.air.dir?.copy?.(this.dir); }
  },
  interact(kind, ev) { if (kind !== 'use' || ev?.held || !this.knob || ev?.part === 'knob' || ev?.part === 'head') return false; const n = (this.step + 1) % 4; this.knob.target(n * 40, { speed: 500 }); return true; },
  prompt(ev) { if (ev?.held || !this.knob) return null; if (ev?.part === 'head') return 'Tilt fan'; return ['Turn fan to low', 'Turn fan to medium', 'Turn fan to high', 'Turn off fan'][this.step]; },
};
