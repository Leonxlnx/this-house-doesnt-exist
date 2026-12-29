// The quiet rooms: study, primary bedroom, primary bath, child's room, loft. Blender axes, metres. See README.md
const BATH = { joints: { door_pbath_leaf: 0 }, after: ["house.joint('door_pbath_leaf', 0.851)"] };                       // the door leaf stands in the picture: shut for the shot
// lamps: switched on before the shot, a moment earlier than the first picture, because their light comes from a file
const LAMP = (v) => ({ before: [`house.group('f3_loft_accent', ${v})`, 'await house.step(1.5)'], after: ["house.group('f3_loft_accent', 0)"] });
// parts of things, as code for the page
const THING = (id, room) => `[...sys.world.rooms.get('${room}').entities].find((e) => e.id === '${id}').node`;
const PART = (id, part, room) => `(${room ? `[...sys.world.rooms.get('${room}').entities].find((e) => e.id === '${id}').node` : `sys.find('${id}')`}).getObjectByName('${part}')`;
// the clear cover shows torn pieces of reflections (28 Dec): the player stands there without it
const RECORD = { before: [`${PART('record_player', 'dust_cover')}.visible = false`, `await house.use(${PART('record_player', 'tonearm')})`, 'await house.step(6)'], after: [`${PART('record_player', 'dust_cover')}.visible = true`, `await house.use(${PART('record_player', 'tonearm')})`, 'await house.step(3)', `house.joint(${PART('record_player', 'knob')}, 0)`] };
// The turned back end of the linen (oat cloth and white sheet, bed_made) has no baked light: black and brown (28 Dec). Without it the duvet runs up to the pillows.
// As soon as the light of the linen is baked anew: leave LINEN out.
const TURNED = PART('bedding', 'bed_turned', 'f2_primary'), LINEN = { before: [`${TURNED}.visible = false`], after: [`${TURNED}.visible = true`] };
const GLOBE = { before: [`await house.use(${PART('globe', 'globe_ball', 'f2_kid')})`, 'await house.step(0.6)'] };                // it turns by itself and comes to rest
export default [
  // study: from the foyer through the open french doors to the piano
  { id: 's12', name: 'through the french doors to the piano', seconds: 4.6, N: 4, ev: -0.35, shake: 0.2, before: ["sys.byBehavior('metronome')[0].start()", 'await house.step(2)'], after: ["sys.byBehavior('metronome')[0].stop()", 'await house.step(1.5)'], keys: [
    { pos: [5.55, 3.2, 1.5], look: [1.2, 1.6, 1.0], fov: 60, focus: [0.8, 1.0, 1.0] }, { pos: [4.45, 2.85, 1.4], look: [0.95, 1.5, 0.98], fov: 62, focus: [0.8, 1.0, 1.0] }, { pos: [3.35, 2.6, 1.3], look: [0.6, 1.4, 0.98], fov: 64, focus: [0.8, 1.0, 1.0] } ] },
  // the record on the player, then the whole library
  { id: 'q_library', name: 'from the record to the whole library', seconds: 5, N: 2.8, ev: -0.25, shake: 0.12, ease: 'soft', ...RECORD, keys: [
    { pos: [2.38, 3.78, 1.14], look: [2.33, 4.5, 0.93], fov: 44, focus: [2.32, 4.42, 0.93] }, { pos: [2.44, 2.75, 1.22], look: [2.3, 4.55, 1.18], fov: 60, focus: [2.32, 4.45, 1.0] }, { pos: [2.45, 1.6, 1.3], look: [2.2, 4.7, 1.47], fov: 71, focus: [2.32, 4.55, 1.2] } ] },
  { id: 'q_hifi', name: 'along the hi-fi behind the ladder', seconds: 4.4, N: 2.4, ev: -0.3, shake: 0.12, ...RECORD, keys: [
    { pos: [4.05, 3.35, 1.2], look: [2.9, 4.5, 1.1], fov: 52, focus: [2.9, 4.45, 1.05] }, { pos: [2.75, 3.15, 1.22], look: [1.85, 4.5, 1.13], fov: 54, focus: [1.75, 4.45, 1.05] } ] },
  // primary bedroom: rises from behind the bench to the made bed
  { id: 's14', name: 'rising behind the bench to the bed, the lamps are on', seconds: 4.4, N: 3.5, ev: -0.15, shake: 0.12, before: [...LINEN.before, "house.group('f2_primary_bed_l', 0.5)", "house.group('f2_primary_bed_r', 0.5)", 'await house.step(1.5)'], after: [...LINEN.after, "house.group('f2_primary_bed_l', 0)", "house.group('f2_primary_bed_r', 0)"], keys: [
    { pos: [1.95, 9.05, 3.93], look: [5.2, 9.52, 4.06], fov: 55, focus: [4.7, 9.45, 4.1] }, { pos: [1.4, 9.33, 4.42], look: [5.2, 9.5, 4.09], fov: 50, focus: [4.7, 9.45, 4.1] } ] },
  // primary bedroom, the bright corner (the picture ends left of the empty brass hook on the north wall)
  { id: 'q_corner', name: 'the reading chair in the sun', seconds: 4.4, N: 3.2, ev: -0.45, shake: 0.15, before: ["house.group('f2_primary_read', 0.5)", 'await house.step(1.5)'], after: ["house.group('f2_primary_read', 0)"], keys: [
    { pos: [3.6, 7.35, 4.25], look: [0.45, 9.3, 4.22], fov: 56, focus: [0.85, 10.8, 4.0] }, { pos: [2.9, 7.65, 4.5], look: [0.28, 9.85, 4.16], fov: 52, focus: [0.85, 10.8, 4.0] } ] },
  // primary bath
  { id: 's15', name: 'past the shower glass to the tub', seconds: 4.4, N: 4, ev: 0, shake: 0.15, ...BATH, keys: [
    { pos: [3.4, 4.78, 4.55], look: [0.65, 4.45, 3.98], fov: 60, focus: [0.75, 4.8, 3.95] }, { pos: [2.3, 4.8, 4.33], look: [0.4, 4.8, 4.14], fov: 58, focus: [0.5, 4.8, 4.1] } ] },
  { id: 'q_tub', name: 'water runs into the tub', seconds: 3.8, N: 2.2, ev: -0.1, shake: 0.12, joints: { door_pbath_leaf: 0 },
    before: [`house.joint(${PART('tub_primary', 'popup_plug')}, 0)`, `house.joint(${PART('tub_primary_filler', 'handle_hot')}, 0.7)`, 'await house.step(14)'], after: [`house.joint(${PART('tub_primary_filler', 'handle_hot')}, 0)`, 'await house.step(1)', `house.joint(${PART('tub_primary', 'popup_plug')}, 1)`, "house.joint('door_pbath_leaf', 0.851)"], keys: [
    { pos: [0.98, 6.05, 4.5], look: [0.5, 4.5, 4.02], fov: 48, focus: [0.42, 4.8, 4.2] }, { pos: [1.45, 5.7, 4.36], look: [0.45, 4.6, 4.08], fov: 46, focus: [0.42, 4.8, 4.2] } ] },
  // the loft: from the balls on the cloth back and up until the whole room is there
  { id: 'q_loft', name: 'from the balls to the whole loft', seconds: 5, N: 3.2, ev: -0.25, shake: 0.18, ease: 'soft', ...LAMP(0.45), keys: [
    { pos: [3.85, 7.3, 7.6], look: [4.95, 6.4, 7.24], fov: 48, focus: [4.64, 6.66, 7.27] }, { pos: [2.85, 7.6, 7.88], look: [5.7, 6.15, 7.35], fov: 62, focus: [5.0, 6.4, 7.3] }, { pos: [1.95, 7.7, 8.12], look: [6.5, 5.9, 7.42], fov: 71, focus: [5.6, 6.3, 7.4] } ] },
  { id: 's17', name: 'drone under the lamp over the green cloth', seconds: 4.6, N: 4, ev: -0.2, shake: 0.2, ...LAMP(0.45), keys: [
    { pos: [10.3, 6.95, 8.4], look: [4.4, 6.2, 7.3], fov: 74, focus: 5.5 }, { pos: [8.4, 6.6, 8.05], look: [2.6, 6.15, 7.35], fov: 74, focus: 4 }, { pos: [6.5, 6.33, 7.76], look: [0.8, 6.05, 7.45], fov: 74, focus: 4 } ] },
  // child
  { id: 's16', name: 'over the toy shelf to the desk', seconds: 4, N: 3.2, ev: -0.2, shake: 0.15, ...GLOBE, keys: [
    { pos: [11.35, 8.15, 4.72], look: [10.2, 11.2, 4.2], fov: 62, focus: [10.5, 11.2, 4.2] }, { pos: [10.95, 9.35, 4.45], look: [10.3, 11.4, 4.2], fov: 60, focus: [10.5, 11.3, 4.2] } ] },
  { id: 'q_globe', name: 'the globe turns at the window', seconds: 3.4, N: 2.2, ev: 0.15, shake: 0.1, ...GLOBE, keys: [
    { pos: [10.55, 10.35, 4.3], look: [10.72, 11.45, 4.19], fov: 46, focus: [10.85, 11.4, 4.2] }, { pos: [10.95, 10.4, 4.25], look: [10.78, 11.45, 4.19], fov: 44, focus: [10.88, 11.4, 4.2] } ] },
  // garage: the door goes up behind the car, daylight comes in
  { id: 'q_garage', name: 'the garage door goes up', seconds: 5, N: 4, ev: -0.1, shake: 0.12, before: ["sys.events.emit('remote', { target: 'door_garage_big', want: 'open' })", 'await house.step(1.5)'], after: ["sys.events.emit('remote', { target: 'door_garage_big', want: 'close' })", 'await house.step(16)'], keys: [
    { pos: [17.2, 7.2, 0.15], look: [20.0, 2.6, 0.55], fov: 68, focus: 3 }, { pos: [17.05, 6.2, 0.35], look: [19.8, 1.6, 0.6], fov: 68, focus: 3 } ] },
];
