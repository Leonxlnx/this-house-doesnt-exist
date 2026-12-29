// Lawn sprinkler at the end of the garden hose. It has no switch of its own: the water comes from the outdoor tap (behaviour `hose_bib`, hs.hose is its id),
// through the hose, past the small brass valve at the inlet. So the tap at the wall starts it, the valve or the tap stops it.
// Asset: blender/assets/outside/sprinkler.py. Children: hs.part 'rotor' (the three arms), hs.part 'head' (where the water leaves), a rotary joint (the valve, 0 = open).
// The programme of the irrigation box (life_garden.js) looks for sprinklers with set(), start() or level. This one hangs on a hose, so it has none of them.
const FULL = 0.22;                    // l/s of the open tap (hose_bib.js)
const TURN = 7, SEED = Math.PI * 2 / 3;     // rad/s and the angle after which three arms look the same: as in fx/index.js and fx/spray.js
const FILL = 1.6, DRAIN = 2.6;        // seconds until the hose is full, until its pressure is gone
const START = 0.12;                   // share of the flow below which the bearing sticks and it only dribbles

export default {
  name: 'sprinkler',
  setup(node, hs, sys) {
    this.node = node; this.sys = sys; this.hs = hs; this.rotor = this.head = this.valveNode = this.valve = this.bib = null; this.flow = 0; this.share = 0; this.angle = 0; this.speed = 0; this.water = null; this.look = 0;
    node.traverse((n) => { if (n === node) return; const h = sys.hs?.(n) ?? {}; if (h.part === 'rotor') this.rotor = n; else if (h.part === 'head') this.head = n; else if (h.joint === 'rotary') this.valveNode = n; });
    // stands in for the water at the tap: hose_bib.js only ever writes `flow` and calls dispose()
    const me = this; this.link = { get flow() { return me.flow; }, set flow(v) { me.flow = +v || 0; }, dispose() { me.flow = 0; } };
  },
  /** The tap at the house belongs to another room file: it may arrive later than this node, or go and come back. */
  couple() {
    const list = this.sys.byBehavior?.('hose_bib') ?? []; let bib = null; for (let i = 0; i < list.length; i++) { const b = list[i]; if ((b.id ?? b.node?.userData?.id ?? b.node?.name) === this.hs.hose) bib = b; }
    if (this.bib && this.bib !== bib && this.bib.tap === this.link) this.bib.tap = null; if (!bib) this.flow = 0; this.bib = bib;
    if (bib && bib.tap !== this.link) { bib.tap?.dispose?.(); bib.tap = this.link; }
  },
  update(dt) {
    if ((this.look -= dt) <= 0) { this.look = 0.5; this.couple(); this.valve ??= this.valveNode ? this.sys.joints.of(this.valveNode) : null; }
    const pass = this.valve ? Math.max(0, 1 - this.valve.open01 * 1.06) : 1, want = Math.min(1, this.flow / FULL) * (1 - (1 - pass) ** 2);
    this.share += Math.max(-dt / DRAIN, Math.min(dt / FILL, want - this.share)); const on = this.share > START;
    if (on && !this.water) this.water = this.sys.fx?.sprinkler?.({ kind: this.hs.kind ?? 'spin', from: this.head ?? this.node, reach: this.hs.reach ?? 4.2 }) ?? null;
    if (this.water) { const l = on ? 0.35 + 0.65 * this.share : 0; if (this.water.level !== l) this.water.level = l; }
    // the arms: spun up by the jets, in step with the spirals of the shader once they run, coasting when the water stops
    const goal = on ? TURN : 0; this.speed += (goal - this.speed) * (1 - Math.exp(-dt * (on ? 3.2 : 1.1))); if (!on && this.speed < 0.02) this.speed = 0;
    if (this.speed > 0) {
      this.angle += this.speed * dt;
      if (on && this.speed > TURN * 0.8 && this.sys.fx?.time) { let e = (TURN * this.sys.fx.time.value - this.angle) % SEED; if (e > SEED / 2) e -= SEED; else if (e < -SEED / 2) e += SEED; this.angle += e * Math.min(1, dt * 4); }
      if (this.angle > 6000) this.angle -= Math.PI * 2 * 900; if (this.rotor) this.rotor.rotation.y = -this.angle;
    }
  },
  prompt(ev) { return ev?.held || !this.valve ? null : this.valve.open01 > 0.5 ? 'Open valve' : this.share > START ? 'Close valve' : null; },
  interact(kind) { if (kind !== 'use' || !this.valve || (this.share <= START && this.valve.open01 < 0.5)) return false; this.valve.target(this.valve.open01 > 0.5 ? this.valve.min : this.valve.max); return true; },
  dispose() { this.water?.dispose?.(); this.water = null; if (this.bib && this.bib.tap === this.link) this.bib.tap = null; this.bib = null; this.flow = 0; },
};
