// Cans, cartons and bags for physics/damage.js: dents, crushed corners, burst seams, a popped bag. (D, b, st) as in damage_food.js.
import * as THREE from 'three';

const clamp = (x, a, b) => (x < a ? a : x > b ? b : x);
const _v = new THREE.Vector3(), UP = new THREE.Vector3(0, 1, 0);
/** What the hint says for the key B. */
export const WORDS_HAND = { egg: 'crack it', bag: 'pop it', stick: 'break it over your knee', paper: 'tear it', bread: 'tear it apart', cake: 'break it apart', book: 'bend it open too far', soda: 'crush it', can: 'crush it', carton: 'crush it', sack: 'crush it', bricks: 'take it apart', magazine: 'tear a page out', tomato: 'squash it', berry: 'squash it', banana: 'break it' };
/** Too much for two hands: no hint then, and the key does nothing. */
export const TOO_STRONG = { fruit: (r, st) => st.row.burst > 4, dough: (r, st) => st.kind === 'butter', can: (r, st) => st.kind === 'can' || r.mass > 0.06, carton: (r) => r.mass > 0.7, bag: (r, st) => !!st.open, leaves: (r, st) => (st.out ?? 0) >= 6 };
const depthOf = (r, d) => Math.abs(d.x) * r.bh.x + Math.abs(d.y) * r.bh.y + Math.abs(d.z) * r.bh.z;

// ------------------------------------------------------------------------------------------------ cans
/** The axis of a round thing: the one whose two others are alike. A tuna can is wider than high. */
const axisOf = (h) => { const d = [Math.abs(h.y - h.z), Math.abs(h.x - h.z), Math.abs(h.x - h.y)]; return d.indexOf(Math.min(...d)); };
/** Sheet metal folds at an almost constant force: depth = energy / force. A hit near the rim bends the rim. */
export function can(D, b, st) {
  const { r, E } = b, row = st.row, { at, dir } = D.local(r, b), ax = axisOf(r.bh), R = Math.min(r.bh.x, r.bh.y, r.bh.z), empty = r.mass < 0.06, depth = Math.min((E / row.force) * (empty ? 3.4 : 1), R * (empty ? 0.7 : 0.3)); if (depth < 0.0007) return;
  const shape = D.shape(r, st), a = clamp(1.9 * Math.sqrt(2 * R * depth) * 0.8 + 0.004, 0.008, R * 1.3), end = Math.abs(at.getComponent(ax) - r.bc.getComponent(ax)) > r.bh.getComponent(ax) * 0.86, flat = Math.abs(dir.getComponent(ax)) > 0.93;
  if (end && !flat) { const u = dir.clone().setComponent(ax, -Math.sign(at.getComponent(ax) - r.bc.getComponent(ax)) * 0.8).normalize(); shape.prepare(at, a, a * 0.22, 6000); shape.crush(u, depth * 0.9, { keep: 0.9 }); } else if (!flat) { shape.prepare(at, a * 1.3, a * 0.2, 6000); shape.press(at, dir, depth, a, { reach: Math.max(depth * 2.5, R * 0.8) }); } else return;
  shape.draw(); D.sound('can_dent', b.at, clamp(0.25 + E * 0.05, 0.25, 0.8), 0.92 + 0.16 * D.rand()); D.tell(r, b, 'dent'); if (end || depth > 0.003) D.refit(r, st);
  if (row.burst && !st.open && !empty && (st.dose += E) > 0 && E > row.burst) jet(D, r, st, b);
}
/** A soda can that tears: the pressure drives everything out in about a second and a half, and the can with it. */
function jet(D, r, st, b) {
  st.open = true; const litres = st.row.litres * clamp(r.mass / 0.35, 0.5, 1.4), water = /water|sparkling|seltzer/.test((r.hs.name ?? '').toLowerCase()), liquid = water ? 'water' : st.row.liquid, fx = D.sys.fx, side = b.n.clone().negate().add(_v.set(0, 0.5, 0)).normalize(), q = r.q1.clone().invert(), out = side.applyQuaternion(q), at = b.at.clone().sub(r.p1).applyQuaternion(q); D.sound('can_open', b.at, 0.9); D.sound('fizz', b.at, 0.6); D.tell(r, b, 'burst'); let t = 0, left = litres, last = 0; const m0 = r.mass;
  D.undo(() => { st.open = false; }); D.flex.add((dt) => {
    if (!r.body || st.gone) return false; t += dt; const p = Math.exp(-t / 0.55), v = 9 * Math.sqrt(p), dm = Math.min(left, (litres / 0.55) * p * dt); left -= dm; const w = at.clone().applyQuaternion(r.q1).add(r.p1), d = out.clone().applyQuaternion(r.q1); D.phys.impulse(r.node, d.clone().multiplyScalar(-dm * v * 0.5), w);
    if (t - last > 0.05) { last = t; fx?.splash?.({ at: w, normal: d, speed: 1 + v * 0.35, strength: 0.5 * p, count: 6, liquid: fx.liquidOf?.(liquid), spread: 0.35 }); const u = D.under(w.addScaledVector(d, 0.25 * v * 0.2), r.node); if (u) fx?.spill?.({ at: u.point.clone(), litres: (litres / 0.55) * p * 0.05, liquid }); } if (t < 2.4) return true; D.weigh(r, Math.max(0.014, m0 - litres)); return false;
  });
}
/** An empty drink can between two hands. A full one does not give. */
export function canHand(D, r, st, dir) { const b = { r, at: r.p1.clone().addScaledVector(dir, -Math.min(r.bh.x, r.bh.z)), n: dir.clone(), dv: 1, E: 3 }; can(D, b, st); }

// ------------------------------------------------------------------------------------------------ cartons
/** What the names of packs say: [name, what comes out, opens at J, density of a powder]. What was baked from something comes before the something: sea salt crackers hold no salt. */
const INSIDE = [
  [/ice cream|gelato/, { liquid: 'cream', opens: 14, thick: true }], [/cracker|cookie|pretzel|biscuit|wafer|waffle|granola bar/, { bits: 'crust', opens: 9, count: 16 }], [/cereal|rings|granola|flakes|crunch|puffs|bran( |$)/, { bits: 'cereal', opens: 9, count: 34 }], [/tea( bags?)?( |$)/, { bits: 'teabag', opens: 5, count: 9 }],
  [/chocolate chips?/, { bits: 'brownie', opens: 7, count: 40, scale: 0.55 }], [/popping corn|popcorn kernel/, { bits: 'kernel', opens: 7, count: 46 }], [/frozen (peas|corn)/, { bits: 'pea', opens: 6, count: 40 }], [/lentil/, { powder: 'lentil', bits: 'lentil', opens: 7, density: 800, count: 30 }], [/coffee beans?/, { bits: 'coffeebean', opens: 7, count: 46 }], [/(^| )beans?( |$)/, { bits: 'bean_black', opens: 7, count: 40 }],
  [/pancake mix|cake mix|brownie mix|baking (powder|soda|mix)|corn ?starch/, { powder: 'flour', opens: 10, density: 560 }], [/corn ?meal/, { powder: 'cornmeal', opens: 10, density: 640 }], [/spaghetti|pasta|penne|macaroni|noodle/, { bits: 'pasta', opens: 10, count: 22 }], [/oat(s|meal)/, { powder: 'oats', opens: 12, density: 360 }], [/(^| )rice( |$)/, { powder: 'rice', bits: 'rice', opens: 12, density: 820 }],
  [/powdered sugar|icing/, { powder: 'flour', opens: 7, density: 560 }], [/brown sugar/, { powder: 'brown_sugar', opens: 9, density: 800 }], [/sugar/, { powder: 'sugar', opens: 9, density: 850 }], [/flour(?!less)/, { powder: 'flour', opens: 8, density: 560 }], [/(^| )salt( |$)/, { powder: 'salt', opens: 16, density: 1200 }], [/cocoa/, { powder: 'cocoa', opens: 14, density: 480 }], [/coffee(?! filter| machine| pod)/, { powder: 'coffee', opens: 14, density: 400 }],
  [/half and half|cream( |$)/, { liquid: 'cream', opens: 13 }], [/milk(?! chocolate)/, { liquid: 'milk', opens: 13 }], [/juice|lemonade/, { liquid: 'juice', opens: 13 }], [/broth|(chicken|beef|vegetable) stock/, { liquid: 'broth', opens: 14 }], [/eggs?( |$)/, { eggs: 12, opens: 2.6 }], [/potting|soil|compost/, { powder: 'soil', bits: 'clod', opens: 12, density: 900 }],
];
const packName = (r) => `${r.hs.name ?? ''} ${r.node.userData?.asset ?? ''}`.replace(/_/g, ' ').toLowerCase();
export const insideOf = (name) => /coffee filter|paper towel|napkin|tissue|(trash|storage|bin|tote|shopping|sleeping|tent|freezer|zip) bag|bag of (sticks|marbles)/.test(name) ? null : INSIDE.find(([re]) => re.test(name))?.[1] ?? null;
/** A corner gives way at the force its board stands (55 N cereal, 220 N parcel), what is inside takes a part of the energy. Hard enough, and a seam opens. */
export function carton(D, b, st) {
  const { r, E } = b, row = st.row, { at, dir } = D.local(r, b), h = depthOf(r, dir), force = row.force * clamp(Math.sqrt(r.mass / 0.4), 0.8, 2.6), flat = Math.max(Math.abs(dir.x), Math.abs(dir.y), Math.abs(dir.z)) > 0.985, depth = Math.min((E * row.share) / (force * (flat ? 9 : 1)), h * 0.35); st.dose += E;                   // on a whole side the load is spread: nine times as stiff
  if (depth > 0.0012) {
    const shape = D.shape(r, st), size = Math.min(r.bh.x, r.bh.y, r.bh.z); if (shape.dents.length < 9) { shape.prepare(at, depth * 2 + size * 0.5, clamp(size * 0.28, 0.006, 0.03), 5000); shape.crush(dir, depth, { keep: 0.9, wrinkle: Math.min(depth * 0.5, 0.0045), grain: clamp(size * 0.5, 0.010, 0.03) }); shape.draw(); D.refit(r, st); if (depth > 0.004 && st.skins.length < 3) D.skin(r, b.at, b.n.clone().negate(), clamp(depth * 3, 0.012, 0.05), 'crease'); D.tell(r, b, 'crushed'); D.sound('box_dent', b.at, clamp(E * 0.04, 0.08, 0.5)); }
  }
  const I = insideOf(packName(r)); if (!I || r.hs.empty || (st.spilt ?? 0) >= 0.75) return; const need = I.opens * (st.open ? 0.35 : 1); if (E < need) return; if (!st.open) { st.open = true; D.undo(() => { st.open = false; st.spilt = 0; }); }
  spillOut(D, b, st, I, clamp(0.08 + 0.5 * ((E - need) / (need * 3)), 0.08, 0.6) * (1 - (st.spilt ?? 0)));
}
/** A share of what a pack holds comes out where it was hit. */
export function spillOut(D, b, st, I, share) {
  const { r } = b, net = r.mass * 0.94 * share, at = b.at.clone().addScaledVector(b.n, -0.01), u = D.under(at, r.node); st.spilt = (st.spilt ?? 0) + share; D.tell(r, b, 'spilt'); const dir = r.lv.clone().setY(0); if (dir.lengthSq() > 0.01) dir.normalize(); else dir.set(0, 0, 0); D.weigh(r, Math.max(0.02, r.mass - net));
  if (I.powder && u) { const litres = (net / I.density) * 1000; D.ground.pour({ kind: I.powder, at: u.point, litres, wide: clamp(1.2 + b.dv * 0.22, 1.2, 2.4), dir }); if (/flour|cocoa/.test(I.powder)) { D.puff({ at: u.point.clone().add(_v.set(0, 0.05, 0)), size: clamp(0.10 + litres * 0.12, 0.1, 0.35), density: 0.55, seconds: 3.5, white: I.powder === 'flour' ? 0.95 : 0.4, count: 7, speed: 0.6, rise: 0.05 }); D.after(0.4, () => D.sound('cloth', u.point, 0.3, 0.7)); } D.sound('powder_fall', u.point, 0.4); }
  if (I.bits) D.debris.emit({ kind: I.bits, n: Math.round((I.count ?? 20) * clamp(share * 2.2, 0.35, 1)), at, speed: 0.7 + b.dv * 0.15, area: 0.03, dir: UP, scale: I.scale ?? 1 }); if (I.liquid) { D.spill(at, net * (I.thick ? 0.4 : 1), I.liquid, r.node); D.sound('water_spill', at, 0.4 + share * 0.5); }
  if (I.eggs) { const n = Math.max(1, Math.round(I.eggs * share)); D.spill(at, 0.012 * n, { sigma: [1.6, 7, 60], scatter: 0.25, albedo: [0.9, 0.68, 0.22], nu: 40 }, r.node); D.debris.emit({ kind: 'shell', n: 3 * n, at, speed: 0.4, area: 0.05 }); D.sound('egg_crack', at, 0.7); }
}
export function cartonHand(D, r, st, dir) { if (r.mass > 0.7) return false; carton(D, { r, at: r.p1.clone(), n: dir.clone(), dv: 2, E: 7 }, st); }

// ------------------------------------------------------------------------------------------------ bags
/** A bag of crisps is closed under a little pressure: hit hard or stepped on, a seam opens with a bang and it lies there flat. */
export function bag(D, b, st) {
  const { r, E } = b; if (st.open) { if (E > 3 && (st.spilt ?? 0) < 5) { st.spilt = (st.spilt ?? 0) + 1; D.debris.emit({ kind: 'crisp', n: 4, at: b.at, speed: 0.5, area: 0.04 }); D.sound('crisps_crunch', b.at, 0.12); } return; } if (E < st.row.pop) return; pop(D, r, st, b);
}
export function bagHand(D, r, st) { if (st.open) return false; pop(D, r, st, { r, at: r.p1.clone().addScaledVector(UP, r.bh.y), n: new THREE.Vector3(0, -1, 0), dv: 2, E: st.row.pop }); }
function pop(D, r, st, b) {
  st.open = true; D.undo(() => { st.open = false; st.spilt = 0; }); const shape = D.shape(r, st), h = [r.bh.x, r.bh.y, r.bh.z], ax = h.indexOf(Math.min(...h)), name = `${r.hs.name ?? ''} ${r.node.userData?.asset ?? ''}`.toLowerCase();
  shape.add({ type: 'crumple', size: 0.028, amount: 0.010, seed: D.rand() * 90 }); shape.add({ type: 'flat', axis: ax, k: 0.34, at: r.bc.clone() }); shape.draw(); D.refit(r, st); D.sound('bag_pop', b.at, 1); D.sound('bag_rustle', b.at, 0.6); D.tell(r, b, 'pop'); D.phys.impulse(r.node, _v.copy(b.n).multiplyScalar(r.mass * 0.6));
  D.debris.emit({ kind: /popcorn/.test(name) ? 'tuft' : /pretzel|cracker|nuts/.test(name) ? 'crust' : 'crisp', n: 26, at: b.at, speed: 1.5, area: 0.05, scale: 1 }); D.debris.emit({ kind: 'crumb', n: 10, at: b.at, speed: 1.2, area: 0.05 });
}
