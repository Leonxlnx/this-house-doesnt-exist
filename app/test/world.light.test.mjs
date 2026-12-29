// Light of outside doors and of things at the outside walls, shut doors, without a picture. node app/test/world.light.test.mjs
import fs from 'node:fs'; import path from 'node:path'; import * as THREE from 'three';
import { housePlan, OUTSIDE } from '../src/world/plan.js'; import { createLights, ProbeVolume } from '../src/world/light.js'; import { createRecords } from '../src/world/records.js'; import { createVisibility } from '../src/world/visibility.js'; import { toThree } from '../src/core/axes.js';

const root = path.resolve(import.meta.dirname, '../..'), plan = housePlan(JSON.parse(fs.readFileSync(path.join(root, 'spec/house.json'), 'utf8'))); let bad = 0;
const ok = (name, yes, more = '') => { if (!yes) bad++; console.log(yes ? 'ok  ' : 'FAIL', name, more); }, near = (a, b, e = 1e-3) => Math.abs(a - b) <= e;

// ------------------------------------------------------------------ where is outdoors?
const spot = (p) => { const v = toThree(p), r = plan.roomAt(v); if (r) return r; const m = plan.roomAt(v, 0.35); return m && !plan.beside(v) ? m : OUTSIDE; };
ok('porch, a hand from the wall', spot([4.4, -0.13, 1.2]) === OUTSIDE); ok('door leaf, outer face', spot([5.8, -0.03, 1.2]) === OUTSIDE); ok('picture on the inside of the same wall', spot([6.9, 0.12, 1.5]) === 'f1_foyer', spot([6.9, 0.12, 1.5]));
ok('in front of the garage door', spot([19, -0.2, 0.5]) === OUTSIDE); ok('garage, just under the ceiling', spot([19, 3, 2.72]) === 'garage', spot([19, 3, 2.72])); ok('between two rooms, inside the wall', spot([3.0, 5.9, 1.2]) !== OUTSIDE, spot([3.0, 5.9, 1.2]));

// ------------------------------------------------------------------ the two sides of a door
const materials = { emitters: new Set(), setSky(a) { this.last = a; }, addPatch() {}, forget() {}, has: () => true, typeOf: (n) => (/glass/.test(n) ? 'glass' : 'standard'), def: () => ({}), get: (name, o) => ({ name, userData: { hs: { ...o, name }, u: { uHsMix: { value: 0 } } }, o }), unique: (m) => ({ ...m, userData: { hs: m.userData.hs, u: { uHsMix: { value: 0 } } } }), drop() {} };
const sys = { state: new Map(), events: { on() {}, emit() {} }, settings: { smallLights: 0, smallSpots: 0, portalDepth: 4, minPixels: 0 }, canvas: { height: 900 }, scene: new THREE.Scene(), camera: new THREE.PerspectiveCamera(), timeOfDay: 'afternoon', report: (w, e) => { throw e; } }; sys.state.has = () => false;
const lights = createLights(sys, materials), flat = (v) => new ProbeVolume({ axes: 'three', kind: 'irradiance', origin: [0, 0, 0], step: 1, count: [1, 1, 1], sh: [v / 0.282095, v / 0.282095, v / 0.282095, ...new Array(24).fill(0)] });
lights.addRoom('f1_foyer', { lm: { sky: new THREE.Texture(), groups: [] }, volume: flat(0.01) }); const sky = new Array(27).fill(0); sky[0] = sky[1] = sky[2] = 1; sky[3] = 0.4; materials.setSky(sky);
ok('open air follows the sky', near(lights.open.volume.sample(new THREE.Vector3(), new THREE.Vector3(0, 1, 0)).r, 1.4, 2e-3) && lights.openAir(toThree([5.8, -3, 1])) === lights.open);
const front = plan.portals.find((p) => p.id === 'door_front'), smooth = (x) => { x = Math.min(Math.max((x + 1) / 2, 0), 1); return x * x * (3 - 2 * x); };
const share = (c, p, n) => { const pl = c.probes.uShPlane.value; return smooth(pl.x * (p.x + n.x * 0.14) + pl.y * (p.y + n.y * 0.14) + pl.z * (p.z + n.z * 0.14) + pl.w); }, g = lights.gate(front, -0.023, 0.05);
ok('front door: normal points to the street', front.b === OUTSIDE && near(front.normal.z, 1)); ok('outer face takes all of the open air', share(g, toThree([5.5, -0.02, 1]), toThree([0, -1, 0])) === 1); ok('inner face takes none', share(g, toThree([5.5, 0.03, 1]), toThree([0, 1, 0])) === 0); ok('wide open, 45 degrees: none', share(g, toThree([5.2, 0.35, 1]), toThree([-0.7, -0.7, 0])) === 0);
ok('gate goes with its room', (lights.removeRoom('f1_foyer'), lights.gate(front, -0.023, 0.05) === null));

// ------------------------------------------------------------------ a shut door is drawn, its room is not
const V = createVisibility(sys), batches = { batches: new Set(), leave() {}, settle() {}, forget() {} }, occlusion = { hides: () => false, wake() {} }, R = createRecords(sys, { materials, lights, batches, occlusion, visibility: V, plan: () => plan, hsOf: (n) => n.userData.hs ?? {} }); sys.world = { visibility: V };
const box = (w, h, d, name) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), new THREE.MeshStandardMaterial()); m.name = name; return m; };
const kid = new THREE.Group(); kid.userData.room = 'f2_kid'; const door = new THREE.Group(); door.userData.id = 'door_kid'; kid.add(door);
const p = plan.portals.find((q) => q.id === 'door_kid'), leaf = new THREE.Group(); leaf.position.copy(p.points[0]).setY(3.4); leaf.userData.hs = { joint: 'hinge', axis: 'z', min: -93, max: 15 }; leaf.rotation.y = THREE.MathUtils.degToRad(93); const panel = box(0.76, 2.0, 0.035, 'leaf'); panel.position.set(0.38, 1.0, 0); leaf.add(panel); door.add(leaf);
const bed = box(1, 0.5, 2, 'bed'); bed.position.copy(toThree([10, 9.5, 3.8])); kid.add(bed); sys.scene.add(kid); sys.scene.updateMatrixWorld(true); R.add(kid, { id: 'f2_kid', level: 'f2' }); V.link({ plan, records: R, batches, occlusion });
const j = R.joints.get(leaf); ok('a door built open knows how far it is from shut', near(j.gap, THREE.MathUtils.degToRad(93), 1e-4), j.gap.toFixed(4));
const cam = new THREE.PerspectiveCamera(60, 1.5, 0.05, 100), from = toThree([9.4, 6.0, 4.9]); cam.position.copy(from); cam.lookAt(toThree([9.4, 8, 4.6])); cam.updateMatrixWorld(true);
const look = () => { sys.scene.updateMatrixWorld(); R.update(); p.closed = j.gap < 0.006; p.home = 'f2_kid'; p.body = [panel.hsRec]; V.apply(cam); return [V.cameraRoom, V.visibleRooms.has('f2_kid'), panel.hsRec.culled, bed.hsRec.culled].join(); };
ok('standing open: the room is in view', look().startsWith('f2_hall,true,false'), look()); leaf.rotation.y = 0; ok('shut: the leaf is drawn, the bed behind it is not', look() === 'f2_hall,false,false,true', look()); ok('shut means a gap of nothing', j.gap < 1e-4, j.gap.toExponential(1));
console.log(bad ? `${bad} FAILED` : 'all ok'); process.exit(bad ? 1 : 0);
