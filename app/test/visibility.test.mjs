// Which rooms does the walk through the doorways reach? node app/test/visibility.test.mjs [--list]
// The upper stairs belong to the hall on the second floor but hang in the foyer: they have to be drawn from wherever one sees them.
import fs from 'node:fs'; import path from 'node:path'; import * as THREE from 'three';
import { housePlan } from '../src/world/plan.js'; import { createVisibility } from '../src/world/visibility.js'; import { toThree } from '../src/core/axes.js';

const root = path.resolve(import.meta.dirname, '../..'), json = (f) => JSON.parse(fs.readFileSync(path.join(root, f), 'utf8')), plan = housePlan(json('spec/house.json')); let bad = 0;
const V = createVisibility({ settings: { portalDepth: 4, minPixels: 1 }, canvas: { height: 900 } });
V.link({ plan, records: { byRoom: new Map([...plan.rooms.keys()].map((k) => [k, []])), all: () => [] }, batches: { batches: [] } });

/** Looks from pos to target (Blender metres) and compares the rooms in view with what must and must not be there. */
function look(name, pos, target, { must = [], not = [], fov = 53.1 } = {}) {
  const c = new THREE.PerspectiveCamera(fov, 1.5, 0.05, 200); c.position.copy(toThree(pos)); c.lookAt(toThree(target)); c.updateMatrixWorld(true); V.apply(c);
  const seen = [...V.visibleRooms], miss = must.filter((r) => !seen.includes(r)), extra = not.filter((r) => seen.includes(r)), ok = !miss.length && !extra.length; if (!ok) bad++;
  if (!ok || process.argv.includes('--list')) console.log(ok ? 'ok  ' : 'FAIL', name.padEnd(34), 'in', V.cameraRoom, '->', seen.join(' '), miss.length ? `| missing ${miss}` : '', extra.length ? `| not in view ${extra}` : '');
}

const UP = ['f1_foyer', 'f2_hall'], shots = json('cook/shots.json'), shot = (id, want) => { const s = shots.find((q) => q.id === id); look(`${id} ${s.name}`.slice(0, 34), s.pos, s.target, { fov: s.fovVertical, ...want }); };
shot('S05', { must: ['f1_kitchen', 'f1_dining'], not: ['f2_hall', 'f1_living'] }); shot('S06', { must: ['f1_kitchen'], not: ['f2_hall'] }); shot('S07', { must: ['f1_kitchen'] });
shot('S08', { must: ['f1_kitchen', 'f1_dining', 'f1_living'], not: ['f2_hall'] }); shot('S09', { must: ['f1_living'], not: ['f2_hall'] }); shot('S10', { must: ['f1_living'], not: ['f2_hall'] });
shot('S11', { must: [...UP, 'f1_study', 'f1_dining'] }); shot('S15', { must: UP });
// the opening between foyer and great room is wider than the dining room: its left metre leads straight into the kitchen
look('foyer, left part of the wide opening', [5.0, 4.3, 1.6], [2.5, 9, 1.3], { must: ['f1_foyer', 'f1_kitchen'] });
look('foyer, straight into the kitchen', [5.1, 2.0, 1.6], [5.0, 9, 1.4], { must: ['f1_foyer', 'f1_kitchen', 'f1_dining'], fov: 30 });
look('kitchen, back into the foyer', [4.6, 8.5, 1.6], [5.3, 3, 1.4], { must: ['f1_kitchen', 'f1_foyer'], fov: 30 });
look('front door, up the stairs', [5.8, 1.2, 1.6], [9, 2.6, 3.6], { must: [...UP, 'f3_loft'] });
look('foyer, landing 2 from below', [5.8, 3.8, 1.6], [8.2, 1.4, 4.4], { must: UP });
look('landing 1, south wall', [8.3, 1.4, 3.1], [8.2, 0.2, 3.9], { must: UP });
look('on the second flight, upwards', [7.6, 3.0, 5.2], [7.6, 0.5, 5.2], { must: UP });
look('foyer, down at the rug', [5.8, 1.2, 1.6], [5.8, 3.0, 0], { must: ['f1_foyer'], not: ['f2_hall', 'f3_loft'] });
look('study, away from the door', [4.2, 4.3, 1.55], [1, 0.9, 1], { must: ['f1_study'], not: ['f2_hall'] });
look('front walk, at the door', [5.8, -5, 1.2], [5.8, 0, 1.6], { must: ['f1_foyer'] });
console.log(bad ? `${bad} FAILED` : 'all ok'); process.exit(bad ? 1 : 0);
