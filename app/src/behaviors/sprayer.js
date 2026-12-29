// Trigger bottles, spray cans and the fire extinguisher: {"behavior":"sprayer","jet":"trigger"|"can"|"powder"} on the root (a prop) with an empty {"fx":"nozzle"}, its front (-Y in Blender) along the jet.
// Only in the hand: the right button squirts once (trigger) or sprays as long as it is held. The mist lands as fine drops on what is in front, powder puts candles out.
const JETS = {
  trigger: { reach: 0.75, every: 0, puff: { size: 0.018, density: 0.05, seconds: 0.7, white: 1, count: 2, speed: 0.10, rise: -0.05 }, at: [0.07, 0.18, 0.32], drops: 9, db: 54, hold: 0.13 },
  can: { reach: 0.55, every: 0.07, puff: { size: 0.014, density: 0.05, seconds: 0.6, white: 1, count: 1, speed: 0.08, rise: -0.03 }, at: [0.06, 0.16, 0.28], drops: 2, db: 58 },
  powder: { reach: 3.0, every: 0.05, puff: { size: 0.10, density: 0.55, seconds: 2.6, white: 0.75, count: 2, speed: 0.45, rise: 0.02 }, at: [0.25, 0.7, 1.3, 2.0], drops: 0, db: 80, seconds: 13 },
};

export default {
  name: 'sprayer',
  setup(node, hs, sys) {
    const V = sys.THREE.Vector3; this.sys = sys; this.jet = JETS[hs.jet] ?? JETS.trigger; this.nozzle = null; this.p = new V(); this.d = new V(); this.q = new V(); this.on = false; this.wait = 0; this.left = this.jet.seconds ?? Infinity; this.hiss = null; this.stop = 0; this.step = 0;
    node.traverse((n) => { if (!this.nozzle && sys.hs(n).fx === 'nozzle') this.nozzle = n; });
  },
  dispose() { this.quiet(); },
  quiet() { this.hiss?.stop?.(); this.hiss = null; },
  /** One burst: soft clouds along the jet, drops where it lands. */
  burst() {
    const { sys, jet, p, d, q } = this; this.nozzle.getWorldPosition(p); d.set(0, 0, 1).transformDirection(this.nozzle.matrixWorld);
    if (sys.grab?.held === this.node && sys.camera) { sys.camera.getWorldDirection(q).multiplyScalar(jet.reach + 0.6).add(sys.camera.position).sub(p); if (q.lengthSq() > 1e-4) d.copy(q).normalize(); }          // the hand aims where the eyes look
    const hit = sys.physics?.raycast?.(p, d, jet.reach, { exclude: this.node }) || null, far = hit ? hit.distance : jet.reach;
    if (jet.every && jet.at.length > 1) { const a = jet.at[this.step++ % jet.at.length]; if (a < far) sys.fx?.puff?.({ ...jet.puff, at: q.copy(p).addScaledVector(d, a).clone(), size: jet.puff.size * (0.5 + 1.6 * a / jet.reach) }); }
    else for (const a of jet.at) if (a < far) sys.fx?.puff?.({ ...jet.puff, at: q.copy(p).addScaledVector(d, a).clone(), size: jet.puff.size * (0.6 + 1.6 * a / jet.reach) });
    if (hit?.point && jet.drops) sys.fx?.splash?.({ at: hit.point.clone(), normal: hit.normal?.clone?.(), speed: 0.35, count: jet.drops, liquid: 'water', rest: 9, spread: 1.5 });
    if (jet === JETS.powder) { if (hit?.point) sys.fx?.puff?.({ ...jet.puff, at: hit.point.clone(), size: 0.16 }); for (const c of sys.byBehavior?.('candle') ?? []) { c.node.getWorldPosition(q).sub(p); const l = q.dot(d); if (l > 0 && l < far + 0.3 && q.addScaledVector(d, -l).length() < 0.10 + 0.22 * l) c.light?.(false); } }
  },
  start() {
    const { sys, jet } = this; if (!this.nozzle || this.on) return; if (this.left <= 0) { sys.audio?.play?.('button_down', { at: this.nozzle, gain: 0.3 }); return; }
    this.on = true; this.wait = 0; if (!jet.every) sys.audio?.play?.('button_down', { at: this.nozzle, gain: 0.4 }); this.hiss ??= sys.audio?.noise?.({ at: this.nozzle, color: 'white', db: jet.db }) ?? null; if (!jet.every) { this.burst(); this.stop = jet.hold; }
  },
  update(dt) {
    if (this.stop > 0 && (this.stop -= dt) <= 0) this.quiet(); if (!this.on || !this.jet.every) return;
    if (this.sys.grab && this.sys.grab.held !== this.node) return this.end(); this.left -= dt; if (this.left <= 0) return this.end();
    this.wait -= dt; if (this.wait <= 0) { this.wait = this.jet.every; this.burst(); }
  },
  end() { this.on = false; if (this.jet.every) this.quiet(); },
  interact(kind, ev) {
    if (!this.nozzle || ev.tool !== true) return false; if (kind === 'press') { this.start(); return true; } if (kind === 'release') { this.end(); return true; }
    if (kind !== 'use') return false; this.start(); this.on = false; if (this.jet.every) { this.burst(); this.stop = 0.15; } return true;
  },
};
