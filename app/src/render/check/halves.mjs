// post.js: how often the slow part is made and where it is laid in between; shadows.js: what stirs a map. No browser, no card, a second: node app/src/render/check/halves.mjs
import * as THREE from 'three';
import { Post } from '../post.js';
import { SunShadows } from '../shadows.js';
import { Quick } from '../quick.js';
import fsys from 'node:fs';
let bad = 0; const ok = (c, t) => { console.log(c ? 'ok  ' : 'BAD ', t); if (!c) bad++; };
const drawn = [], fs = { render: (m, t) => drawn.push(m.name) }, renderer = { setRenderTarget() {}, setClearColor() {}, clear() {}, copyTextureToTexture() {}, initRenderTarget() {}, render() {} };
const post = new Post(fs, renderer, null); post.resize(1920, 1080); const cam = new THREE.PerspectiveCamera(60, 16 / 9, 0.05, 200), vp = new THREE.Matrix4(), inverse = new THREE.Matrix4(), eye = { vp, inverse, z: 0, every: 2 };
const look = (yaw, x = 0) => { cam.position.set(x, 1.6, 0); cam.rotation.set(0, yaw, 0); cam.updateMatrixWorld(true); vp.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse); inverse.copy(vp).invert(); const e = cam.projectionMatrix.elements; eye.z = (e[10] * -4 + e[14]) / 4; };
const run = (n, every, step, x = 0) => { eye.every = every; const m0 = post.made; drawn.length = 0; for (let i = 0; i < n; i++) { look(yaw += step, xx += x); post.render(null, 1920, 1080, 1 / 60, false, i, eye); } return { made: post.made - m0, draws: drawn.length / n }; }; let yaw = 0, xx = 0;
let r = run(40, 2, 0.01); ok(r.made === 20, `turning: made ${r.made} of 40, ${r.draws.toFixed(1)} draws a picture`); r = run(40, 4, 0); ok(r.made === 10, `resting: made ${r.made} of 40, ${r.draws.toFixed(1)} draws`);
r = run(20, 2, 0.6); ok(r.made === 20, `spinning: made ${r.made} of 20`); r = run(20, 4, 0, 5); ok(r.made === 20, `jumping 5 m each picture: made ${r.made} of 20`); r = run(20, 2, 0.002, 0.02); ok(r.made === 10, `walking: ${r.made} of 20`);
// the shift: a point 4 m away, seen then and now
look(0.3, 1); const p = new THREE.Vector3(1.4, 1.2, -4).applyEuler(cam.rotation).add(cam.position); post.age = 1e9; post.render(null, 1920, 1080, 1 / 60, false, 0, eye); const then = p.clone().applyMatrix4(vp); look(0.32, 1.02); post.render(null, 1920, 1080, 1 / 60, false, 1, eye); const now = p.clone().applyMatrix4(vp), w = post.final.uniforms.uWarp.value, q = new THREE.Vector4(now.x, now.y, eye.z, 1).applyMatrix4(w);
ok(post.final.uniforms.uWarpZ.value < 1.5 && Math.hypot(q.x / q.w - then.x, q.y / q.w - then.y) < 0.01 && Math.hypot(now.x - then.x, now.y - then.y) > 0.01, `the last one lies where it belongs: off by ${(Math.hypot(q.x / q.w - then.x, q.y / q.w - then.y) * 960).toFixed(1)} of ${(Math.hypot(now.x - then.x, now.y - then.y) * 960).toFixed(1)} pixels`);
post.render(null, 1920, 1080, 0, true, 0, eye); ok(post.final.uniforms.uWarpZ.value === 2, 'a still has its own'); let m0 = post.made; for (let i = 0; i < 5; i++) post.render(null, 1920, 1080, 0, true, 0, null); ok(post.made - m0 === 5, 'every picture of a still');
// shadows
const mesh = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.2, 0.2), new THREE.MeshBasicMaterial()), scene = new THREE.Scene(); scene.add(mesh); mesh.castShadow = true; const e = { mesh, caster: true, dyn: true, proxy: null }, sph = new THREE.Sphere(), index = { entries: [e], dynamics: [e], moved: [], changed: [], staticVersion: 0, dynamicVersion: 0, sphere: (x) => sph.set(x.mesh.position, 0.17) };
const s = new SunShadows(renderer, { params: new URLSearchParams() }, index); s.configure({ near: 512, far: 512, nearSize: 17, farSize: 120 }); s.setSun(new THREE.Vector3(0.4, 0.8, 0.3).normalize()); cam.position.set(0, 1.6, 2); cam.rotation.set(0, 0, 0); cam.updateMatrixWorld(true); mesh.position.set(0, 1, 0);
const pics = (n, move) => { const c = s.count; for (let i = 0; i < n; i++) { move(i); mesh.updateMatrixWorld(true); index.moved = [e]; index.dynamicVersion++; s.update(cam, true, 1 / 60); } return s.count - c; };
pics(10, () => {}); let n = pics(120, (i) => mesh.position.set(0.0015 * Math.sin(i * 2.1), 1 + 0.0015 * Math.cos(i * 1.7), 0)); ok(n < 25, `trembles by 1.5 mm: ${n} maps in 120 pictures`); n = pics(120, (i) => mesh.position.set(0.0015 * Math.sin(i * 2.1), 1 + 0.0015 * Math.cos(i * 1.7), 0)); ok(n < 3, `and then: ${n} in 120`);
n = pics(60, (i) => mesh.position.set(i * 0.01, 1, 0)); ok(n >= 28 && n <= 32, `moves 1 cm a picture: ${n} maps in 60`); n = pics(3, () => mesh.position.set(1.2, 1.3, 0)); const l = e.laid; ok(Math.abs(l[12] - 1.2) < 1e-4 && n >= 1, `the last place is drawn: ${n}`);
// resting things: a new map only when it would show something else
{
  const box = new THREE.BoxGeometry(0.2, 0.2, 0.2), mat = new THREE.MeshBasicMaterial(), sc = new THREE.Scene(), S = new THREE.Sphere(), all = [];
  const thing = (x, z) => { const m = new THREE.Mesh(box, mat); m.position.set(x, 1, z); m.castShadow = true; m.updateMatrixWorld(true); sc.add(m); const en = { mesh: m, caster: true, dyn: false, proxy: null }; all.push(en); return en; };
  const T = Array.from({ length: 6 }, (_, i) => thing(i * 0.5, 0)), I = { entries: all, dynamics: [], moved: [], changed: [], staticVersion: 0, dynamicVersion: 0, sphere: (en) => (en.mesh.recs ? S.set(new THREE.Vector3(1, 1, 0), 3) : S.set(en.mesh.position, 0.17)) };
  const q = new SunShadows(renderer, { params: new URLSearchParams() }, I); q.configure({ near: 3072, far: 2048, nearSize: 17, farSize: 120 }); q.setSun(new THREE.Vector3(0.4, 0.8, 0.3).normalize());
  const run2 = (k) => { const c = q.count + q.added; for (let i = 0; i < k; i++) { q.update(cam, true, 1 / 30); I.moved = []; } return q.count + q.added - c; }, maps = (what, want, k = 120) => { const got = run2(k); ok(want ? got > 0 : got === 0, `${what}: ${got} maps`); };
  maps('at the start', true); let calm = q.same; for (let i = 0; i < 10; i++) { I.staticVersion++; run2(20); } ok(q.same > calm, `the number goes up ten times, nothing has changed: ${q.same - calm} times asked`); I.staticVersion++; maps('and then', false);
  // it moves by a millimetre and counts as moving, then as resting
  T[0].dyn = true; T[0].mesh.position.x += 0.001; T[0].mesh.updateMatrixWorld(true); I.moved = [T[0]]; I.staticVersion++; maps('one trembles', false); T[0].dyn = false; I.staticVersion++; maps('and comes to rest', false);
  // into a batch and out again
  const rec = (en) => ({ mesh: en.mesh, batched: true, center: en.mesh.position.clone(), radius: 0.17, card: { shut: false } }), b = new THREE.Mesh(box, mat); b.isBatchedMesh = true; b._matricesTexture = {}; b.castShadow = true; b.updateMatrixWorld(true); sc.add(b); b.recs = [rec(T[1]), rec(T[2]), null]; for (const r of b.recs) if (r) r.mesh.hsRec = { batched: true, center: r.center, radius: r.radius };
  all.push({ mesh: b, caster: true, dyn: false, proxy: null }); I.staticVersion++; maps('two of them are put into a batch', false); b.recs[0].card.shut = true; I.staticVersion++; maps('one is behind a shut door now', true); b.recs[0].card.shut = false; I.staticVersion++; maps('and is seen again', true);
  // it really goes
  T[3].dyn = true; for (let i = 0; i < 20; i++) { T[3].mesh.position.x += 0.02; T[3].mesh.updateMatrixWorld(true); I.moved = [T[3]]; if (i === 0) I.staticVersion++; q.update(cam, true, 1 / 30); } ok(!q.near.notes.at.has(T[3].mesh), 'one walks away: the map forgets it'); T[3].dyn = false; I.staticVersion++; maps('it lies down elsewhere', true);
  T[4].caster = false; I.staticVersion++; maps('one is gone', true); T[5].mesh.geometry = new THREE.BoxGeometry(0.1, 0.1, 0.1); I.staticVersion++; maps('one has another shape', true); I.staticVersion++; maps('nothing', false); q.flush(); maps('a still asks for new ones', true); cam.position.x += 6; cam.updateMatrixWorld(true); maps('one walks six metres', true);
  // it leaves while the map is being drawn, without any news about resting things
  I.staticVersion++; T[0].mesh.position.x += 1; T[0].mesh.updateMatrixWorld(true); T[0].dyn = true; I.moved = [T[0]]; maps('one that counts as moving leaves later', true); ok(!q.near.notes.at.has(T[0].mesh), 'and is not in the map any more');
}
// the depth first (quick.js): a batch is asked once for what it shows, and again by everybody who is not the picture itself
{
  let asked = 0; class B { onBeforeRender() { asked++; } } const o = new B(), scene = {}, camera = {}, me = { solids: true, stamp: 7, sys: { scene, camera } }; Quick.prototype.once.call(me, o); const ask = (who, s = scene, c = camera) => { asked = 0; who.onBeforeRender(null, s, c, null, null, null); return asked; };
  ok(ask(o) === 1, 'a batch that has not been laid is asked'); o.hlOnce = 7; ok(ask(o) === 0, 'one that has just been laid is not'); me.stamp = 8; ok(ask(o) === 1, 'in the next picture it is'); o.hlOnce = 8;
  ok(ask(o, scene, {}) === 1, 'by another camera too'); const p = Object.assign(new B(), o); ok(ask(p) === 1, 'and its stand-in'); me.solids = false; ok(ask(o) === 1, 'and by a pass that is not the main one');
  // many single things: the larger ones only, and all of them again when there are few
  const mesh1 = (i) => { const m = new THREE.Mesh(new THREE.BufferGeometry(), new THREE.MeshBasicMaterial()); m.material.hsCard = { solid: true, special: 0, far: false }; m.hsRec = { radius: 0.1 + i * 0.01, center: new THREE.Vector3(0, 0, -5) }; return { object: m, material: m.material, geometry: m.geometry, group: null }; };
  let list = Array.from({ length: 200 }, (_, i) => mesh1(i)), draws = 0; const c = new THREE.PerspectiveCamera(), lay = Object.assign(Object.create(Quick.prototype), { renderer: { renderLists: { get: () => ({ opaque: list }) } }, sys: {}, keep: 1, depths: [{}, {}, {}, {}], small: 0.07, calm: 0, stamp: 0 }), go = (k) => { for (let i = 0; i < k; i++) { draws = 0; lay.lay(() => draws++, c, scene); } return draws; };
  const first = go(1), later = go(60); ok(first > 150 && later <= 60 && later >= 40, `depth first with 200 single things: ${first} draws, a second later ${later}`); list = [...list.slice(160)]; ok(go(160) === 40, 'few things: all of them again');
  const many2 = (i, big) => { const t = mesh1(0); delete t.object.hsRec; Object.assign(t.object, { isBatchedMesh: true, recs: big ? [{ radius: 3 }, null] : [{ radius: 0.05 + (i % 40) * 0.005 }], onBeforeRender() {} }); return t; }, wall = mesh1(400); list = [...Array.from({ length: 100 }, (_, i) => many2(i, i > 94)), wall]; wall.object.hsRec.radius = 6; let walls = 0; go(60); lay.lay((a, b, g, m, o) => { if (o === wall.object || o.recs?.[0].radius === 3) walls++; }, c, scene);
  ok(go(1) <= 60 && walls === 6, `100 batches: ${go(1)} draws, walls among them: ${walls} of 6`); let over = 0; for (let i = 0; i < 400; i++) if (go(1) > 60) over++; ok(over < 20, `and in 400 pictures ${over} with too many`);
  // index.js once gave the switch of it the name of the promise that world/warmup.js waits for, and the start waited for nothing
  ok(!/quick\.first\s*=/.test(fsys.readFileSync(new URL('../index.js', import.meta.url), 'utf8')), 'nobody writes over the promise of the short shaders');
}
process.exitCode = bad ? 1 : 0;
