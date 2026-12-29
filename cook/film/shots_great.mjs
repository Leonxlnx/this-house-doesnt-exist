// THE GREAT ROOM (kitchen, dining, living). Same form as shots.mjs, see README.md. Blender axes, metres.
// The fire: the switch on the chimney breast opens the gas, 1.3 s later it burns, after a few seconds the light on the walls stands. In daylight its light on the walls is
// stronger than a real fire's: `glow` is the share of the fader that is left (the fader works squared). 28 Dec: the house takes half of the fader away by itself now (behaviors/fireplace.js), so 1 here.
// The pane in front of it goes away: its reflections of the windows hide the flames.
const pane = (on) => `sys.find('fireplace').traverse((n) => { if (n.isMesh && /glass_pane/.test([].concat(n.material)[0]?.name ?? '')) n.visible = ${on}; })`;
const fire = (glow = 0.7) => [pane(false), `const g = sys.lights.group('f1_living_fire'), set = Object.getPrototypeOf(g).set; g.set = function (l, ...a) { return set.call(this, l * ${glow}, ...a); }`, "house.joint('fireplace_switch', 1)", 'await house.step(9)'];
const OUT = [pane(true), "house.joint('fireplace_switch', 0)", 'await house.step(14)', "delete sys.lights.group('f1_living_fire').set"];
/** The two candles on the dining table, burning or not whatever the shot before has left (house.use() only toggles). */
const candles = (on) => `for (const id of ['taper_1', 'taper_2']) [...sys.interact.registry.byNode.get(sys.find(id))].find((b) => b.name === 'candle').light(${on})`;
/** Lamps that are on from the start, and off again afterwards. */
const LAMPS = ['f1_kitchen_main', 'f1_kitchen_accent', 'f1_foyer_main', 'f1_foyer_accent', 'f1_dining_accent', 'f1_dining_main', 'f1_living_lamp', 'f1_living_accent', 'f1_living_console'], dark = LAMPS.map((id) => `house.group('${id}', 0)`);
// The insect screen outside the left pane of the garden door has a black rail across the middle: it drew a black line through the garden.
const screen = (on) => `for (const r of sys.world.rooms.values()) for (const e of r.entities) if (e.id === 'door_patio_screen') e.node.traverse((o) => { if (o.isMesh) o.visible = ${on}; });`;
// The eye above the ceiling: everything higher than 2.72 m is cut away by the near plane, and the three parts of the great room count as in view (their reflections too).
const CUT = `const P = sys.world.plan, cam = sys.camera, U = window.__uncut = { roomAt: P.roomAt, aim: house.aim, depth: sys.settings.portalDepth, near: cam.near, hang: P.hanging.length };
P.roomAt = (p, m) => (p.y > 2.9 && p.distanceTo(cam.position) < 0.05 ? 'f1_dining' : U.roomAt.call(P, p, m));
house.aim = (pos, ...a) => { U.aim(pos, ...a); const n = Math.max(U.near, pos[2] - 2.72); if (Math.abs(cam.near - n) > 1e-4) { cam.near = n; cam.updateProjectionMatrix(); } };
const any = { containsPoint: () => true }, R = ['f1_kitchen', 'f1_dining', 'f1_living']; for (const a of R) for (const b of [...R, 'outside']) if (a !== b) P.hanging.push({ a, b, box: any, faces: [] });
sys.settings.portalDepth = 0;`;
const UNCUT = `const U = window.__uncut, P = sys.world.plan, cam = sys.camera; if (U) { delete P.roomAt; house.aim = U.aim; sys.settings.portalDepth = U.depth; cam.near = U.near; cam.updateProjectionMatrix(); P.hanging.length = U.hang; window.__uncut = null; }`;
export default [
  { id: 's05', name: 'over the island', seconds: 5.6, N: 4, ev: -0.4, shake: 0.15, keys: [
    { pos: [6.9, 6.2, 1.2], look: [1.7, 9.2, 1.05], fov: 62, focus: [3.2, 8.6, 1.0] }, { pos: [5.4, 6.0, 1.72], look: [1.7, 9.4, 1.0], fov: 65, focus: [2.9, 8.6, 1.0] }, { pos: [3.75, 6.25, 2.3], look: [2.3, 10.0, 0.85], fov: 69, focus: [2.6, 8.8, 1.0] } ] },
  { id: 's08', name: 'along the dining table', seconds: 5.2, N: 2.8, ev: -0.35, shake: 0.15, before: [screen(false), candles(true), 'await house.step(2)'], after: [screen(true), candles(false), 'await house.step(1)'], keys: [
    { pos: [6.0, 6.3, 1.08], look: [7.95, 9.5, 0.98], fov: 58, focus: [7.7, 8.4, 0.95] }, { pos: [6.3, 7.8, 1.13], look: [8.42, 10.75, 1.04], fov: 60, focus: [7.7, 8.85, 0.97] } ] },
  { id: 's09', name: 'the living room from behind the sofa: garden, chairs, fire', seconds: 5.6, N: 4, ev: -0.45, shake: 0.12, before: fire(1), after: OUT, keys: [
    { pos: [10.4, 6.35, 1.18], look: [14.7, 9.85, 0.98], fov: 62 }, { pos: [10.95, 7.95, 1.22], look: [15.0, 9.3, 0.86], fov: 62 } ] },
  { id: 'g_hearth', name: 'past the blossom to the fire', seconds: 4.4, N: 2.4, ev: -0.8, shake: 0.1, before: fire(1), after: OUT, keys: [
    { pos: [12.5, 7.98, 0.8], look: [15.6, 7.62, 0.6], fov: 50, focus: [15.3, 7.6, 0.5] }, { pos: [12.6, 8.95, 0.84], look: [15.6, 7.7, 0.62], fov: 50, focus: [15.3, 7.6, 0.5] } ] },
  { id: 's18', name: 'the island from straight above, rising and turning', seconds: 5.2, N: 5.6, ev: -0.35, shake: 0.04, ease: 'soft', before: CUT, after: UNCUT, keys: [
    { pos: [2.6, 7.4, 3.9], look: [2.58, 7.4, 0], fov: 56, roll: -18 }, { pos: [2.42, 8.42, 6.2], look: [2.4, 8.42, 0], fov: 56, roll: 0 } ] },
  { id: 'g_roof', name: 'up through the roof: the whole great room as a plan', seconds: 7, ev: -0.45, shake: 0.03, ease: 'sine', before: [candles(false), 'await house.step(1)', CUT], after: UNCUT, keys: [
    { pos: [13.2, 7.75, 2.6], look: [13.2, 7.77, 0], fov: 58, roll: 14 }, { pos: [12.6, 7.85, 4.0], look: [12.6, 7.87, 0], fov: 58, roll: 10.5 }, { pos: [11.5, 8.0, 6.2], look: [11.5, 8.02, 0], fov: 58, roll: 7 }, { pos: [9.8, 8.25, 9.5], look: [9.8, 8.27, 0], fov: 58, roll: 3 }, { pos: [8.0, 8.5, 14.3], look: [8.0, 8.52, 0], fov: 58, roll: 0 } ] },
  { id: 'g_lemons', name: 'the island as a still life: lemons, olive, herbs in the window', seconds: 4.2, N: 2.0, ev: 0.25, shake: 0.1, keys: [
    { pos: [3.98, 9.15, 1.24], look: [0.9, 7.76, 1.05], fov: 42, focus: [2.62, 8.25, 1.0] }, { pos: [3.84, 8.62, 1.22], look: [0.9, 7.8, 1.06], fov: 42, focus: [2.62, 8.2, 1.0] } ] },
  { id: 'g_pendants', name: 'between the lamps over the island', seconds: 4.6, N: 2.8, ev: -0.4, shake: 0.12, keys: [
    { pos: [3.05, 6.0, 1.95], look: [2.35, 11.3, 1.5], fov: 56, focus: [2.6, 8.5, 1.85] }, { pos: [3.05, 7.9, 1.98], look: [2.35, 11.3, 1.4], fov: 56, focus: [2.6, 9.6, 1.6] } ] },
  { id: 's19', name: 'the last look: slowly back through the whole room, the lamps come on', seconds: 10, N: 5.6, ev: -0.2, shake: 0.1, before: [screen(false), candles(false), 'await house.step(1)'], after: [screen(true), ...dark], keys: [
    { t: 0, pos: [6.7, 7.15, 1.28], look: [1.0, 8.95, 1.15], fov: 60 }, { t: 3.4, pos: [10.0, 7.45, 1.45], look: [1.3, 9.0, 1.15], fov: 63 }, { t: 6.8, pos: [13.0, 7.45, 1.62], look: [2.0, 8.8, 1.08], fov: 66 }, { t: 10, pos: [14.75, 7.4, 1.74], look: [2.5, 8.55, 1.02], fov: 68 } ],
    events: [[0.8, "house.group('f1_kitchen_accent', 0.4, 0.9)"], [2.4, "house.group('f1_dining_accent', 0.6, 0.9)"], [3.6, "house.group('f1_foyer_main', 0.7, 0.9)"], [4.6, "house.group('f1_living_accent', 0.8, 0.9); house.group('f1_living_lamp', 0.8, 0.9)"]] },
  { id: 'g_dusk', name: 'the last look while the day ends', seconds: 10, N: 5.6, ev: -0.2, shake: 0.1, before: [screen(false), candles(false), 'await house.step(1)'], after: [screen(true), ...dark, "house.time('afternoon', 0)"], keys: [
    { t: 0, pos: [6.7, 7.15, 1.28], look: [1.0, 8.95, 1.15], fov: 60 }, { t: 3.4, pos: [10.0, 7.45, 1.45], look: [1.3, 9.0, 1.15], fov: 63 }, { t: 6.8, pos: [13.0, 7.45, 1.62], look: [2.0, 8.8, 1.08], fov: 66 }, { t: 10, pos: [14.75, 7.4, 1.74], look: [2.5, 8.55, 1.02], fov: 68 } ],
    events: [[0.5, "house.time('evening', 7)"], [0.8, "house.group('f1_kitchen_accent', 0.4, 0.9)"], [2.4, "house.group('f1_dining_accent', 0.6, 0.9)"], [3.6, "house.group('f1_foyer_main', 0.7, 0.9)"], [4.6, "house.group('f1_living_accent', 0.8, 0.9); house.group('f1_living_lamp', 0.8, 0.9)"]] },
  { id: 'g_garden', name: 'back over the table and out through the open garden door: the front door where the film began stands in the axis', seconds: 6.4, N: 2.8, ev: -0.2, shake: 0.12, ease: 'soft', joints: { door_patio_leaf: 1 }, before: [screen(false), candles(false), 'await house.step(1)', "house.group('f1_kitchen_accent', 0.22)", "house.group('f1_dining_accent', 0.5)", "house.group('f1_foyer_main', 0.7)", "house.group('f1_living_accent', 0.7)", "house.group('f1_living_lamp', 0.7)"], after: [screen(true), ...dark], keys: [
    { pos: [7.7, 10.35, 1.4], look: [7.0, 6.4, 1.26], fov: 62, focus: [7.7, 8.6, 1.1] }, { pos: [7.7, 11.9, 1.44], look: [7.3, 7.4, 1.27], fov: 62, focus: [7.7, 8.7, 1.1] }, { pos: [7.7, 13.35, 1.46], look: [7.62, 8.8, 1.27], fov: 60, focus: [7.7, 8.8, 1.1] } ] },
];
