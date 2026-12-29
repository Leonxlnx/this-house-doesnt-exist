// The crowd inside the whole app without a browser: does it start by itself, does it hide, nap and bundle with the real times, does a cupboard open in the same picture?
// Run: node app/test/join/boot.mjs "rooms=f1_kitchen&room=f1_kitchen" --frames 30 --script app/test/crowd.join.test.mjs
export default async ({ house, sys, picture, breathe, say }) => {
  const C = sys.crowd; if (!C) { say('CROWD NOT STARTED: hook line in app/src/world/index.js, or ?crowd=0'); return; }
  const line = (w) => say(`crowd ${w}: ${JSON.stringify(C.stats())}`), run = async (s, until) => { const t = performance.now(); let n = 0; while (performance.now() - t < s * 1000 && !until?.()) { picture(); if (++n % 3 === 0) await breathe(); } return n; };
  line('at the start'); sys.physics.playing = true; let last = -1, same = 0; await run(60, () => { const s = C.stats(); same = s.sealed === last && s.napping === s.sealed ? same + 1 : 0; last = s.sealed; return same > 40 && !s.work; }); line('after a while'); say(`pieces of work: ${JSON.stringify(C.pieces, (k, v) => (typeof v === 'number' ? +v.toFixed(1) : v))}`);
  const by = new Map(); for (const p of sys.physics.props) for (const j of p.thing?.lids ?? []) by.set(j, (by.get(j) ?? 0) + 1); say(`fronts that hide something: ${[...by].map(([j, n]) => `${j.name ?? j.node.name} ${n}`).join(', ')}`);
  for (const [j] of [...by].filter(([x]) => !x.locked && !x.parentJoint).slice(0, 8)) { const mine = [...sys.physics.props].filter((p) => p.thing?.lids?.includes(j)); j.target(j.farValue * 0.7); let n = 0; while (j.idle && n++ < 10) picture(); picture(); const late = mine.filter((p) => p.thing.shut || p.thing.out).length; await run(2); say(`${j.name}: ${mine.length} things, ${late} late, open ${(j.open01 * 100).toFixed(0)} %`); j.target(0); await run(3); }
  line('at the end');
};
