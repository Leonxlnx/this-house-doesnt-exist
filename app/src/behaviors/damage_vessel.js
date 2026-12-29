// Bottles, jars, dishes and plant pots for physics/damage.js. The glass itself is broken by physics (fracture.js); here is what was in it, the chipped edge, and the pot with its plant.
import * as THREE from 'three';
import { cell, look as wears } from './damage_draw.js';
import { capOf } from './damage_shape.js';
import { ownMeshes, poseOf } from '../physics/shapes.js';
import { rng } from '../physics/fracture.js';
import { handleOff, holder } from './damage_small.js';

const clamp = (x, a, b) => (x < a ? a : x > b ? b : x);
const _v = new THREE.Vector3(), UP = new THREE.Vector3(0, 1, 0);
/** Liquids that fx has no name for: absorption per m (r, g, b), scatter, colour, viscosity against water. */
export const LIQUID = {
  tomato: { sigma: [6, 90, 160], scatter: 0.85, albedo: [0.72, 0.10, 0.04], nu: 90 }, berry: { sigma: [30, 260, 200], scatter: 0.12, albedo: [0.45, 0.03, 0.08], nu: 6 }, jam: { sigma: [22, 320, 260], scatter: 0.18, albedo: [0.5, 0.03, 0.05], nu: 900 }, mayo: { sigma: [0.4, 1.4, 6], scatter: 1, albedo: [0.90, 0.85, 0.66], nu: 700 },
  yogurt: { sigma: [0.3, 0.8, 2.4], scatter: 1, albedo: [0.94, 0.90, 0.85], nu: 900 }, hummus: { sigma: [4, 12, 40], scatter: 1, albedo: [0.72, 0.58, 0.38], nu: 2500 }, ketchup: { sigma: [8, 160, 260], scatter: 0.9, albedo: [0.55, 0.05, 0.02], nu: 600 }, ranch: { sigma: [0.4, 1.0, 4], scatter: 1, albedo: [0.90, 0.88, 0.80], nu: 350 },
  brine: { sigma: [2, 1.4, 12], scatter: 0.02, albedo: [0.72, 0.78, 0.42], nu: 1.2 }, peanut: { sigma: [12, 60, 260], scatter: 0.95, albedo: [0.62, 0.36, 0.14], nu: 3000 }, broth: { sigma: [8, 34, 120], scatter: 0.05, albedo: [0.7, 0.42, 0.12], nu: 1.3 }, vinegar: { sigma: [24, 230, 210], scatter: 0.002, albedo: [0.3, 0.03, 0.04], nu: 1.2 }, chili: { sigma: [9, 160, 260], scatter: 0.6, albedo: [0.75, 0.12, 0.03], nu: 8 }, mustard: { sigma: [2, 20, 300], scatter: 0.95, albedo: [0.86, 0.62, 0.05], nu: 400 },
};
/** What a glass holds by its name: a liquid (share of the net weight that runs), a powder, bits. */
const HOLDS = [
  [/ketchup/, { liquid: 'ketchup' }], [/marinara|tomato|pasta sauce|salsa/, { liquid: 'tomato' }], [/(^| )oil( |$)/, { liquid: 'oil' }], [/vinegar/, { liquid: 'vinegar' }], [/hot sauce|chili|sriracha/, { liquid: 'chili' }], [/mayo/, { liquid: 'mayo' }], [/ranch|tartar|dressing/, { liquid: 'ranch' }], [/pickle|olives|capers/, { liquid: 'brine', bits: 'pulp_green', count: 9 }], [/(^| )soy|worcester|maple|syrup/, { liquid: 'cola' }], [/(^| )jam( |$)|jelly|preserve/, { liquid: 'jam' }], [/honey(?! oat)/, { liquid: 'honey' }], [/peanut|almond butter/, { liquid: 'peanut' }], [/mustard/, { liquid: 'mustard' }],
  [/yogh?urt|sour cream/, { liquid: 'yogurt' }], [/hummus/, { liquid: 'hummus' }], [/shampoo|conditioner|hand soap|dish soap|lotion/, { liquid: 'dish_soap' }], [/detergent|softener/, { liquid: 'detergent' }],
  [/white wine|wine white|prosecco|champagne/, { liquid: 'white_wine' }], [/wine/, { liquid: 'wine' }], [/root beer|cola|(^| )soda/, { liquid: 'cola' }], [/beer|(^| )ale( |$)|lager/, { liquid: 'beer' }], [/juice|lemonade/, { liquid: 'juice' }], [/milk/, { liquid: 'milk' }], [/half and half|cream/, { liquid: 'cream' }], [/water/, { liquid: 'water' }],
  [/basil|oregano|parsley|thyme|rosemary|(^| )(dill|bay|sage)( |$)/, { powder: 'herb' }], [/pepper/, { powder: 'pepper' }], [/cinnamon|paprika|cumin|curry|turmeric|nutmeg|(^| )ginger(?! jar)|cayenne|spice/, { powder: 'spice' }], [/salt/, { powder: 'salt' }], [/coffee/, { powder: 'coffee', bits: 'coffeebean', count: 34 }], [/lentil/, { powder: 'lentil', bits: 'lentil', count: 34 }], [/chickpea/, { bits: 'chickpea', count: 44 }], [/(^| )beans?( |$)/, { bits: 'bean_black', count: 48 }], [/(^| )rice( |$)/, { powder: 'rice', bits: 'rice', count: 36 }], [/(^| )oat/, { powder: 'oats' }], [/pasta|penne|noodle|macaroni/, { bits: 'pasta', count: 36 }], [/flour/, { powder: 'flour' }], [/brown sugar/, { powder: 'brown_sugar' }], [/sugar/, { powder: 'sugar' }], [/cookie/, { bits: 'crust', count: 18 }], [/cereal|granola/, { bits: 'cereal', count: 34 }],
];
/** Things one drinks from, cooks in or looks at: nothing is in them unless their container says so. A wine glass holds no wine, a ginger jar no ginger. */
const EMPTY = /(^| )(glass|tumbler|goblet|flute|cup|mug|pitcher|carafe|vase|bowl|plate|dish|saucer|lamp|ginger jar|urn|sculpture)( |$)/, PACKED = /(jar|bottle|canister|crock|tin|tub) of |(jar|bottle|canister|crock)( |$)/;
const DENSITY = { herb: 180, pepper: 500, spice: 450, salt: 1200, coffee: 400, lentil: 800, rice: 820, oats: 360, flour: 560, sugar: 850, brown_sugar: 800 };
export const holds = (name) => HOLDS.find(([re]) => re.test(name))?.[1] ?? null;
const nameOf = (r) => `${r.hs?.name ?? ''} ${r.node.userData?.asset ?? ''}`.replace(/_/g, ' ').toLowerCase();

/** Called right before physics breaks a thing: what has to be known afterwards. */
export function look(D, r) {
  const st = r.dmg === undefined ? D.meet(r) : r.dmg, node = r.node, fx = D.sys.fx; let liquid = null; if (fx) for (const l of fx.live ?? []) if (l.node === node && l.kind === 'liquid' && l.litres > 0.002) liquid = l; const known = liquid && [...(D.sys.tumble?.liquids?.values?.() ?? [])].includes(liquid); node.getWorldScale(_v);
  return { st, node, room: r.room, home: { p: r.home.p.clone(), q: r.home.q.clone() }, scale: _v.clone(), liquid: liquid && !known ? { l: liquid, litres: liquid.litres, what: liquid.liquid } : null, full: !!liquid, lv: r.lv.clone(), level: r.hs?.container?.level };
}
/** Broken: what was in it is on the floor now. */
export function broken(D, r, before, point, J) {
  const { st, node } = before; if (st) st.gone = true; D.undo(() => { if (st) st.gone = false; D.putBack(node, before.home, before.scale, before.room); }, before.room); D.counts.broken = (D.counts.broken ?? 0) + 1; if (r.mat === 'ceramic') D.debris.emit({ kind: /terracotta/.test(nameOf(r)) ? 'terracotta' : 'clay', n: 10, at: point, speed: 0.9, area: 0.02 });
  if (before.liquid) { D.spill(point, before.liquid.litres, before.liquid.what, node); before.liquid.l.dispose?.(); D.sound('water_spill', point, 0.5); return; } if (before.full) return;                                     // tumble.js empties its own glasses
  const own = `${r.hs?.name ?? ''}`.toLowerCase(), name = nameOf(r); if (before.level === 0 || (!(before.level > 0) && EMPTY.test(own) && !PACKED.test(own.replace('ginger jar', ''))) || (r.mat !== 'glass' && !PACKED.test(own.replace('ginger jar', '')))) return;
  const H = holds(name); if (H) contents(D, H, point, r.mass * 0.6 * (before.level ?? 0.75 + 0.3 * rng(r.id + 5)()), before.lv, node);                                   // half used packs: 75 to 105 % of what the net weight says
}
/** net: kg of food that comes out at `point`. */
function contents(D, H, point, net, lv, node) {
  const dir = lv.clone().setY(0); if (dir.lengthSq() > 0.01) dir.normalize(); const u = D.under(point, node);
  if (H.liquid) { const thick = (LIQUID[H.liquid]?.nu ?? 1) > 300; D.spill(point, net * (thick ? 0.35 : 0.8), H.liquid, node); D.sound('water_spill', point, thick ? 0.25 : 0.6, thick ? 0.7 : 1); if (!thick) D.sys.fx?.splash?.({ at: point.clone(), normal: UP, speed: 1.6, count: 14, liquid: D.sys.fx.liquidOf?.(LIQUID[H.liquid] ?? H.liquid) }); }
  if (H.powder && u) { const kg = H.bits ? net * 0.8 : net; D.ground.pour({ kind: H.powder, at: u.point, litres: (kg / (DENSITY[H.powder] ?? 700)) * 1000, wide: 1.9, dir }); D.sound('powder_fall', point, 0.45); if (/flour/.test(H.powder)) D.puff({ at: point.clone(), size: 0.2, density: 0.5, seconds: 3, white: 0.95, count: 6, speed: 0.5 }); }
  if (H.bits) { const n = H.count; D.debris.emit({ kind: H.bits, n: Math.ceil(n / 2), at: point, speed: 1.1, area: 0.03 }); D.debris.emit({ kind: H.bits, n: n >> 1, at: point, speed: 0.5, area: 0.05 }); D.sound('crumbs_fall', point, 0.4); }
}

// ------------------------------------------------------------------------------------------------ a chipped edge
/** Not hard enough to break it, hard enough for the edge: a notch of 4 to 9 mm at the rim, raw clay inside. */
export function dish(D, b, st) {
  const { r } = b, limit = r.limit ?? st.row.limit, k = b.dv / limit; if (r.broken || k < 0.72 || k >= 1.02 || (st.chips ?? 0) >= 3 || r.mat !== 'ceramic') return; if (handleOff(D, b, st)) return; const { at } = D.local(r, b), size = clamp(0.004 + (k - 0.72) * 0.018, 0.004, 0.009), shape = D.shape(r, st), c = nearest(shape, at); if (!c || c.distanceTo(at) > 0.02) return;
  const rim = Math.hypot(c.x - r.bc.x, c.z - r.bc.z) > Math.max(r.bh.x, r.bh.z) * 0.78 || Math.abs(c.y - r.bc.y) > r.bh.y * 0.85; if (!rim) return; shape.prepare(c, size * 1.5, size * 0.3, 9000); const wob = D.rand() * 6, loops = shape.cut((x, y, z) => { const dx = x - c.x, dy = y - c.y, dz = z - c.z; return Math.sqrt(dx * dx + dy * dy + dz * dz) - size * (1 + 0.22 * Math.sin(dx * 900 + wob) * Math.cos(dz * 760)); }); if (!loops) return; st.chips = (st.chips ?? 0) + 1; shape.draw();
  const n = c.clone().sub(r.bc).setY(0); if (n.lengthSq() < 1e-6) n.set(0, 1, 0); n.normalize(); const g = capOf(loops, 1, n, cell('clay'), { size: 0.02, jag: size * 0.12, dome: -size * 0.35, rand: D.rand }); if (g) { const m = new THREE.Mesh(g, wears('bits')); m.name = 'damage_skin'; m.userData.dmgSkin = true; m.userData.castShadow = false; m.raycast = () => {}; D.hang(r, m); D.undo(() => { D.drop(m); st.chips = 0; }); }
  D.debris.emit({ kind: 'clay', n: 4, at: b.at, speed: 0.8, area: 0.004, scale: 1.2 }); D.sound('ceramic_chip', b.at, 0.28); D.tell(r, b, 'chip');
}
function nearest(shape, at) { let best = 1e9, out = null; for (const { soup: { d, w } } of shape.parts) for (let i = 0; i < d.length; i += w) { const q = (d[i] - at.x) ** 2 + (d[i + 1] - at.y) ** 2 + (d[i + 2] - at.z) ** 2; if (q < best) { best = q; (out ??= new THREE.Vector3()).set(d[i], d[i + 1], d[i + 2]); } } return out; }

// ------------------------------------------------------------------------------------------------ plant pots
const POTTERY = /terracotta|ceramic|pot|glaze|clay|stoneware|porcelain|concrete|saucer/, EARTH = /soil|earth|dirt|moss|gravel|pebble|bark|mulch/;
/**
 * The pot breaks, the plant does not: its meshes go into a dish of their own that shatters, the plant falls over with its root ball, 40 % of the soil lies on the floor.
 * Which mesh is which is told by the names of the materials.
 */
export function pot(D, b, st) {
  const { r } = b, limit = (r.hs.strength ?? st.row.limit) * (0.9 + 0.2 * ((r.id * 0.37) % 1)) * clamp(1.15 - r.mass * 0.02, 0.75, 1.1); if (b.dv < limit) { if (b.dv > limit * 0.5 && b.E > 0.8) { const { at } = D.local(r, b); at.y = r.bc.y + r.bh.y * 0.2; D.debris.emit({ kind: 'clod', n: 5, at: at.applyQuaternion(r.q1).add(r.p1), speed: 0.4, area: r.bh.x * 0.4 }); } return; }
  const node = r.node, pose = D.pose(r), pots = [], rest = [], sys = D.sys; for (const m of ownMeshes(node)) { const n = `${(Array.isArray(m.material) ? m.material[0] : m.material)?.name ?? ''} ${m.hsRec?.name ?? ''}`.toLowerCase() + ` ${m.name}`.toLowerCase(); if (EARTH.test(n)) rest.push(m); else if (POTTERY.test(n)) pots.push(m); else rest.push(m); } if (!pots.length || !rest.length) return holder(D, b, st, true);                   // all in one mesh: told apart by its closed bodies
  node.updateWorldMatrix(true, true); const inv = poseOf(node).invert(), own = (list) => list.map((m) => ({ geometry: m.geometry.clone().applyMatrix4(new THREE.Matrix4().multiplyMatrices(inv, m.matrixWorld)), material: D.matOf(m) })), shell = own(pots), green = own(rest), box = new THREE.Box3();
  for (const x of shell) { x.geometry.computeBoundingBox(); box.union(x.geometry.boundingBox); } const size = box.getSize(new THREE.Vector3()), mid = box.getCenter(new THREE.Vector3()), R = Math.min(size.x, size.z) / 2, H = size.y, ball = new THREE.CylinderGeometry(R * 0.80, R * 0.58, H * 0.78, 18, 5); ball.translate(mid.x, box.min.y + H * 0.47, mid.z); const P = ball.attributes.position, uv = cell('soil'), U = ball.attributes.uv; for (let i = 0; i < P.count; i++) { const k = 1 + 0.10 * Math.sin(P.getX(i) * 190 + P.getY(i) * 130) * Math.cos(P.getZ(i) * 170); P.setX(i, mid.x + (P.getX(i) - mid.x) * k); P.setZ(i, mid.z + (P.getZ(i) - mid.z) * k); U.setXY(i, uv[0] + (uv[2] - uv[0]) * U.getX(i), uv[1] + (uv[3] - uv[1]) * U.getY(i)); } ball.computeVertexNormals();
  const mass = r.mass, clay = mass * 0.3, vol = Math.PI * R * R * H * 0.62; D.consume(r); const pottery = D.part(shell, pose, { mass: clay, mat: 'ceramic', name: /terracotta/.test(nameOf(r)) ? 'terracotta pot' : 'pot', big: true, spin: 0 });
  // the plant: a hull round the ball only, so that it lies on its leaves a little sunk in, as leaves give way
  const g = new THREE.Group(); g.name = 'dmg_part'; g.userData.hs = { prop: true, mass: mass * 0.45, mat: 'food_soft', name: 'plant without its pot', damage: false }; for (const x of [...green, { geometry: ball, material: wears('bits') }]) { const m = new THREE.Mesh(x.geometry, x.material); m.castShadow = m.receiveShadow = true; g.add(m); } const c = new THREE.Mesh(ball.clone()); c.name = 'col_ball'; c.userData.hs = { collider: 'hull' }; c.visible = false; g.add(c); g.position.copy(pose.p); g.quaternion.copy(pose.q); sys.scene.add(g); const p = D.phys.adopt(g); if (p) { p.free = true; p.dmg = null; p.body.setLinvel(pose.v.clone().multiplyScalar(0.5), true); p.body.setAngvel({ x: pose.w.x + 1.5 * (D.rand() - 0.5), y: 0, z: pose.w.z + 1.5 * (D.rand() - 0.5) }, true); D.props.add(p); D.undo(() => { if (D.phys.byNode.get(g) === p) D.phys.remove(g); }); }
  if (pottery) D.phys.breakNode(pottery.node, b.at, Math.max(b.J, clay * b.dv)); const u = D.under(b.at, [g, pottery?.node].filter(Boolean)); if (u) D.ground.pour({ kind: 'soil', at: u.point, litres: vol * 0.4 * 1000, wide: 1.8, dir: pose.v.clone().setY(0).normalize() }); D.debris.emit({ kind: 'clod', n: 26, at: b.at, speed: 1, area: R * 0.6 }); D.tell(r, b, 'pot broken');
}
