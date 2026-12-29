// The lawn round the house as long as nobody has built the real ground. Without it one looks through every window at the ground that is painted
// into the sky photo: one flat colour, twice as bright as a lawn in the sun and six times as bright as one in the shade, which the picture shows as
// pure white. pack.mjs marks an outdoor room that holds real ground ("ground": true in the manifest), then nothing of this is made.
import * as THREE from 'three';
import { toThree } from '../core/axes.js';

export const LAWN = 'green_lawn';
const FAR = { x: [-120, 140], y: [-120, 130] };          // so far out that the edge lies one degree below the horizon
const STEPS = [-12, -11, -9, -7, -5, -3, -0.02, 5, 6, 7, 8, 9, 10, 11, 12, 13];      // where the lot changes its slope, along y

/** Height of the lot in metres, as the garden stands on it (ground() in blender/layout/ext_yard_parts/green.py). */
export function lotHeight(x, y) {
  if (y < 0) return -0.45 - 0.3 * Math.min(1, Math.max(0, (-y - 3) / 8));
  if (y < 13 && (x < 0 || x > 16)) { const t = Math.min(1, Math.max(0, (y - 5) / 8)); return -0.45 + 0.15 * t * t * (3 - 2 * t); }
  return -0.3;
}

/** One piece of lawn over x0..x1, y0..y1 (Blender metres), the texture runs on from piece to piece. */
function piece(name, [x0, x1], [y0, y1]) {
  const cut = (lo, hi, at) => [lo, ...at.filter((v) => v > lo + 1e-3 && v < hi - 1e-3), hi], X = cut(x0, x1, [-0.02, 0, 16, 16.02]), Y = cut(y0, y1, STEPS), pos = [], uv = [], index = [], v = new THREE.Vector3();
  for (const y of Y) for (const x of X) { toThree([x, y, lotHeight(x, y)], v); pos.push(v.x, v.y, v.z); uv.push(x, 1 - y); }            // glTF counts v downwards
  for (let j = 0; j + 1 < Y.length; j++) for (let i = 0; i + 1 < X.length; i++) { const a = j * X.length + i, b = a + X.length; index.push(a, a + 1, b + 1, a, b + 1, b); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(pos.map((_, i) => (i % 3 === 1 ? 1 : 0)), 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(index); const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ name: LAWN })); m.name = `stand_in_${name}`; m.userData.castShadow = false; return m;
}

/**
 * Lawn on all sides of the house, as plain meshes for the group of an outdoor room. house: spec/house.json. Several pieces, because the world lights
 * a thing by the place of its middle (records.js), and the middle of one large lawn would lie in the living room.
 */
export function standInLawn(house) {
  const span = (k, garage) => { const r = house.rooms.filter((q) => (q.level === 'garage') === garage).flatMap((q) => q[k]); return [Math.min(...r), Math.max(...r)]; };
  const [x0, x1] = span('x', false), [y0, y1] = span('y', false), [, g1] = span('x', true), [s0, s1] = span('y', true);
  return [piece('front', FAR.x, [FAR.y[0], y0]), piece('back', FAR.x, [y1, FAR.y[1]]), piece('west', [FAR.x[0], x0], [y0, y1]), piece('east', [g1, FAR.x[1]], [y0, y1]), piece('garage_front', [x1, g1], [y0, s0]), piece('garage_back', [x1, g1], [s1, y1])];
}
