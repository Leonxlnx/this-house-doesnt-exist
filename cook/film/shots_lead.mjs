// Shots: the flight through the great room, and the way out in the evening
import fs from 'node:fs';
// THE END, l_home. The evening of this shot is made by cook/film/dusk.js (every lamp with its shadow, a sky of its own, one list of times for the light); its text runs in the page, stop() puts the house back.
// The piano: use the shot from 0.5, then the last chords (0, 3.37, 6.74 s after the cut) fall on the lamps: porch 0.3, windows upstairs 3.50, garden, garage and loft 6.75 (a lamp is seen only when it is half on, so each begins a little before its chord).
const DUSK = fs.readFileSync(new URL('./dusk.js', import.meta.url), 'utf8');
const KEYS = [
  { t: 0, pos: [5.55, -6.5, 1.75], look: [6.2, 0, 1.95], fov: 58 },
  { t: 3.1, pos: [5.25, -12.2, 3.0], look: [6.9, 0, 3.15], fov: 62 },
  { t: 6.5, pos: [4.7, -18.4, 4.7], look: [7.8, 0, 4.2], fov: 68 },
  { t: 11, pos: [4.05, -23.6, 6.1], look: [8.8, 0, 5.6], fov: 75.5 },
];
const options = {
  whole: KEYS.at(-1), white: [1.18, 0.965, 0.72], ground: 0.9, haze: 1 / 2600, glowAt: -28, glowWide: 0.75, glowHigh: 0.10,
  groups: ['ext_house_main', 'ext_house_accent', 'f2_office_main', 'f2_closet_main', 'f1_powder_accent', 'f1_laundry_main', 'f3_loft_main', 'garage_main'],
  change: [['patio|string|garage_back', { out: true }], ['porch_can', { times: 1.9, soft: 0.07, to: [0, 0, -1], cone: 0.0, core: 0.5 }], ['lantern', { near: 0.17, soft: 0.09 }], ['porch_lantern', { times: 2.2 }], ['f2_office_main|f2_closet_main|f1_powder_accent|f1_laundry_main|garage_main', { kind: 3 }], ['f3_loft_main', { kind: 4 }],
    ['loft_can_(150|400|620|660|920)', { out: true }], ['garden_spot|path_light|porch_step', { when: [6.75, 0.5] }]],
  more: [...[8.7, 11.4, 14.2].map((x, i) => ({ name: `bush ${i}`, at: [x, -5.0, -0.25], cd: 0.05, soft: 0.05, dir: [0, 1, 0.42], cone: 0.2, core: 0.85, group: 'ext_house_main', when: [6.75, 0.5] })), { name: 'bounce 0', at: [7.2, -1.4, 0.1], cd: 0.02, shadow: false, kind: 2, group: 'ext_house_main' }, { name: 'bounce 1', at: [11.3, -1.4, 0.1], cd: 0.02, shadow: false, kind: 2, group: 'ext_house_main' }, { name: 'bounce 2', at: [15, -1.4, 0.1], cd: 0.02, shadow: false, kind: 2, group: 'ext_house_main' }, { name: 'study', at: [2.3, 1.7, 2.3], cd: 0.03, kind: 1, group: 'f1_study_accent' }, { name: 'study in', at: [2.3, 1.7, 2.3], cd: 0.05, soft: 0.15, kind: 3, group: 'f1_study_accent' }, { name: 'foyer', at: [5.83, 2.35, 4.5], cd: 0.12, soft: 0.25, kind: 1, group: 'f1_foyer_main' }],
  hide: ['^life_insects$', '^(s_|batch )green_(bark_pine|pine_needles|twig_pine)'], reach: [['f1_foyer', 6.2]], glow: [['^ext_lens', 0.06, { color: [1, 0.52, 0.2], when: [6.75, 0.5] }]],
  look: { colourDim: 0.8, bloom: 0.03 },
  keys: [
    { t: 0, exposure: 30, day: 0.034, tint: [0.93, 0.97, 1.06], top: [0.08, 0.18, 0.40], mid: [0.20, 0.34, 0.52], low: [0.60, 0.55, 0.52], glow: [1.0, 0.52, 0.2], lit: [0.95, 0.5, 0.3], shade: [0.2, 0.23, 0.3], cover: 0.55, stars: 0, air: [0.25, 0.27, 0.32] },
    { t: 5.5, exposure: 34, day: 0.015, tint: [0.9, 0.96, 1.1], top: [0.026, 0.068, 0.175], mid: [0.058, 0.13, 0.25], low: [0.28, 0.26, 0.29], glow: [0.95, 0.45, 0.15], lit: [0.6, 0.27, 0.14], shade: [0.07, 0.09, 0.14], cover: 0.55, stars: 0, air: [0.08, 0.10, 0.14] },
    { t: 11, exposure: 38, day: 0.0075, tint: [0.86, 0.95, 1.16], top: [0.006, 0.019, 0.058], mid: [0.015, 0.042, 0.098], low: [0.085, 0.082, 0.108], glow: [0.62, 0.27, 0.085], lit: [0.26, 0.11, 0.06], shade: [0.016, 0.026, 0.05], cover: 0.55, stars: 0.35, air: [0.022, 0.032, 0.055] },
  ],
};
const G = (id, l, s = 0) => (l > 1 ? `{ const g = sys.lights.group('${id}'); g.set(1, 0, 'film'); g.level = g.goal = ${l}; }` : `sys.lights.group('${id}').set(${l}, ${s}, 'film');`);
export default [
  { id: 'l_fly', name: 'one flight from the fireplace over sofa, table and island', seconds: 5.2, N: 8, ev: -0.35, shake: 0.12,
    keys: [
      { t: 0, pos: [14.95, 8.1, 1.62], look: [9, 9.3, 0.95], fov: 80, roll: -5 },
      { t: 1.3, pos: [12.3, 9.25, 1.42], look: [6.2, 9.3, 1.05], fov: 82, roll: 2 },
      { t: 2.6, pos: [8.9, 9.62, 1.3], look: [2.8, 9.0, 1.12], fov: 84, roll: 5 },
      { t: 3.9, pos: [5.6, 9.2, 1.36], look: [0, 8.9, 1.2], fov: 84, roll: 1 },
      { t: 5.2, pos: [3.5, 8.75, 1.44], look: [-3, 9.2, 1.3], fov: 80, roll: -3 },
    ] },
  { id: 'l_home', name: 'the day ends', seconds: 11, shake: 0.08, ease: 'sine',
    before: ["sys.setTime('evening', 0)", 'await house.step(2)', "await new Promise((r) => setTimeout(r, 2500))", 'await house.step(1)', DUSK,
      [['f1_study_accent', 1.35], ['f1_foyer_lamp', 1], ['f1_foyer_main', 0.8], ['f1_powder_accent', 1], ['f1_laundry_main', 0.9], ['street_homes', 0.085], ['f2_office_main', 0.75], ['f2_closet_main', 0.8], ['f3_loft_main', 0.8], ['garage_main', 0.8], ['ext_house_main', 1], ['ext_house_accent', 1]].map((g) => G(...g)).join(' '),
      `window.__duskNames = await window.__dusk.start(${JSON.stringify(options)})`, ['ext_house_main', 'ext_house_accent', 'f2_office_main', 'f2_closet_main', 'f3_loft_main', 'garage_main'].map((g) => G(g, 0)).join(' ')],
    events: [[0.3, G('ext_house_main', 1, 0.5)], [3.5, G('f2_office_main', 0.75, 0.5) + G('f2_closet_main', 0.8, 0.5)], [6.75, G('ext_house_accent', 1, 0.5) + G('f3_loft_main', 0.8, 0.5) + G('garage_main', 0.8, 0.5)]],
    after: ['window.__dusk.stop()', "sys.setTime('afternoon', 0)", 'await house.step(2)'],
    keys: KEYS },
];
