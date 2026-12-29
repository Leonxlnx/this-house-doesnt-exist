// A plate, mug or fork that was used: the stain (part "dirt") goes away in the dishwasher, or after half a litre of water from the tap.
import { partsOf } from './kitchen_util.js';

export default {
  name: 'used_dish',
  setup(node, hs, sys) { this.sys = sys; this.dirt = partsOf(sys, node).get('dirt') ?? null; this.wet = 0; this.clean = !this.dirt; },
  /** From the dishwasher at the end of a programme. */
  washed() { if (this.clean) return; this.clean = true; this.dirt.visible = false; this.sys.world?.touch?.(this.dirt); },
  /** From the tap: litres that ran over it. */
  rinsed(warmth, litres) { if (this.clean) return; this.wet += litres > 0 ? litres * (warmth > 38 ? 1.4 : 1) : 0; if (this.wet > 0.5) this.washed(); },
};
