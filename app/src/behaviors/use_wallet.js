// Wallet. {"behavior": "use_wallet"}; "inside": kinds of use_little.js, the first lies deepest. A click with a free hand (or E while it is held) takes the front one out, a bill or a card in the hand goes back in.
import { give, isHeld, isPaper, note, propOf, seedOf, sound, v3 } from './use_common.js';
import { KINDS, little } from './use_little.js';

export default {
  name: 'use_wallet',
  setup(node, hs, sys) { this.sys = sys; const s = seedOf(node); this.in = (hs.inside ?? (s % 2 ? ['folded receipt', 'dollar bill', 'five dollar bill', 'dollar bill'] : ['folded receipt', 'folded receipt', 'twenty dollar bill', 'dollar bill'])).filter((k) => KINDS.includes(k)).map((kind, i) => ({ kind, seed: s + i * 17 })); },
  fits(held) { const r = propOf(this.sys, held); return !!r && (isPaper(r) || /card/.test(r.hs.name ?? '')) && r.mass < 0.008 && [r.bh.x, r.bh.y, r.bh.z].sort((a, b) => b - a)[0] < 0.085; },
  prompt(ev) { return ev?.held ? (this.fits(ev.held) ? 'Put in wallet' : null) : this.in.length ? 'Look in wallet' : null; },
  interact(kind, ev) {
    if (kind !== 'use') return false; const { sys, node } = this; if (ev.tool) { if (!isHeld(sys, node) || sys.input?.down?.('Mouse2')) return false; return !!this.take(true); }
    if (ev.held) { if (!this.fits(ev.held)) return false; const r = propOf(sys, ev.held); this.in.push(r.little ?? { node: ev.held }); sys.grab.drop(); sys.physics.remove(ev.held); sound(sys, 'paper_soft', node); return true; } return !!this.take(false);
  },
  take(held) {
    const { sys, node } = this, e = this.in.pop(); if (!e) { note(sys, 'The wallet is empty'); return held; } const at = node.localToWorld(v3(0, 0.035, 0)); let r = null; if (e.node) { e.node.position.copy(at); sys.scene.add(e.node); r = sys.physics.adopt(e.node); } else { r = little(sys, e.kind, at, { seed: e.seed }); if (r) r.little = e; } if (!r) return null;
    sound(sys, 'paper_soft', node); if (held) sys.grab.drop({ still: true }); give(sys, r, v3(0, 0.3, 0)); this.last = r; return r;
  },
};
