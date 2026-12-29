// A billiard ball. {"behavior": "pool_ball", "ball": 0..15} (0 = cue ball). It only tells pool.js which one it is; on the cloth pool_physics.js moves it.
// With a cue in the hand both mouse buttons shoot: the left one is handed on to the cue.
import { balls } from './pool.js';
export default {
  name: 'pool_ball',
  setup(node, hs, sys) { this.sys = sys; this.n = hs.ball ?? 0; this.tool = null; balls.add(this); },
  dispose() { balls.delete(this); },
  /** Behaviour of the thing in the hand that can do something with a ball. */
  ask(ev) { if (!ev?.held || ev.tool || ev.held === this.node) return null; for (const b of this.sys.interact?.registry?.chain?.(ev.held) ?? []) if (typeof b.can === 'function' && b.can(ev)) return b; return null; },
  prompt(ev) { return this.ask(ev)?.can(ev) ?? null; },
  interact(kind, ev) {
    if (kind === 'drag' || kind === 'release') { const t = this.tool; if (kind === 'release') this.tool = null; return t ? t.interact(kind, ev) : false; }
    if (kind !== 'press') return false; const b = this.ask(ev); if (!b) return false; ev.tool = true; if (b.interact(kind, ev)) { this.tool = b; return true; } ev.tool = false; return false;
  },
};
