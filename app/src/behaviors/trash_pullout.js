// Pull-out with two bins: trash in front under a lid, recycling behind. Click with something in the hand: the drawer comes out, the lid lifts,
// the thing falls into the right bin, everything closes again. The lid never stands up while the drawer goes in.
import { THREE, Wires, drive, hsOf, isFood, lockIf, partsOf, play, setDown } from './kitchen_util.js';

const RECYCLE = new Set(['paper', 'cardboard', 'glass', 'metal', 'metal_thin', 'plastic']), FULL = 12, OUT = { speed: 1.1 }, IN = { speed: 0.8 }, LID = { speed: 320 }, SHUT = { speed: 200 };
const p = new THREE.Vector3(), d = new THREE.Vector3(), q = new THREE.Vector3();

export default {
  name: 'trash_pullout',
  setup(node, hs, sys) {
    this.sys = sys; this.parts = partsOf(sys, node); this.wires = new Wires(sys); this.drawer = this.parts.get('drawer') ?? null; this.lid = this.parts.get('lid') ?? null; this.job = null; this.bins = { trash: [], recycling: [] };
    const s = this.drawer ? hsOf(sys, this.drawer) : {}; this.dir = new THREE.Vector3(0, 0, 1); const a = sys.axes?.axis?.(s.axis ?? '-y'); if (a) this.dir.copy(a);
  },
  kind(node) { const h = hsOf(this.sys, node); if (h.trash) return h.trash === 'recycling' ? 'recycling' : 'trash'; return RECYCLE.has(h.mat) && !isFood(h.mat, h) && !(h.container?.level > 0) ? 'recycling' : 'trash'; },
  fits(node) { const r = this.sys.physics?.byNode?.get?.(node); if (!r?.bh) return true; const s = [r.bh.x, r.bh.y, r.bh.z].sort((x, y) => x - y); return s[0] < 0.105 && s[1] < 0.15 && s[2] < 0.24; },                          // half sizes against the mouth of a bin, 0.33 x 0.245 m
  /** A point over one of the bins, at the height of the rim. */
  over(bin) { const n = this.lid ?? this.drawer; if (!n) return null; n.getWorldPosition(p); d.copy(this.dir).transformDirection(this.node.matrixWorld); const back = this.drawer ? d.dot(this.drawer.getWorldPosition(q).sub(p)) : 0;               // the lid sits on the front bin, or on the rear one
    p.addScaledVector(d, bin === 'trash' ? 0.125 : back > 0.4 ? 0.388 : -0.14); p.y += 0.05; return p.clone(); },

  update(dt) {
    this.wires.link(); const j = this.wires.joint(this.drawer), l = this.wires.joint(this.lid); if (!j) return; const J = this.job;
    if (J) this.work(J, j, l, dt);
    if (l) { if (j.value < 0.40 && l.value > 1 && !(J && J.step < 3)) { if (l.locked) l.unlock(); drive(l, 0, LID); } else lockIf(l, j.value < 0.30 && l.value <= 1, 'Pull the bins out first'); }
  },
  work(J, j, l, dt) {
    J.t += dt; const held = this.sys.grab?.held === J.node;
    if (J.step === 0) { drive(j, j.max, OUT); if (!held) { this.job = null; return; } if (j.value > j.max - 0.06) { J.step = 1; J.t = 0; if (J.bin === 'trash' && l) { l.unlock(); l.target(l.max, { speed: 260, hold: true }); } } else if (J.t > 2.5) this.job = null; }
    else if (J.step === 1) { if (!held) { J.step = 3; J.t = 0; return; } if (J.bin === 'recycling' || !l || l.value > l.max * 0.75 || J.t > 1) { const at = this.over(J.bin); if (!at || !setDown(this.sys, at)) { this.job = null; return; } J.step = 2; J.t = 0; } }
    else if (J.step === 2) { if (held && J.t < 2) return; J.step = 3; J.t = 0; this.keep(J); }
    else if (J.step === 3) { if (J.t > 0.9) { if (l) { l.motor = null; drive(l, 0, SHUT); } J.step = 4; J.t = 0; } }
    else if (J.t > 0.7) { if (J.closes) drive(j, 0, IN); this.job = null; }
  },
  keep(J) { const list = this.bins[J.bin]; list.push(J.node); play(this.sys, 'trash_drop', J.node, 0.5); this.sys.events?.emit?.('thrown_away', { node: J.node, bin: J.bin }); while (list.length > FULL) { const n = list.shift(); if (n.parent && this.sys.grab?.held !== n && this.inside(n)) this.sys.physics?.remove?.(n); } },
  inside(n) { const c = n.getWorldPosition(d).clone(), a = this.drawer?.getWorldPosition(p); return a ? Math.hypot(c.x - a.x, c.z - a.z) < 0.6 : false; },

  interact(kind, ev) {
    if (kind !== 'use' || !ev.held || this.job || !this.drawer) return false; if (!this.fits(ev.held)) return false; const j = this.wires.joint(this.drawer); if (!j || j.locked) return false;
    this.job = { node: ev.held, bin: this.kind(ev.held), step: 0, t: 0, closes: j.value < 0.1 }; return true;
  },
  prompt(ev) { if (!ev.held || this.job) return null; if (!this.fits(ev.held)) return 'Too big for the bin'; return this.kind(ev.held) === 'recycling' ? 'Recycle' : 'Throw away'; },
  dispose() { this.wires.dispose(); },
};
