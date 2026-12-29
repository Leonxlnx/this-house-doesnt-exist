// Shared by the tests of the person's body (body*.test.mjs): furniture that gives, keys that are pressed for one picture, and what the eye does.
import * as THREE from 'three';
import { fmt, kit as bare } from './physics.lib.mjs';
export * from './physics.lib.mjs';
export const at = (x, y, z) => new THREE.Vector3(x, y, z);

export async function kit() {
  const k = await bare(), { input: inp, events } = k.sys, p = k.sys.player; k.p = p; k.inp = inp; k.heard = [];
  for (const n of ['footstep', 'land', 'jump', 'climb', 'seat', 'stand', 'dent']) events.on(n, (e) => k.heard.push({ n, t: k.sys.time, ...e, position: e?.position?.clone?.(), point: e?.point?.clone?.() }));
  k.count = (n) => k.heard.filter((e) => e.n === n).length; k.last = (n) => k.heard.findLast((e) => e.n === n);
  /** A key pressed for one picture; hold: seconds it stays down. */
  k.press = (code, hold = 0) => { inp.edges.add(code); inp.keys.add(code); k.run(1 / 60); inp.edges.delete(code); if (hold) k.run(hold); inp.keys.delete(code); };
  /** Runs and samples once per picture: fn(t) -> value. */
  k.trace = (seconds, fn = () => p.eye.y) => { const out = []; let i = 0; for (; i < Math.round(seconds * 60); i++) { k.run(1 / 60); out.push(fn(i / 60)); } return out; };
  /** Runs picture by picture until something is true; fn after every picture. */
  k.until = (cond, max = 6, fn = null) => { for (let t = 0; t < max; t += 1 / 60) { if (cond()) return t; k.run(1 / 60); fn?.(); } throw new Error('waited in vain: ' + cond); };
  k.stop = () => { inp.move.x = inp.move.y = 0; inp.keys.clear(); };
  k.sounds = (name) => k.log.filter((l) => l[0] === 'play' && l[1] === name).length;
  return k;
}
/** Largest change of the change between pictures: a cut in the camera path shows as a spike. metres per picture^2 */
export const jerk = (ys) => { let m = 0; for (let i = 2; i < ys.length; i++) m = Math.max(m, Math.abs(ys[i] - 2 * ys[i - 1] + ys[i - 2])); return m; };
export const step = (ys) => { let m = 0; for (let i = 1; i < ys.length; i++) m = Math.max(m, Math.abs(ys[i] - ys[i - 1])); return m; };

/** Sofa of the living room in small: hard frame, three loose seat cushions, back. Front towards +z. */
export function sofa(k, x = 0, z = 0) {
  const s = k.node('sofa', [x, 0, z], k.scene, { mat: 'fabric' }); s.userData.asset = 'living/sofa';
  k.box('col_base', [2.2, 0.32, 0.9], [0, 0.16, 0], s); k.box('col_back', [2.2, 0.44, 0.22], [0, 0.54, -0.4], s); k.box('col_arm_l', [0.18, 0.61, 0.95], [-1.15, 0.305, 0], s); k.box('col_arm_r', [0.18, 0.61, 0.95], [1.15, 0.305, 0], s);
  for (const i of [0, 1, 2]) { const u = (i - 1) * 0.7; k.box(`sofa_seat_cushion_${i + 1}`, [0.69, 0.14, 0.68], [x + u, 0.391, z + 0.06], k.scene, { prop: true, mass: 3.4, mat: 'foam', collider: 'box' }); k.node(`seat_${i + 1}`, [u, 0.46, 0.1], s, { seat: true, eye: 0.73 }); }
  return s;
}
/** Bed 1.9 x 2.0 m without seat nodes, head towards -z. */
export function bed(k, x = 0, z = 0) { const b = k.node('bed_1', [x, 0, z], k.scene, { mat: 'fabric' }); b.userData.asset = 'bed/bed_king'; k.box('col_mattress', [1.9, 0.6, 2.0], [0, 0.3, 0], b); k.box('col_head', [1.95, 1.2, 0.08], [0, 0.6, -1.06], b); return b; }
export function trampoline(k, x = 0, z = 0) { const t = k.node('trampoline_1', [x, 0, z], k.scene, { mat: 'fabric' }); t.userData.asset = 'yard/trampoline'; k.box('col_mat', [3, 0.05, 3], [0, 0.875, 0], t); return t; }
/** Dining chair: four legs, seat, back; looks towards +z. */
export function chair(k, x = 0, z = 0, turn = 0, hs = {}, name = 'chair_1') {
  const c = k.node(name, [x, 0, z], k.scene, { prop: true, mass: 5.2, mat: 'wood', name: 'chair', ...hs }); c.userData.asset = 'dining/chair'; c.rotation.y = turn;
  for (const [a, b] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) k.box(`col_leg${a}${b}`, [0.04, 0.42, 0.04], [a * 0.19, 0.21, b * 0.19], c); k.box('col_seat', [0.45, 0.04, 0.44], [0, 0.44, 0], c); k.box('col_back', [0.43, 0.48, 0.03], [0, 0.7, -0.21], c);
  k.box('mesh', [0.45, 0.04, 0.44], [0, 0.44, 0], c); k.node(`${name}_seat`, [0, 0.46, 0], c, { seat: true, eye: 0.76 }); return c;
}
export const cm = (x) => `${fmt(x * 100, 1)} cm`;
