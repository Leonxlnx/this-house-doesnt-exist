// render/shadows.js without a browser: rooms that have not come yet stand as boxes in the sun maps, and go when they come. node app/test/roombox.test.mjs
import * as THREE from 'three';
import { SunShadows } from '../src/render/shadows.js';
let ok = 0, bad = 0; const is = (what, a, b = true) => { if (JSON.stringify(a) === JSON.stringify(b)) ok++; else { bad++; console.log(`WRONG ${what}: ${JSON.stringify(a)}, wanted ${JSON.stringify(b)}`); } };
const room = (id, a, b, more) => [id, { id, aabb: new THREE.Box3(new THREE.Vector3(...a), new THREE.Vector3(...b)), loaded: false, ...more }];
function house(no = '') {
  const rooms = new Map([room('f1', [0, 0, 0], [4, 3, 4], { loaded: true }), room('f2', [0, 3, 0], [4, 6, 4]), room('f3', [0, 6, 0], [4, 9, 4]), room('out', [-50, -5, -50], [50, 12, 50], { exterior: true }), room('none', [0, 0, 0], [0, 0, 0])]); rooms.get('none')[1]; rooms.get('none').aabb.makeEmpty();
  const drawn = [], renderer = { target: null, setRenderTarget(t) { this.target = t; }, clear() { drawn.push({ map: this.target, names: [] }); }, render(scene) { drawn.at(-1).names.push(...scene.children.map((c) => c.name)); }, initRenderTarget() {}, copyTextureToTexture() {} };
  const mesh = new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshBasicMaterial()); mesh.name = 'table'; new THREE.Scene().add(mesh); mesh.updateMatrixWorld();
  const e = { mesh, caster: true, dyn: false, visible: true }, index = { entries: [e], dynamics: [], moved: [], changed: [], staticVersion: 1, dynamicVersion: 1, byMesh: new Map([[mesh, e]]), sphere: () => new THREE.Sphere(new THREE.Vector3(), 0.9) };
  const sys = { params: new URLSearchParams(no ? `no=${no}` : ''), world: { rooms } }, S = new SunShadows(renderer, sys, index); S.configure({ near: 64, nearSize: 18, far: 64, farSize: 60 }); S.setSun(new THREE.Vector3(-0.7, 0.6, 0.3)); const cam = new THREE.PerspectiveCamera(); cam.position.set(2, 1.6, 2); cam.updateMatrixWorld();
  return { rooms, drawn, S, step: (n = 1, dt = 0.1) => { for (let i = 0; i < n; i++) S.update(cam, true, dt); }, last: (v) => [...(drawn.findLast((d) => d.map === S[v].front.target)?.names ?? [])].sort() };
}
{
  const h = house(); h.step(5); is('both maps are there', [h.S.near.empty, h.S.far.empty], [false, false]);
  is('far map: the table and the two rooms that are missing', h.last('far'), ['roombox:f2', 'roombox:f3', 'table']); is('near map as well', h.last('near'), ['roombox:f2', 'roombox:f3', 'table']);
  const b = h.S.box.get('f2'), p = new THREE.Vector3(0.5, 0.5, 0.5).applyMatrix4(b.matrixWorld), q = new THREE.Vector3(-0.5, -0.5, -0.5).applyMatrix4(b.matrixWorld); is('the box fills the room', [p.toArray(), q.toArray()], [[4, 6, 4], [0, 3, 0]]);
  const n = h.S.count; h.step(60); is('nothing comes: no new map', h.S.count, n);
  h.rooms.get('f2').loaded = true; h.step(60); is('the room has come: its box is gone, the other stays', [h.last('near'), h.last('far')], [['roombox:f3', 'table'], ['roombox:f3', 'table']]); is('one new map each', h.S.count, n + 2);
  h.rooms.get('f3').loaded = true; h.step(60); is('all there: no box', [h.last('near'), h.last('far'), h.S.near.boxed.size], [['table'], ['table'], 0]); const m = h.S.count; h.step(100); is('and quiet', h.S.count, m);
}
{ const h = house('roombox'); h.step(60); is('?no=roombox: as before', [h.last('near'), h.last('far')], [['table'], ['table']]); }
{ const h = house(); h.S.sys.world = undefined; h.step(5); is('without a world', h.last('far'), ['table']); }
console.log(`${ok} ok, ${bad} wrong`); process.exit(bad ? 1 : 0);
