// The list of everything drawable (render/sceneindex.js) against the truth, a walk of the whole tree: after things were added, taken out, hidden, moved and got another material. Then its cost at rest.
// node app/test/page_work.index.test.mjs [other copy of sceneindex.js, with imports that work from there]
import path from 'node:path'; import { registerHooks } from 'node:module'; import { pathToFileURL } from 'node:url';
registerHooks({ resolve(spec, ctx, next) { const r = next(spec, ctx); return /\.json$/.test(r.url) ? { ...r, importAttributes: { type: 'json' } } : r; } }); const THREE = await import('three');
const file = process.argv[2] ? path.resolve(process.argv[2]) : new URL('../src/render/sceneindex.js', import.meta.url), { SceneIndex } = await import(file instanceof URL ? file.href : pathToFileURL(file).href);
let bad = 0; const ok = (name, yes, more = '') => { console.log(`${yes ? 'ok ' : 'NOT ok'}  ${name}${yes ? '' : `  [${more}]`}`); if (!yes) bad++; };
let seed = 7; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647), any = (l) => l[Math.floor(rnd() * l.length)];
const scene = new THREE.Scene(), sys = { scene, renderer: null }, patched = new Set(), index = new SceneIndex(sys, (m) => patched.add(m)); index.quick = { number: () => 1 };
const geo = new THREE.BoxGeometry(0.1, 0.1, 0.1), mats = Array.from({ length: 300 }, (_, i) => new THREE.MeshStandardMaterial({ transparent: i % 10 === 0, color: i })), rooms = [], things = [];
const thing = () => { const g = new THREE.Group(); for (let k = 0; k < 3; k++) { const m = new THREE.Mesh(geo, any(mats)); m.castShadow = k !== 1; m.hsTick = 1; const h = new THREE.Group(); h.add(m); (k ? g.children[0] : g).add(h); } g.position.set(rnd() * 20, 0, rnd() * 20); return g; };
for (let r = 0; r < 20; r++) { const room = new THREE.Group(); scene.add(room); rooms.push(room); for (let i = 0; i < 140; i++) { const t = thing(); room.add(t); things.push(t); } room.add(new THREE.PointLight()); }
const truth = () => { const all = new Map(), lights = []; const go = (o, v) => { v = v && o.visible; if (o.isLight && v) lights.push(o); if (o.isMesh) all.set(o, { v, caster: v && o.castShadow && !o.material.transparent, m: o.material }); for (const c of o.children) go(c, v); }; go(scene, true); return { all, lights }; };
const same = () => {
  const t = truth(), i = index; if (i.entries.length !== t.all.size) return `${i.entries.length} entries, ${t.all.size} meshes`; if (i.byMesh.size !== t.all.size) return 'byMesh';
  let glass = 0; for (const e of i.entries) { const x = t.all.get(e.mesh); if (!x) return 'a mesh that is gone'; if (e.visible !== x.v) return 'visible'; if (e.caster !== x.caster) return 'caster'; if (e.material !== x.m) return 'material'; if (i.byMesh.get(e.mesh) !== e) return 'entry'; if (e.transparent) glass++; }
  if (new Set(i.entries).size !== i.entries.length) return 'twice in the list'; if (i.glass.length !== glass || i.glass.some((e) => !e.transparent)) return `glass ${i.glass.length} of ${glass}`; for (const e of i.glass) if (!i.transparent.has(e.material)) return 'transparent materials';
  if (i.lights.length !== t.lights.length || t.lights.some((l) => !i.lights.includes(l))) return `lights ${i.lights.length} of ${t.lights.length}`; for (const e of i.entries) if (!patched.has(e.material)) return 'not patched';
  const d = i.dynamics; if (new Set(d).size !== d.length || d.some((e) => i.byMesh.get(e.mesh) !== e)) return 'dynamics'; return '';
};
const pictures = (n) => { for (let i = 0; i < n; i++) index.update(); };
scene.updateMatrixWorld(); pictures(1); ok('the first picture knows everything', !same(), same());
const v0 = index.staticVersion; pictures(400); ok('nothing happens: nothing changes', !same() && index.staticVersion === v0 && index.moved.length === 0, `${same()} ${index.staticVersion - v0}`);
{ const t = thing(), l = new THREE.PointLight(); rooms[3].add(t, l); t.updateMatrixWorld(true); pictures(1); ok('added: known in the same picture', !same(), same()); rooms[4].add(t); t.updateMatrixWorld(true); pictures(1); ok('hung somewhere else', !same(), same()); t.removeFromParent(); l.removeFromParent(); pictures(130); ok('taken out: gone', !same(), same()); }
{ const m = things[50].children[0].children[0]; const { stirred } = await import('../src/world/pose.js'); m.position.x += 0.1; m.updateMatrixWorld(); m.hsTick++; stirred.add(m); const d = index.dynamicVersion; pictures(1); ok('moved: noticed in the same picture', index.moved.length === 1 && index.moved[0].mesh === m && index.dynamicVersion > d, index.moved.length); pictures(100); ok('at rest again after a second', index.dynamics.length === 0, index.dynamics.length); }
let wrong = ''; for (let round = 0; round < 60 && !wrong; round++) {
  for (let i = 0; i < 12; i++) { const k = rnd(), t = any(things); if (k < 0.2) t.visible = !t.visible; else if (k < 0.4) { if (t.parent) t.removeFromParent(); else any(rooms).add(t); } else if (k < 0.55) any(rooms).add(t); else if (k < 0.7) { const m = t.children[0].children[0]; m.material = any(mats); } else if (k < 0.8) any(rooms).visible = rnd() < 0.7; else if (k < 0.9) { const m = t.children[0].children[0]; m.visible = !m.visible; } else { const n = thing(); any(rooms).add(n); things.push(n); } pictures(Math.floor(rnd() * 9)); }
  scene.updateMatrixWorld(); pictures(250); wrong = same();
}
ok('720 times something was changed: the list is right within two rounds', !wrong, wrong);
let n = 0; scene.traverse(() => n++); const cost = (f) => { let best = 1e9; for (let k = 0; k < 12; k++) { const t = performance.now(); for (let i = 0; i < 120; i++) { f?.(); index.update(); } best = Math.min(best, (performance.now() - t) / 120); } return (best * 1000).toFixed(0); };
const rest = cost(), bird = new THREE.Mesh(geo, mats[1]), sky = new THREE.Group(); scene.add(sky); console.log(`${n} nodes at rest: ${rest} us per picture; something is added and taken out in every picture: ${cost(() => { sky.add(bird); bird.removeFromParent(); sky.add(bird); })} us; something blinks: ${cost(() => { bird.visible = !bird.visible; })} us (best of 12 rounds of 120)`);
index.dispose(); console.log(bad ? `${bad} NOT ok` : 'all ok'); process.exit(bad ? 1 : 0);
