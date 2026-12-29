// A nail, a screw or a picture hook in the hand: right button on a wall or on wood sets its point there, the hammer or the screwdriver does the rest. {"behavior": "use_nail"}.
// Boxes and jars with them ("jar of screws", "box of screws", "picture hooks"): a click takes one out. {"behavior": "use_nail", "gives": ["screw", "nail"]}.
import { burst, give, isHeld, note, propOf, recOf, sound } from './use_common.js';
import { groundOf, setPeg, spare } from './use_peg.js';

const GIVES = [[/hook/, ['hook']], [/jar/, ['screw', 'nail', 'nail']], [/box/, ['screw']]];
export default {
  name: 'use_nail',
  setup(node, hs, sys) { this.sys = sys; const n = hs.name ?? ''; this.gives = hs.gives ?? (/jar|box|hooks/.test(n) ? GIVES.find(([re]) => re.test(n))?.[1] ?? ['nail'] : null); this.n = 0; this.left = hs.count ?? (/hooks/.test(n) ? 6 : 60); },
  /** A jar gives nothing through its lid. */
  get shut() { const c = this.sys.interact?.registry?.byNode?.get(this.node)?.find((b) => b.behavior === 'use_screwcap'); return !!c?.learn() && c.closed && !c.lost; },
  prompt(ev) { return this.gives && !this.shut && this.left > 0 && !ev?.held && !ev?.tool ? `Take ${this.gives[this.n % this.gives.length] === 'hook' ? 'picture hook' : this.gives[this.n % this.gives.length]}` : null; },
  /** On what a peg can be set, for the words and for the act: 'yes' | 'hard' | ''. */
  ground(ev) { const s = this.sys.grab?.surface, host = ev.node ? recOf(this.sys, ev.node) : s?.rec; if (!host || !(ev.distance < 1.7) || !ev.normal || host.node === this.node) return ''; return groundOf(host, ev.normal) === 'hard' ? 'hard' : /fabric|foam|paper|food|glass/.test(host.mat ?? '') ? '' : 'yes'; },
  can(ev) { return !this.gives && this.ground(ev) === 'yes' ? 'Set it here' : null; },
  interact(kind, ev) {
    const { sys, node } = this; if (this.gives) { if (kind !== 'use' || ev.held || ev.tool || this.left <= 0 || this.shut) return false; const r = propOf(sys, node); if (!r) return false; const p = r.p1.clone(); p.y = r.p1.y + r.bc.y + r.bh.y + 0.03; const x = spare(sys, this.gives[this.n++ % this.gives.length], p); if (!x) return false; this.left--; sound(sys, 'pills', p, 0.8, 0.8); give(sys, x); return true; }
    if (kind !== 'use' || !ev.tool || !isHeld(sys, node)) return false; const how = this.ground(ev), host = ev.node ? recOf(sys, ev.node) : sys.grab?.surface?.rec; if (!how) return false; if (how === 'hard') { sound(sys, 'slip', ev.point, 0.3); note(sys, 'Too hard for that'); return true; }
    const peg = setPeg(sys, propOf(sys, node), ev.point, ev.normal, host); burst(sys, 'pencil', ev.point, 0.05, 0.4); if (!this.sys.told_peg) { this.sys.told_peg = true; note(sys, peg.kind === 'screw' ? 'Now the screwdriver' : 'Now the hammer'); } sys.events?.emit?.('peg', { node, kind: peg.kind, set: true }); return true;
  },
};
