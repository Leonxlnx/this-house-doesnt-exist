// Two small things that can be wrong without any shader being wrong: the way back from the mirrored picture into the house (mirrors.js), and which
// rooms the first picture waits for (waiting.js). No browser, no picture, under a second:  node app/src/render/check/logic.mjs
import * as THREE from 'three';
import { Mirrors } from '../mirrors.js';
import { Outside } from '../outside.js';
import { Waiting } from '../waiting.js';

let bad = 0; const ok = (is, text) => { if (!is) bad++; console.log(is ? 'ok   ' : 'BAD  ', text); };
const none = () => {}, gl = { COLOR_ATTACHMENT0: 36064, NONE: 0, drawBuffers: none }, renderer = { setRenderTarget: none, clear: none, render: none, getContext: () => gl };

// ---------------------------------------------------------------- mirror: a pane at x = 0 that looks to +x, the eye in the room, a thing behind the eye
{
  const sys = { params: new URLSearchParams(''), world: {}, scene: new THREE.Scene(), camera: null }, shared = { hlMode: { value: 0 } }, mirrors = new Mirrors(renderer, sys, shared, {}, new Outside(sys));
  mirrors.width = 1600; mirrors.height = 900;
  const pane = (z, room) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(0.8, 1.2), new THREE.MeshStandardMaterial()); m.rotation.y = Math.PI / 2; m.position.set(0, 1.5, z); mirrors.add(m, room); return m; };
  const V = (...a) => new THREE.Vector3(...a), here = new THREE.Box3(V(0, 0, -5), V(20, 2.7, 2)), next = new THREE.Box3(V(0, 0, 2), V(20, 2.7, 5)); pane(0, here); pane(1, here); pane(3, next);
  const p0 = mirrors.list[0].uniforms.uPlane.value; ok(p0.x > 0.999 && Math.abs(p0.w) < 1e-6, 'a new mirror knows its plane before anybody has looked into it');
  const eye = new THREE.PerspectiveCamera(55, 16 / 9, 0.05, 200); eye.position.set(1.9, 1.62, 0.7); eye.lookAt(0, 1.5, 0.1); eye.updateMatrixWorld(true);
  mirrors.update(eye, { x: 0.3, y: -0.2 });
  const m = mirrors.owner, u = m.uniforms, cam = mirrors.camera, w = mirrors.target.width; let far = 0, off = 0;
  for (const P of [[2.4, 0.9, -0.5], [6, 2.2, -1.4], [18, 0.4, -4]]) {
    const at = new THREE.Vector3(...P), ndc = at.clone().applyMatrix4(cam.matrixWorldInverse).applyMatrix4(cam.projectionMatrix), d = ndc.z * 0.5 + 0.5;
    const b = new THREE.Vector4(ndc.x, ndc.y, Math.fround(d) * 2 - 1, 1).applyMatrix4(u.uBack.value); far = Math.max(far, new THREE.Vector3(b.x / b.w, b.y / b.w, b.z / b.w).distanceTo(at) / Math.max(at.length(), 1)); if (!(d > 0 && d < 1)) far = 1;
    const seen = new THREE.Vector3(-at.x, at.y, at.z).sub(eye.position), hit = eye.position.clone().addScaledVector(seen, -eye.position.x / seen.x), t = new THREE.Vector4(hit.x, hit.y, hit.z, 1).applyMatrix4(u.uTexM.value);
    off = Math.max(off, Math.abs(t.x / t.w - (ndc.x * 0.5 + 0.5)) * w, Math.abs(t.y / t.w - (ndc.y * 0.5 + 0.5)) * mirrors.target.height);
  }
  ok(far < 0.002, `from the depth of the mirrored picture back to the place in the house: off by ${(far * 100).toFixed(4)} % of the distance`);
  ok(off < 0.7, `a thing is found in the mirrored picture where the glass shows it: off by ${off.toFixed(2)} pixels (the sub-pixel offset alone is up to 0.6)`);
  const [a, b, c] = mirrors.list.map((x) => x.uniforms); ok(a.uOn.value === 1 && b.uOn.value === 1 && b.uDepth.value === mirrors.target.depthTexture && c.uOn.value === 0 && c.uTex.value === null, 'two mirrors of one room share the picture, the one next door does not');
  mirrors.resize(800, 450); ok(mirrors.list.every((x) => !x.uniforms.uTex.value && !x.uniforms.uDepth.value && !x.uniforms.uOn.value), 'nothing reads the picture after a change of size');
  const plain = new Mirrors(renderer, { ...sys, params: new URLSearchParams('no=mirrorout') }, shared, {}, new Outside(sys)), q = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshStandardMaterial()); plain.add(q); plain.resize(300, 200); q.position.z = -2; q.updateMatrixWorld(true); eye.position.set(0, 0, 0); eye.rotation.set(0, 0, 0); eye.updateMatrixWorld(true);
  ok(plain.update(eye, { x: 0, y: 0 }) && !plain.target.depthTexture && !q.material.defines.MIRROR_OUT, "?no=mirrorout: a mirror without the second texture");
}

// ---------------------------------------------------------------- waiting: foyer with a shut door to the garage, an open one to the hall, behind it a shut one to the bath and a way into the kitchen
{
  const joint = (parent, amount) => { const node = new THREE.Object3D(); parent.add(node); return { node, hs: { joint: 'hinge' }, amount, gap: amount }; };
  const doors = { d_garage: ['foyer', 0], d_study: ['foyer', 0.4], d_bath: ['hall', 0], d_pantry: ['kitchen', 0] }, node = {}, joints = new Map();
  const gate = (a, b, door) => ({ a, b, door, solid: !!door, closed: false }), portals = [gate('foyer', 'garage', 'd_garage'), gate('foyer', 'study', 'd_study'), gate('foyer', 'hall'), gate('hall', 'bath', 'd_bath'), gate('hall', 'kitchen'), gate('kitchen', 'pantry', 'd_pantry'), gate('garage', 'shed', 'd_never')];
  const rooms = new Map(['foyer', 'garage', 'study', 'hall', 'bath', 'kitchen', 'pantry', 'shed'].map((id) => [id, { id, loaded: false }])), asked = [];
  const come = (id) => { rooms.get(id).loaded = true; for (const [d, [room, amount]] of Object.entries(doors)) if (room === id) { node[d] = new THREE.Object3D(); const j = joint(node[d], amount); joints.set(j.node, j); } };
  const vis = { rects: new Map(), apply() { vis.rects.clear(); const go = (id) => { if (vis.rects.has(id)) return; vis.rects.set(id, [-1, -1, 1, 1]); for (const p of portals) if (!p.closed && (p.a === id || p.b === id)) go(p.a === id ? p.b : p.a); }; go('foyer'); } };
  const world = { rooms, visibility: vis, records: { joints }, plan: { rooms, portals }, spawnPoint: { yaw: 0 }, find: (id) => node[id] ?? null, async loadRoom(id) { asked.push(id); await 0; come(id); }, async loadStart() { come('foyer'); } };
  const w = new Waiting({ params: new URLSearchParams(''), world, camera: new THREE.PerspectiveCamera(), settings: {} }, renderer); await world.loadStart();
  ok(asked.slice().sort().join() === 'hall,kitchen,study', `waits for the rooms that can be seen, not for those behind shut doors: ${asked.join(', ')}`);
  ok(portals.every((p) => !p.closed), 'all doors are given back to the world as they were');
  vis.apply(); w.missing.length = 0; ok(w.absent('garage') && !w.absent('hall'), 'the garage may come later');
}
console.log(bad ? `${bad} WRONG` : 'all right'); process.exitCode = bad ? 1 : 0;
