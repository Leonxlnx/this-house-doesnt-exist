// Motor screen on the wall: {"behavior":"projector_screen","travel":1.27} on the root. Part "sheet" = cloth and weight bar, a slide joint that goes up (0 = down as it was modelled), its origin lies in the slot of the housing;
// part "picture" = the mesh with the screen material below it, part "glow" = the place of the light. Whatever would stand above the slot is laid into the slot, so the cloth really disappears in the housing.
const SPEED = 0.11;                          // m/s of the motor

export default {
  name: 'projector_screen',
  setup(node, hs, sys) { this.sys = sys; this.travel = hs.travel ?? 1.2; this.joint = null; this.edges = null; this.at = 0; this.want = null; this.motor = null; this.parts = {}; node.traverse((n) => { const p = sys.hs(n).part; if (p) this.parts[p] = n; }); },
  dispose() { this.motor?.stop?.(); this.motor = null; },
  get picture() { return this.parts.picture ?? null; }, get glow() { return this.parts.glow ?? null; },
  /** 1 = the whole picture hangs free. */
  get open() { return this.at < 0.02 ? 1 : 0; }, get up() { return this.at > this.travel * 0.5; }, get moving() { return !!this.motor || this.want !== null; },
  /** Sends the cloth up or down. */
  roll(up) { this.want = up ? this.travel : 0; if (Math.abs(this.want - this.at) < 0.004) this.want = null; },
  prepare() {
    this.edges = []; this.parts.sheet?.traverse((mesh) => { const P = mesh.isMesh && mesh.geometry?.attributes.position; if (!P) return; const g = (mesh.geometry = mesh.geometry.clone()); this.sys.world?.batches?.forget?.(mesh.hsRec ?? {}); const y = new Float32Array(P.count); for (let i = 0; i < P.count; i++) y[i] = P.getY(i); g.computeBoundingSphere(); if (g.boundingSphere) g.boundingSphere.radius += this.travel; g.boundingBox = null; this.edges.push({ g, y, off: mesh === this.parts.sheet ? 0 : mesh.position.y }); });
  },
  update() {
    const j = (this.joint ??= this.parts.sheet ? this.sys.joints?.of?.(this.parts.sheet) ?? null : null); if (!j) return;
    if (this.want !== null) { j.target(this.want, { speed: SPEED }); if (!this.motor) { this.motor = this.sys.audio?.loop?.('microwave_hum', { at: this.node, gain: 0.5, rate: 1.25 }) ?? { stop() {} }; this.sys.audio?.play?.('switch_flip', { at: this.node, gain: 0.3 }); } if (Math.abs(j.value - this.want) < 0.004) { this.want = null; this.motor?.stop?.(); this.motor = null; } }
    if (Math.abs(j.value - this.at) < 1e-5) return; if (!this.edges) this.prepare(); this.at = j.value; for (const e of this.edges) { const P = e.g.attributes.position, m = -this.at - e.off; for (let i = 0; i < e.y.length; i++) P.setY(i, Math.min(e.y[i], m)); P.needsUpdate = true; }
  },
  projector() { return (this.sys.byBehavior?.('projector') ?? []).find((p) => p.cloth?.() === this) ?? null; },
  prompt(ev) { if (ev?.held) return null; if (this.want !== null) return 'Stop screen'; if (this.up) return 'Lower screen'; const p = this.part(ev); if (p === 'bar') return 'Raise screen'; const m = this.projector(); return !m ? 'Raise screen' : !m.on ? 'Start film night' : m.film === 'menu' ? 'Play film' : m.paused ? 'Play' : 'Pause'; },
  part(ev) { const p = ev?.point, w = this.sys.THREE; if (p && this.parts.sheet) { const y = this.parts.sheet.worldToLocal(new w.Vector3().copy(p)).y; if (y < -0.012 - this.travel) return 'bar'; } let n = ev?.node; for (let i = 0; n && i < 5; i++, n = n.parent) { const p = this.sys.hs(n).part; if (p === 'bar' || p === 'housing') return 'bar'; if (p) return p; } return null; },
  interact(kind, ev) {
    if (kind === 'press') return !ev.held && !ev.tool; if (kind === 'drag') return true; if (kind === 'release') { if (ev.click) this.click(ev); return true; } if (kind !== 'use' || ev.held) return false; this.click(ev); return true;
  },
  click(ev) { if (this.want !== null) { this.want = null; const j = this.joint; j?.target?.(j.value); this.motor?.stop?.(); this.motor = null; return; } if (this.up) return this.roll(false); const m = this.part(ev) === 'bar' ? null : this.projector(); if (!m) { if (this.projector()?.on) this.projector().power(false); return this.roll(true); } m.key(m.on ? 'ok' : 'power'); },
};
