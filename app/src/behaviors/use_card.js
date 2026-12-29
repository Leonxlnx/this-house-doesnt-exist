// One playing card. {"behavior": ["use_target", "use_card"]}; "card": 0..51 when it came from the deck. A click turns it over where it lies, holding the button takes it, E turns it in the hand.
import * as THREE from 'three';
import { boxOf, isHeld, propOf, sound, v3, weigh, having } from './use_common.js';
import { BACK, packOf } from './use_deck.js';
const TIME = 0.34, _q = new THREE.Quaternion(), _p = v3(), _z = v3(0, 0, 1), _z2 = v3();
/** Only the turn about the vertical, so that a new pack lies flat. */
const upright = (q) => { const x = v3(1, 0, 0).applyQuaternion(q); return new THREE.Quaternion().setFromAxisAngle(v3(0, 1, 0), Math.atan2(-x.z, x.x)); };
export default {
  name: 'use_card',
  setup(node, hs, sys) { this.sys = sys; this.turn = null; this.wide = null; },
  /** A pack in the hand picks the card up; a card in the hand and this one become a small pack. */
  meets(held) { const { sys, node } = this; if (!held || held === node) return ''; const c = sys.hs?.(held)?.card, me = sys.hs?.(node)?.card; if (me === undefined) return ''; if (c !== undefined) return 'pack'; const d = having(sys, held, 'gather'); return d?.kind === 'deck' ? 'gather' : ''; },
  prompt(ev) { if (!ev?.held) return 'Turn over'; const m = this.meets(ev.held); return m === 'pack' ? 'Put together' : m ? 'Pick up' : null; },
  interact(kind, ev) {
    if (kind !== 'use') return false; const { sys, node } = this; if (isHeld(sys, node)) { if (!ev.tool || sys.input?.down?.('Mouse2')) return false; sys.interact.hand.rel.multiply(_q.setFromAxisAngle(_z, Math.PI)); sound(sys, 'card', node); return true; } if (this.turn) return false;
    if (ev.held) { const m = this.meets(ev.held), h = ev.held; if (!m || propOf(sys, node)?.lv.length() > 0.2) return false; if (m === 'gather') return having(sys, h, 'gather').gather(node); const r0 = propOf(sys, node), q = r0.q1.clone(), up = _z2.set(0, 1, 0).applyQuaternion(q).y > 0; if (up) q.multiply(_q.setFromAxisAngle(_z, Math.PI)); const back = node.children.find((c) => c.name === 'back')?.material; const cards = [sys.hs(node).card, sys.hs(h).card], p = r0.p1.clone(); sys.physics.remove(h); sys.physics.remove(node); packOf(sys, cards, { mat: back, rect: BACK }, p.setY(p.y + 0.001), upright(q)); sound(sys, 'card', p); return true; }
    const r = propOf(sys, node); if (!r || r.lv.length() > 0.2) return false; this.wide ??= boxOf(node); weigh(sys, r, false); this.turn = { t: 0, r, p: r.p1.clone(), q: r.q1.clone(), c: this.wide.getCenter(v3()) }; sound(sys, 'card', node, 1.2); return true;
  },
  /** Lifted at one long side and laid down again: the middle rises by half its width. */
  fixed(h) { const j = this.turn; if (!j) return; if (!j.r.body || j.r.held) { weigh(this.sys, j.r, true); this.turn = null; return; } j.t += h; const k = Math.min(1, j.t / TIME), e = k * k * (3 - 2 * k), w = (this.wide.max.x - this.wide.min.x) / 2; _q.copy(j.q).multiply(_q2.setFromAxisAngle(_z, Math.PI * e)); _p.copy(j.c).applyQuaternion(j.q).add(j.p); _p.y += Math.sin(Math.PI * e) * w * 1.03 + 0.0008; _p.sub(_c.copy(j.c).applyQuaternion(_q)); this.sys.physics.place(this.node, _p, _q); if (k >= 1) { weigh(this.sys, j.r, true); this.turn = null; } },
  dispose() { if (this.turn) weigh(this.sys, this.turn.r, true); },
};
const _q2 = new THREE.Quaternion(), _c = v3();
