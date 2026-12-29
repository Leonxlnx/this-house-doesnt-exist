// A loose sheet: hold the right button (or move the mouse with it) and it is crumpled, more and more; a finished ball is thrown with the right button like everything else.
// E smooths it again, but it never gets quite flat. {"behavior": "use_paper"}; "thin": true for a tissue, it makes less noise; "air": 2 falls slowly.
import { Crumple } from './use_sheet.js';
import { Ink } from './use_ink.js';
import { stickOn } from './use_sticky.js';
import { carryStuck, clamp, isHeld, propOf, recOf, sound, tapped } from './use_common.js';

const TIME = 0.95, REACH = 0.32;            // seconds of holding, or metres of the hand, that make a ball
const LEFT = 0.3;                           // what stays of the creases after smoothing
export default {
  name: 'use_paper',
  setup(node, hs, sys) { this.sys = sys; this.soft = !!hs.thin || /tissue/.test(hs.name ?? ''); this.c = null; this.t = 0; this.goal = 0; this.busy = false; this.heard = 0; this.least = 0; },
  dispose() { this.c?.dispose(); this.c = null; },
  get ball() { return this.t >= 0.98; },
  crumple(t) { if (t === this.t) return; this.c ??= new Crumple(this.sys, this.node); this.t = clamp(t); this.c.set(this.t); if (Math.abs(this.t - this.heard) > 0.17) { this.heard = this.t; sound(this.sys, this.soft ? 'tissue' : 'crumple', this.node, this.soft ? 0.5 : 0.7 + 0.5 * Math.random()); } },
  /** A sheet somebody put glue on (use_write, glue stick) sticks where it is pressed on, with that side. */
  glue(ev) { const i = Ink.of(this.sys, this.node, false); if (!i?.glue || !ev?.point || !ev.normal || !(ev.distance < 1.7)) return false; const s = this.sys.grab?.surface, r = ev.node ? recOf(this.sys, ev.node) ?? s?.rec : s?.rec; if (!r || r.node === this.node) return false; const f = i.faces.get('-y')?.strokes.some((q) => q.width > 0.012) ? 1 : -1; if (!stickOn(this.sys, this.node, ev.point, ev.normal, r.node, { turn: (Math.random() - 0.5) * 0.1, face: f })) return false; i.glue = 0; return true; },
  can(ev) { return Ink.of(this.sys, this.node, false)?.glue && ev?.distance < 1.7 ? 'Glue on' : null; },
  interact(kind, ev) {
    if (kind === 'drag') { if (this.busy) this.goal = clamp(this.goal + Math.hypot(ev.dx, ev.dy) / REACH); return true; }
    if (kind === 'release') { const small = this.busy && tapped(ev) && this.t < 0.3; this.busy = false; this.goal = this.t; if (small && isHeld(this.sys, this.node) && !this.glue(this.at)) this.sys.grab.toss(0.12); return true; }
    if (!ev.tool || !isHeld(this.sys, this.node)) return false; if (kind === 'press') { if (this.ball) return false; this.busy = true; this.since = 0; this.at = ev; this.back = false; Ink.of(this.sys, this.node, false)?.hide(); this.goal = Math.max(this.goal, this.t); return true; }
    if (kind === 'use' && this.t > this.least + 0.02 && !this.sys.input?.down?.('Mouse2')) { this.back = true; this.least = LEFT; this.goal = LEFT; return true; } return false;
  },
  /** "air": a light open sheet falls slowly. In the hand it must not lag behind. */
  fixed() { carryStuck(this.sys); if (this.hs.air) { const held = isHeld(this.sys, this.node), k = held ? 0.05 : this.ball ? 0.3 : this.hs.air; if (k !== this.air) { this.air = k; propOf(this.sys, this.node)?.body?.setLinearDamping(k); } } },
  update(dt) {
    if (this.busy && !isHeld(this.sys, this.node)) this.busy = false; if (this.busy) { if ((this.since += dt) < 0.2 && this.goal - this.t < 0.03) return; /* a tap puts it somewhere, it does not crease it */ this.goal = clamp(this.goal + dt / TIME); const to = Math.min(this.goal, this.t + dt * 3.2); this.crumple(to); return; }
    if (this.back) { const to = Math.max(this.goal, this.t - dt * 1.3); this.crumple(to); if (to <= this.goal + 1e-4 || !isHeld(this.sys, this.node)) { this.back = false; Ink.of(this.sys, this.node, false)?.show(); } }
  },
};
