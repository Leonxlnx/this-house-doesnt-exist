// The mirror draws only the part of its picture in which the glass lies (mirrors.js, part and see). Does a point of the house land there on the same pixel on which the glass looks for it, does the
// camera come back from the walk through the rooms as it went, and is what the way through the rooms gets a real place in the room? node app/src/render/check/mirrorpart.mjs, under a second.
import * as THREE from 'three';
import { Mirrors } from '../mirrors.js';
import { Outside } from '../outside.js';

let bad = 0; const ok = (yes, text) => { if (!yes) bad++; console.log(yes ? 'ok   ' : 'WRONG', text); };
const gl = { COLOR_ATTACHMENT0: 1, NONE: 0, drawBuffers() {} }; let shots = [], target = null;
const renderer = { getContext: () => gl, setRenderTarget(t) { target = t; }, clear() {}, render(scene, cam) { shots.push({ vp: new THREE.Matrix4().multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse), port: target.viewport.clone(), cut: target.scissorTest, eye: new THREE.Vector3().setFromMatrixPosition(cam.matrixWorld), back: cam.matrixWorldInverse.clone().multiply(cam.matrixWorld) }); } };
const asked = []; const visibility = { visibleRooms: new Set(['a']), apply(cam) { cam.updateMatrixWorld(); asked.push({ cam, eye: new THREE.Vector3().setFromMatrixPosition(cam.matrixWorld), inverse: cam.matrixWorldInverse.clone(), fov: cam.fov }); } };
const sys = { params: new URLSearchParams(''), world: { visibility, crowd: { lens: { pixels: 900 } }, occlusion: { hides: () => true } }, settings: { minPixels: 1 }, canvas: { height: 900 }, scene: new THREE.Scene(), report: (w, e) => { throw e; } };
const mirrors = new Mirrors(renderer, sys, { hlMode: { value: 0 } }, {}, new Outside(sys)); mirrors.width = 1600; mirrors.height = 900; mirrors.scale = 0.6;
const glass = new THREE.Mesh(new THREE.CircleGeometry(0.5, 32), new THREE.MeshStandardMaterial()); glass.rotation.y = Math.PI / 2; glass.position.set(0, 1.5, -4); sys.scene.add(glass); glass.updateMatrixWorld(true); mirrors.add(glass, new THREE.Box3(new THREE.Vector3(0, 0, -8), new THREE.Vector3(6, 3, 0)));
const eye = new THREE.PerspectiveCamera(52, 16 / 9, 0.05, 200); sys.camera = eye; let worst = 0, small = 1, inside = 0, most = 0, home = 0;
for (const [x, y, z, lx, ly, lz] of [[3, 1.6, -3, 0, 1.5, -4], [5, 1.7, -7, 0, 1.2, -3], [1.2, 1.5, -4.6, 0, 1.5, -4], [0.4, 1.6, -4.1, 0, 1.5, -4.3], [4, 0.6, -1, 1, 1.5, -4.5], [2, 1.6, -5, 0, 2.2, -2.7]]) {
  eye.position.set(x, y, z); eye.lookAt(lx, ly, lz); eye.updateMatrixWorld(true); shots = []; asked.length = 0; mirrors.update(eye, { x: 0.3, y: -0.4 }); const s = shots[0], u = mirrors.list[0].uniforms; if (!s) continue; inside++;
  const flat = new THREE.Vector3(-x, y, z); if (s.eye.distanceTo(flat) > 1e-4) ok(false, `the picture is drawn from ${s.eye.toArray()}, not from the mirrored eye ${flat.toArray()}`);
  home = Math.max(home, asked[0].eye.distanceTo(new THREE.Vector3(0.04, 1.5, -4))); most = Math.max(most, ...s.back.elements.map((v, i) => Math.abs(v - (i % 5 ? 0 : 1)))); small = Math.min(small, mirrors.area);
  for (let i = 0; i < 400; i++) {      // points in front of the glass that are seen through it
    const a = Math.random() * 6.283, r = 0.5 * Math.sqrt(Math.random()), g = new THREE.Vector3(0, 1.5 + r * Math.sin(a), -4 + r * Math.cos(a)), d = g.clone().sub(flat).normalize(), p = g.clone().addScaledVector(d, Math.random() * 8 + 0.01);
    const t = new THREE.Vector4(g.x, g.y, g.z, 1).applyMatrix4(u.uTexM.value), at = [t.x / t.w * mirrors.target.width, t.y / t.w * mirrors.target.height]; if (t.w <= 0 || at[0] < 0 || at[1] < 0 || at[0] > mirrors.target.width || at[1] > mirrors.target.height) continue;
    const c = new THREE.Vector4(p.x, p.y, p.z, 1).applyMatrix4(s.vp), px = s.port.x + (c.x / c.w * 0.5 + 0.5) * s.port.z, py = s.port.y + (c.y / c.w * 0.5 + 0.5) * s.port.w;
    worst = Math.max(worst, Math.abs(px - at[0]), Math.abs(py - at[1])); if (Math.abs(c.x) > c.w * 1.01 || Math.abs(c.y) > c.w * 1.01 || c.z < -c.w) ok(false, `a point that the glass shows is outside of the part: ${[c.x / c.w, c.y / c.w, c.z / c.w].map((v) => v.toFixed(3))}`);
  }
}
ok(inside === 6 && worst < 0.7, `the glass finds every point where it was drawn: off by ${worst.toFixed(3)} pixels at most (the sub-pixel offset alone is up to 0.6)`);
ok(home < 1e-6, 'the way through the rooms begins 4 cm in front of the glass');
ok(most < 1e-4, 'the picture itself is drawn by a camera whose matrix and its inverse belong together');
ok(small < 0.05, `from across the room ${(small * 100).toFixed(1)} % of the picture are drawn`);
ok(sys.world.occlusion.hides() === true && sys.settings.minPixels === 1 && sys.world.crowd.lens.pixels === 900, 'all numbers of the world are given back');
console.log(bad ? `${bad} wrong` : 'all right'); process.exit(bad ? 1 : 0);
