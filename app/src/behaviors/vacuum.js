// Upright vacuum cleaner: {"behavior":"vacuum"} on the root (a prop) with an empty {"fx":"intake"} under the head. A click switches the motor on and off; while it runs, crumbs, splinters and dust under the head go.
export default {
  name: 'vacuum',
  setup(node, hs, sys) { this.sys = sys; this.on = false; this.motor = null; this.head = null; this.level = 0; this.wait = 0; this.p = new sys.THREE.Vector3(); node.traverse((n) => { if (!this.head && sys.hs(n).fx === 'intake') this.head = n; }); },
  dispose() { this.motor?.stop?.(); this.motor = null; },
  set(on) { if (on === this.on) return; this.on = on; this.sys.audio?.play?.('switch_flip', { at: this.node, gain: 0.5 }); if (on) { this.motor?.stop?.(); this.motor = this.sys.audio?.loop?.('vacuum', { at: this.node, gain: 0.02, rate: 0.5 }) ?? null; } },
  update(dt) {
    if (!this.on && !this.motor) return; this.level = Math.min(1, Math.max(0, this.level + (this.on ? dt / 0.7 : -dt / 1.6)));
    if (this.motor) { this.motor.gain = 0.5 * this.level; this.motor.rate = 0.45 + 0.55 * this.level; if (!this.on && this.level === 0) { this.motor.stop?.(); this.motor = null; } }
    if (this.on && (this.wait -= dt) <= 0) { this.wait = 0.1; (this.head ?? this.node).getWorldPosition(this.p); this.sys.fx?.wipe?.(this.p, 0.17); }
  },
  interact(kind, ev) { if (kind !== 'use' || ev.held) return false; this.set(!this.on); return true; },
  prompt(ev) { return ev?.held ? null : this.on ? 'Turn off vacuum' : 'Turn on vacuum'; },
};
