// Sit-stand desk, {"behavior":"office_desk"}: two keys under the front edge drive the top (slide joint "top", 0 to 42 cm) for as long as they are held, 38 mm per second. Between that the spindles hold it:
// the joint is locked, whatever stands on it. Everything on the top rides along by contact, nothing is glued. The leads between wall, computer and tray (part "lead") are one
// mesh: their upper ends go up with the tray, the lower ends stay, between hs.x[0] and hs.x[1] (metres along the desk) one goes over into the other.
const SPEED = 0.038, FORCE = 2600;

export default {
  name: 'office_desk',
  setup(node, hs, sys) { this.sys = sys; this.node = node; this.off = []; this.dir = 0; this.top = null; this.motor = null; this.parts = {}; node.traverse((n) => { const p = sys.hs(n)?.part; if (p) this.parts[p] ??= n; }); },
  dispose() { for (const f of this.off) f(); this.off.length = 0; this.motor?.stop?.(0.1); this.motor = null; for (const w of this.wire ?? []) w.g.dispose(); this.wire = null; },
  ready() {
    const J = (p) => (this.parts[p] ? this.sys.joints?.of?.(this.parts[p]) ?? null : null), top = J('top'), up = J('up'), down = J('down'); if (!top) return; this.top = top; top.lock('spindle');
    for (const [j, d] of [[up, 1], [down, -1]]) if (j) this.off.push(j.on('press', () => this.go(d)), j.on('release', () => { if (this.dir === d) this.go(0); }));
  },
  go(d) {
    const t = this.top; if (!t || d === this.dir) return; this.dir = d; if (!d) { t.lock('spindle'); this.motor?.stop?.(0.12); this.motor = null; this.sys.audio?.play?.('button_down', { at: this.parts.top, gain: 0.12, rate: 0.6 }); return; }
    t.unlock(); t.target(d > 0 ? t.max : t.min, { speed: SPEED, force: FORCE }); this.motor ??= this.sys.audio?.loop?.('mixer', { at: this.parts.top, gain: 0.10, rate: 0.62 }) ?? null;
  },
  update() { if (!this.top) { this.ready(); return; } if (!this.dir) return; const t = this.top; this.wires(t.value); if (this.dir > 0 ? t.value >= t.max - 0.0005 : t.value <= t.min + 0.0005) this.go(0); },
  /** Leads at a lift of h metres. */
  wires(h) {
    const L = this.parts.lead; if (!L || Math.abs(h - (this.h ?? 0)) < 0.0015) return; this.h = h; this.wire ??= this.prepare(L);
    for (const w of this.wire) { for (let i = 0; i < w.k.length; i++) w.pos[i * 3 + 1] = w.y[i] + h * w.k[i]; w.g.attributes.position.needsUpdate = true; }
  },
  prepare(L) {
    const [a, b] = this.sys.hs(L)?.x ?? [-0.64, -0.47], T = this.sys.THREE, out = [];
    L.traverse((mesh) => {
      const P = mesh.isMesh && mesh.geometry?.attributes.position; if (!P) return; const n = P.count, pos = new Float32Array(n * 3), y = new Float32Array(n), k = new Float32Array(n);
      for (let i = 0; i < n; i++) { const x = P.getX(i), s = Math.min(1, Math.max(0, (x - a) / (b - a))); pos[i * 3] = x; pos[i * 3 + 1] = y[i] = P.getY(i); pos[i * 3 + 2] = P.getZ(i); k[i] = s * s * (3 - 2 * s); }
      const g = mesh.geometry.clone(); g.setAttribute('position', new T.BufferAttribute(pos, 3)); g.boundingBox = null; g.computeBoundingSphere(); g.boundingSphere.radius += 0.45;      // stays right for every height
      this.sys.world?.batches?.forget?.(mesh.hsRec ?? {}); if (mesh.userData) mesh.userData.batched = false; mesh.geometry = g; out.push({ g, pos, y, k });
    }); return out;
  },
  /** The top is a part that moves, but nobody pulls it: a click with something in the hand puts that down, any other click does nothing. */
  interact(kind, ev) { if (ev?.part !== 'top' || (kind !== 'use' && kind !== 'press')) return false; if (ev.held) { if (!ev.point || !ev.normal || ev.normal.y < 0.7) return kind === 'use'; this.sys.grab?.putDown?.(ev.point.clone(), ev.normal.clone()); return true; } return kind === 'use'; },
  prompt(ev) { const p = ev?.part; if (p === 'top') return ev.held ? 'Put down' : ''; if (ev?.held) return null; return p === 'up' ? 'Hold to raise desk' : p === 'down' ? 'Hold to lower desk' : null; },
};
