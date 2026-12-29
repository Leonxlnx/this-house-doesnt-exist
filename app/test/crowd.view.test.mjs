// world/crowd.js in the real page: is the picture the same with and without it, and does everything appear when a cupboard opens?
// A script for tools/shot.mjs, NOT RUN YET (rendering was paused when it was written). Works with and without the hook line in world/index.js.
//   node tools/shot.mjs --script app/test/crowd.view.test.mjs --part same --res 1280x720 --timeout 900        stills with and without, difference per view
//   node tools/shot.mjs --script app/test/crowd.view.test.mjs --part live --ui --res 1280x720 --timeout 900   draw calls, naps, every cupboard and drawer opened once
// Pictures: build/shots/crowd/. Blender axes, metres.
import path from 'node:path';
import { sharp } from '../../tools/compare.mjs';

const ROOMS = ['f1_foyer', 'f1_living', 'f1_kitchen', 'f1_dining'], DIR = 'build/shots/crowd';
const VIEWS = { kitchen: { pos: [6.9, 6.4, 1.6], target: [1.2, 9.4, 1.0] }, sink: { pos: [1.9, 7.0, 1.55], target: [0.2, 8.1, 1.15] }, living: { pos: [9.4, 10.6, 1.6], target: [15.2, 7.4, 1.1] }, dining: { pos: [5.6, 6.3, 1.6], target: [8.0, 9.4, 1.0] } };

/** Share of the pixels that differ by more than 8 of 255 in one colour, and the box around them. */
async function differs(a, b) {
  const [x, y] = await Promise.all([a, b].map((f) => sharp(f).removeAlpha().raw().toBuffer({ resolveWithObject: true }))), { width: w, height: h, channels: c } = x.info; let n = 0; const box = [w, h, 0, 0];
  for (let i = 0; i < w * h; i++) { let d = 0; for (let k = 0; k < c; k++) d = Math.max(d, Math.abs(x.data[i * c + k] - y.data[i * c + k])); if (d > 8) { n++; const px = i % w, py = (i / w) | 0; box[0] = Math.min(box[0], px); box[1] = Math.min(box[1], py); box[2] = Math.max(box[2], px); box[3] = Math.max(box[3], py); } }
  return { percent: +((n / (w * h)) * 100).toFixed(3), box: n ? box : null };
}

export default async function look({ evaluate, still, save, log, args, sleep, ROOT }) {
  await evaluate(`await Promise.all(${JSON.stringify(ROOMS)}.map((r) => sys.world.loadRoom(r)))`);
  // without the hook line: started here, and the rooms that are loaded change over
  log('crowd', await evaluate(`{ let how = 'by the hook line'; if (!sys.crowd) { how = 'by this script'; const m = await import('/src/world/crowd.js'); const C = m.createCrowd(sys); C.on = false; C.set(true); } await sys.crowd.drain(); return how; }`));
  const turn = (on) => evaluate(`sys.crowd.set(${on}); await sys.crowd.drain(); for (let i = 0; i < 4; i++) house.frame(1 / 60); return sys.world.batches.stats();`);
  if ((args.part ?? 'same') === 'same') {
    for (const [name, job] of Object.entries(VIEWS)) {
      if (args.view && !args.view.split(',').includes(name)) continue; const files = []; for (const on of [true, false]) { const s = await turn(on), f = `${DIR}/${name}_${on ? 'with' : 'without'}.png`; await still(f, job); files.push(path.resolve(ROOT, f)); log(name, on ? 'with' : 'without', JSON.stringify(s)); }
      const d = await differs(...files); log(name, d.percent < 0.05 ? 'SAME' : 'DIFFERENT, LOOK AT IT', JSON.stringify(d));
    }
    await turn(true); return 'done';
  }
  // a normal page: what a picture costs, then every lid once
  await evaluate(`sys.physics.playing = true; Object.assign(sys.crowd.times, { shut: 200, look: 100 })`); await sleep(15000);
  for (const [name, job] of Object.entries(VIEWS)) { const out = {}; for (const on of [true, false]) { await turn(on); out[on ? 'with' : 'without'] = await evaluate(`await house.view(${JSON.stringify(job)}); sys.renderer.info.autoReset = false; let t = 0; for (let i = 0; i < 40; i++) { if (i === 10) t = performance.now(); sys.renderer.info.reset(); house.frame(1 / 60); } t = (performance.now() - t) / 30; const i = sys.renderer.info.render, r = { calls: i.calls, triangles: i.triangles, ms: +t.toFixed(2) }; sys.renderer.info.autoReset = true; return r;`); } log(name, JSON.stringify(out)); }
  await turn(true); await sleep(12000); log('stats', JSON.stringify(await evaluate('sys.crowd.stats()')));
  const lids = await evaluate(`const n = new Map(); for (const p of sys.physics.props) for (const j of p.thing?.lids ?? []) n.set(j, (n.get(j) ?? 0) + 1); window.__lids = [...n.keys()]; return [...n].map(([j, k]) => [j.node.userData.id ?? j.node.name, k]);`); log('things hidden behind closed parts', JSON.stringify(lids));
  log('one can look through these although they are closed (percent)', JSON.stringify(await evaluate(`return sys.physics.list.filter((j) => j.closes).map((j) => [j.name ?? j.node.name, Math.round(sys.crowd.front(j) * 100)]).filter((x) => x[1] > 1);`)));      // more than 2: its contents are always drawn
  for (let i = 0; i < lids.length; i++) {
    const r = await evaluate(`const j = window.__lids[${i}], mine = [...sys.physics.props].filter((p) => p.thing?.lids?.includes(j)), was = mine.map((p) => p.p1.clone()); j.target(j.farValue * 0.8); house.frame(1 / 60);
      const late = mine.filter((p) => p.thing.shut || p.thing.out).map((p) => p.node.name); for (let i = 0; i < 90; i++) house.frame(1 / 60); const fell = mine.filter((p, k) => p.p1.y < was[k].y - 0.02).map((p) => p.node.name); window.__at = j.node.getWorldPosition(new THREE.Vector3()).toArray(); return { things: mine.length, late, fell };`);
    if (r.late.length || r.fell.length || i % 8 === 0) { const [x, y, z] = await evaluate('window.__at'); await evaluate(`const c = new THREE.Vector3(...sys.world.rooms.get(sys.world.roomAt(new THREE.Vector3(${x}, ${y}, ${z})) ?? 'f1_kitchen').aabb.getCenter(new THREE.Vector3()).toArray()); const d = c.sub(new THREE.Vector3(${x}, ${y}, ${z})).setY(0).normalize(); await house.view({ pos: [${x} + d.x * 1.1, -(${z} + d.z * 1.1), Math.max(1.5, ${y} + 0.5)], target: [${x}, ${-z}, ${y}], fov: 69 }); for (let i = 0; i < 12; i++) house.frame(1 / 60);`); await save(`${DIR}/open_${i}.png`); }
    log(lids[i][0], JSON.stringify(r)); await evaluate(`window.__lids[${i}].target(0); for (let i = 0; i < 90; i++) house.frame(1 / 60);`);
  }
  log('stats', JSON.stringify(await evaluate('sys.crowd.stats()'))); return 'done';
}
