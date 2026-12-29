// Close-ups: the house is alive. Coordinates in Blender axes (metres), form as in shots.mjs. See README.md
// Small words for the page: P = part of a thing, J = its joint, B = its behaviour.
const H = `const P = (id, p) => { let r = null; sys.find(id).traverse((n) => { if (!r && sys.hs(n)?.part === p) r = n; }); return r; }, J = (id, p) => sys.joints.of(P(id, p)), B = (id, name) => [...sys.interact.registry.byNode.get(sys.find(id))].find((b) => b.name === name); `;
const js = (s) => H + s;
// A flame has no depth of its own, so the lens takes it for the wall behind and blurs it: here it writes its depth. And it sits a little lower, close to the wick.
const sharp = (ids) => js(`for (const id of ${JSON.stringify(ids)}) { const m = B(id, 'candle').flame.material; if (!m.userData.sharp) { m.userData.sharp = true; m.depthWrite = true; m.vertexShader = m.vertexShader.replace('up * y * uAt.w', 'up * ( y - 0.2 ) * uAt.w'); m.fragmentShader = m.fragmentShader.replace('light *= uForm.w;', 'light *= uForm.w; if ( max( light.r, max( light.g, light.b ) ) < 40.0 ) discard;'); m.needsUpdate = true; } }`);
// The fire without the pane in front of it: its reflections hide the flames.
const pane = (on) => js(`sys.find('fireplace').traverse((n) => { if (n.isMesh && /glass_pane/.test([].concat(n.material)[0]?.name ?? '')) n.visible = ${on}; })`);
// And its light on the bricks a good deal weaker than in the house, or the flames drown in orange.
const FIRE = [js(`const f = B('fireplace', 'fireplace'), g = sys.lights.group(f.id); Object.defineProperty(f, 'group', { configurable: true, get: () => ({ on: g.on, set: (v, ...a) => g.set(v, ...a) }) }); J('fireplace', 'switch').set(28)`), pane(false), 'await house.step(16)'];
const COLD = [js(`J('fireplace', 'switch').set(0)`), pane(true), 'await house.step(14)', js(`delete B('fireplace', 'fireplace').group`)];
// A thing stands somewhere else for this shot; home() puts it back.
const place = (id, x, y, z) => js(`{ const b = sys.physics.byNode.get(sys.find('${id}')).body, t = b.translation(), n = sys.find('${id}').getWorldPosition(new THREE.Vector3()); ((window.__home ??= {})['${id}'] ??= [{ ...t }, { ...b.rotation() }]); b.setTranslation({ x: t.x + ${x} - n.x, y: t.y + ${z} - n.y, z: t.z - ${y} - n.z }, true); b.setLinvel({ x: 0, y: 0, z: 0 }, true); }`);
const home = (id) => js(`{ const h = window.__home?.['${id}'], b = sys.physics.byNode.get(sys.find('${id}')).body; if (h) { b.setTranslation(h[0], true); b.setRotation(h[1], true); b.setLinvel({ x: 0, y: 0, z: 0 }, true); b.setAngvel({ x: 0, y: 0, z: 0 }, true); delete window.__home['${id}']; } }`);

export default [
  // water into the white sink
  { id: 's06', name: 'water runs', seconds: 3.4, N: 2.8, shake: 0.12, ev: -0.6, keys: [
    { pos: [1.2, 8.62, 0.98], look: [0.36, 7.99, 1.125], fov: 44, focus: [0.4, 8.0, 1.05] }, { pos: [1.14, 8.2, 0.97], look: [0.36, 7.99, 1.125], fov: 43, focus: [0.4, 8.0, 1.05] } ],
    before: [js(`J('kitchen_faucet', 'lever').set(26)`), 'await house.step(0.5)', 'await house.converge(4)', 'await new Promise((r) => setTimeout(r, 1000))', js(`J('kitchen_faucet', 'lever').set(0)`), 'await house.step(1.5)'],      // once before: the water's drawing is ready when the picture needs it
    events: [[0.35, js(`J('kitchen_faucet', 'lever').target(26, { speed: 70 })`)]], after: [js(`J('kitchen_faucet', 'lever').set(0)`), 'await house.step(1.5)'] },
  // gas under the red pot
  { id: 's07', name: 'the flame', seconds: 3.2, N: 1.8, shake: 0.1, ev: -1.2, keys: [
    { pos: [2.24, 10.76, 1.18], look: [2.62, 11.2, 0.935], fov: 38, focus: [2.64, 11.25, 0.925] }, { pos: [2.5, 10.72, 1.08], look: [2.62, 11.2, 0.935], fov: 36, focus: [2.64, 11.25, 0.925] } ],
    events: [[0.25, js(`J('range', 'knob_fl').target(90, { speed: 420 })`)], [0.5, js(`for (const b of B('range', 'range').burners) if (b.id === 'fl') b.wait = 0.3`)]],
    after: [js(`J('range', 'knob_fl').set(0)`), 'await house.step(1)'] },
  // the fire
  { id: 's10', name: 'the fire', seconds: 3.4, N: 2.8, shake: 0.1, ev: -1.0, keys: [
    { pos: [14.62, 8.1, 0.38], look: [15.6, 7.56, 0.39], fov: 38, focus: [15.56, 7.58, 0.36] }, { pos: [14.7, 7.64, 0.36], look: [15.6, 7.52, 0.39], fov: 36, focus: [15.56, 7.58, 0.36] } ],
    before: FIRE, after: COLD },
  // the piano plays
  { id: 's11', name: 'piano keys', seconds: 3.8, N: 2.0, shake: 0.1, ev: -0.7, keys: [
    { pos: [1.04, 1.78, 0.955], look: [0.67, 1.12, 0.73], fov: 40, focus: [0.68, 1.14, 0.74] }, { pos: [1.0, 1.32, 0.945], look: [0.66, 0.82, 0.715], fov: 38, focus: [0.68, 0.88, 0.74] } ],
    before: [js(`const M = await import('/src/behaviors/study_music.js'), p = B('piano', 'piano'); J('piano', 'player').set(9); await house.step(0.1); p.start(); p.auto.piece = M.PIECES[4].notes.map((x, i) => (i % 4 === 2 ? x + 5 : x)); p.auto.i = 0; p.auto.t = -0.1;`)],
    after: [js(`B('piano', 'piano').pause()`), 'await house.step(1)'] },
  // the record
  // (the arm rises by itself now, 28 Dec: behaviors/record_player.js)
  { id: 'c_record', name: 'the needle goes down', seconds: 3.8, N: 4, shake: 0.08, ev: -0.9, keys: [
    { pos: [2.5, 3.98, 1.09], look: [2.31, 4.4, 0.975], fov: 36, focus: [2.33, 4.35, 0.975] }, { pos: [2.36, 3.99, 1.06], look: [2.3, 4.4, 0.975], fov: 34, focus: [2.33, 4.35, 0.975] } ],
    before: [js(`const r = B('record_player', 'record_player'); r.start(); await house.step(0.7)`)], after: [js(`B('record_player', 'record_player').stop()`), 'await house.step(5)'] },
  // the metronome
  { id: 'c_metronome', name: 'the metronome', seconds: 3.4, N: 2.8, shake: 0.08, ev: -0.8, keys: [
    { pos: [0.98, 0.82, 1.33], look: [0.27, 1.15, 1.32], fov: 36, focus: [0.3, 1.16, 1.33] }, { pos: [0.96, 1.08, 1.33], look: [0.27, 1.16, 1.32], fov: 35, focus: [0.3, 1.16, 1.33] } ],
    before: [js(`B('metronome', 'metronome').start(); await house.step(2)`)], after: [js(`B('metronome', 'metronome').stop()`), 'await house.step(1.5)'] },
  // the bath runs in
  { id: 'c_tub', name: 'the bath runs in', seconds: 3.4, N: 2.8, shake: 0.1, ev: -0.3, keys: [
    { pos: [1.16, 5.64, 4.14], look: [0.46, 4.82, 4.16], fov: 37, focus: [0.54, 4.8, 4.12] }, { pos: [1.36, 5.24, 4.12], look: [0.46, 4.82, 4.16], fov: 37, focus: [0.54, 4.8, 4.12] } ],
    events: [[0.35, js(`J('tub_primary_filler', 'handle_hot').target(170, { speed: 260 }); J('tub_primary_filler', 'handle_cold').target(170, { speed: 260 })`)]],
    after: [js(`J('tub_primary_filler', 'handle_hot').set(0); J('tub_primary_filler', 'handle_cold').set(0)`), 'await house.step(2)'] },
  // the break, four times slower
  { id: 'c_break', name: 'the break', seconds: 3.4, N: 4, shake: 0.08, ev: -0.9, warp: 0.25, groups: { f3_loft_accent: 1 }, keys: [
    { pos: [6.98, 6.04, 7.43], look: [6.0, 6.33, 7.225], fov: 50, focus: [6.24, 6.3, 7.265] }, { pos: [7.0, 6.28, 7.405], look: [6.0, 6.33, 7.225], fov: 48, focus: [6.24, 6.3, 7.265] } ],
    before: [js(`const p = B('pool_table', 'pool'), L = window.__balls = []; for (let i = 0; i < 16; i++) { const n = sys.find('pool_ball_' + i), b = n && sys.physics.byNode.get(n)?.body; if (b) L.push([b, { ...b.translation() }, { ...b.rotation() }]); } p.rack(); await house.step(2.4)`)],
    events: [[0.5, js(`const b = sys.physics.byNode.get(sys.find('pool_ball_0')).body; b.wakeUp(); b.setLinvel({ x: 5.6, y: 0, z: 0.035 }, true); b.setAngvel({ x: 0, y: 0, z: -190 }, true)`)]],
    after: [js(`const p = B('pool_table', 'pool'); p.release(); for (const [b, t, q] of window.__balls ?? []) { b.setBodyType(sys.RAPIER.RigidBodyType.Dynamic, true); b.setLinvel({ x: 0, y: 0, z: 0 }, true); b.setAngvel({ x: 0, y: 0, z: 0 }, true); b.setTranslation(t, true); b.setRotation(q, true); } delete window.__balls`), "house.group('f3_loft_accent', 0)", 'sys.filmSpeed = undefined', 'await house.step(0.5)'] },
  // the curtain in the wind of the open window
  { id: 'c_curtain', name: 'the curtain breathes', seconds: 3.6, N: 2.4, shake: 0.1, ev: -0.5, keys: [
    { pos: [12.5, 10.35, 1.3], look: [10.9, 11.6, 1.4], fov: 50, focus: [10.95, 11.55, 1.4] }, { pos: [12.2, 10.3, 1.35], look: [10.9, 11.6, 1.4], fov: 48, focus: [10.95, 11.55, 1.4] } ],
    before: ["house.joint('win_living_n_u1_lower', 0.8); await house.step(4)"], after: ["house.joint('win_living_n_u1_lower', 0)", 'await house.step(4)'] },
  // the lamps over the island, unlit: when they burn their black shades turn brown and the cords glow
  { id: 'c_pendants', name: 'the lamps over the island', seconds: 3.4, N: 2.0, shake: 0.1, ev: -0.7, keys: [
    { pos: [3.45, 6.45, 1.5], look: [2.62, 7.9, 1.74], fov: 46, focus: [2.62, 7.5, 1.8] }, { pos: [3.95, 6.72, 1.5], look: [2.62, 8.0, 1.74], fov: 46, focus: [2.62, 7.5, 1.8] } ] },
  // candles and the fire: the focus walks
  { id: 'c_rack', name: 'from the candles to the fire', seconds: 3.8, N: 2.0, shake: 0.1, ev: -1.2, keys: Array.from({ length: 13 }, (_, i) => {
    const u = i / 12, t = 3.8 * u, x = Math.min(1, Math.max(0, (t - 1.3) / 1.2)), k = x * x * (3 - 2 * x), near = 0.98 - 0.13 * u; return { t, pos: [12.58 + 0.16 * u, 7.58 + 0.2 * u, 0.9 - 0.03 * u], look: [14.6, 7.35 + 0.11 * u, 0.72 - 0.03 * u], fov: 37, focus: near + (2.88 - near) * k }; }),
    before: [place('vase_table', 13.1, 8.95, 0.02), place('taper_1', 13.55, 7.45, 0.392), place('taper_2', 13.64, 7.33, 0.392), ...FIRE, js(`for (const id of ['taper_1', 'taper_2']) B(id, 'candle').light(true)`), sharp(['taper_1', 'taper_2']), 'await house.step(1.5)'],
    after: [js(`for (const id of ['taper_1', 'taper_2']) B(id, 'candle').light(false)`), home('taper_1'), home('taper_2'), home('vase_table'), ...COLD] },
  // the lamp at the bed
  { id: 'c_lamp', name: 'the bedside lamp comes on', seconds: 3.2, N: 2.8, shake: 0.1, ev: -0.55, keys: [
    { pos: [4.02, 9.98, 4.52], look: [5.28, 10.94, 4.455], fov: 42, focus: [5.25, 10.95, 4.45] }, { pos: [4.02, 10.42, 4.52], look: [5.28, 10.96, 4.455], fov: 42, focus: [5.25, 10.95, 4.45] } ],
    // only a little, and the eye of the camera stays as it is: at full strength the shade burns out and the room goes dark
    events: [[0.9, 'sys.render.setExposure({ lock: true })'], [0.95, "house.group('f2_primary_bed_l', 0.38, 0.9)"]], after: ["house.group('f2_primary_bed_l', 0)"] },
];
