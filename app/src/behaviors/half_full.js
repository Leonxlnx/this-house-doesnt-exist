// Clear bottle with a drink in it: {"behavior":"half_full","level":0..1,"profile":[[radius, height], ...],"liquid":"water"} on the prop, a child {"part":"water_still"} is the water as it was baked.
// The baked water disappears and moving water takes its place, so it leans and sloshes when the bottle is carried, thrown or knocked over. The cap is on: nothing runs out.
export default {
  name: 'half_full',
  setup(node, hs, sys) {
    this.still = null; this.water = null;
    node.traverse((n) => { if (sys.hs(n).part === 'water_still') this.still = n; });
    if (!(hs.level > 0) || !hs.profile?.length || !sys.fx?.liquid) return;
    try { this.water = sys.fx.liquid(node, { profile: hs.profile, level: hs.level, color: hs.liquid ?? 'water', lid: true }); } catch (e) { sys.report?.('half_full', e); }
    if (this.water && this.still) this.still.visible = false;                   // without moving water the baked one stays
  },
  dispose() { this.water?.dispose?.(); this.water = null; if (this.still) this.still.visible = true; },
};
