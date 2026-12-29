// Old calls, new sounds. While the house was built, breaking glass, torn paper, a dented can and a trampoline borrowed whatever existed and
// bent its pitch. The real sounds exist now. This table recognises such a call by name, pitch and level and plays the proper one at its own pitch;
// callers that ask for the new name directly are not touched. `src` says who calls like that: when they have changed, the row can go.
//   rate, gain   [from, to] of the call        ref   level of the call that means "normal"
//   bend         the pitch still means the size of the thing: the new sound is bent by rate / bend
//   to           new name, null = say nothing (it is part of the sound that was played just before)
//   over         this sound of the same moment is contained in the new one and is taken back
//   when(c)      c = {gain, rate, db, ear: metres to the listener, feet: near the listener and lower than the head, sole: exactly under the shoes,
//                below: metres under the ear (standing on it 1.7, sitting on it 0.8), out: outdoors, kind(): what sort of pane is there}
import { CATALOG } from '../catalog.js';
import { clamp } from '../dsp/core.js';

export const RECASTS = [
  // ---- glass (physics/panes.js, behaviors/tumble.js)
  { from: 'break_glass', rate: [1.65, 2.25], gain: [0.03, 0.45], ref: 0.2, to: 'glass_crunch', when: (c) => c.sole, src: 'panes.js step(), damage.js crunch()' },
  { from: 'chop', rate: [1.7, 2.25], gain: [0.04, 0.21], ref: 0.2, to: 'glass_crunch', when: (c) => c.sole && c.rate !== 1.7 && c.rate !== 1.8, src: 'damage.js crunch(): every other step on glass is a chop at a random pitch; at 1.7 and 1.8 sharp it is crumbs and crisps' },
  { from: 'break_glass', rate: [1.85, 1.95], gain: [0.1, 0.13], ref: 0.12, to: 'glass_slide', src: 'panes.js shove()' },
  { from: 'break_glass', rate: [1.45, 1.95], gain: [0.14, 0.17], ref: 0.16, to: 'glass_piece', src: 'panes.js tooth falls' },
  { from: 'break_glass', rate: [1.85, 1.95], gain: [0.18, 0.22], ref: 0.2, to: 'mirror_crack', when: (c) => c.kind() === 'mirror', src: 'panes.js noise()' },
  { from: 'break_glass', rate: [1.85, 1.95], gain: [0.18, 0.22], ref: 0.2, to: 'pane_crack', src: 'panes.js noise()' },
  { from: 'break_glass', rate: [0.7, 0.74], ref: 0.75, to: 'tempered_crumble', src: 'panes.js noise(), cubes' },
  { from: 'break_glass', rate: [1.33, 1.37], ref: 0.5, to: 'tempered_rain', src: 'panes.js noise(), cubes' },
  { from: 'break_glass', rate: [1.78, 1.82], gain: [0.3, 1], ref: 0.43, to: 'bulb_pop', src: 'panes.js noise(), bulb' },
  { from: 'break_glass', rate: [1.54, 1.56], ref: 0.3, to: 'bulb_pop', src: 'tumble.js lamp' },
  { from: 'break_glass', rate: [1.48, 1.52], gain: [0.3, 1], ref: 0.5, to: 'screen_crack', src: 'panes.js noise(), screen' },
  { from: 'break_glass', rate: [0.88, 1.13], not: 1, ref: 0.6, to: 'mirror_break', when: (c) => c.kind() === 'mirror', src: 'panes.js noise()' },
  { from: 'break_glass', rate: [0.88, 1.13], not: 1, ref: 0.6, to: 'pane_break', src: 'panes.js noise()' },
  // ---- sofa, bed, trampoline (physics/player*.js, behaviors/life_outside.js)
  { from: 'bed_creak', rate: [1.4, 1.6], ref: 0.5, to: 'trampoline_bounce', src: 'life_outside.js children' },
  { from: 'cushion', rate: [0.69, 0.71], ref: 0.5, to: null, when: (c) => c.db !== undefined, src: 'life_outside.js children' },
  { from: 'bed_creak', rate: [1, 1], ref: 0.5, to: 'trampoline_bounce', when: (c) => c.out && c.feet, src: 'player.js trampoline' },
  { from: 'bed_creak', rate: [1, 1], gain: [0.2, 1.2], ref: 0.6, to: 'bed_bounce', over: 'sofa_sit', when: (c) => c.feet && c.below > 1.3, src: 'player.js bed: landing, and pushing off at 0.3' },
  { from: 'bed_creak', rate: [1, 1], gain: [0.23, 0.5], ref: 0.42, to: 'bed_sit', over: 'sofa_sit', when: (c) => c.feet && c.below <= 1.3, src: 'player_seat.js bed' },
  { from: 'cushion', rate: [1, 1], gain: [0.29, 0.31], ref: 0.3, to: 'sofa_rise', when: (c) => c.feet, src: 'player_seat.js getting up, player.js pushing off' },
  { from: 'cushion', rate: [1, 1], gain: [0.25, 1.2], ref: 0.5, to: 'sofa_sit', when: (c) => c.feet, src: 'player.js, player_seat.js' },
  { from: 'cloth', rate: [1, 1], ref: 0.5, to: 'clothes_move', when: (c) => c.ear < 0.35, src: 'player.js climb, player_seat.js sigh' },
  // ---- things that give way (behaviors/damage_*.js, physics/damage.js)
  { from: 'chop', rate: [0.45, 0.72], ref: 0.8, to: 'drywall_crunch', src: 'damage_house.js wall' },
  { from: 'chop', rate: [0.79, 0.9], gain: [0.25, 1], ref: 0.8, bend: 1.1, to: 'wood_snap', src: 'damage_wood.js; a knife chops at 0.92 to 1.08, ice in the blender at 1.2' },
  { from: 'chop', rate: [1.09, 1.19], gain: [0.25, 1], ref: 0.6, bend: 1.1, to: 'wood_snap', src: 'damage_wood.js' },
  { from: 'chop', rate: [1.21, 1.61], gain: [0.2, 1], ref: 0.5, bend: 1.2, to: 'wood_snap', src: 'damage_wood.js, thin sticks' },
  { from: 'strainer', rate: [0.69, 0.71], ref: 0.4, to: 'crumbs_fall', src: 'damage_house.js wall' },
  { from: 'strainer', rate: [1.29, 1.31], ref: 0.4, to: 'crumbs_fall', src: 'damage_vessel.js bits' },
  { from: 'chop', rate: [1.65, 1.85], gain: [0.03, 0.5], ref: 0.12, to: 'crisps_crunch', src: 'damage_pack.js, damage.js' },
  { from: 'strainer', rate: [0.79, 0.81], ref: 0.35, to: 'powder_fall', src: 'damage_pack.js, a sack runs out; the basket of the sink is 0.3 at 1' },
  { from: 'strainer', rate: [1, 1], gain: [0.49, 0.51], ref: 0.45, to: 'powder_fall', src: 'damage_vessel.js, flour jar' },
  { from: 'break_ceramic', rate: [1.44, 1.46], gain: [0.27, 0.29], ref: 0.28, to: 'ceramic_chip', src: 'damage_small.js, a handle comes off' },
  { from: 'break_ceramic', rate: [1.69, 1.71], ref: 0.16, to: 'ceramic_chip', src: 'damage_vessel.js, a chipped edge' },
  { from: 'break_ceramic', rate: [0.79, 0.81], gain: [0.4, 0.5], ref: 0.45, to: 'tile_crack', src: 'damage_house.js tile' },
  { from: 'break_ceramic', rate: [1.45, 1.55], gain: [0.15, 0.25], ref: 0.45, to: 'tile_crack', src: 'damage_house.js tile, chip only' },
  { from: 'popcorn_pop', rate: [0.54, 0.56], ref: 1, to: 'bag_pop', src: 'damage_pack.js bag' },
  { from: 'cloth', rate: [1.49, 1.51], gain: [0.55, 0.65], ref: 0.6, to: 'bag_rustle', src: 'damage_pack.js bag' },
  { from: 'cloth', rate: [0.69, 0.71], gain: [0.85, 1], ref: 0.9, to: 'cloth_rip', src: 'damage_soft.js seam' },
  { from: 'zip', rate: [1.49, 1.51], gain: [0.3, 0.4], ref: 0.35, to: null, src: 'damage_soft.js seam' },
  { from: 'cloth', rate: [1.88, 1.92], gain: [0.85, 1], ref: 0.9, to: 'paper_tear', src: 'damage_soft.js paper' },
  { from: 'zip', rate: [0.79, 0.81], gain: [0.38, 0.42], ref: 0.4, to: null, src: 'damage_soft.js paper' },
  { from: 'zip', rate: [0.74, 0.76], gain: [0.45, 0.55], ref: 0.5, to: 'paper_tear', src: 'damage_small.js, a page is torn out' },
  { from: 'book_close', rate: [1.29, 1.31], ref: 0.7, to: 'spine_crack', src: 'damage_soft.js spine' },
  { from: 'pocket_drop', rate: [1.29, 1.31], ref: 0.3, to: 'box_dent', src: 'damage_pack.js carton' },
  { from: 'pocket_drop', rate: [1.49, 1.51], ref: 0.3, to: 'box_dent', src: 'damage_soft.js lampshade' },
  { from: 'coin_slot', rate: [1.14, 1.26], ref: 0.3, to: 'coin_drop', src: 'use_common.js coin_land: 1.2 times 0.96 to 1.04' },
];
const BY = new Map(); for (const r of RECASTS) (BY.get(r.from) ?? BY.set(r.from, []).get(r.from)).push(r);
const within = (x, [a, b]) => x >= a - 1e-6 && x <= b + 1e-6;

/** Does anything in the table start with this name? Cheap question before the context is worked out. */
export const mayRecast = (name) => BY.has(name);
/** {name, gain, rate} for a call that borrowed, null when the call means what it says. name null: silence. */
export function recast(name, c) {
  for (const r of BY.get(name) ?? []) {
    if (!within(c.rate, r.rate) || (r.gain && !within(c.gain, r.gain)) || r.not === c.rate || (r.when && !r.when(c))) continue;
    if (!r.to) return { name: null, gain: 0, rate: 1 }; return { name: r.to, over: r.over, gain: CATALOG[r.to].at * clamp(c.gain / r.ref, 0.15, 2.5), rate: r.bend ? clamp(c.rate / r.bend, 0.75, 1.35) : 1 };
  }
  return null;
}

/** Rubbing: use_common.js asks for filtered noise. Every kind has a loop of its own now, recognised by colour and cut-off (Hz). */
export const RUBS = { pen: 'rub_pen', pencil: 'rub_pencil', marker: 'rub_marker', crayon: 'rub_crayon', eraser: 'rub_eraser', cloth: 'rub_cloth', tape: 'rub_tape', scissors: 'rub_scissors', wind: 'rub_wind', tear: 'rub_tear', water: 'rub_water', blade: 'rub_blade', breath: 'rub_breath', wheels: 'rub_wheels' };
const TABLE = { 'white/5200': (db) => (db < 43 ? 'pen' : 'scissors'), 'pink/4200': 'pencil', 'pink/2600': 'marker', 'pink/1600': 'crayon', 'brown/1500': 'eraser', 'pink/1700': 'cloth', 'white/6500': 'tape', 'brown/500': 'wind', 'white/6000': 'tear', 'pink/3200': 'water', 'white/7500': 'blade', 'pink/1100': 'breath', 'brown/1300': 'wheels' };
export function rubName({ color, cut, db }) { const t = TABLE[`${color}/${cut}`], k = typeof t === 'function' ? t(db) : t; return k ? RUBS[k] : null; }
