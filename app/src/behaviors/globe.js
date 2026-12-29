// Table globe (blender/assets/study/globe.py). The ball follows the finger, turns on when it is let go and comes to rest by itself; a click gives it a push.
// The foot is an ordinary thing: hold it to carry the globe.
const REST = 0.02, DRAG = 0.42, RUB = 0.10;                                    // rad/s that count as standing still; air and felt: share of the speed per second, and rad/s2
const PUSH = 3.4, MOST = 22;                                                   // rad/s of a click, and at most
const show = (n) => { if (!n.matrixAutoUpdate) { n.updateMatrix(); n.matrixWorldNeedsUpdate = true; } };

export default {
  name: 'globe',
  setup(node, hs, sys) {
    this.node = node; this.sys = sys; this.ball = null; this.a = 0; this.w = 0; this.hand = false; this.moved = 0; this.sum = 0; this.r = 0.13;
    node.traverse((n) => { const h = n === node ? null : sys.hs(n); if (h?.part === 'ball') { this.ball = n; this.r = h.r ?? 0.13; } });
    if (this.ball) this.q0 = this.ball.quaternion.clone(); this.Y = new sys.THREE.Vector3(0, 1, 0); this.q = new sys.THREE.Quaternion();
  },
  update(dt) {
    if (!this.ball || (!this.hand && this.w === 0)) return;
    if (this.hand) { const v = this.sum / Math.max(dt, 1e-3); this.w += (v - this.w) * Math.min(1, dt * 18); this.a += this.sum; this.sum = 0; }
    else { this.a += this.w * dt; const s = Math.abs(this.w), k = Math.max(0, s * Math.exp(-DRAG * dt) - RUB * dt); this.w = k < REST ? 0 : Math.sign(this.w) * k; }
    this.a %= Math.PI * 2; this.ball.quaternion.copy(this.q0).multiply(this.q.setFromAxisAngle(this.Y, this.a)); show(this.ball); this.sys.world?.touch?.(this.ball);
  },
  interact(kind, ev) {
    if (!this.ball || ev?.held || ev?.tool) return false;
    if (kind === 'press') { if (ev.part !== 'ball') return false; this.hand = true; this.moved = 0; this.sum = 0; return true; }
    if (kind === 'drag') { if (!this.hand) return false; const d = (ev.dx || 0) / this.r; this.sum += d; this.moved += Math.abs(ev.dx || 0) + Math.abs(ev.dy || 0); return true; }
    if (kind === 'release') { if (!this.hand) return false; this.hand = false; if (this.moved < 0.004) this.push(); this.w = Math.max(-MOST, Math.min(MOST, this.w)); return true; }
    if (kind === 'use' && ev?.part === 'ball') { this.push(); return true; } return false;
  },
  /** The world turns to the east. */
  push() { this.w = Math.min(MOST, Math.max(this.w, 0) + PUSH); this.sys.audio?.play?.('cloth', { at: this.node, gain: 0.12, rate: 1.4 }); },
  prompt(ev) { return !ev?.held && ev?.part === 'ball' ? 'Turn the globe' : null; },
};
