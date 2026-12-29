// Corrections of materials (build/materials.json) found in the pictures of the film: the page takes them over the file, so no room has to be assembled or packed again for them.
// Only numbers a finished room does not hold: roughness, strength of the relief. ?no=paints switches it off.
import { without } from '../render/config.js';

/** name: [what it has in the file, what it gets]. A material that has other numbers by now (changed in blender/lib) is left alone. */
const PAINTS = {
  // wall paint: at a flat angle beside a window the relief of the roller and the uneven gloss stood on the wall as a pale mottled cloud
  paint_wall_green: [{ rough: [0.58, 0.78], normal: 1.6 }, { rough: [0.76, 0.86], normal: 0.8 }],
  paint_wall_blue: [{ rough: [0.62, 0.82], normal: 1.6 }, { rough: [0.76, 0.86], normal: 0.9 }],
  paint_wall_white: [{ rough: [0.64, 0.84], normal: 1.6 }, { rough: [0.74, 0.86], normal: 1 }],
  // satin white of crown mouldings and frames: seen along the wall the mouldings shone like polished metal
  paint_trim_white: [{ rough: [0.33, 0.55], normal: 1 }, { rough: [0.48, 0.62], normal: 0.6 }],
  // car paint: the base coat went from nearly polished to satin within a hand's breadth, so the doors looked dusty and mottled beside the clear coat
  cars_paint_slate: [{ rough: [0.26, 0.48], clearcoatRough: 0.035 }, { rough: [0.36, 0.44], clearcoatRough: 0.045 }],
};

/** The definitions that change, for materials.define(). */
export function paints(sys, defs) {
  const out = {}; if (!defs || without(sys).has('paints')) return out; const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
  for (const [name, [was, now]] of Object.entries(PAINTS)) { const d = defs[name]; if (d && Object.keys(was).every((k) => same(d[k], was[k]))) out[name] = { ...d, ...now }; }
  return out;
}
