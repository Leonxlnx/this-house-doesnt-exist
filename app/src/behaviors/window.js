// Windows. Every part carries {"behavior":"window","role":...,"unit":"<opening>_u<n>"}; the parts of one unit work together.
//
// Double-hung (class Hung): two sashes on balances that stay where they are left, one or two cam locks on the lower sash.
//   lower, upper   slide joints, 0 = closed
//   lock           rotary, min = locked, max = open. The levers only turn while both sashes are closed
// Casement (class Casement): the sash swings out, moved only by the crank on the sill, held shut by a lever on the side.
//   casement       hinge joint, 0 = closed
//   crank          rotary, seven turns from closed to open
//   lock           rotary, min = locked, max = open
const OPEN = 0.55;                          // a lock past this share of its way lets go
const SLACK = 40;                           // degrees of crank before the sash follows
const clamp = (x, a, b) => (x < a ? a : x > b ? b : x);

class Unit {
  constructor(sys, id) { this.sys = sys; this.id = id; this.parts = {}; this.locks = []; this.next = null; this.ready = false; }
  /** Collects the joints of the unit: possible once every part is registered and physics has seen the room. */
  link() {
    if (this.ready) return true;
    const { sys } = this, found = {}, locks = [];
    for (const b of sys.byBehavior('window')) { if (b.hs.unit !== this.id) continue; const j = sys.joints.of(b.node); if (!j) return false; if (b.role === 'lock') locks.push(j); else found[b.role] = j; b.joint = j; b.unit = this; }
    if (!found.lower && !found.casement) return false;
    this.parts = found; this.locks = locks; this.ready = true;
    const tell = () => { this.settle(); sys.events.emit('opening', { id: this.id, kind: 'window', node: this.main.node, open01: this.open01 }); };
    for (const j of this.sashes) { j.on('open', tell); j.on('close', tell); }
    this.start(); this.settle(); return true;
  }
  get locked() { for (const l of this.locks) if (l.open01 < OPEN) return true; return false; }
  after(test, then) { this.next = { test, then, t: 0 }; }
  update(dt) {
    if (!this.link()) return;
    const n = this.next; if (n) { n.t += dt; if (n.test()) { this.next = null; n.then(); } else if (n.t > 3) this.next = null; }
    this.settle();
  }
  turnLocks(open) { for (const l of this.locks) l.target(open ? l.max : l.min, { speed: 460 }); }
  useLock() { if (this.shut && !this.next) this.turnLocks(this.locked); return true; }
  hold(joint, on, why) { if (joint && joint.locked !== on) { if (on) joint.lock(why); else joint.unlock(); } }
}

class Hung extends Unit {
  start() {}
  get main() { return this.parts.lower; }
  get sashes() { return this.parts.upper ? [this.parts.lower, this.parts.upper] : [this.parts.lower]; }
  get shut() { const { lower, upper } = this.parts; return lower.open01 < 0.004 && (!upper || upper.open01 < 0.004); }
  /** Share of the window that lets air and sound through. */
  get open01() { return Math.min(1, this.parts.lower.open01 + (this.parts.upper?.open01 ?? 0)); }
  settle() {
    const shut = this.shut, locked = this.locked, { lower, upper } = this.parts;
    this.hold(lower, shut && locked, 'window lock'); this.hold(upper, shut && locked, 'window lock');
    for (const l of this.locks) this.hold(l, !shut && l.open01 > 0.98, 'sash');
  }
  use(joint) {
    if (this.next) return true;
    if (joint.open01 > 0.06) { joint.target(joint.min); return true; }
    const up = () => { this.settle(); joint.target(joint.min + (joint.max - joint.min) * (joint === this.parts.upper ? 0.4 : 0.62)); };
    if (this.shut && this.locked) { this.turnLocks(true); this.after(() => this.locks.every((l) => l.open01 > 0.9), up); } else up();
    return true;
  }
  prompt(joint) { return joint.open01 > 0.06 ? 'Close window' : 'Open window'; }
}

class Casement extends Unit {
  start() { this.last = this.parts.crank?.value ?? 0; this.noise = null; }
  get main() { return this.parts.casement; }
  get sashes() { return [this.parts.casement]; }
  get shut() { return this.parts.casement.open01 < 0.004; }
  get open01() { return this.parts.casement.open01; }
  settle() {
    const { casement, crank } = this.parts, shut = this.shut, locked = this.locked;
    if (crank) this.hold(casement, true, 'operator');                       // the arm of the operator holds the sash
    this.hold(crank, shut && locked, 'window lock');
    for (const l of this.locks) this.hold(l, !shut && l.open01 > 0.98, 'sash');
  }
  fixed() {
    const { casement, crank } = this.parts; if (!crank || crank.value === this.last) return;
    this.last = crank.value; const f = clamp((crank.value - crank.min - SLACK) / (crank.max - crank.min - SLACK), 0, 1), was = casement.open01;
    casement.set(casement.min + (casement.max - casement.min) * f);
    if (was > 0 && f === 0) this.sys.audio.play('sash_close', { at: casement.node, gain: 0.35 });
  }
  update(dt) {
    super.update(dt); const { crank } = this.parts; if (!crank) return;
    const speed = Math.abs(crank.velocity) / 600;                           // 1 = a brisk hand
    if (speed > 0.04 && !crank.locked) { this.noise ??= this.sys.audio.loop('window_crank', { at: crank.node, gain: 0 }); if (this.noise) { this.noise.gain = Math.min(0.5, speed * 0.4); this.noise.rate = 0.7 + Math.min(speed, 1.5) * 0.4; } this.quiet = 0; }
    else if (this.noise) { this.noise.gain = 0; if ((this.quiet += dt) > 0.3) { this.noise.stop?.(); this.noise = null; } }
  }
  /** One press winds it open or shut, a press while it moves stops it. */
  use() {
    const { casement, crank } = this.parts; if (this.next) return true;
    if (!crank) { casement.target(casement.open01 > 0.1 ? casement.min : casement.max); return true; }
    if (Math.abs(crank.velocity) > 20) { crank.target(crank.value, { speed: 2000 }); return true; }
    if (casement.open01 > 0.04) { crank.target(crank.min, { speed: 860 }); return true; }
    const wind = () => { this.settle(); crank.target(crank.min + (crank.max - crank.min) * 0.8, { speed: 860 }); };
    if (this.locked) { this.turnLocks(true); this.after(() => !this.locks.some((l) => l.open01 < 0.9), wind); } else wind();
    return true;
  }
  prompt() { const c = this.parts.crank; return c && Math.abs(c.velocity) > 20 ? 'Stop' : this.open01 > 0.04 ? 'Close window' : 'Open window'; }
}

export default {
  name: 'window',
  setup(node, hs, sys) {
    this.node = node; this.hs = hs; this.sys = sys; this.role = hs.role; this.joint = null;
    // one part of every unit runs it: the lower sash or the casement sash. link() then hands the unit to the others
    this.unit = this.role === 'lower' ? new Hung(sys, hs.unit) : this.role === 'casement' ? new Casement(sys, hs.unit) : null; this.leads = !!this.unit;
  },
  dispose() { if (this.leads && this.unit.noise) { this.unit.noise.stop?.(); this.unit.noise = null; } },
  update(dt) { if (this.leads) this.unit.update(dt); },
  fixed() { if (this.leads && this.unit.ready && this.unit.fixed) this.unit.fixed(); },
  interact(kind) {
    if (kind !== 'use' || !this.unit?.ready) return false;
    return this.role === 'lock' ? this.unit.useLock() : this.unit.use(this.joint);
  },
  prompt() {
    if (!this.unit?.ready || this.unit.next) return null;
    if (this.role === 'lock') return this.unit.shut ? (this.unit.locked ? 'Unlock window' : 'Lock window') : '';
    return this.unit.prompt(this.joint);
  },
};
