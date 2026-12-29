// COMING HOME: the walk to the door, in, up through the foyer, out into the great room, the stairs. Form as in shots.mjs, see README.md. Blender axes, metres.
// The front door by its own joints, slow enough for a film: the lever goes down and stays, then the leaf (degrees, degrees per second).
const J = (id) => `sys.joints.of(sys.find('${id}'))`;
const LEVER = (speed = 75) => `{ const j = ${J('door_front_handle')}; j.target(j.farValue ?? j.max, { speed: ${speed}, hold: true }); }`;
const LEAF = (to = 92, speed = 46) => `{ const j = ${J('door_front_leaf')}; j.unlatch(); j.target(${to}, { speed: ${speed}, hold: true }); }`;
const FREE = `{ const h = ${J('door_front_handle')}; h.motor = null; h.live = true; }`;
const SHUT = ["house.joint('door_front_leaf', 0)", "house.joint('door_front_handle', 0)"];
// The eye of the camera gets used to the shade of the room at once, otherwise the way in is black for half a second; and close to the door the black frame stays black (out there shadows
// are lifted and the sky's blue is made stronger: the frame was steel blue)
const look = (o) => `Object.assign((await import('/src/render/config.js')).LOOK, ${JSON.stringify(o)})`;
const warm = (x) => `sys.render.parts.post.meter.uniforms.uWhite.value.x = ${x}`;
const EYE = [look({ adaptUp: 6, adaptDown: 6, shadowsOut: 0.25, fresh: 0 }), warm(0.12)], EYE0 = [look({ adaptUp: 1.6, adaptDown: 3, shadowsOut: 0.8, fresh: 0.15 }), warm(0.8)];
// the picture is nearly all warm wood at first: the automatic white balance took that for lamp light and made the shade grey and the black frame blue. Off until the door opens
const WHITE = warm(0.8);
// a sharp sun for the close-up of the lever (its shadow had steps like a saw): the map of the shadows covers 5 m instead of 18, until the door is open
const SUN = 'sys.render.parts.shadows.near.configure(4096, 5)', SUN0 = 'sys.render.parts.shadows.near.configure(4096, 18)';
// the lamp of the foyer at a share of its light. One of its twelve candles is a burnt-out bulb: in the film it burns like the others
const BULB = "{ let lit, dead; sys.scene.traverse((o) => { if (o.name === 's_light_bulb_warm' && o.userData.group === 'f1_foyer_main') lit = o; if (o.name === 's_out_bulb_dead') dead = o; }); if (lit && dead) { dead.userData.was ??= dead.material; dead.material = lit.material; } }";
const BULB0 = "sys.scene.traverse((o) => { if (o.userData.was) { o.material = o.userData.was; delete o.userData.was; } })";
const LIT = (x) => [`house.group('f1_foyer_main', ${x})`, BULB], DARK = ["house.group('f1_foyer_main', 0)", BULB0];
// the insect screen stands open behind the left pane of the patio door: from the room its middle rail is a black bar across the garden
const NET = ["sys.find('door_patio_screen').visible = false"], NET0 = ["sys.find('door_patio_screen').visible = true"];
// the timber truss in the gable: in the sun it was the brightest orange of the picture and drew the eye off the house. A weathered brown for this one shot
const TRUSS = "{ const all = new Set(); sys.scene.traverse((o) => { for (const m of [].concat(o.material ?? [])) if (m.name === 'ext_cedar') all.add(m); }); window.__truss = [...all].map((m) => [m, m.color.clone()]); for (const m of all) m.color.multiply(new THREE.Color().setRGB(0.52, 0.56, 0.62)); }", TRUSS0 = "for (const [m, c] of window.__truss ?? []) m.color.copy(c); window.__truss = null";
// the sun on the whole front from one sharp map: beyond 9 m the coarse one had steps of 3 cm (a comb down the edge of the door and the post), and its change to the fine one could be seen on the way
const FRONT = 'sys.render.parts.shadows.near.configure(8192, 44)';
// and its edge a third softer: the thin shadows under the white trim had fine teeth
const SOFT = "for (const s of [sys.render.parts.shadows.near.front, sys.render.parts.shadows.near.back]) { let z = s.params.z; Object.defineProperty(s.params, 'z', { configurable: true, enumerable: true, get: () => z * 1.35, set: (x) => { z = x; } }); s.hard = () => Object.defineProperty(s.params, 'z', { configurable: true, enumerable: true, writable: true, value: z }); }", SOFT0 = "for (const s of [sys.render.parts.shadows.near.front, sys.render.parts.shadows.near.back]) { s.hard?.(); delete s.hard; }";
export default [
  // the first picture: over the street between the maples, the house in the sun, and down to the porch
  { id: 'a_drone', name: 'between the maples to the porch', seconds: 5.6, N: 8, ev: -0.45, shake: 0.12, ease: 'soft', before: [TRUSS, SOFT, FRONT], after: [TRUSS0, SOFT0, SUN0], keys: [
    { pos: [4.2, -21.6, 5.0], look: [8.2, 0, 4.7], fov: 66 }, { pos: [4.8, -14.6, 3.2], look: [7.3, 0, 3.1], fov: 63 }, { pos: [5.3, -8.0, 1.6], look: [6.2, 0, 1.68], fov: 58 } ] },
  // white hydrangeas in the sun, behind them the oak door: an arc round the flowers
  { id: 'a_flowers', name: 'round the hydrangeas, the front door appears', seconds: 4.4, N: 1.5, ev: -0.35, shake: 0.12, ease: 'soft', keys: [
    { pos: [9.15, -5.0, 0.42], look: [6.5, -0.6, 0.86], fov: 50, focus: [6.2, 0, 1] }, { pos: [8.2, -5.65, 0.62], look: [6.35, -0.2, 1.04], fov: 51, focus: [6, 0, 1.2] }, { pos: [7.3, -6.0, 0.86], look: [6.45, 0, 1.17], fov: 52, focus: [5.9, 0, 1.2] } ] },
  { id: 's01', name: 'up the walk to the front door', seconds: 4.6, N: 5.6, ev: -0.5, shake: 0.25, keys: [
    { pos: [6.3, -9.0, 0.9], look: [6.0, 0, 1.5], fov: 58 }, { pos: [6.0, -6.0, 1.2], look: [5.85, 0, 1.45], fov: 59 }, { pos: [5.85, -3.1, 1.42], look: [5.8, 0, 1.4], fov: 60 } ] },
  // one take: the lever goes down, the oak door swings open, through the foyer to the garden behind the house
  { id: 's02', name: 'the door opens, into the foyer', seconds: 6.2, N: 4, ev: -0.35, shake: 0.2, before: [...LIT(0.18), ...EYE, ...NET, SUN], keys: [
    { t: 0, pos: [5.98, -1.0, 1.14], look: [5.97, 0.05, 1.0], fov: 47, focus: [6.2, 0, 0.98] }, { t: 1.3, pos: [5.96, -0.82, 1.17], look: [6.05, 0.3, 1.04], fov: 52, focus: [6.2, 0.25, 1.0] }, { t: 3.4, pos: [5.88, 0.75, 1.46], look: [6.7, 7, 1.45], fov: 64, focus: [6.6, 7, 1.3] }, { t: 6.2, pos: [5.8, 2.7, 1.52], look: [7.2, 11, 1.42], fov: 66, focus: [7.0, 9, 1.2] } ],
    events: [[0.4, LEVER()], [1.05, LEAF()], [1.6, WHITE], [1.7, FREE], [2.1, SUN0]], after: [...SHUT, ...DARK, ...EYE0, ...NET0, SUN0] },
  // the same take, but it does not stop: past the railing into the great room
  { id: 'a_oner', name: 'one take: handle, door, foyer, great room', seconds: 9.6, N: 4, ev: -0.35, shake: 0.2, before: [...LIT(0.18), ...EYE, ...NET, SUN], keys: [
    { t: 0, pos: [5.98, -1.0, 1.14], look: [5.97, 0.05, 1.0], fov: 47, focus: [6.2, 0, 0.98] }, { t: 1.3, pos: [5.96, -0.82, 1.17], look: [6.05, 0.3, 1.04], fov: 52, focus: [6.2, 0.25, 1.0] }, { t: 3.3, pos: [5.95, 0.7, 1.45], look: [6.8, 7, 1.45], fov: 64, focus: [6.6, 7, 1.3] }, { t: 6.4, pos: [6.45, 4.0, 1.5], look: [7.9, 11, 1.38], fov: 69, focus: [7.6, 9.5, 1.2] }, { t: 9.6, pos: [7.15, 6.2, 1.6], look: [10.3, 11, 1.25], fov: 72, focus: [9, 10.5, 1.2] } ],
    events: [[0.4, LEVER()], [1.05, LEAF()], [1.6, WHITE], [1.7, FREE], [2.1, SUN0]], after: [...SHUT, ...DARK, ...EYE0, ...NET0, SUN0] },
  // straight down through the rings of the lamp: rug, oak, stairs
  { id: 'a_down', name: 'straight down through the chandelier', seconds: 4.4, N: 8, ev: -0.35, shake: 0.05, ease: 'soft', before: LIT(0.35), after: DARK, keys: [
    { pos: [6.02, 2.33, 5.55], look: [6.02, 2.35, 0], fov: 74, roll: -12, focus: 3 }, { pos: [6.06, 2.33, 5.98], look: [6.06, 2.35, 0], fov: 76, roll: 10, focus: 3 } ] },
  { id: 's03', name: 'rising through the foyer', seconds: 5, N: 8, ev: -0.25, shake: 0.15, before: [...LIT(0.18), ...NET], after: [...DARK, ...NET0], keys: [
    { pos: [5.0, 0.75, 2.3], look: [6.7, 4.4, 2.75], fov: 72 }, { pos: [5.05, 0.8, 4.1], look: [6.75, 4.4, 3.75], fov: 73 }, { pos: [5.2, 0.95, 5.55], look: [6.8, 4.2, 3.5], fov: 74 } ] },
  { id: 's04', name: 'past the railing into the great room', seconds: 5, N: 5.6, ev: -0.3, shake: 0.2, before: NET, after: NET0, keys: [
    { pos: [6.5, 2.4, 1.42], look: [7.3, 11, 1.4], fov: 68 }, { pos: [6.6, 4.4, 1.48], look: [8.0, 11, 1.35], fov: 70 }, { pos: [7.2, 6.2, 1.6], look: [10.3, 11, 1.25], fov: 72 } ] },
  { id: 'a_climb', name: 'up the stairs to the window seat', seconds: 4.2, N: 5.6, ev: -0.3, shake: 0.2, keys: [
    { pos: [7.58, 5.0, 1.45], look: [7.9, 0.1, 2.7], fov: 68 }, { pos: [7.6, 3.5, 2.45], look: [8.05, 0.1, 3.25], fov: 70 } ] },
  { id: 's13', name: 'along the upper gallery', seconds: 4.6, N: 5.6, ev: -0.2, shake: 0.2, before: LIT(0.18), after: DARK, keys: [
    { pos: [6.7, 5.2, 4.7], look: [6.6, 1.2, 4.0], fov: 72 }, { pos: [4.95, 5.2, 4.85], look: [7.2, 1.2, 3.95], fov: 74 } ] },
];
