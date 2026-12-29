// Shared by the headless physics tests: a tiny test runner, tolerant checks, and test furniture with the hs metadata of the real assets.
import { H, PER, kit as bareKit } from './_kit.mjs';
export { H, PER };

/** The headless house. `build()` loads the scene like a room behind the loading screen (everything settles), `start()` while somebody is already walking (things in the air start to fall now). */
export async function kit() { const k = await bareKit(), load = k.build; k.start = () => { k.phys.playing = true; return load(); }; k.build = (root) => { load(root); k.phys.settle(); return k.phys; }; return k; }
export const fmt = (x, n = 3) => (+x).toFixed(n);
export const ok = (cond, msg) => { if (!cond) throw new Error(msg); };
export const near = (a, b, tol, msg) => ok(Math.abs(a - b) <= tol, `${msg}: got ${fmt(a, 4)}, want ${fmt(b, 4)} +- ${tol}`);

const tests = [], notes = [];
export const test = (name, fn) => tests.push([name, fn]);
/** A measured value that is printed under the test's result line. */
export const say = (...a) => notes.push(a.join(' '));

/** Runs the tests of one file. `node <file> [part of a test name]` runs only the matching ones. Ends the process: 0 = all green. */
export async function run() {
  const only = process.argv[2]; let bad = 0, n = 0;
  for (const [name, fn] of tests) {
    if (only && !name.includes(only)) continue;
    notes.length = 0; n++; const t = performance.now();
    try { await fn(); console.log(`ok    ${name} (${fmt((performance.now() - t) / 1000, 1)} s)`); }
    catch (e) { bad++; console.log(`FAIL  ${name}: ${e.message}`); if (e.constructor !== Error) console.log(e.stack); }
    for (const line of notes) console.log('        ' + line);
  }
  console.log(bad ? `${bad} of ${n} failed` : `all ${n} passed`); process.exit(bad ? 1 : 0);
}

// ---------------------------------------------------------------- furniture
/** A static 8 x 8 m floor of a physics material; its top is at y. */
export const floor = (k, mat = 'wood', y = 0) => k.box('col_floor', [8, 0.4, 8], [0, y - 0.2, 0], k.node('floor_' + mat, [0, 0, 0], k.scene, { mat }));

/** Interior door, 0.80 x 2.05 m, hinge at the origin, swings about the vertical. */
export function door(k, hs = {}) {
  const d = k.node('door', [0, 0, 0], k.scene, { joint: 'hinge', axis: 'z', min: 0, max: 100, name: 'study door', feel: 'door_int', ...hs });
  k.box('leaf', [0.8, 2.05, 0.04], [0.4, 1.03, 0], d); k.box('col_1', [0.8, 2.05, 0.04], [0.4, 1.03, 0], d);
  return d;
}

/** Kitchen drawer, 0.56 wide, 0.50 deep, opens towards +z (Blender -y), with bottom, sides, back and front. */
export function drawer(k, hs = {}, at = [0, 0.7, 0], name = 'drawer') {
  const d = k.node(name, at, k.scene, { joint: 'slide', axis: '-y', min: 0, max: 0.45, name, feel: 'drawer_soft', ...hs });
  const part = (i, size, pos) => { k.box('part' + i, size, pos, d); k.box('col_' + i, size, pos, d); };
  part(1, [0.6, 0.18, 0.02], [0, 0.08, 0.01]);          // front
  part(2, [0.54, 0.01, 0.5], [0, 0.005, -0.25]);        // bottom
  part(3, [0.012, 0.11, 0.5], [-0.27, 0.06, -0.25]);
  part(4, [0.012, 0.11, 0.5], [0.27, 0.06, -0.25]);
  part(5, [0.54, 0.11, 0.012], [0, 0.06, -0.494]);      // back
  return d;
}

// Sections (radius, height) for lathed dishes, metres.
export const PLATE = [[0, 0.004], [0.05, 0.004], [0.052, 0], [0.058, 0], [0.06, 0.004], [0.08, 0.007], [0.133, 0.022], [0.135, 0.0235], [0.133, 0.025], [0.08, 0.0125], [0.06, 0.0092], [0, 0.0092]];
export const TUMBLER = [[0, 0], [0.031, 0], [0.033, 0.002], [0.037, 0.12], [0.0355, 0.1205], [0.0348, 0.12], [0.031, 0.009], [0, 0.009]];
export const BOWL = [[0, 0.003], [0.03, 0.003], [0.032, 0], [0.036, 0], [0.038, 0.004], [0.085, 0.03], [0.12, 0.075], [0.121, 0.0775], [0.118, 0.077], [0.082, 0.035], [0.038, 0.0095], [0, 0.0085]];
