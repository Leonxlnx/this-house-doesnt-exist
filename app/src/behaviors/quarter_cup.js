// Cup with quarters beside the arcade machine. {"behavior": "quarter_cup", "count": 38}. arcade.js takes one out when somebody clicks on a coin slot with an empty hand.
export default {
  name: 'quarter_cup',
  setup(node, hs, sys) { this.sys = sys; this.count = hs.count ?? 38; },
  take() { if (this.count <= 0) return false; this.count--; try { this.sys.audio?.play?.('coin_drop', { at: this.node, gain: 0.25, rate: 1.15 }); } catch { /* no sound */ } return true; },
};
