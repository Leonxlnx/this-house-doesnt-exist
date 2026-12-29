// Nobody touches anything: a room is loaded and its loose things get five seconds. What fell, slid, tipped, sits inside something, floats or never comes to rest was put down wrong by its layout.
//   node --max-old-space-size=900 app/test/join/visits/run.mjs arrive --room f1_dining      -> build/t/playtest/arrive/<room>.json and a list by kind
import fs from 'node:fs'; import path from 'node:path';
import { fmt, xy } from './visit.mjs';
const i = process.argv.indexOf('--room'), ROOM = i < 0 ? 'f1_dining' : process.argv[i + 1], OUT = path.resolve(import.meta.dirname, '../../../../build/t/playtest/arrive');

export default { rooms: [ROOM], room: ROOM, async story(v) {
  const { phys } = v, Q = v.THREE.Quaternion, mine = () => [...phys.props].filter((r) => r.body && r.node.parent), all = mine(), out = { room: ROOM, things: all.length, fell: [], moved: [], inside: [], floats: [], awake: [] };
  await v.step(`the loose things of ${ROOM} stay where they were put`, async () => {
    await v.until(() => !phys.arriving.length, 12); await v.seconds(4); const q = new Q(), at = (r) => `${xy(r.home.p)} z ${fmt(r.home.p.y)}`;
    for (const r of mine()) {
      const t = r.body.translation(), o = r.body.rotation(), side = Math.hypot(t.x - r.home.p.x, t.z - r.home.p.z), down = r.home.p.y - t.y, turn = (r.home.q.angleTo(q.set(o.x, o.y, o.z, o.w)) * 180) / Math.PI, up = v.V(0, 1, 0).applyQuaternion(r.home.q).angleTo(v.V(0, 1, 0).applyQuaternion(q)) * 180 / Math.PI, round = /sphere|cylinder/.test(r.hs?.collider ?? '');
      const w = { id: v.id(r.node), of: v.id(r.node.parent), at: at(r), side: +(side * 1000).toFixed(1), down: +(down * 1000).toFixed(1), turn: +turn.toFixed(1), tilt: +up.toFixed(1), mass: r.mass }; if (r.node.parent === v.sys.scene || w.of === ROOM) delete w.of;
      if (down > 0.03 || (up > 35 && !round)) out.fell.push(w); else if (side > 0.008 || Math.abs(down) > 0.006 || up > 4) out.moved.push(w); if (r.awake && !r.body.isSleeping()) out.awake.push({ ...w, speed: +r.speed?.toFixed?.(3) });
    }
    for (const [r, d] of v.scanDepth(true)) if (d.deep > (/fabric|foam/.test(`${r.mat} ${d.who.mat}`) ? 0.026 : 0.007)) out.inside.push({ id: v.id(r.node), deep: +(d.deep * 1000).toFixed(1), who: v.id(d.who.node), kind: d.who.kind, at: at(r) });
    for (const l of [out.fell, out.moved]) l.sort((a, b) => Math.abs(b.down) + b.side - Math.abs(a.down) - a.side); out.inside.sort((a, b) => b.deep - a.deep); fs.mkdirSync(OUT, { recursive: true }); fs.writeFileSync(path.join(OUT, `${ROOM}.json`), JSON.stringify(out, null, 1));
    const say = (n, l, f, k = 60) => { if (l.length) v.say(`${n}: ${l.length}${l.slice(0, k).map((x) => `\n   ${f(x)}`).join('')}`); }; say('FELL OR TIPPED', out.fell, (x) => `${x.id}${x.of ? ` in ${x.of}` : ''}  ${x.at}  ${x.down} mm down, ${x.side} mm aside, tilted ${x.tilt}`); say('MOVED', out.moved, (x) => `${x.id}  ${x.at}  ${x.down} mm down, ${x.side} mm aside, tilted ${x.tilt}`, 40); say('INSIDE SOMETHING', out.inside, (x) => `${x.id}  ${x.at}  ${x.deep} mm in ${x.who} (${x.kind})`); say('NOT AT REST', out.awake, (x) => `${x.id}  ${x.at}  ${x.speed} m/s`, 20);
    v.need(!out.fell.length, `${out.fell.length} fell or tipped`); return `${all.length} things, ${out.fell.length} fell or tipped, ${out.moved.length} moved a little, ${out.inside.length} inside something, ${out.awake.length} not at rest`;
  }, { allow: /inside/ });
} };
