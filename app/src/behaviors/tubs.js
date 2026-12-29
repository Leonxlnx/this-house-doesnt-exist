// Finds the bathtubs of the house and gives them what a kitchen sink and a kitchen faucet do not have, without a change to faucet.js, sink_basin.js or
// the assets: tub_filler (diverter and hand shower) to a faucet of kind "tub", tub_water (overflow plate, big valves, somebody in it) to its basin.
const PAIRS = [['faucet', 'tub_filler'], ['sink_basin', 'tub_water']];

export default {
  name: 'tubs', house: true,
  setup(node, hs, sys) { this.sys = sys; this.look = 0; },
  update(dt) {
    if ((this.look -= dt) > 0) return; this.look = 1; const reg = this.sys.interact?.registry; if (!reg?.defs || !reg.byNode) return;
    for (const [of, more] of PAIRS) { if (!reg.defs.has(more)) continue; const l = this.sys.interact.byBehavior?.(of) ?? []; for (const i of [...l]) if (i.hs?.kind === 'tub' && !reg.byNode.get(i.node)?.some((x) => x.behavior === more)) reg.add(i.node, more, i.room); }
  },
};
