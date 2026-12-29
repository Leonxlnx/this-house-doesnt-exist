// Outdoor sill cock: {"joint":"rotary","min":0,"max":540,"behavior":"hose_bib"} on the wheel. The water leaves at the Empty "<id>_outlet" along its Z axis.
// A gate valve: it opens quickly over the first turn. Splashes land on the ground below. Built by blender/shell/exterior.py (hose_bib).
const FLOW = 0.22;                           // l/s fully open, a real one gives 10 to 15 l/min
const LEAK = 0.012;                          // share of the travel in which the washer still seals

export default {
  name: 'hose_bib',
  setup(node, hs, sys) { this.node = node; this.sys = sys; this.id = node.userData?.id ?? node.name; this.joint = null; this.outlet = null; this.tap = null; },
  update() {
    this.joint ??= this.sys.joints.of(this.node); if (!this.joint) return;
    const open = Math.max(0, (this.joint.open01 - LEAK) / (1 - LEAK));
    if (open > 0 && !this.tap) { this.outlet ??= this.sys.find(`${this.id}_outlet`); if (this.outlet) this.tap = this.sys.fx.water?.({ from: this.outlet, dir: 'z', radius: 0.0085, flow: 0, air: 0.35, until: 'floor' }) ?? null; }
    if (this.tap) this.tap.flow = FLOW * (1 - (1 - open) ** 2);
  },
  prompt(ev) { return !this.joint || ev?.held ? null : this.joint.open01 > 0.5 ? 'Close tap' : 'Open tap'; },
  dispose() { this.tap?.dispose?.(); this.tap = null; },
};
