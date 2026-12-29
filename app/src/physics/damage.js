// Things break, bend and spill like real ones. fracture.js breaks loose glass and ceramics, panes.js fixed panes, tumble.js leaves smears and small dents;
// here is the rest: what a thing is (by its name, material and size), how much energy it stands, what is left of it, and how all of it is put back.
//   sys.damage.repairAll()            everything as it was
//   sys.damage.strike(node, {at, dir, energy})   a hit from code, joules
//   sys.damage.byHand(node)           what the key B does with the thing in the hand: snap, tear, pop, crack
//   sys.damage.ground.pour({kind, at, litres, wide}), .debris.emit({kind, n, at, speed}), .fx for other behaviours that spill something
//   hs.damage: a kind of TABLE for assets whose name says nothing, false = never touched
// Events: 'damage' {node, kind, what, energy, point}
// The parts: behaviors/damage_*.js (files without a default export are no behaviours).
import * as THREE from 'three';
import { material } from './materials.js';
import { GROUPS } from './groups.js';
import { bounds, hsOf, hullPart, ownMeshes } from './shapes.js';
import { rng } from './fracture.js';
import { Debris, Decals, Settled, Sheets, atlas, cell, look, paintAtlas } from '../behaviors/damage_draw.js';
import { DRINKS_UP, Ground } from '../behaviors/damage_ground.js';
import { Shape, skinOf } from '../behaviors/damage_shape.js';
import * as FOOD from '../behaviors/damage_food.js';
import * as PACK from '../behaviors/damage_pack.js';
import * as VESSEL from '../behaviors/damage_vessel.js';
import * as WOOD from '../behaviors/damage_wood.js';
import * as SOFT from '../behaviors/damage_soft.js';
import * as SMALL from '../behaviors/damage_small.js';
import { House } from '../behaviors/damage_house.js';

const clamp = (x, a, b) => (x < a ? a : x > b ? b : x);
const _half = { x: 0.013, y: 0.006, z: 0.013 }, _foot = { x: 0.07, y: 0.05, z: 0.07 };
const _v = new THREE.Vector3(), _w = new THREE.Vector3(), _q = new THREE.Quaternion(), DOWN = new THREE.Vector3(0, -1, 0);
FOOD.setLiquids((x) => VESSEL.LIQUID[x] ?? x);
const ALL = { ...FOOD, ...PACK, ...VESSEL, ...WOOD, ...SOFT, ...SMALL };

/**
 * What stands what. All energies in joules, already for a hard floor: E = m v2 / 2 with v times hard(other)^0.75, so oak counts 0.46 and a sofa 0.02 of a stone floor.
 * from: below this nothing is looked at. do: function in damage_*.js. The other numbers belong to that function.
 * Sources: egg shells crack at 8 to 10 mm drop, 0.006 J (drop tests, Communications Physics 2025) and at 35 to 45 N; here three times the speed, so that an egg can be put down by
 * a mouse. Apple 6 ml bruise per joule. Bread crumb yields at 2 to 4 kPa and comes back 85 %, butter 40 kPa at 20 C. A full steel can folds in at about 400 N, a full soda can at 300 N.
 * Corner of a cereal carton 55 N, of a parcel 220 N. Pine and oak: energy of a broken bar = strength^2 / (18 * stiffness) per volume, 32 kJ/m3. Mitre of a picture frame 4 to 8 J: one that falls off the wall onto oak (1.2 kg, 8 J) has an open corner, onto stone (17 J) it is in pieces.
 * Gypsum board 12.7 mm: ASTM C1629 soft and hard body classes start at 14 and 68 J for a dent of 3 mm and a hole; a small hard thing goes through at 28 J.
 */
export const TABLE = {
  egg: { do: 'egg', from: 0.02, crack: 0.9, open: 1.5, yolk: 3.2, sound: 'egg_crack', left: '2 half shells, 8 bits, white and yolk', bodies: 2 },
  tomato: { do: 'fruit', from: 0.12, bruise: 0.15, burst: 1.6, squash: 0.45, soft: 14, bits: 'pulp_red', cell: 'flesh_red', juice: 0.35, liquid: 'tomato', sound: 'fruit_squash', left: 'flat skin, pulp, juice', bodies: 1 },
  berry: { do: 'fruit', from: 0.01, bruise: 0.02, burst: 0.05, squash: 0.3, soft: 20, bits: 'pulp_red', cell: 'flesh_red', juice: 0.4, liquid: 'berry', sound: null, left: 'flat skin, a spot', bodies: 1 },
  banana: { do: 'fruit', from: 0.04, bruise: 0.05, burst: 3, soft: 12, bits: 'pulp_pale', cell: 'flesh_pale', juice: 0, sound: 'slice', left: '2 halves', bodies: 2 },
  peach: { do: 'fruit', from: 0.04, bruise: 0.05, burst: 3.5, soft: 10, bits: 'pulp_orange', cell: 'flesh_orange', juice: 0.12, liquid: 'apple_juice', sound: 'slice', left: '2 halves, pulp', bodies: 2 },
  citrus: { do: 'fruit', from: 0.5, bruise: 0.8, burst: 10, soft: 2, bits: 'pulp_orange', cell: 'flesh_orange', juice: 0.2, liquid: 'juice', sound: 'slice', left: '2 halves, juice', bodies: 2 },
  apple: { do: 'fruit', from: 0.035, bruise: 0.04, burst: 8, soft: 6, bits: 'pulp_pale', cell: 'flesh_pale', juice: 0.08, liquid: 'apple_juice', sound: 'chop', left: '2 or 3 pieces, pulp', bodies: 3 },
  avocado: { do: 'fruit', from: 0.3, bruise: 0.4, burst: 6, soft: 5, bits: 'pulp_green', cell: 'flesh_green', juice: 0, sound: 'slice', left: '2 halves', bodies: 2 },
  melon: { do: 'fruit', from: 3, bruise: 4, burst: 14, soft: 1, bits: 'pulp_red', cell: 'flesh_red', juice: 0.12, liquid: 'tomato', sound: 'chop', left: '3 pieces, pulp, juice', bodies: 3 },
  root: { do: 'fruit', from: 0.5, bruise: 0.6, burst: 14, soft: 1.5, bits: 'pulp_pale', cell: 'flesh_pale', juice: 0, sound: 'chop', left: '2 pieces', bodies: 2 },
  bread: { do: 'dough', from: 0.04, yield: 4000, back: 0.85, tau: 1.6, crumbs: 'crumb', tear: 60, cell: 'bread', bulge: 0.08, sound: null, left: 'a flat side, crumbs', bodies: 0 },
  cake: { do: 'dough', from: 0.03, yield: 4500, back: 0.12, tau: 0.8, crumbs: 'cake', tear: 0.9, cell: 'cake', bulge: 0.25, sound: 'cushion', left: '2 pieces, crumbs', bodies: 2 },
  butter: { do: 'dough', from: 0.05, yield: 40000, back: 0, tau: 1, crumbs: null, tear: 40, cell: 'flesh_pale', bulge: 0.3, sound: null, left: 'a flat corner', bodies: 0 },
  can: { do: 'can', from: 0.35, force: 400, left: 'a dent', bodies: 0 },
  soda: { do: 'can', from: 0.3, force: 300, burst: 25, litres: 0.33, liquid: 'cola', sound: 'fizz', left: 'a dent, from 25 J on a jet of 0.33 l', bodies: 0 },
  carton: { do: 'carton', from: 0.12, force: 55, share: 0.55, left: 'a crushed corner', bodies: 0 },
  parcel: { do: 'carton', from: 1.2, force: 220, share: 0.6, left: 'a crushed corner', bodies: 0 },
  sack: { do: 'carton', from: 0.5, force: 120, share: 0.3, left: 'a slack corner, then a split and what was in it', bodies: 0 },
  jug: { do: 'jug', from: 0.4, force: 260, tough: 4.7, left: 'gives way and comes back, from 4.7 J per kg on it splits and runs out in gulps', bodies: 0 },
  bricks: { do: 'bricks', from: 0.1, open: 0.16, left: '1 to 6 lumps, 2 to 12 single bricks that click together again', bodies: 18 },
  bag: { do: 'bag', from: 1.5, pop: 14, sound: 'popcorn_pop', left: 'a flat bag, 26 crisps', bodies: 0 },
  glass: { do: 'vessel', from: 1e9, limit: 4.2, sound: 'break_glass', left: '7 to 18 shards and what was in it', bodies: 18 }, bottle: { do: 'vessel', from: 1e9, limit: 5.2, sound: 'break_glass', left: '7 to 18 shards and what was in it', bodies: 18 }, wineglass: { do: 'vessel', from: 1e9, limit: 2.7, sound: 'break_glass', left: '7 to 14 shards', bodies: 14 }, tumbler: { do: 'vessel', from: 1e9, limit: 3.3, sound: 'break_glass', left: '7 to 12 shards', bodies: 12 },
  bulb: { do: 'vessel', from: 1e9, limit: 2.2, sound: 'break_glass', left: '7 or 8 thin shards', bodies: 8 },
  dish: { do: 'dish', from: 0.05, limit: 3.2, sound: 'break_ceramic', left: 'from 0.72 of the limit a chipped edge or a mug without its handle, then 7 to 18 shards', bodies: 18 },
  vase: { do: 'holder', from: 0.3, limit: 3.2, left: 'shards, the flowers as a bunch, 0.35 l of water when they are fresh', bodies: 15 }, waxjar: { do: 'holder', from: 0.3, limit: 3.3, left: 'shards, the wax with its wick', bodies: 13 },
  pot: { do: 'pot', from: 0.4, limit: 3.4, sound: 'break_ceramic', left: 'shards, root ball with the plant, 40 % of the soil', bodies: 14 },
  frame: { do: 'frame', from: 3, open: 4, burst: 16, sound: 'wood_creak', left: 'an open mitre, then 4 bars', bodies: 4 }, chair: { do: 'chair', from: 20, burst: 50, sound: 'chop', left: 'a leg less', bodies: 1 }, stick: { do: 'stick', from: 0.15, density: 32000, sound: 'chop', left: '2 halves with splinters', bodies: 2 },
  crayon: { do: 'stick', from: 0.008, density: 1300, own: true, sound: 'chop', left: '2 halves of the same colour', bodies: 2 },
  cushion: { do: 'cushion', from: 6, count: 10, dose: 140, burst: 60, sound: 'cloth', left: 'an open seam, filling', bodies: 0 },
  book: { do: 'book', from: 1.2, force: 1500, spine: 10, sound: 'page_turn', left: 'bumped corners, then a cracked spine and 3 to 14 pages', bodies: 0 }, magazine: { do: 'leaves', from: 0.5, force: 420, open: 1.2, left: 'a dog-ear; a newspaper loses a sheet or two', bodies: 0 }, paper: { do: 'paper', from: 1e9, sound: 'cloth', left: '2 torn halves', bodies: 2 },
  lamp: { do: 'lamp', from: 0.04, force: 25, left: 'a dented shade (bulb and cord: tumble.js)', bodies: 0 },
  // the house itself, damage_house.js. Energies of the thing that hits, times hard^1.5 of it
  wall: { from: 6, scuff: 6, crater: 14, hole: 28, left: 'torn paper, a crater, a hole of 6 to 12 cm; crumbs, dust', bodies: 0 }, floor: { from: 3, left: 'half a moon of 6 to 14 mm in the oak', bodies: 0 }, tile: { from: 6, chip: 6, crack: 22, left: 'a chip, then a crack', bodies: 0 }, tv: { from: 2, fall: 65, left: 'hangs, then falls, 23 kg, dead screen', bodies: 1 },
  door: { from: 60, sag: 300, fall: 700, left: 'hangs 7 mm lower and drags, then falls out', bodies: 1 }, drawer: { pull: 1.1, yank: 2.2, left: 'comes out, goes back in', bodies: 1 },
};
/** Names -> kind. The first that fits. mat: only for these materials. */
const NAMES = [
  ['egg', /(^| )eggs?( |$)/, /carton|box|salad|noodle|cup|beater|timer|tray|basket|holder/, /food|ceramic|plastic/], ['tomato', /tomato/, /soup|crushed|sauce|paste|can|diced|ketchup/, /food/], ['berry', /berr(y|ies)|grape(s| |$)|cherr(y|ies)/, /jam|juice|muffin|bowl|box/, /food/], ['banana', /banana/, /bread|box/, /food/],
  ['peach', /peach|plum|apricot|mango|(^| )pears?( |$)|nectarine|kiwi/, /juice|can|jam/, /food/], ['citrus', /lemon|lime|orange|grapefruit|clementine|mandarin|tangerine/, /juice|soda|soap|water|oil|cleaner|squeezer/, /food/], ['avocado', /avocado|zucchini|cucumber|bell pepper|eggplant/, /oil/, /food/], ['melon', /melon|pumpkin/, /pie|spice|can/, /food/],
  ['apple', /apple/, /sauce|juice|pie|pineapple|cider|phone/, /food/], ['root', /potato|onion|garlic|carrot|squash|beet|broccoli|cabbage|pineapple|ginger|celery|corn|cauliflower|turnip|sweet potato/, /chips|crisps|soup|powder|can|salt/, /food/],
  ['cake', /cake|brownie|cupcake|donut|doughnut|pie( |$)|muffin|cookie/, /mix|tin|pan|stand|cutter|jar|box|pancake/, /food/], ['butter', /butter|cream cheese|(^| )cheese/, /peanut|dish|knife|box|cookie/, /food/], ['bread', /bread|loaf|bagel|bun( |$)|buns|roll( |$)|rolls|croissant|baguette|toast|tortilla|pancake|sandwich|pizza/, /box|knife|board|bin|crumbs|toaster|pin|towel|tape|rolling|paper|foil|wrap|cable|film|tissue|sticker|coin/, /food|plastic|paper/],
  ['bag', /crisps|chips|pretzel|(^| )popcorn|snack/, /clip|bowl|chocolate chip|popping|poker/, /plastic|paper|metal_thin|fabric/],
];
const has = (s, re) => re.test(s);

/** Which row of the table a thing belongs to, or null. */
export function kindOf(node, hs, mat, h) {
  if (hs.damage === false) return null; if (typeof hs.damage === 'string') return TABLE[hs.damage] ? hs.damage : null;
  const asset = `${node.userData?.asset ?? ''}`.replace(/_/g, ' '), s = `${hs.name ?? ''} ${asset} ${node.name ?? ''}`.replace(/[_.\d]+/g, ' ').toLowerCase(), size = [...h].sort((a, b) => a - b);                        // half sizes, small to large
  for (const [kind, yes, no, mats] of NAMES) if (has(s, yes) && !has(s, no) && has(mat, mats)) { if (kind === 'egg' && size[2] > 0.045) continue; return kind; }
  const b = hs.behavior ? [].concat(hs.behavior) : []; if (b.some((x) => /^lamp/.test(x))) return 'lamp';
  if (mat === 'glass' && has(s, /candle/)) return 'waxjar'; if (/^(ceramic|glass|stone)$/.test(mat) && has(s, /flowers|bouquet|tulips|hydrangea|eucalyptus|pampas/)) return 'vase'; if (/plastic|food_hard/.test(mat) && has(s, /(^| )(crayon|chalk)( |$)/)) return 'crayon'; if (mat === 'plastic' && has(s, /brick house|of bricks|brick (car|tower|castle|ship|set)/)) return 'bricks';
  if (/paper|plastic|cardboard|fabric/.test(mat) && has(s, /(^| )(bag|sack|pouch)( |$)|frozen (peas|corn)/) && PACK.insideOf(s)) return 'sack';
  if (mat === 'plastic' && !b.length && size[0] > 0.02 && !has(s, /(^| )(rack|crate|can|gun|tray|cooler|filter|bowl|holder|pump|stand|dispenser|mat|toy|glass|doll|play)( |$)/) && VESSEL.holds(s)?.liquid) return 'jug';
  if (has(s, /pillow|cushion/) && /fabric|foam|leather/.test(mat)) return 'cushion';
  if (has(s, /plant|basil|rosemary|thyme|fern|succulent|cactus|monstera|ficus|olive tree|pothos|snake/) && /ceramic|stone/.test(mat) && !has(s, /jar|spice|watering/)) return 'pot';
  if (/^(metal|metal_thin)$/.test(mat) && size[2] < 0.12 && size[0] / size[2] > 0.3 && (size[0] / size[1] > 0.85 || size[1] / size[2] > 0.92) && hs.mass > 0.012 && hs.mass < 1.6) return has(s, /sparkling|soda|cola|seltzer|beer|lemonade|energy|(^| )pop( |$)/) ? 'soda' : has(s, /(^| )can( |$)|tin( |$)|beans|tomato|soup|chickpeas|corn|tuna|peas|broth|pumpkin|olives|coconut/) && !has(s, /opener|(^| )(pots?|pans?|mug|candle|holder|shaker|tumbler|kettle|biscuit|cake|muffin|mint|caps|paint|spray|gasoline|watering|trash)( |$)/) ? 'can' : null;
  if (mat === 'cardboard') return size[2] > 0.16 && size[0] > 0.05 ? 'parcel' : size[0] > 0.012 ? 'carton' : null;
  if (mat === 'glass' && has(s, /(^| )bulb( |$)/)) return 'bulb'; if (mat === 'glass' && !b.length) return has(s, /wine glass|flute|goblet|martini/) ? 'wineglass' : has(s, /bottle|vinegar|oil|sauce|wine|beer|syrup|soy|ketchup|perfume/) ? 'bottle' : has(s, /jar|jam|pickles|peanut|mayo|honey|salsa|marinara|spice|pepper|vase|candle|dressing/) ? 'glass' : has(s, /frame|mirror|picture|photo|clock|globe/) ? null : 'tumbler';
  if (mat === 'glass') return has(s, /bottle/) ? 'bottle' : null;
  if (mat === 'ceramic') return b.every((x) => /^(pour|used_dish)$/.test(x)) ? 'dish' : null;
  if (mat === 'wood') { if (has(s, /chair|stool/) && hs.mass > 3) return 'chair'; if (has(s, /photo|frame|picture|print|poster|painting/)) return 'frame'; if (size[2] > 0.03 && size[0] < 0.012 && has(s, /pencil|skewer|chopstick|ruler|dowel/)) return 'stick'; if (size[2] > 0.06 && size[0] < 0.02 && size[2] / size[0] > 7 && hs.mass < 3 && !b.length) return 'stick'; if (has(s, /broom|mop|rake|bat|cue|stick|pole|dowel|yardstick|handle/) && size[2] > 0.2) return 'stick'; return null; }
  if (mat === 'paper') { if (has(s, /book|novel|atlas|dictionary|cookbook|album/) && size[0] > 0.006) return 'book'; if (has(s, /magazine|newspaper|catalog|comic|flyer/) && size[0] > 0.0008 && hs.mass > 0.02) return 'magazine'; if (size[0] < 0.004 && size[1] > 0.02 && hs.mass < 0.09) return 'paper'; return null; }
  return null;
}

export class Damage {
  constructor(sys, phys) {
    this.sys = sys; this.phys = phys; this.table = TABLE; this.rand = rng(20251); this.states = new WeakMap(); this.blows = []; this.jobs = []; this.waits = []; this.log = []; this.flex = new Set(); this.chunks = new Set(); this.props = new Set(); this.busy = 0; this.quiet = 0; this.sorted = 0; this.counts = {}; this.hold = 0; this.yolks = new Set(); this.head = null; this.atlas = false; this.steps = 0;
    this.debris = new Debris(this); this.sheets = new Sheets(this); this.decals = new Decals(this); this.settled = new Settled(this); this.ground = new Ground(this); this.house = new House(this);
    // Everything hangs on methods of the finished physics, no file of it is changed
    const { tell, fixed, update, shatter, prepare } = phys;
    phys.tell = (r, o, J, c, speed) => { tell.call(phys, r, o, J, c, speed); if (speed > 0.6) this.safe('hit', () => this.hit(r, o, J, c, speed)); };
    phys.fixed = (h) => { fixed.call(phys, h); this.safe('fixed', () => this.fixed(h)); }; phys.update = (dt, a) => { update.call(phys, dt, a); this.safe('update', () => this.update(dt)); };
    // The cut reads the meshes at its first slice but the pose when it is asked for: with several glasses in the air the later ones had fallen on by then and their shards appeared below the floor. The first slice runs at once.
    phys.prepare = (r) => { const n = phys.fractures.size, f = prepare.call(phys, r); if (phys.fractures.size > n && !f.pieces) { const x = f.gen.next(); if (x.done) f.pieces = x.value ?? []; } return f; };
    phys.shatter = (r, point, J) => { const before = this.safe('before', () => VESSEL.look(this, r)), made = shatter.call(phys, r, point, J); if (made && before) this.safe('broken', () => VESSEL.broken(this, r, before, point, J)); return made; };
    this.off = [sys.events?.on?.('footstep', (e) => this.safe('step', () => this.step(e))), sys.events?.on?.('drop', (e) => this.safe('drop', () => this.house.dropped(e.node))), sys.events?.on?.('room:unload', (room) => this.safe('unload', () => this.forget(room)))];
  }
  /** A room leaves the memory with everything in it: when it comes back it is built whole. What would put its things back a second time is forgotten. */
  forget(room) { if (!room?.group) return; this.house.forget(room); this.log = this.log.filter((f) => f.room === undefined || f.room !== room.id); this.blows = this.blows.filter((b) => b.r.room !== room.id); }
  safe(where, fn) { try { return fn(); } catch (e) { this.sys.report?.('damage: ' + where, e); return null; } }
  dispose() { for (const f of this.off) f?.(); }

  // ================================================================ what is it, how hard was it hit
  /** Asked once per loose thing, when it moves for the first time. */
  meet(r) {
    const known = this.states.get(r.node); if (known) { r.dmg = known; if (known.kind) this.ready(r, known.row); return known; }
    const kind = r.kind === 'prop' && r.bh ? kindOf(r.node, r.hs ?? hsOf(r.node), r.mat, [r.bh.x, r.bh.y, r.bh.z]) : null, st = kind ? { kind, row: TABLE[kind], dose: 0, hits: 0, shape: null, skins: [], gone: false } : null; r.dmg = st; if (st) { this.states.set(r.node, st); this.ready(r, st.row); } return st;
  }
  /** Glass and ceramics that nobody marked: the physics breaks them, it only has to know at what speed. */
  ready(r, row) { if (row.do === 'pot' || row.do === 'holder') { r.breakable = false; return; } if (!row.limit || r.broken) return; if (!r.breakable) { r.breakable = true; r.limit ??= (r.hs.strength ?? row.limit) * (0.88 + 0.24 * rng(r.id)()); } }
  hit(r, o, J, c, speed) {
    if (r.kind === 'prop') {
      const st = r.dmg === undefined ? this.meet(r) : r.dmg; if (!st || st.gone || r.broken || !r.body) return; const dv = speed * material(o.mat).hard ** 0.75, m = o.mass && o.body ? (r.mass * o.mass) / (r.mass + o.mass) : r.mass, E = 0.5 * m * dv * dv; if (E < st.row.from) return;
      const n = c.normal.clone(); _v.copy(r.bc).applyQuaternion(r.q1).add(r.p1).sub(c.point); if (_v.dot(n) < 0) n.negate(); if (this.blows.length < 12) this.blows.push({ r, o, at: c.point.clone(), n, dv, E, J, v: speed });
    } else if (o.kind === 'prop' && (r.kind === 'static' || r.kind === 'joint')) this.house.hit(r, o, J, c, speed);
  }
  /** A hit from code. dir: the way the hit goes. */
  strike(node, { at = null, dir = DOWN, energy = 10 } = {}) { const r = this.phys.byNode.get(node); if (!r?.body) return false; if (r.dmg === undefined) this.meet(r); if (!r.dmg) return false; this.blows.push({ r, o: { mat: 'metal', kind: 'code' }, at: at?.clone() ?? r.p1.clone(), n: dir.clone().normalize(), dv: Math.sqrt((2 * energy) / r.mass), E: energy, J: 0, v: Math.sqrt((2 * energy) / r.mass) }); return true; }
  /** In the frame of the thing. */
  local(r, b) { _q.copy(r.q1).invert(); return { at: b.at.clone().sub(r.p1).applyQuaternion(_q), dir: b.n.clone().applyQuaternion(_q) }; }

  // ================================================================ time
  fixed(h) {
    this.steps = this.phys.stepCount; for (const r of this.phys.active) if (r.dmg === undefined) this.meet(r);
    if (this.blows.length) { let n = 0; while (this.blows.length && n++ < 2) { const b = this.blows.shift(), st = b.r.dmg; if (!b.r.body || !st || st.gone) continue; st.hits++; this.safe(st.kind, () => ALL[st.row.do]?.(this, b, st)); } }
    this.house.fixed(h);
  }
  update(dt) {
    if (!(dt > 0)) return; this.hook(); const t0 = performance.now(); if (this.waits.length) for (let i = this.waits.length - 1; i >= 0; i--) if ((this.waits[i].t -= dt) <= 0) { const w = this.waits.splice(i, 1)[0]; this.safe('later', w.fn); }
    for (const f of this.flex) if (!f(dt)) this.flex.delete(f);
    this.debris.update(dt); this.sheets.update(dt); if (this.waits.length > 400) this.waits.splice(0, 100); this.ground.update(dt); this.house.update(dt); this.hands(dt); this.broom(dt);
    if ((this.quiet += dt) > 0.5) { this.quiet = 0; if (this.sys.fx?.puddles?.list.length) this.ground.watch(this.sys.fx.puddles.list); this.settle(); for (const y of this.yolks) for (const r of this.phys.near(y.at, _half)) if (r.kind === 'prop' && r.body && r.mass > 0.01 && r.p1.y - y.at.y < 0.2) { FOOD.popYolk(this, y); break; } }
    this.work(t0); this.busy = performance.now() - t0;
  }
  /** Long work, a little per picture. */
  job(gen) { this.jobs.push(gen); return gen; }
  work(t0, ms = 1.5) { while (this.jobs.length && performance.now() - t0 < ms) { let done = true; this.safe('work', () => { done = !!this.jobs[0].next().done; }); if (done) this.jobs.shift(); } }
  after(seconds, fn) { this.waits.push({ t: seconds, fn }); }
  /** Everything that waits is done now (tests, repair). */
  finish() { let n = 0; while (this.jobs.length && n++ < 1e5) if (this.jobs[0].next().done) this.jobs.shift(); }
  /** The effects come after the physics: their methods are extended when they are there. */
  hook() {
    const fx = this.sys.fx; if (!this.atlas && this.phys.stepCount > 600 && !this.jobs.length) { this.atlas = true; this.job(paintAtlas()); } if (!fx?.puddles || fx.dmgHook) return; fx.dmgHook = true; const wipe = fx.wipe, add = fx.puddles.add, D = this;
    fx.wipe = function (at, radius = 0.06) { const r = wipe.call(this, at, radius), p = fx.particles.at(at); return D.safe('wipe', () => ({ ...r, bits: (r?.bits ?? 0) + D.wipe(p, radius), powder: D.powder })) ?? r; };
    fx.puddles.add = function (point, m3, liquid, normal) { const cloth = D.safe('soak', () => D.soaks(point, m3, liquid)); return cloth ? null : add.call(this, point, m3, liquid, normal); };
  }
  /** Takes everything loose around a point away: bits, pages, prints, small shards, powder. Returns how many things. */
  wipe(p, r) { for (const y of this.yolks) if (Math.hypot(y.at.x - p.x, y.at.z - p.z) < r + 0.015 && Math.abs(y.at.y - p.y) < 0.08) FOOD.popYolk(this, y, false); const n = this.debris.wipe(p, r) + this.sheets.wipe(p, r) + this.decals.wipe(p, r) + this.settled.wipe(p, r); this.powder = this.ground.wipe(p, r); return n; }
  /** Cloth drinks what is spilled on it. */
  soaks(p, m3, liquid) {
    const known = this.ground.stains.find((s) => s.fabric && Math.hypot(s.at.x - p.x, s.at.z - p.z) < s.r && Math.abs(s.at.y - p.y) < 0.02); if (known) { known.add(m3, liquid); return true; } if (this.dryAt && this.dryAt.distanceToSquared(p) < 0.0025 && this.steps - this.dryStep < 240) return false;
    const h = this.phys.raycast(_v.copy(p).setY(p.y + 0.02), DOWN, 0.06, { filter: (r) => r.kind !== 'shard' }); if (!h || !DRINKS_UP.has(h.rec?.mat)) { (this.dryAt ??= new THREE.Vector3()).copy(p); this.dryStep = this.steps; return false; }
    if (h.rec.kind === 'prop') { if (h.rec.dmg === undefined) this.meet(h.rec); this.skin(h.rec, h.point, h.normal, clamp(Math.sqrt(m3 / 0.003 / Math.PI), 0.01, 0.16), 'wet'); return true; } this.ground.soak(h.point, m3, liquid); return true;
  }

  // ================================================================ tools for the kinds
  tell(r, b, what) { this.counts[what] = (this.counts[what] ?? 0) + 1; this.sys.events?.emit?.('damage', { node: r?.node ?? null, kind: r?.dmg?.kind ?? null, what, energy: b?.E ?? 0, point: b?.at ?? r?.p1?.clone() ?? null }); }
  sound(name, at, gain = 0.7, rate = 1) { if (name) try { this.sys.audio?.play?.(name, { at: at.clone(), gain: clamp(gain, 0.03, 1), rate }); } catch (e) { this.sys.report?.('damage: sound', e); } }
  puff(o) { this.sys.fx?.puff?.(o); }
  /** Gives a mesh of ours the light of the room. */
  lit(mesh) { try { this.sys.world?.adopt?.(mesh); } catch (e) { this.sys.report?.('damage: light', e); } }
  unlit(mesh) { try { this.sys.world?.release?.(mesh); } catch { /* gone already */ } }
  /** What repairAll does for one change. room: only while this room is there (a thing or a door that goes back to its place in it). */
  undo(fn, room) { if (room !== undefined && room !== null) fn.room = room; this.log.push(fn); }
  /** A thing became lighter (or gets its weight back): record and body. */
  weigh(r, kg) {
    const { node } = r, m0 = r.mass, k = kg / m0; if (!(k > 0) || Math.abs(k - 1) < 1e-4) return; r.mass = kg; if (!r.hs?.com) { for (const c of r.colliders ?? []) if (c.isValid()) c.setMass(c.mass() * k); r.body?.recomputeMassPropertiesFromColliders?.(); }
    const st = r.dmg; if (!st || st.weight !== undefined) return; st.weight = m0; this.undo(() => { st.weight = undefined; const now = this.phys.byNode.get(node); if (now) this.weigh(now, m0); });
  }
  /** The surface below a point: {point, normal, rec} or null. */
  under(p, exclude = null, max = 5) { return this.phys.raycast(_v.copy(p).setY(p.y + 0.03), DOWN, max, { exclude: exclude ?? undefined, filter: (r) => r.kind === 'static' || r.kind === 'joint' || (r.kind === 'prop' && r.mass > 0.25) }); }
  spill(p, litres, liquid, exclude = null) { const fx = this.sys.fx; if (!fx || !(litres > 0)) return false; const u = this.under(p, exclude); if (!u) return false; fx.spill({ at: u.point.clone(), litres, liquid: typeof liquid === 'string' ? VESSEL.LIQUID[liquid] ?? liquid : liquid }); return true; }
  /** The visible shape of a thing, made changeable at its first dent. */
  shape(r, st, filter = null) { if (!st.shape) { const s = (st.shape = new Shape(this.sys, r.node, filter)), node = r.node; this.undo(() => { s.dispose(); st.shape = null; if (st.refit) { st.refit = false; this.renew(node); } }); } return st.shape; }
  /** The collider follows the shape: a crushed carton stands on its crushed corner. Only things with one convex collider. */
  refit(r, st) {
    if (!r.body || r.parts !== 1 || r.colliders?.length !== 1 || !st.shape) return false; const part = hullPart(this.phys.R, st.shape.points(700)), old = r.colliders[0], w = this.phys.world, g = old.collisionGroups(), b = bounds(st.shape.points(700)); if (!(part.vol > 1e-9)) return false;
    const c = w.createCollider(this.phys.desc([part], r.mat, r.hs, GROUPS.prop, Math.max(0.25, 2.2 * r.mass * 9.81)).setMass(r.hs.com ? 0 : r.mass), r.body); c.setCollisionGroups(g); this.phys.recs.delete(old.handle); w.removeCollider(old, true); r.colliders = []; this.phys.rec(c, r); r.bc.set(...b.c); r.bh.set(...b.h); r.radius = Math.hypot(...b.h); st.refit = true; r.body.wakeUp(); return true;
  }
  /** Comes back after a dent: x of the depth stays. */
  recover(shape, dent, keep, tau) { const d0 = dent.depth; let t = 0, last = 0; this.flex.add((dt) => { t += dt; if (!shape.dents.includes(dent)) return false; if (t - last > 0.07 || t > tau * 4) { last = t; dent.depth = d0 * (keep + (1 - keep) * Math.exp(-t / tau)); shape.draw(); } return t < tau * 4; }); }
  /** A thin picture on the skin of a thing: bruise, crack, wet spot. at, n: world, n outwards. */
  skin(r, at, n, radius, name, o = {}) {
    const st = r.dmg ?? (r.dmg = { kind: null, row: { from: Infinity }, skins: [], shape: null, dose: 0, gone: false }); if (st.skins.length >= 6) return null; _q.copy(r.q1).invert(); const a = at.clone().sub(r.p1).applyQuaternion(_q), m = n.clone().applyQuaternion(_q), soups = (st.shape ?? new Shape(this.sys, r.node)).soups(), g = skinOf(soups, a, m, radius, cell(name), { turn: this.rand() * 6.283, ...o }); if (!g) return null;
    const mesh = new THREE.Mesh(g, look('marks')); mesh.name = 'damage_skin'; mesh.userData.dmgSkin = true; mesh.userData.castShadow = false; mesh.castShadow = false; mesh.raycast = () => {}; this.hang(r, mesh); st.skins.push(mesh); this.undo(() => { this.drop(mesh); st.skins = st.skins.filter((x) => x !== mesh); }); return mesh;
  }
  /** Hangs a mesh made in the frame of the thing (metres) under its node, whatever its scale is. */
  hang(r, mesh) { const n = r.node; n.updateWorldMatrix(true, false); _v.setFromMatrixScale(n.matrixWorld); mesh.scale.set(1 / _v.x, 1 / _v.y, 1 / _v.z); n.add(mesh); mesh.updateMatrixWorld(true); this.lit(mesh); return mesh; }
  drop(mesh) { this.unlit(mesh); mesh.removeFromParent(); mesh.geometry?.dispose(); }
  /** Takes a thing out of the world; the undo puts it back to its home. */
  consume(r) { const { node, room } = r, st = r.dmg, home = { p: r.home.p.clone(), q: r.home.q.clone() }; node.getWorldScale(_v); const scale = _v.clone(); if (st) st.gone = true; this.phys.remove(node); this.undo(() => { if (st) st.gone = false; this.putBack(node, home, scale, room); }, room); }
  /** Back in the scene at its home. It counts as moved: it no longer hangs in the group of its room, so a room that is unloaded has to take it along by itself. */
  putBack(node, home, scale, room) { if (this.phys.byNode.has(node)) this.phys.remove(node); node.visible = true; this.sys.scene.add(node); node.position.copy(home.p); node.quaternion.copy(home.q); node.scale.copy(scale); if (!node.matrixAutoUpdate) node.updateMatrix(); const p = this.phys.adopt(node); if (p) { p.room = room; p.moved = true; p.home.p.copy(home.p); p.home.q.copy(home.q); } return p; }
  /** The same thing with its first collider, at home. */
  renew(node) { const r = this.phys.byNode.get(node); if (!r?.home) return; node.getWorldScale(_v); this.putBack(node, { p: r.home.p.clone(), q: r.home.q.clone() }, _v.clone(), r.room); }
  /**
   * A broken-off part becomes a thing of its own. list: [{geometry, material}] in the frame of r. pose, v, w: of r before it broke. kick: extra speed. hs: mass, mat, collider, name.
   */
  part(list, pose, { mass, mat, name = 'piece', collider = 'hull', kick = null, spin = 3, big = false, more = null }) {
    const g = new THREE.Group(); g.name = 'dmg_part'; g.userData.hs = { prop: true, mass, mat, collider, name, damage: false, ...more }; for (const x of list) { if (!x?.geometry) continue; const m = new THREE.Mesh(x.geometry, x.material); m.castShadow = m.receiveShadow = true; g.add(m); } if (!g.children.length) return null; g.position.copy(pose.p); g.quaternion.copy(pose.q); this.sys.scene.add(g);
    const r = this.phys.adopt(g); if (!r) { g.removeFromParent(); return null; } r.free = true; r.dmg = null; r.chunk = !big; r.born = this.steps; const c = _v.copy(r.body.worldCom()).sub(pose.p), v = _w.crossVectors(pose.w, c).add(pose.v); if (kick) v.add(kick); r.body.setLinvel(v, true); const s = () => (this.rand() - 0.5) * 2 * spin; r.body.setAngvel({ x: pose.w.x + s(), y: pose.w.y + s(), z: pose.w.z + s() }, true);
    this.props.add(r); if (r.chunk) this.chunks.add(r); this.undo(() => { if (this.phys.byNode.has(g)) this.phys.remove(g); g.removeFromParent(); this.props.delete(r); this.chunks.delete(r); for (const m of g.children) m.geometry?.dispose?.(); }); return r;
  }
  pose(r) { return { p: r.p1.clone(), q: r.q1.clone(), v: r.lv.clone(), w: r.wv.clone(), held: r.held }; }
  /** The material a new mesh of the same stuff wears. */
  matOf(mesh) { return mesh.hsRec?.material ?? (Array.isArray(mesh.material) ? mesh.material[0] : mesh.material); }

  // ================================================================ feet, hands, broom
  step(e) {
    const p = e.position, yaw = this.sys.player?.yaw ?? 0, side = e.foot === 'right' ? 0.075 : -0.075, at = p.clone(); at.x += Math.cos(yaw) * side; at.z -= Math.sin(yaw) * side; const bits = this.debris.step(_v.copy(at)); if (bits.broken) this.sound('crisps_crunch', at, 0.10 + 0.03 * bits.broken);
    if (this.ground.patches.length || this.ground.feet.left.kind || this.ground.feet.right.kind) this.ground.step(p, yaw, e.foot); if (this.ground.printable) this.ground.wade(p, yaw, e.foot, e.mat);
    for (const y of this.yolks) if (Math.hypot(y.at.x - at.x, y.at.z - at.z) < 0.09 && Math.abs(y.at.y - p.y) < 0.05) FOOD.popYolk(this, y);
    this.crunch(at); const under = new Set(); if (e.node) { const r = this.phys.byNode.get(e.node); if (r) under.add(r); } for (const r of this.phys.near(_w.copy(at).setY(at.y + 0.055), _foot)) if (r.kind === 'prop' && r.radius < 0.1 && r.p1.y - p.y < 0.09 && Math.hypot(r.p1.x - at.x, r.p1.z - at.z) < 0.055) under.add(r); for (const r of under) if (r.kind === 'prop' && r.body && !r.held && !r.broken && r.mass < 3) this.trodden(r, at);
  }
  /** Glass on the floor: it crunches and a few pieces slide away. */
  crunch(p) {
    let n = 0; for (const s of this.phys.shards) { if (!s.body || s.piece || s.mass > 0.3) continue; const dx = s.p1.x - p.x, dz = s.p1.z - p.z, d = Math.hypot(dx, dz); if (d > 0.11 || Math.abs(s.p1.y - p.y) > 0.05) continue; n++; const k = (s.mass * (0.3 + 0.5 * this.rand())) / Math.max(d, 0.02); s.body.applyImpulse({ x: dx * k, y: 0, z: dz * k }, true); }
    if (n) this.sound('glass_crunch', p, Math.min(0.05 + 0.025 * n, 0.2));
  }
  /** 75 kg on a heel, about 1100 N. Eggs, fruit, bags and thin glass do not stand that, a can or a carton gives, a plate that lies flat and a book do not mind. */
  trodden(r, at) {
    if (r.dmg === undefined) this.meet(r); const st = r.dmg; if (!st || st.gone || /cushion|paper|book|magazine|lamp|frame|chair|dish|pot|vase|waxjar|jug/.test(st.kind)) return;
    if (/^(wineglass|bulb)$/.test(st.kind) || (st.kind === 'tumbler' && r.mass < 0.22)) { this.phys.breakNode(r.node, r.p1.clone(), 1); return; } if (st.row.do === 'vessel') return;
    this.blows.push({ r, o: { mat: 'rubber', kind: 'foot' }, at: at.clone().setY(r.p1.y + 0.5 * Math.min(r.bh.x, r.bh.y, r.bh.z)), n: DOWN.clone(), dv: 1.2, E: st.kind === 'stick' ? 6 : st.kind === 'bricks' ? 1 : 18, J: 60, v: 1.2 });
  }
  /** What two hands can do with it: 'pop it', 'crush it' ..., '' when nothing. */
  words(r) { const st = r?.dmg; if (!st || st.gone || !st.kind || !ALL[`${st.row.do}Hand`] || PACK.TOO_STRONG[st.row.do]?.(r, st)) return ''; return PACK.WORDS_HAND[st.kind] ?? 'break it'; }
  /** B, held for a moment: both hands break what one of them holds. */
  hands(dt) {
    const s = this.sys, node = s.grab?.held; if (!node) { this.hold = 0; return; } const r = this.phys.byNode.get(node); if (!r) return; if (r.dmg === undefined) this.meet(r); const st = r.dmg, can = !!this.words(r);
    if (st && !st.gone) st.words = can ? this.words(r) : '';                                   // read by the list of keys (ui/verbs.js)
    if (!can || !s.input?.down?.('KeyB') || this.done) { if (!s.input?.down?.('KeyB')) this.done = false; this.hold = 0; return; } this.hold += dt; const need = st.kind === 'stick' ? 0.9 : 0.35; if (st.kind === 'stick' && Math.floor((this.hold - dt) / 0.3) !== Math.floor(this.hold / 0.3)) this.sound('wood_creak', r.p1, 0.35, 1.2); if (this.hold < need) return; this.hold = 0; this.done = true; this.byHand(node);
  }
  byHand(node) { const r = this.phys.byNode.get(node); if (!r?.body) return false; if (r.dmg === undefined) this.meet(r); const st = r.dmg, fn = st && !st.gone ? ALL[`${st.row.do}Hand`] : null; if (!fn || PACK.TOO_STRONG[st.row.do]?.(r, st)) return false; const cam = this.sys.camera; _v.set(0, 0, -1).applyQuaternion(cam?.quaternion ?? _q.identity()); return this.safe('hand', () => fn(this, r, st, _v.clone())) !== false; }
  /** A broom, a brush or a dustpan in the hand moves what lies on the floor. */
  broom(dt) {
    const node = this.sys.grab?.held, had = this.head; this.head = null; if (!node || !(this.debris.heaps.length || this.ground.patches.length || this.sheets.mesh)) return; const name = `${hsOf(node).name ?? ''} ${node.userData?.asset ?? ''}`.toLowerCase(), pan = /dustpan/.test(name); if (!pan && !/broom|brush|mop|duster/.test(name)) return; if (/tooth|paint|hair|makeup|nail/.test(name)) return; const r = this.phys.byNode.get(node); if (!r?.bh) return;
    const b = r.bh, ax = b.x > b.y && b.x > b.z ? 'x' : b.y > b.z ? 'y' : 'z', end = (s) => new THREE.Vector3().copy(r.bc).add(_w.set(0, 0, 0).setComponent('xyz'.indexOf(ax), s * b[ax])).applyQuaternion(r.q1).add(r.p1), p0 = end(1), p1 = end(-1), p = p0.y < p1.y ? p0 : p1, u = this.under(p, node, 0.4); if (!u || p.y - u.point.y > 0.10) return; p.y = u.point.y; this.head = p; if (!had) return;
    const v = p.clone().sub(had).divideScalar(Math.max(dt, 1e-3)), s = Math.hypot(v.x, v.z); if (pan) { if (s > 0.05) { this.debris.wipe(p, 0.10); this.ground.wipe(p, 0.09, 0.5); } return; } if (s < 0.08 || s > 6) return; const w = Math.min(0.2, Math.max(0.10, Math.min(b.x, b.y, b.z) * 3)); this.debris.push(p, v, w); this.sheets.push(p, v, w); this.ground.push(p, v, w, dt);
    for (const q of this.phys.props) if (q !== r && /dustpan/.test(`${q.hs?.name ?? ''}`) && q.p1.distanceToSquared(p) < 0.09) { this.debris.wipe(q.p1, 0.14); this.ground.wipe(q.p1, 0.12, 0.6); break; }
  }
  // ================================================================ order
  /** Shards and small parts that have slept for 3 s: when there are many, the oldest become one mesh without bodies. */
  settle() {
    const { phys } = this; if (this.sorting || (phys.shards.size < 120 && this.chunks.size < 44)) return; const ripe = (r) => { if (r.awake || r.held || r.piece || !r.body) { r.dmgRest = 0; return false; } r.dmgRest = (r.dmgRest ?? 0) + 1; return r.dmgRest > 6; }, S = [...phys.shards].filter(ripe).slice(0, phys.shards.size < 120 ? 0 : 40), C = [...this.chunks].filter((r) => ripe(r) && r.radius < 0.14).slice(0, this.chunks.size < 44 ? 0 : 14); if (!S.length && !C.length) return;
    const D = this; this.sorting = true;
    this.job((function* () { try { yield* D.settled.take([...S, ...C], (r) => r.body && !r.awake && !r.held, (r) => { D.sorted++; if (r.kind === 'shard') { D.unlit(r.node); phys.forget(r); } else { phys.remove(r.node); D.chunks.delete(r); D.props.delete(r); } }); } finally { D.sorting = false; } })());
  }
  /** Everything as it was: things whole and at home, floor clean, doors on their hinges. */
  repairAll() {
    this.finish(); this.blows.length = this.waits.length = 0; this.flex.clear(); const list = this.log.splice(0).reverse(); for (const f of list) this.safe('undo', f); for (const s of [...this.phys.shards]) if (!s.piece) { this.unlit(s.node); this.phys.forget(s); }
    this.debris.clear(); this.sheets.clear(); this.decals.clear(); this.settled.clear(); this.ground.clear(); this.house.reset(); const fx = this.sys.fx; if (fx?.puddles) { fx.puddles.list = fx.puddles.list.filter((p) => p.film); fx.puddles.dirty = true; } this.chunks.clear(); this.props.clear(); this.yolks.clear(); this.safe('panes', () => this.sys.panes?.repairAll?.()); this.counts = {}; return list.length;
  }
  stats() { return { bits: this.debris.count, flying: this.debris.flying, pages: this.sheets.list.length, marks: this.decals.count, settled: this.settled.count, patches: this.ground.patches.length, litres: this.ground.litres, stains: this.ground.stains.length, parts: this.props.size, shards: this.phys.shards.size, jobs: this.jobs.length, undo: this.log.length, ms: this.busy }; }
}

/** Puts sys.damage in place. Called once by createPhysics, after panes.js. */
export function createDamage(sys, phys) { if (sys.damage) return sys.damage; const d = (sys.damage = new Damage(sys, phys)); return d; }
export { atlas, ownMeshes };
