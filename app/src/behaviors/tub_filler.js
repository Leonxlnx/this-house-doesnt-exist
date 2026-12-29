// The part of a tub filler that faucet.js does not know: the small lever that sends the water to the hand shower, and the hand shower on its hose.
// Runs beside the behaviour `faucet` on the same node (started by tubs.js) and only sets how much of the water the spout gets (faucet.max).
import { Wires, clamp, ease, lerp, partsOf, play, smooth } from './kitchen_util.js';
import { Drips, HOSES, HandShower, airOf, warm, washed } from './bath_util.js';

const COLD = 14, HOT = 53, PIPE = 0.7, HAND = 0.115;

export default {
  name: 'tub_filler',
  setup(node, hs, sys) {
    this.sys = sys; this.parts = partsOf(sys, node); this.wires = new Wires(sys); const g = (k) => this.parts.get(k) ?? null; this.lever = g('diverter'); const head = g('hand_shower'), outlet = g('hand_outlet'); this.main = null; this.full = 0; this.share = 0; this.hand = 0; this.drawn = 0; this.warmth = COLD; this.air = airOf(sys, this.room?.id ?? this.room);
    this.shower = head ? new HandShower(sys, node, { head, outlet, hose: g('hose'), path: HOSES.tub(), wall: false, max: HAND, jets: 40, spread: 0.15, speed: 3.2, tell: (e) => washed(sys, e, this.warmth) }) : null; this.drip = new Drips(sys, outlet, { radius: 0.02, drops: 9 });
  },
  faucet() { if (this.main) return this.main; const l = this.sys.interact?.registry?.byNode?.get?.(this.node); this.main = l?.find((i) => i.behavior === 'faucet') ?? null; if (this.main) this.full = this.main.max; return this.main; },
  update(dt) {
    this.wires.link(); const f = this.faucet(); if (!f) return; const j = this.wires.joint(this.lever), x = j ? clamp((j.value - j.min) / (j.max - j.min || 1)) : 0; this.share = this.shower ? smooth(0.45, 0.85, x) : 0; f.max = this.full * (1 - smooth(0.25, 0.7, x));
    const all = this.share > 0 ? f.handles() : 0, was = this.hand; this.hand = all * this.share; const run = this.hand * HAND;
    if (f.flow > 0) { this.drawn = f.drawn; this.warmth = f.warmth; } else if (run > 0) this.drawn = f.drawn = Math.min(this.drawn + run * (0.25 + 0.75 * (f.mix ?? 0)) * dt, PIPE * 1.2); else this.drawn = f.drawn;
    if (f.flow <= 0) this.warmth = ease(this.warmth, run > 0 ? lerp(COLD, HOT, (f.mix ?? 0) * smooth(PIPE * 0.4, PIPE, this.drawn)) : 22, dt, run > 0 ? 0.8 : 40); if (run > 0 || f.flow > 0) this.air.add((run + f.flow * 0.35) * dt, warm(this.warmth));
    if (was > 0 && this.hand === 0) this.drip.start(1); if (this.hand > 0) this.drip.stop(); else this.drip.update(dt); this.shower?.update(dt, this.hand, smooth(38, 48, this.warmth) * 0.6);
  },
  interact(kind, ev) {
    if (this.shower?.interact(kind, ev)) return true; if (kind !== 'use' || ev.part !== 'diverter') return false; const j = this.wires.joint(this.lever); if (!j) return false; const to = j.motor ? j.motor.to / j.unit : j.value; j.target(to < 45 ? j.max : j.min, { speed: 240 }); play(this.sys, 'valve_click', this.lever, 0.2); return true;
  },
  prompt(ev) { if (ev.part === 'diverter') return this.share > 0.5 ? 'Send the water to the spout' : 'Send the water to the hand shower'; return this.shower?.prompt(ev) ?? null; },
  dispose() { this.wires.dispose(); this.shower?.dispose(); if (this.main) this.main.max = this.full; },
};
