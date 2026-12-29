// Blowing out candles. {"behavior": ["use_blow", "candle"]}: before the candle's own behaviour. A click on a lit candle is a breath: the flames in its way lean over and go out,
// near ones at once, far ones not always; a breath reaches all candles in line within half a metre.
import { burst, later, v3 } from './use_common.js';

const REACH = 1.9, CONE = 0.1;                    // metres from the mouth; half width of the breath at the first candle
const _d = v3(), _p = v3(), _e = v3();
export default {
  name: 'use_blow',
  setup(node, hs, sys) { this.sys = sys; this.draft = null; this.busy = 0; },
  dispose() { this.draft?.dispose?.(); this.draft = null; },
  mine() { for (const b of this.sys.interact?.registry?.chain?.(this.node) ?? []) if (b !== this && typeof b.light === 'function' && b.wick) return b; return null; },
  interact(kind, ev) {
    if (kind !== 'use' || ev.held) return false; const c = this.mine(); if (!c?.lit) return false; if (this.busy > 0) return true; const { sys } = this, mouth = sys.camera.position.clone(); mouth.y -= 0.07; const e = c.wick.matrixWorld.elements, to = v3(e[12], e[13] + 0.01, e[14]), dir = _d.copy(to).sub(mouth).normalize().clone(), dist = mouth.distanceTo(to); if (dist > REACH) return false; this.busy = 0.6; burst(sys, 'breath', mouth, 0.34, 0.5);
    this.draft = sys.fx?.draft?.({ at: to, dir, speed: 2.6, radius: 0.2 }) ?? null; later(sys, 0.36, () => { this.draft?.dispose?.(); this.draft = null; });
    later(sys, 0.12 + dist * 0.1, () => { let n = 0; for (const b of sys.byBehavior?.('candle') ?? []) { if (!b.lit || !b.wick) continue; const m = b.wick.matrixWorld.elements; _p.set(m[12], m[13], m[14]).sub(mouth); const l = _p.dot(dir); if (l < 0 || l > dist + 0.5) continue; const off = _e.copy(_p).addScaledVector(dir, -l).length(); if (off > CONE + (l - dist) * 0.25 && b !== c) continue; const k = (b === c ? 0.97 : 0.8) - 0.18 * Math.max(0, l - 0.7); if (Math.random() < k) { b.light(false); n++; } } this.out = n; }); return true;
  },
  update(dt) { if (this.busy > 0) this.busy -= dt; },
};
