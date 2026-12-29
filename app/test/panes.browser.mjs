// A mug through the living room window, then the glass of the patio door, the television and a mirror. Pictures in build/shots/panes_*.png.
// node tools/shot.mjs --script app/test/panes.browser.mjs --res 1280x720 --timeout 420 [--only window,slider,tv,mirror]
export default async ({ page, house, still, evaluate, log, args }) => {
  const only = args.only ? args.only.split(',') : ['window', 'slider', 'tv', 'mirror'], S = 'build/shots/panes_', C = +args.converge || 28;
  await evaluate(() => {
    const { sys } = window.__house, T = sys.THREE; const w = (window.__panes = { log: [], cost: [], at: -1, n: 0 }); sys.events.on('pane', (e) => { w.log.push([e.kind, e.state, e.id, w.n]); if (w.at < 0 && e.state !== 'repaired') w.at = w.n; });
    /** Blender axes. */ w.v = (a) => new T.Vector3(a[0], a[2], -a[1]);
    w.thing = (re) => { let best = null; for (const r of new Set(sys.physics.recs.values())) if (r.kind === 'prop' && r.body && re.test(r.node.userData?.id ?? r.node.name)) { best = r; if (!r.used) break; } if (best) best.used = true; return best; };
    /** One picture at a time until something breaks (at most n), with the cost of each. */
    w.run = (n, untilHit) => { const t = []; for (let i = 0; i < n; i++) { const a = performance.now(); window.__house.step(1 / 60); t.push(+(performance.now() - a).toFixed(1)); w.n++; if (untilHit && w.at >= 0) break; } w.cost.push(...t); return t; };
    w.throw = (re, from, to, speed) => { const r = w.thing(re); if (!r) return null; const a = w.v(from), b = w.v(to), d = b.clone().sub(a), t = Math.hypot(d.x, d.z) / speed, v = new T.Vector3(d.x / t, d.y / t + 4.905 * t, d.z / t); sys.physics.place(r.node, a, new T.Quaternion()); r.body.setLinvel(v, true); r.body.setAngvel({ x: 3, y: 5, z: 2 }, true); w.at = -1; w.flying = r; return { id: r.node.userData?.id ?? r.node.name, mass: r.mass, mat: r.mat, visible: r.node.visible, t }; };
    return sys.panes ? sys.panes.stats() : 'no panes';
  }).then((x) => log('panes', JSON.stringify(x)));
  /** Rooms that came with the last view settle in the next step and take the speed out of everything that flies: first a second of nothing. */
  const throwing = async (...a) => { await house('step', 1); await evaluate(() => { const P = window.__house.sys.panes; P.finish(); window.__panes.log.length = 0; }); log('throw', JSON.stringify(await page.evaluate(([re, ...b]) => window.__panes.throw(new RegExp(re), ...b), a))); };
  const until = async (n, hit = false) => log(hit ? 'to the hit' : 'after', JSON.stringify(await page.evaluate(([k, h]) => { const t = window.__panes.run(k, h); return { pictures: t.length, worst: Math.max(...t), all: t.slice(0, 60).join(' '), hit: window.__panes.at }; }, [n, hit])));
  const state = async (what) => log(what, JSON.stringify(await evaluate(() => { const w = window.__panes, { sys } = window.__house, f = w.flying; return { events: w.log.splice(0), stats: sys.panes.stats(), thing: f?.body ? { at: [f.p1.x, -f.p1.z, f.p1.y].map((x) => +x.toFixed(2)), speed: +f.lv.length().toFixed(2) } : 'gone', calls: sys.renderer.info.render.calls, cost: +(sys.panes.spent ?? 0).toFixed(3) }; })));
  const shot = (name, pos, target, fov = 69, extra = {}) => still(`${S}${name}.png`, { pos, target, fov, converge: C, ...extra }).then(() => log('picture', name));

  if (only.includes('window')) {
    const eye = [13.75, 8.75, 1.55], look = [12.75, 11.8, 1.2]; await shot('w0_before', eye, look); log('gpu before', JSON.stringify(await house('gpu', 20)));
    await throwing('mug', [13.35, 8.95, 1.45], [12.78, 11.8, 1.1], 9); await until(60, true); await state('hit'); await shot('w1_016', eye, look); await until(3); await shot('w2_066', eye, look); await until(8); await shot('w3_200', eye, look); await until(108); await state('2 s'); await shot('w4_2s', eye, look);
    log('gpu after', JSON.stringify(await house('gpu', 20)));
    await shot('w5_close', [13.2, 10.7, 1.5], [12.75, 11.8, 0.95]); await shot('w6_floor', [13.3, 10.5, 1.25], [12.8, 11.55, 0.0]); await shot('w7_outside', [12.2, 13.9, 1.5], [12.9, 11.8, 0.9]);
  }
  if (only.includes('slider')) {
    const eye = [7.2, 8.9, 1.55], look = [8.3, 11.8, 1.0]; await shot('s0_before', eye, look); await house('step', 1); await evaluate(() => { const w = window.__panes, P = window.__house.sys.panes; w.at = -1; const u = [...P.units].find((x) => x.kind === 'tempered' && /fixed_a/.test(x.id)) ?? [...P.units].find((x) => x.kind === 'tempered'); w.u = u; return P.strike(u, { at: w.v([8.6, 11.8, 1.25]), dir: { x: 0, y: 0, z: -1 }, severity: 1.6, speed: 9 }); }).then((x) => log('strike', x));
    await until(60, true); await until(4); await shot('s1_066', eye, look); await until(20); await shot('s2_400', eye, look); await until(120); await state('slider 2 s'); await shot('s3_2s', eye, look); await shot('s4_floor', [8.2, 10.6, 1.2], [8.6, 11.7, 0]);
  }
  if (only.includes('tv')) { const eye = [13.0, 7.9, 1.55], look = [15.4, 7.6, 1.6]; await throwing('mug', [13.0, 7.3, 1.6], [15.42, 7.5, 1.85], 8); await until(60, true); await until(6); await shot('t1_100', eye, look); await until(90); await state('tv'); await shot('t2', [13.9, 7.7, 1.6], [15.4, 7.6, 1.75]); }
  if (only.includes('mirror')) { await house('step', 1); await evaluate(() => { const P = window.__house.sys.panes, u = [...P.units].find((x) => x.kind === 'mirror'); if (!u) return 'no mirror'; P.pose(u); return [P.strike(u, { severity: 1.5, speed: 6 }), u.id, u.centre.toArray()]; }).then((x) => log('mirror', JSON.stringify(x))); await until(120); await state('mirror'); await shot('m1', [5.2, 2.5, 1.6], [4.67, 1.33, 1.55], 60, { room: 'f1_foyer' }); }
};
