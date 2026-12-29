// THE FLIGHTS: a small camera drone through the house, ids d_. Form of a shot as in shots.mjs, see README.md. Blender axes, metres.
// The pilot gives the places on the way (p, what he looks at, fov, how fast); fly() makes the camera path from them: one smooth curve through the places, the speed changes softly,
// and the drone leans into the curve by itself (more at more speed, at most `lean` degrees). Out come ordinary keys, ten a second.
const spline = (t, v) => {                                                                                                  // natural cubic curve, as in tools/film_page.js
  const n = t.length, h = [], a = Array(n).fill(0), l = Array(n).fill(1), m = Array(n).fill(0), z = Array(n).fill(0), c = Array(n).fill(0), b = [], d = [];
  for (let i = 0; i < n - 1; i++) h[i] = t[i + 1] - t[i];
  for (let i = 1; i < n - 1; i++) { a[i] = 3 * ((v[i + 1] - v[i]) / h[i] - (v[i] - v[i - 1]) / h[i - 1]); l[i] = 2 * (t[i + 1] - t[i - 1]) - h[i - 1] * m[i - 1]; m[i] = h[i] / l[i]; z[i] = (a[i] - h[i - 1] * z[i - 1]) / l[i]; }
  for (let i = n - 2; i >= 0; i--) { c[i] = z[i] - m[i] * c[i + 1]; b[i] = (v[i + 1] - v[i]) / h[i] - h[i] * (c[i + 1] + 2 * c[i]) / 3; d[i] = (c[i + 1] - c[i]) / (3 * h[i]); }
  return (x) => { let i = 0; while (i < n - 2 && x > t[i + 1]) i++; const s = x - t[i]; return v[i] + s * (b[i] + s * (c[i] + s * d[i])); };
};
const soft = (t, v) => (x) => { let i = 0; while (i < t.length - 2 && x > t[i + 1]) i++; const u = Math.min(1, Math.max(0, (x - t[i]) / (t[i + 1] - t[i]))); return v[i] + (v[i + 1] - v[i]) * u * u * (3 - 2 * u); };       // from value to value without shooting over
/** Values at equal steps, smoothed over about `w` steps to each side. */
const calm = (L, w) => L.map((_, i) => { let s = 0, n = 0; for (let j = -3 * w; j <= 3 * w; j++) { const g = Math.exp(-j * j / (2 * w * w)); s += g * L[Math.min(L.length - 1, Math.max(0, i + j))]; n += g; } return s / n; });
/** way: [{ p, look, fov?, v? (share of the mean speed), roll? (added) }]; in `seconds`. */
export function fly(seconds, way, { lean = 7, gain = 1 } = {}) {
  const fill = (k, none) => { let last = way.find((w) => w[k] !== undefined)?.[k] ?? none; return way.map((w) => (last = w[k] ?? last)); };
  const at = [0]; for (let i = 1; i < way.length; i++) at.push(at[i - 1] + Math.hypot(...way[i].p.map((x, j) => x - way[i - 1].p[j])));
  const P = [0, 1, 2].map((j) => spline(at, way.map((w) => w.p[j]))), L = [0, 1, 2].map((j) => spline(at, way.map((w) => w.look[j]))), F = spline(at, fill('fov', 80)), V = soft(at, fill('v', 1)), R = soft(at, way.map((w) => w.roll ?? 0));
  const N = 2000, end = at.at(-1), T = [0], place = (u) => P.map((f) => f(u)); let was = place(0);
  for (let i = 1; i <= N; i++) { const q = place(end * i / N); T.push(T[i - 1] + Math.hypot(...q.map((x, j) => x - was[j])) / V(end * (i - 0.5) / N)); was = q; }
  const k = seconds / T[N], U = (sec) => { let a = 0, b = N; while (b - a > 1) { const c = (a + b) >> 1; if (T[c] * k <= sec) a = c; else b = c; } return end * (a + Math.min(1, Math.max(0, (sec / k - T[a]) / (T[b] - T[a])))) / N; };
  // sideways acceleration (to the left: plus) at 50 steps a second gives the lean
  const n = Math.round(seconds * 50), S = Array.from({ length: n + 1 }, (_, i) => place(U(seconds * i / n))), A = S.map((_, i) => { const j = Math.min(n - 1, Math.max(1, i)), dt = seconds / n, vx = (S[j + 1][0] - S[j - 1][0]) / (2 * dt), vy = (S[j + 1][1] - S[j - 1][1]) / (2 * dt), ax = (S[j + 1][0] - 2 * S[j][0] + S[j - 1][0]) / dt ** 2, ay = (S[j + 1][1] - 2 * S[j][1] + S[j - 1][1]) / dt ** 2; return (vx * ay - vy * ax) / Math.max(0.3, Math.hypot(vx, vy)); });
  const roll = calm(calm(A, 9).map((a) => lean * Math.tanh(gain * Math.atan(a / 9.81) * 57.3 / lean)), 5), m = Math.round(seconds * 10), r3 = (x) => +x.toFixed(4);
  return Array.from({ length: m + 1 }, (_, i) => { const t = seconds * i / m, u = U(t); return { t: r3(t), pos: place(u).map(r3), look: L.map((f) => r3(f(u))), fov: r3(F(u)), roll: r3(roll[Math.round(i / m * n)] + R(u)) }; });
}
// the lamp of the foyer at a share of its light (the bulb that is burnt out in the house burns in the film), and the insect screen away
const BULB = "{ let lit, dead; sys.scene.traverse((o) => { if (o.name === 's_light_bulb_warm' && o.userData.group === 'f1_foyer_main') lit = o; if (o.name === 's_out_bulb_dead') dead = o; }); if (lit && dead) { dead.userData.was ??= dead.material; dead.material = lit.material; } }";
const BULB0 = "sys.scene.traverse((o) => { if (o.userData.was) { o.material = o.userData.was; delete o.userData.was; } })";
const LIT = (x) => [`house.group('f1_foyer_main', ${x})`, BULB], DARK = ["house.group('f1_foyer_main', 0)", BULB0];
const NET = ["sys.find('door_patio_screen').visible = false"], NET0 = ["sys.find('door_patio_screen').visible = true"];
// the panes of the garden door: from outside they show the garden only as a smear
const PANES = (on) => `for (const id of ['door_patio_fixed_a', 'door_patio_fixed_c', 'door_patio_leaf']) sys.find(id).traverse((o) => { if (o.isMesh && /glass/i.test([].concat(o.material)[0]?.name ?? '')) o.visible = ${on}; })`;
// The small moving lights of a group at a share of their strength. The reading lamp in the bedroom is one of them, and they shine only from a certain strength on: at a level of 0.3 it went on
// when the camera was 5 m away. So: the level high, the colour dark. The lamp of the refrigerator is made for the eye in front of it: from within the doors were nothing but white.
const SMALL = (id, share) => `for (const s of sys.lights.group('${id}').small) { s.film ??= s.color.clone(); s.color.copy(s.film).multiplyScalar(${share}); }`, SMALL0 = (id) => `for (const s of sys.lights.group('${id}').small) if (s.film) { s.color.copy(s.film); delete s.film; }`;
// the brass hook on the north wall of the bedroom has no picture
const HOOK = (on) => `sys.find('sm_primary_hook').visible = ${on}`;
// both doors of the refrigerator, by their own motors (degrees per second), or shut at once
const DOORS = (open) => `{ let f = null; for (const e of sys.world.rooms.get('f1_kitchen').entities) if (e.id === 'fridge') f = e.node; for (const n of ['door_l', 'door_r']) { const j = sys.joints.of(f.getObjectByName(n)); if (${open}) { j.unlatch?.(); j.target(108, { speed: 120, hold: true }); } else { j.motor = null; j.set(0); } } }`;
// the eye is set for the room outside the refrigerator before the doors open, and stays so
const EYE = "house.aim([4.2, 6.85, 1.47], [10.6, 8.75, 1.15], 82, 0); await house.converge(12); sys.render.setExposure({ lock: true })";
export default [
  // from the hearth past the blossom, over the back of the sofa, between the lamp and the candles on the table, to the lemons and the window
  { id: 'd_fly', name: 'from the hearth over the sofa, between lamp and candles, to the lemons in the window light', seconds: 4.8, N: 8, ev: -0.35, shake: 0.08, keys: fly(4.8, [
    { p: [14.75, 8.45, 0.6], look: [11.0, 8.35, 0.78], fov: 78, v: 0.75 },
    { p: [13.1, 8.48, 0.74], look: [8.6, 8.7, 0.98], fov: 80, v: 1 },
    { p: [11.6, 8.58, 1.21], look: [6.2, 9.0, 1.1], fov: 82, v: 1.2 },
    { p: [9.7, 8.98, 1.27], look: [3.6, 9.05, 1.2], fov: 84, v: 1.25 },
    { p: [7.7, 9.21, 1.39], look: [1.2, 8.85, 1.22], fov: 84, v: 1.25 },
    { p: [5.5, 9.14, 1.43], look: [0, 8.45, 1.2], fov: 83, v: 1.1 },
    { p: [3.9, 9.0, 1.39], look: [-1.2, 8.05, 1.12], fov: 80, v: 0.7 },
    { p: [3.2, 8.94, 1.34], look: [-1.2, 7.8, 1.08], fov: 77, v: 0.35 } ]) },
  // from the front door up round the chandelier, out over the railing: the whole foyer from the gallery
  { id: 'd_rise', name: 'up round the chandelier to the gallery', seconds: 4.8, N: 8, ev: -0.25, shake: 0.08, before: [...LIT(0.3), ...NET], after: [...DARK, ...NET0], keys: fly(4.8, [
    { p: [5.85, 0.62, 1.55], look: [6.6, 4.6, 2.9], fov: 78, v: 0.95 },
    { p: [5.5, 0.85, 2.75], look: [6.35, 3.3, 3.8], fov: 80, v: 1.05 },
    { p: [5.08, 1.7, 3.95], look: [6.35, 2.75, 4.35], fov: 82, v: 1.1 },
    { p: [4.99, 2.8, 4.68], look: [6.5, 2.0, 4.25], fov: 82, v: 1.1 },
    { p: [5.2, 4.1, 5.05], look: [6.65, 1.1, 3.85], fov: 80, v: 0.95 },
    { p: [5.5, 4.95, 5.08], look: [6.5, 0.8, 3.75], fov: 77, v: 0.45 } ], { gain: 1.2 }) },
  // over the void, between the chain of the lamp and the stairs, over the railing, through the open door of the bedroom to the chair in the sun
  { id: 'd_up', name: 'over the foyer and the railing, through the bedroom door to the chair in the sun', seconds: 4.8, N: 8, ev: -0.3, shake: 0.08, before: [HOOK(false), ...LIT(0.3), SMALL('f2_primary_read', 0.16), "house.group('f2_primary_read', 0.8)"], after: [HOOK(true), ...DARK, "house.group('f2_primary_read', 0)", SMALL0('f2_primary_read')], keys: fly(4.8, [
    { p: [6.6, 0.7, 5.3], look: [5.6, 7.0, 4.55], fov: 78, v: 0.95 },
    { p: [6.42, 2.6, 5.22], look: [5.3, 8.6, 4.5], fov: 80, v: 1.1 },
    { p: [5.85, 4.7, 4.98], look: [4.4, 10.4, 4.42], fov: 82, v: 1.2 },
    { p: [4.98, 6.42, 4.8], look: [2.75, 11.6, 4.4], fov: 82, v: 1.15 },
    { p: [4.1, 7.7, 4.66], look: [1.5, 11.6, 4.35], fov: 80, v: 1 },
    { p: [3.25, 8.6, 4.56], look: [0.9, 11.6, 4.24], fov: 76, v: 0.7 },
    { p: [2.75, 9.0, 4.51], look: [0.85, 11.45, 4.2], fov: 72, v: 0.35 } ]) },
  // from the garden through the open door, round the olive branch under the lamps, into the foyer and straight up to its chandelier: the whole house in one breath
  { id: 'd_in', name: 'from the garden through the whole house and up to the chandelier', seconds: 4.8, N: 8, ev: -0.25, shake: 0.08, joints: { door_patio_leaf: 1 }, before: [...LIT(0.3), ...NET, PANES(false)], after: [...DARK, ...NET0, PANES(true)], keys: fly(4.8, [
    { p: [7.95, 13.4, 1.12], look: [7.55, 7.5, 1.25], fov: 78, v: 1 },
    { p: [7.72, 11.8, 1.22], look: [7.6, 5.4, 1.3], fov: 81, v: 1.1 },
    { p: [8.27, 8.75, 1.27], look: [7.25, 2.4, 1.42], fov: 83, v: 1.2 },
    { p: [7.35, 6.2, 1.22], look: [6.35, 0, 2.0], fov: 83, v: 1.25 },
    { p: [6.4, 4.9, 1.45], look: [6.05, 0.4, 3.25], fov: 83, v: 1.2 },
    { p: [5.82, 4.05, 2.55], look: [6.1, 0.8, 4.65], fov: 83, v: 1.1 },
    { p: [5.62, 3.84, 3.85], look: [6.2, 0.8, 4.7], fov: 82, v: 0.75 },
    { p: [5.58, 3.86, 4.58], look: [6.25, 0.9, 4.42], fov: 80, v: 0.3 } ]) },
  // the refrigerator from within: the doors open, out into the kitchen, and the whole great room lies there
  { id: 'd_fridge', name: 'out of the refrigerator into the great room', seconds: 4.6, N: 5.6, ev: -0.6, shake: 0.08, before: [SMALL('fridge_l', 0.08), EYE], events: [[0.1, DOORS(1)]], after: [DOORS(0), SMALL0('fridge_l')], keys: fly(4.6, [
    { p: [2.27, 5.14, 1.6], look: [2.2, 8, 1.5], fov: 74, v: 0.3 },
    { p: [2.27, 5.4, 1.59], look: [2.4, 8.8, 1.4], fov: 76, v: 0.6 },
    { p: [2.5, 6.05, 1.55], look: [4.6, 9.4, 1.3], fov: 80, v: 1.1 },
    { p: [3.4, 6.65, 1.5], look: [8.6, 8.9, 1.2], fov: 82, v: 1.2 },
    { p: [4.7, 6.95, 1.44], look: [11.6, 8.7, 1.1], fov: 82, v: 1.05 },
    { p: [5.75, 7.1, 1.36], look: [13.0, 8.3, 1.02], fov: 78, v: 0.5 } ]) },
];
