// Paddling pool on the lawn. The water in the picture gives way to real water (fx.basin) when somebody comes near: things float in it, it rings when something falls in or a foot moves, the hose fills it, it runs over.
//   {"behavior": "yard_pool"} on the root; parts: water (flat mesh, until then), basin (Empty at the floor of the pool, {"basin": shape, "level": metres of water over the ground}).
import { THREE, clamp, hsOf, partsOf, play } from './kitchen_util.js';

const NEAR = 18, STEP = 0.30, p = new THREE.Vector3(), c = new THREE.Vector3(), half = new THREE.Vector3();

export default {
  name: 'yard_pool',
  setup(node, hs, sys) {
    this.sys = sys; const parts = partsOf(sys, node); this.flat = parts.get('water') ?? null; this.at = parts.get('basin') ?? null; const h = this.at ? hsOf(sys, this.at) : {}; this.shape = h.basin ?? { type: 'ellipse', size: [1.2, 1.2], depth: 0.38, taper: 1 }; this.deep = Math.max(0.02, (h.level ?? 0.17) - (this.at?.position.y ?? 0));
    this.basin = null; this.off = null; this.t = 0; this.foot = new THREE.Vector3(1e9, 0, 0); this.way = 0; this.wet = false; this.y0 = -9; this.each = (rec) => this.stir(rec);
  },
  dispose() { this.off?.(); this.basin?.dispose?.(); this.basin = this.off = null; if (this.flat) this.flat.visible = true; },
  make() {
    const { sys } = this, n = this.at; if (this.basin || !n || !sys.fx?.basin) return; const b = sys.fx.basin(n, { shape: this.shape, drain: { rate: 0 }, open: false, sound: false }); if (!b?.add) { this.at = null; return; } this.basin = b;
    // litres for the height in the picture: the shape of the basin knows them, else a cylinder
    const r = this.shape.size[0] / 2, area = Math.PI * r * r; let lo = 0, hi = area * this.deep * 1600; if (b.heightOf) { for (let i = 0; i < 22; i++) { const m = (lo + hi) / 2; if (b.heightOf(m / 1000) < this.deep) lo = m; else hi = m; } } else hi = area * this.deep * 1000; b.add(hi); if (this.flat) this.flat.visible = false;
    n.getWorldPosition(c); this.x = c.x; this.y = c.y; this.z = c.z; this.r = r; this.off = sys.physics?.addWater?.({ contains: (x, z) => Math.hypot(x - this.x, z - this.z) < this.r, level: () => this.basin.surfaceY, bottom: c.y, density: 1000 }) ?? null;
  },
  update(dt) {
    if (!this.at) return; if ((this.t -= dt) > 0) return; const far = this.sys.camera ? this.at.getWorldPosition(p).distanceTo(this.sys.camera.position) : 0; this.t = far > NEAR ? 0.5 : 0.1; if (far > NEAR) return;
    this.make(); if (!this.basin) return; const y = this.basin.surfaceY; this.rises = Math.abs(y - this.y0) > 0.0015; if (this.rises) this.y0 = y; c.set(this.x, y, this.z); half.set(this.r, 0.16, this.r); this.sys.physics?.inside?.(c, half, this.each); this.step(y);
  },
  /** Things that move in the water make rings. */
  stir(rec) {
    if (this.rises && !rec.held) rec.body?.wakeUp?.(); rec.node.getWorldPosition(p); if (Math.hypot(p.x - this.x, p.z - this.z) > this.r) return; const v = rec.lv?.length?.() ?? 0, r = rec.bh ? Math.max(rec.bh.x, rec.bh.y, rec.bh.z) : rec.radius ?? 0.04;
    if (v > 0.12 && Math.abs(p.y - this.basin.surfaceY) < r + 0.03) { this.basin.disturb?.(p, clamp(v, 0, 1.4), clamp(r, 0.015, 0.12)); if (v > 1.3) { this.sys.fx?.splash?.({ at: p.clone().setY(this.basin.surfaceY), speed: 0.6 + v * 0.4, strength: 0.5, count: 7, liquid: 'water' }); play(this.sys, 'splash', p.clone(), clamp(0.12 * v), 1.1); } }
  },
  /** Somebody wades through it. */
  step(y) {
    const q = this.sys.player?.position; if (!q) return; const inside = Math.hypot(q.x - this.x, q.z - this.z) < this.r - 0.05 && q.y < y + 0.05 && q.y > this.y - 0.4;
    if (inside !== this.wet) { this.wet = inside; p.set(q.x, y, q.z); this.basin.disturb?.(p, 1.1, 0.1); play(this.sys, 'splash', p.clone(), 0.3, 1); this.foot.copy(q); this.way = 0; return; } if (!inside) return;
    const d = Math.hypot(q.x - this.foot.x, q.z - this.foot.z); this.foot.copy(q); if (d < 0.004) return; p.set(q.x, y, q.z); this.basin.disturb?.(p, clamp(d * 9, 0.1, 1.2), 0.08); if ((this.way += d) > STEP) { this.way = 0; play(this.sys, 'splash', p.clone(), 0.16, 1.15); }
  },
};
