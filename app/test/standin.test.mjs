// The stand-in lawn: node app/test/standin.test.mjs. Faces look up, nothing reaches into the house, every piece is lit as an outdoor thing.
import fs from 'node:fs'; import path from 'node:path'; import * as THREE from 'three';
import { housePlan } from '../src/world/plan.js'; import { standInLawn, lotHeight } from '../src/world/standin.js'; import { toThree } from '../src/core/axes.js';
const H = JSON.parse(fs.readFileSync(path.resolve(import.meta.dirname, '../../spec/house.json'), 'utf8')), plan = housePlan(H), parts = standInLawn(H), a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(); let bad = 0, area = 0;
const ok = (name, v, info = '') => { if (!v) bad++; if (!v || process.argv.includes('--list')) console.log(v ? 'ok  ' : 'FAIL', name, info); };
const inHouse = (x, y) => H.rooms.some((r) => x > r.x[0] + 0.01 && x < r.x[1] - 0.01 && y > r.y[0] + 0.01 && y < r.y[1] - 0.01);
for (const m of parts) {
  const P = m.geometry.attributes.position, I = m.geometry.index; let up = true, out = true; m.geometry.computeBoundingSphere();
  for (let i = 0; i < I.count; i += 3) { a.fromBufferAttribute(P, I.getX(i)); b.fromBufferAttribute(P, I.getX(i + 1)); c.fromBufferAttribute(P, I.getX(i + 2)); const x = (a.x + b.x + c.x) / 3, y = -(a.z + b.z + c.z) / 3; b.sub(a).cross(c.sub(a)); if (b.y <= 0) up = false; area += b.y / 2; if (inHouse(x, y)) out = false; }
  ok(`${m.name} looks up`, up); ok(`${m.name} stays out of the house`, out); ok(`${m.name} is lit as outdoors`, plan.roomAt(m.geometry.boundingSphere.center, 0.35) === null, plan.roomAt(m.geometry.boundingSphere.center, 0.35));
}
ok('covers everything but the house (seen from above)', Math.abs(area - (260 * 250 - 16 * 11.8 - 7 * 7.2)) < 2, area.toFixed(1));
const ray = new THREE.Raycaster(); for (const [x, y] of [[7.7, 14], [-5, 6], [30, 5], [19, 0.5], [19, 10], [5.8, -7], [12.9, 40], [-60, -60]]) { ray.set(toThree([x, y, 5]), new THREE.Vector3(0, -1, 0)); const h = ray.intersectObjects(parts)[0]; ok(`height at ${x}, ${y}`, h && Math.abs(h.point.y - lotHeight(x, y)) < 0.03, h?.point.y.toFixed(3) + ' / ' + lotHeight(x, y).toFixed(3)); }
console.log(bad ? `${bad} FAILED` : 'all ok'); process.exit(bad ? 1 : 0);
