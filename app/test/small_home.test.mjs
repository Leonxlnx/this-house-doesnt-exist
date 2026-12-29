// Behaviours of the small household things. node app/test/small_home.test.mjs
import * as THREE from 'three'; import led from '../src/behaviors/led_clock.js'; import full from '../src/behaviors/half_full.js';
let bad = 0; const ok = (c, m) => { console.log(`${c ? 'ok  ' : 'FAIL'} ${m}`); if (!c) bad++; }, hs = (n) => n.userData.hs ?? {};
{ // digital clock: 28 segments and two dots as six- and four-cornered plates, U = cell
  const pos = [], uv = [], idx = []; const plate = (cell, x, y, on, n) => { const b = pos.length / 3; for (let i = 0; i < n; i++) { const a = i / n * 6.283; pos.push(x + 0.003 * Math.cos(a), y + 0.003 * Math.sin(a), (on ? 0.03 : 0.026) - y * 0.15); uv.push((cell + 0.5) / 40, 0.5); } for (let i = 1; i < n - 1; i++) idx.push(b, b + i, b + i + 1); };
  for (let d = 0; d < 4; d++) for (let s = 0; s < 7; s++) plate(d * 8 + s, d * 0.02, s * 0.004, s % 2, 6); plate(32, 0.03, -0.005, 1, 4); plate(32, 0.03, 0.005, 1, 4);
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx);
  const root = new THREE.Object3D(), fig = new THREE.Object3D(), mesh = new THREE.Mesh(g); fig.userData.hs = { part: 'figures' }; root.add(fig); fig.add(mesh); const b = Object.create(led); b.node = root; b.setup(root, {}, { hs }); let t = [22, 5]; b.now = () => ({ getHours: () => t[0], getMinutes: () => t[1] });
  const lit = () => { const p = mesh.geometry.attributes.position; let s = ''; for (let d = 0; d < 4; d++) { let w = ''; for (let q = 0; q < 7; q++) { const o = (d * 7 + q) * 6; if (Math.hypot(p.getX(o) - p.getX(o + 3), p.getY(o) - p.getY(o + 3)) > 0.001) w += 'abcdefg'[q]; } s += w + '|'; } return s; };
  b.update(0.1); ok(lit() === 'bc|abcdef|abcdef|acdfg|', `22:05 shows as 10:05 (${lit()})`); t = [0, 41]; b.wait = 0; b.update(0.1); ok(lit() === 'bc|abdeg|bcfg|bc|', `00:41 shows as 12:41 (${lit()})`); t = [7, 58]; b.wait = 0; b.update(0.1); ok(lit().startsWith('|abc|'), `7:58 without a leading zero (${lit()})`);
  const p = mesh.geometry.attributes.position; let off = 0; for (let i = 0; i < p.count; i++) if (p.getY(i) > 0.02) off = Math.max(off, Math.abs(p.getZ(i) - (0.03 - 0.15 * p.getY(i)))); ok(off < 0.004, `all segments lie on the face (${(off * 1000).toFixed(2)} mm)`); ok(g !== mesh.geometry, 'the shared geometry stays untouched'); b.dispose();
}
{ // bottle: the baked water goes, moving water comes; without fx nothing changes
  const make = () => { const r = new THREE.Object3D(), s = new THREE.Object3D(); s.userData.hs = { part: 'water_still' }; r.add(s); return [r, s]; }, H = { level: 0.5, profile: [[0.02, 0], [0.03, 0.01], [0.03, 0.12]] };
  let [r, s] = make(), got = null; const b = Object.create(full); b.setup(r, H, { hs, fx: { liquid: (n, o) => (got = o, { dispose() { got = 'gone'; } }) } }); ok(got.level === 0.5 && got.lid && !s.visible, 'moving water with a lid, baked water hidden'); b.dispose(); ok(got === 'gone' && s.visible, 'dispose gives everything back');
  [r, s] = make(); Object.create(full).setup(r, H, { hs, fx: {} }); ok(s.visible, 'no fx: the baked water stays'); [r, s] = make(); Object.create(full).setup(r, H, { hs, report() {}, fx: { liquid() { throw new Error('x'); } } }); ok(s.visible, 'an error in fx leaves the baked water');
}
console.log(bad ? `${bad} failed` : 'all passed'); process.exit(bad ? 1 : 0);
