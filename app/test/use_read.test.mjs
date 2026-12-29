// Books, magazines, newspaper, letters. node app/test/use_read.test.mjs [part of a name]
import { suite } from './interact.kit.mjs';
import { THREE, Y, make, sheet, thing } from './use_lib.test.mjs';
import book from '../src/behaviors/use_book.js';
import envelope from '../src/behaviors/use_envelope.js';
import paper from '../src/behaviors/use_paper.js';
import target from '../src/behaviors/use_target.js';
const { test, ok, near, say, run } = suite(), B = { use_book: book, use_envelope: envelope, use_paper: paper, use_target: target };
const flat = (k, name, w, h, t, at = [0, Y + 0.0005, -0.75]) => thing(k, name, at, new THREE.BoxGeometry(w, t, h).translate(0, t / 2, 0), { mass: 0.2, mat: 'paper', behavior: 'use_book' });

for (const [name, w, h, t, inside] of [['magazine', 0.216, 0.276, 0.005, 'magazine'], ['notebook', 0.203, 0.267, 0.009, 'lined'], ['newspaper', 0.305, 0.280, 0.0072, 'news'], ['book', 0.15, 0.22, 0.026, 'text']]) test(`${name}: opens, leafs both ways, closes, is itself again`, async () => {
  const [k, x] = await make((k) => ({ b: flat(k, name, w, h, t) }), B), b = k.inst('use_book'); ok(b.inside === inside, b.inside); k.stand(0, -0.25, [0, 1.5, -3]); k.take(x.b); k.click('Mouse2'); k.seconds(1.4); ok(b.open === 1 && b.show?.visible, `open ${b.open}`); ok(!x.b.mesh.visible, 'closed one still drawn'); near(b.hs.w, w, 1e-3, 'width'); near(b.hs.h, name === 'newspaper' ? h * 2 : h, 1e-3, 'height'); const box = new THREE.Box3().setFromObject(b.show).getSize(new THREE.Vector3()); say('open mm', box.toArray().map((v) => (v * 1000).toFixed(0)).join('x')); ok(box.x > w * 1.9 && box.x < w * 2 + t + 0.03, 'not two pages wide');
  const c = new THREE.Vector3().setFromMatrixPosition(b.show.matrixWorld).project(k.sys.camera); ok(Math.abs(c.x) < 0.5 && Math.abs(c.y) < 0.6, `not before the eyes: ${c.x.toFixed(2)} ${c.y.toFixed(2)}`); k.click('Mouse2'); k.seconds(0.9); ok(b.page === 1, `page ${b.page}`); k.down('Mouse2'); k.frame({ wheel: -1 }); k.up('Mouse2'); k.seconds(0.9); ok(b.page === 0, `back to ${b.page}`); k.down('Mouse2'); k.seconds(0.6); k.up('Mouse2'); k.seconds(1); ok(!b.show && x.b.mesh.visible, 'not closed'); ok(k.sys.grab.held === x.b, 'dropped'); if (name === 'newspaper') ok(k.heard('page_turn') >= 3, 'sound'); k.clean();
});
test('the picture of the cover stays on the cover', async () => {
  const [k, x] = await make((k) => ({ b: flat(k, 'magazine', 0.216, 0.276, 0.005) }), B), b = k.inst('use_book'); k.stand(0, -0.25, [0, 1.5, -3]); k.take(x.b); b.start(); const uv = b.sheets[3].uv.array, a = b.cover.at(-0.108, -0.138), z = b.cover.at(0.108, 0.138); say('corner uv', a.map((v) => v.toFixed(2)).join(), z.map((v) => v.toFixed(2)).join()); near(Math.abs(a[0] - z[0]), 1, 0.02, 'u over the cover'); near(Math.abs(a[1] - z[1]), 1, 0.02, 'v over the cover'); near(Math.abs(uv[0] - uv[uv.length - 2]), 0.98, 0.03, 'mapped'); k.sys.grab.drop(); k.seconds(1.2); ok(!b.show, 'stays open without a hand'); k.clean();
});
test('a letter is torn open and read, strip and envelope stay', async () => {
  const [k, x] = await make((k) => ({ e: sheet(k, [0, Y + 0.0005, -0.75], { w: 0.241, d: 0.105, nx: 12, nz: 8, name: 'letter', mass: 0.008, behavior: 'use_envelope' }) }), B), b = k.inst('use_envelope'); k.stand(0, -0.3, [0, Y, -0.8]); k.take(x.e); let letter = null; k.sys.events.on('letter', (e) => { letter = e; }); k.down('Mouse2'); k.seconds(0.7); k.up('Mouse2'); k.seconds(1.2); ok(letter, 'not open'); ok(k.sys.grab.held === letter.node, 'letter not in the hand'); ok(!x.e.parent, 'the closed envelope is still there'); const bits = [...k.phys.props].filter((r) => /piece of paper/.test(r.hs.name)); ok(bits.length === 2, `pieces ${bits.length}`); say('areas cm2', bits.map((r) => (r.area * 1e4).toFixed(0)).join()); for (const r of bits) ok(r.p1.y < 1.2 && r.p1.y > -0.05, `piece at ${r.p1.y}`); ok(b.done, 'state'); k.clean();
});
run();
