// For the tests of what breaks: the headless physics of physics.lib.mjs with effects and sys.damage. Nothing is drawn.
import * as THREE from 'three';
import { ok } from './physics.lib.mjs';
import { kit as physicsKit } from './physics.lib.mjs';
import { createFx } from '../src/fx/index.js';
import { createDamage } from '../src/physics/damage.js';
export * from './physics.lib.mjs';
export { THREE };

/** mat: of the floor (its top at y = 0), 'wood' or 'stone' ... */
export async function kit(mat = 'wood') {
  const k = await physicsKit(); createFx(k.sys); k.D = createDamage(k.sys, k.phys); k.sys.camera.position.set(0, 1.65, 3); let n = 0; k.hooks.push((h) => { if (n++ % 2 === 0) k.sys.fx.update(2 * h); });
  k.box('col_floor', [8, 0.4, 8], [0, -0.2, 0], k.node('floor_' + mat, [0, 0, 0], k.scene, { mat }));
  k.what = []; k.sys.events.on('damage', (e) => k.what.push(e)); k.rec = (node) => k.phys.byNode.get(node); k.did = (w) => k.what.filter((e) => e.what === w).length; k.stateOf = (node) => k.D.states.get(node);
  /** Lets a thing fall from `height` metres above where it stands, or throws it with v. */
  k.fall = (node, height, v = null) => { const r = k.rec(node); k.phys.place(node, r.p1.clone().setY(r.p1.y + height), r.q1.clone()); if (v) r.body.setLinvel({ x: v[0], y: v[1], z: v[2] }, true); };
  k.go = () => { k.build(); k.run(0.2); return k; };
  /** Nothing of this part reported an error. (Reports of the player belong to player*.test.mjs.) */
  k.clean = () => { const bad = k.problems.filter((p) => !/^player/.test(String(p))); ok(!bad.length, bad.join()); };
  /** A mesh with a named material. */
  k.mesh = (name, geometry, mat, parent, at = [0, 0, 0]) => { const m = new THREE.Mesh(geometry, new THREE.MeshStandardMaterial({ name: mat })); m.name = name; m.position.set(...at); parent.add(m); return m; };
  k.sound = (name) => k.log.filter((l) => l[0] === 'play' && l[1] === name).length; return k;
}
export const width = (geometry, axis) => { geometry.computeBoundingBox(); return geometry.boundingBox.max[axis] - geometry.boundingBox.min[axis]; };
