// Glass pot of the coffee machine. "pour" does the pouring (right button, or a click on a mug); this part lets the coffee through the closed lid and
// lets the lid stay shut meanwhile. "behavior": ["coffee_carafe", "pour"].
import { pourer } from './appliance_util.js';

export default {
  name: 'coffee_carafe',
  setup(node, hs, sys) { this.sys = sys; this.pot = null; },
  update() { this.pot ??= pourer(this.sys, this.node, true); },
  get litres() { return this.pot?.litres ?? 0; },
};
