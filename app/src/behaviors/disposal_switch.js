// Air switch on the counter: runs the grinder of the sink it belongs to ("target": id of the sink).
import { Wires, partsOf } from './kitchen_util.js';

export default {
  name: 'disposal_switch',
  setup(node, hs, sys) { this.sys = sys; this.wires = new Wires(sys); this.target = hs.target ?? 'kitchen_sink'; this.wires.on(partsOf(sys, node).get('switch'), 'press', () => this.sink()?.disposal()); },
  sink() { const l = this.sys.byBehavior?.('sink_basin') ?? []; return l.find((s) => s.node.userData?.id === this.target || s.hs.id === this.target) ?? (l.length === 1 ? l[0] : null); },
  update() { if (this.wires.link()) this.update = nothing; },
  prompt(ev) { return ev.part === 'switch' ? ((this.sink()?.grinding ?? 0) > 0 ? 'Switch off garbage disposal' : 'Switch on garbage disposal') : null; },
  dispose() { this.wires.dispose(); },
};
const nothing = () => {};
