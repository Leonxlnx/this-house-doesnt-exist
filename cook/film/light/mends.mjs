// Which places of the light maps are mended, by room (mend.mjs does it). Blender axes, metres. what / from: {re: name|material, box: [x0, x1, y0, y1, z0, z1], dir: way it faces, face: at least this much} or a list of them
//   how 'from': takes the light of its good neighbours. 'even': the same surface made soft across its seams. 'spots': only dark or pale spots. 'times': by a factor.
const s01 = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); }, every = () => true;
/**
 * The linen over a made bed (bed_made.py): its faces look inwards (app/src/world/mends.js turns them), so the bake looked into the cloth and found nothing: black. It gets the light of the duvet it lies on and of the
 * sheet towards the pillows. x: where the duvet comes out from under the turned back end; d: 1 when the pillows are towards +x, -1 towards -x.
 */
const bed = (x, d, y0, y1, sheet) => { const b = (a, c) => [Math.min(x + a * d, x + c * d), Math.max(x + a * d, x + c * d), y0, y1, 3.5, 4.2]; return [
  { say: 'blanket', maps: every, how: 'from', what: { re: /bed_blanket/ }, from: { re: /\/duvet\|/, box: b(-1.05, -0.02) }, sigma: 0.07, power: 3, far: 0.9 },
  { say: 'turned linen', maps: every, how: 'from', what: { re: /bed_turned/ }, from: [{ re: /\/duvet\|/, box: b(-0.42, -0.01) }, { re: sheet, box: b(0.44, 0.62) }], sigma: 0.07, power: 3, far: 0.9, shade: (X) => 1 - 0.15 * s01(0.12, 0.4, (X - x) * d) },
]; };
/** The colour of a light brought nearer to white: k = 1 as it is, 0 grey. The brightness stays. */
const pale = (c, k) => { const l = c[0] * 0.2126 + c[1] * 0.7152 + c[2] * 0.0722; return l > 0 ? c.map((v) => (v > 0 ? (l * (1 - k)) / v + k : 1)) : 1; };
/** A surface that is one in the house but cut into pieces in the light map: soft across the cuts. */
const even = (say, re, box, sigma = 0.05, power = 3, more = {}) => ({ say, maps: every, how: 'even', what: { re, box }, sigma, power, ...more });
/** Where the ceiling of the foyer goes over into that of the landing: along y = 4.6 up to x = 7.06, and back there beside the stairs. Lower than 5.7 m it does not count any more. */
const foyerLine = (x, y, z) => { const X = 7.06, Y = 4.6, low = Math.max(0, 5.7 - z) * 2; if (x <= X && y < Y) return { q: [x, Y, z], d: Math.min(Y - y, y > 3.87 ? X - x : 99) + low }; const a = Math.max(0, x - X), b = Math.max(0, y - Y); return { q: [Math.min(x, X), Math.min(y, Y), z], d: Math.hypot(a, b) + low }; };
export default {
  f2_primary: [
    ...bed(4.46, 1, 8.2, 10.7, /s_bed_percale_white/),
    even('base boards', /s_paint_trim_white/, [0, 5.6, 6.4, 11.8, 3.38, 3.62], 0.06, 10, { maps: (n) => n === 'sky' }),
    { say: 'less yellow from the sunny floor', how: 'times', what: { re: /./ }, by: (x, y, z, c) => pale(c, 0.5) },
  ],
  f2_primary_bath: [
    even('tub', /s_bath_fixtures_acrylic/, [0.3, 1.25, 3.9, 5.75, 3.35, 4.05], 0.05, 3),
    even('wall under the window', /s_paint_wall_white/, [0, 0.2, 3.3, 6.4, 3.4, 4.5], 0.15, 8),              // light thrown back by the tub: pale patches with edges
    { say: 'shower floor', maps: every, how: 'spots', what: { re: /s_bath_fixtures_mosaic|s_bath_fixtures_grout/, dir: [0, 0, 1], face: 0.7 }, around: 0.14, dark: 0.88, sigma: 0.03, power: 2 },
    even('shower floor', /s_bath_fixtures_mosaic|s_bath_fixtures_grout/, [1.4, 3.4, 2.5, 5, 3.3, 3.5], 0.03, 2),
  ],
  f2_guest: [...bed(13.33, -1, 9.1, 11.2, /s_bed_percale_white/)],
  f2_kid: [{ say: 'turned sheet', maps: every, how: 'from', what: { re: /sheet_turned/ }, from: { re: /\/duvet\/duvet\|/, box: [8.3, 9.8, 10.0, 10.72, 3.5, 4.3] }, sigma: 0.07, power: 3, far: 0.9 },
    { say: 'wall at the foot of the bed', maps: every, how: 'from', what: { re: /s_paint_wall_blue|s_paint_trim_white/, box: [8.38, 8.5, 8.7, 9.56, 3.4, 4.1], dir: [1, 0, 0] }, from: { re: /s_paint_wall_blue|s_paint_trim_white/, box: [8.38, 8.5, 8.3, 8.86, 3.4, 4.1], dir: [1, 0, 0] }, at: (x, y, z) => [x, Math.min(y, 8.72), z], sigma: 0.025, power: 6, far: 0.8, shade: (x, y, z) => 1 - 0.45 * s01(8.95, 9.55, y) * (1 - s01(3.6, 3.86, z)), mix: (x, y, z) => s01(8.72, 8.85, y) * (1 - s01(3.76, 3.92, z)) },
    { say: 'floor by the window: washed out to pink', how: 'times', what: { re: /floor_oak/ }, by: (x, y, z, c) => { const k = 1 - 0.3 * s01(0.0011, 0.0024, c[1]); return [0.96 * k, 1.02 * k, 0.9 * k]; } },
  ],
  f2_hall: [{ say: 'east window', how: 'panes', what: { re: /./ }, panes: [{ at: 15.98, b0: 5.27, b1: 5.93, z0: 4.31, z1: 4.98, side: -1 }, { at: 15.98, b0: 5.27, b1: 5.93, z0: 5.0, z1: 5.68, side: -1 }], light: [0.108, 0.119, 0.122], gain: 1.657, box: [4, 17], rays: 16 },
    { say: 'ceiling over the foyer', maps: every, how: 'meet', room: 'f1_foyer', what: { re: /paint_(ceiling|trim|wall)_white/, box: [4.6, 9.4, 3.87, 6.2, 5.0, 6.2] }, reach: 1.3, seam: foyerLine }],
  // the white niche of the record player: the bake read the divider and the shelf into the edge of the back wall, dark smudges 5 cm wide
  f1_study: [{ say: 'niche of the record player', maps: every, how: 'from', what: ['1.855,1.95,0.93,1.62', '2.68,2.785,0.93,1.62', '1.855,2.785,1.54,1.62'].map((b) => { const [x0, x1, z0, z1] = b.split(',').map(Number); return { re: /study_cabinet/, dir: [0, -1, 0], face: 0.9, box: [x0, x1, 4.68, 4.9, z0, z1] }; }), from: { re: /study_cabinet/, dir: [0, -1, 0], face: 0.9, box: [1.955, 2.675, 4.68, 4.9, 0.93, 1.53] }, sigma: 0.04, power: 6, far: 0.6 }],
  f1_foyer: [even('chandelier', /s_metal_black/, [5.2, 6.45, 1.7, 3.0, 4.0, 5.95], 0.07, 2)],
  f3_loft: [
    { say: 'back of the sofa', maps: every, how: 'spots', what: { re: /s_loft_sofa/ }, around: 0.3, dark: 0.8, level: 0.65, grow: 1, sigma: 0.05, power: 4 },
    even('sofa', /s_loft_sofa/, null, 0.04, 6),
  ],
};
