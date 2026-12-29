// The triangle. {"behavior": "pool_rack"}. In the hand, right click over the table: all balls come back and lie ready for the break.
import { tables } from './pool.js';
export default {
  name: 'pool_rack',
  setup(node, hs, sys) { this.sys = sys; },
  table(ev) { for (const t of tables) if (t.sys === this.sys) { if (ev?.node === t.node) return t; const p = ev?.point && t.inside(ev.point); if (p && Math.abs(p.x) < t.pool.t.L / 2 + 0.16 && Math.abs(p.y) < t.pool.t.W / 2 + 0.16 && p.z > -0.1 && p.z < 0.2) return t; } return null; },
  can(ev) { const t = this.table(ev); return t && !t.busy ? 'Rack the balls' : null; },
  inHand(ev) { return this.table(ev) ? { right: 'Rack the balls' } : null; },
  interact(kind, ev) { if (!ev.tool || kind !== 'use') return false; const t = this.table(ev); if (!t) return false; if (t.busy) { this.sys.ui?.note?.('The balls are still moving', 2); return true; } t.rack(); return true; },
};
